"""Tests unitarios determinísticos para motor PE2, contratos Entrada/Salida y exportador Excel."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import anthropic
import httpx
import openai
import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from src.contracts.parte_personal import (
    CategoriaParte,
    ConvenioTipo,
    DesarraigoOPermanencia,
    DiagramaTrabajo,
    Entrada,
    EstadoFranco,
    FeriadoOFrancoTrabajado,
    FilaCargaParte,
    RolTitular,
    Salida,
    TipoTrasladoTemporario,
)
from src.evaluar_pe2 import CONSULTAS_CON_ESPERADO, evaluar_respuesta_contra_esperado
from src.exporters.excel_exporter import (
    COLUMNAS_CAR_MNG_CABECERA,
    COLUMNAS_CAR_MNG_PARTES_DIARIOS,
    exportar_excel_3_hojas,
    transformar_salida_a_export_y_resumen,
)
from src.motor import (
    DEFAULT_ANTHROPIC_MODEL,
    PrecioModeloDesconocidoError,
    RespuestaCrudaLLM,
    SYSTEM_PROMPT_PATH,
    USER_PROMPT_PATH,
    calcular_costo_usd,
    cargar_plantillas_prompt,
    crear_proveedor_desde_env,
    motor,
)


def _entrada_base(**overrides) -> Entrada:
    datos = {
        "id_legajo": "7104",
        "apellido": "Gómez",
        "nombres": "Martín Ezequiel",
        "codigo_puesto": "MEC",
        "puesto": "Técnico Mecánico Especializado",
        "id_centro_coste": "CC-1001",
        "centro_coste": "Taller Base Norte",
        "convenio": ConvenioTipo.BASE,
        "diagrama": DiagramaTrabajo.D14X7,
        "titular_rol": RolTitular.OPERARIO,
        "fecha_inicio_periodo": date(2026, 10, 16),
        "fecha_fin_periodo": date(2026, 11, 15),
        "texto_parte_crudo": "Parte SFI-PD-001: 16/10 08:00 a 20:00 (12h EQ-101).",
    }
    datos.update(overrides)
    return Entrada(**datos)


def _salida_json_valido(*, hs_trab: float = 12.0, confianza: float = 0.95) -> str:
    return json.dumps(
        {
            "categoria": "parte_valido",
            "resumen_interpretacion": "Jornada diurna de 12 horas en equipo EQ-101.",
            "requiere_humano": False,
            "confianza": confianza,
            "motivo_revision": None,
            "alertas_hitl": [],
            "filas_diarias": [
                {
                    "fecha": "2026-10-16",
                    "h_inicio": "08:00",
                    "h_hasta": "20:00",
                    "hs_trab": hs_trab,
                    "e_50": 4.0,
                    "fdo_ft": None,
                    "franco": None,
                    "desar_perm": None,
                    "equipo": "EQ-101",
                    "viaje": 0.0,
                    "traslado_temporario": "ninguno",
                    "adicional_por_zona": True,
                    "guardia_pasiva": 0.0,
                    "comentario": "Mantenimiento preventivo",
                }
            ],
        }
    )


class _ProveedorMock:
    def __init__(
        self,
        respuestas: list[RespuestaCrudaLLM | Exception],
        *,
        nombre_proveedor: str = "local",
        nombre_modelo: str = "ai/gemma4:e4b-qat",
        sin_costo_directo: bool = True,
    ) -> None:
        self._respuestas = list(respuestas)
        self.nombre_proveedor = nombre_proveedor
        self.nombre_modelo = nombre_modelo
        self.sin_costo_directo = sin_costo_directo
        self.prompts_recibidos: list[str] = []
        self.system_prompts_recibidos: list[str] = []

    def generar(self, system_prompt: str, user_prompt: str) -> RespuestaCrudaLLM:
        self.system_prompts_recibidos.append(system_prompt)
        self.prompts_recibidos.append(user_prompt)
        item = self._respuestas.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def test_entrada_rechaza_datos_invalidos() -> None:
    with pytest.raises(ValidationError):
        _entrada_base(id_legajo="AB12")
    with pytest.raises(ValidationError):
        _entrada_base(texto_parte_crudo="corto")
    with pytest.raises(ValidationError):
        _entrada_base(
            fecha_inicio_periodo=date(2026, 11, 15),
            fecha_fin_periodo=date(2026, 10, 16),
        )


def test_salida_y_fila_validan_reglas_de_negocio() -> None:
    # Franco Gozado con hs_trab > 0 debe fallar
    with pytest.raises(ValidationError, match="Franco Gozado"):
        FilaCargaParte(
            fecha=date(2026, 10, 17),
            hs_trab=8.0,
            franco=EstadoFranco.FRANCO_GOZADO,
        )

    # Hora con patrón inválido debe fallar
    with pytest.raises(ValidationError):
        FilaCargaParte(fecha=date(2026, 10, 17), h_inicio="25:99")

    # fuera_de_tema exige filas_diarias vacías y requiere_humano=True
    with pytest.raises(ValidationError, match="fuera_de_tema"):
        Salida(
            categoria=CategoriaParte.FUERA_DE_TEMA,
            resumen_interpretacion="Consulta sobre vacaciones de Gerencia.",
            requiere_humano=False,
            confianza=0.95,
        )

    # confianza < 0.8 exige requiere_humano=True
    with pytest.raises(ValidationError, match="confianza < 0.8"):
        Salida(
            categoria=CategoriaParte.PARTE_AMBIGUO_HITL,
            resumen_interpretacion="Imagen borrosa con horario incompleto.",
            requiere_humano=False,
            confianza=0.6,
        )


def test_plantillas_system_y_user_separadas_y_sin_mezcla() -> None:
    assert SYSTEM_PROMPT_PATH.exists()
    assert USER_PROMPT_PATH.exists()
    sys_txt, usr_tmpl = cargar_plantillas_prompt()
    assert "ESQUEMA JSON OBLIGATORIO DE SALIDA" in sys_txt
    assert "{texto_parte_crudo}" not in sys_txt
    assert "ESQUEMA JSON OBLIGATORIO" not in usr_tmpl

    entrada = _entrada_base()
    user_msg = usr_tmpl.format(**entrada.model_dump(mode="json"))
    assert "SFI-PD-001" in user_msg
    assert entrada.id_legajo in user_msg
    assert "<parte_crudo>" in user_msg

    mock = _ProveedorMock([
        RespuestaCrudaLLM(
            texto=_salida_json_valido(),
            tokens_entrada=100,
            tokens_salida=50,
            modelo="claude-haiku-4-5-20251001",
            proveedor="anthropic",
        )
    ], nombre_proveedor="anthropic", nombre_modelo="claude-haiku-4-5-20251001", sin_costo_directo=False)
    res = motor(entrada, proveedor=mock)
    assert "salida" in res
    assert "REGLAS DE CLASIFICACIÓN" in mock.system_prompts_recibidos[0]
    assert entrada.texto_parte_crudo in mock.prompts_recibidos[0]
    assert entrada.texto_parte_crudo not in mock.system_prompts_recibidos[0]


def test_motor_flujo_exitoso_local_y_cloud() -> None:
    resp_local = RespuestaCrudaLLM(
        texto=f"```json\n{_salida_json_valido()}\n```",
        tokens_entrada=300,
        tokens_salida=120,
        modelo="ai/gemma4:e4b-qat",
        proveedor="local",
    )
    res_local = motor(_entrada_base(), proveedor=_ProveedorMock([resp_local]))
    assert "salida" in res_local
    assert res_local["intentos"] == 1
    assert res_local["costo_usd"] == 0.0
    assert res_local["costo_equivalente_gpt4o_mini_usd"] > 0.0
    assert res_local["tokens"] == {"tokens_entrada": 300, "tokens_salida": 120}
    assert res_local["latencia_ms"] >= 0.0

    resp_cloud = RespuestaCrudaLLM(
        texto=_salida_json_valido(),
        tokens_entrada=1_000_000,
        tokens_salida=1_000_000,
        modelo="gpt-4o-mini",
        proveedor="openai",
    )
    res_cloud = motor(
        _entrada_base(),
        proveedor=_ProveedorMock(
            [resp_cloud],
            nombre_proveedor="openai",
            nombre_modelo="gpt-4o-mini",
            sin_costo_directo=False,
        ),
    )
    assert res_cloud["costo_usd"] == pytest.approx(0.75)


def test_motor_reintenta_una_vez_si_falla_validacion(caplog) -> None:
    invalida = RespuestaCrudaLLM(
        texto=_salida_json_valido(hs_trab=30.0),  # fuera de rango [0..24]
        tokens_entrada=200,
        tokens_salida=80,
        modelo="ai/gemma4:e4b-qat",
        proveedor="local",
    )
    valida = RespuestaCrudaLLM(
        texto=_salida_json_valido(hs_trab=12.0),
        tokens_entrada=250,
        tokens_salida=90,
        modelo="ai/gemma4:e4b-qat",
        proveedor="local",
    )
    mock = _ProveedorMock([invalida, valida])
    res = motor(_entrada_base(), proveedor=mock)

    assert "salida" in res
    assert res["intentos"] == 2
    assert res["tokens"] == {"tokens_entrada": 450, "tokens_salida": 170}
    assert "hs_trab" in mock.prompts_recibidos[1]
    assert "hs_trab" in caplog.text


def test_motor_devuelve_error_estructurado_si_falla_dos_veces() -> None:
    invalida_1 = RespuestaCrudaLLM(
        texto=_salida_json_valido(confianza=1.8),
        tokens_entrada=100,
        tokens_salida=50,
        modelo="ai/gemma4:e4b-qat",
        proveedor="local",
    )
    invalida_2 = RespuestaCrudaLLM(
        texto="{json roto",
        tokens_entrada=110,
        tokens_salida=20,
        modelo="ai/gemma4:e4b-qat",
        proveedor="local",
    )
    res = motor(_entrada_base(), proveedor=_ProveedorMock([invalida_1, invalida_2]))

    assert "error" in res
    assert res["error"]["tipo"] == "validation_error"
    assert res["intentos"] == 2
    assert res["tokens"] == {"tokens_entrada": 210, "tokens_salida": 70}
    assert any("Invalid JSON" in c or "json_sintaxis" in c for c in res["error"]["campos_fallidos"])


def test_motor_captura_errores_de_api() -> None:
    req = httpx.Request("POST", "http://localhost:12434/engines/llama.cpp/v1/chat/completions")
    resp_429 = httpx.Response(429, request=req)
    rate_err = openai.RateLimitError("rate limit", response=resp_429, body=None)
    res_rate = motor(_entrada_base(), proveedor=_ProveedorMock([rate_err]))
    assert res_rate["error"]["tipo"] == "rate_limit"

    conn_err = openai.APIConnectionError(request=req)
    res_conn = motor(_entrada_base(), proveedor=_ProveedorMock([conn_err]))
    assert res_conn["error"]["tipo"] == "connection_error"

    req_ant = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    resp_429_ant = httpx.Response(429, request=req_ant)
    ant_rate = anthropic.RateLimitError("rate limit", response=resp_429_ant, body=None)
    res_ant_rate = motor(
        _entrada_base(),
        proveedor=_ProveedorMock(
            [ant_rate],
            nombre_proveedor="anthropic",
            nombre_modelo=DEFAULT_ANTHROPIC_MODEL,
            sin_costo_directo=False,
        ),
    )
    assert res_ant_rate["error"]["tipo"] == "rate_limit"

    resp_401_ant = httpx.Response(401, request=req_ant)
    ant_auth = anthropic.AuthenticationError("invalid api key", response=resp_401_ant, body=None)
    res_ant_auth = motor(
        _entrada_base(),
        proveedor=_ProveedorMock(
            [ant_auth],
            nombre_proveedor="anthropic",
            nombre_modelo=DEFAULT_ANTHROPIC_MODEL,
            sin_costo_directo=False,
        ),
    )
    assert res_ant_auth["error"]["tipo"] == "auth_error"


def test_crear_proveedor_default_anthropic_y_costo_haiku(monkeypatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key-123")
    prov = crear_proveedor_desde_env()
    assert prov.nombre_proveedor == "anthropic"
    assert prov.nombre_modelo == DEFAULT_ANTHROPIC_MODEL

    resp_haiku = RespuestaCrudaLLM(
        texto=_salida_json_valido(),
        tokens_entrada=1_000_000,
        tokens_salida=1_000_000,
        modelo="claude-haiku-4-5-20251001",
        proveedor="anthropic",
    )
    res_haiku = motor(
        _entrada_base(),
        proveedor=_ProveedorMock(
            [resp_haiku],
            nombre_proveedor="anthropic",
            nombre_modelo="claude-haiku-4-5-20251001",
            sin_costo_directo=False,
        ),
    )
    assert res_haiku["costo_usd"] == pytest.approx(6.00)  # $1.00 in + $5.00 out


def test_modelo_sin_tarifa_falla_y_no_devuelve_cero(monkeypatch) -> None:
    with pytest.raises(PrecioModeloDesconocidoError, match="no tiene precio publicado"):
        calcular_costo_usd("modelo-desconocido-xyz", 1000, 500, sin_costo_directo=False)

    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("LLM_MODEL", "modelo-inexistente-999")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key-123")
    from src.motor import ConfiguracionProveedorError
    with pytest.raises(ConfiguracionProveedorError, match="no tiene precio publicado"):
        crear_proveedor_desde_env()

    res_err = motor(
        _entrada_base(),
        proveedor=_ProveedorMock(
            [RespuestaCrudaLLM(texto=_salida_json_valido(), tokens_entrada=100, tokens_salida=50, modelo="modelo-sin-tarifa", proveedor="openai")],
            nombre_proveedor="openai",
            nombre_modelo="modelo-sin-tarifa",
            sin_costo_directo=False,
        ),
    )
    assert res_err["error"]["tipo"] == "pricing_error"


def test_evaluador_kpi_separa_extraccion_y_reglas() -> None:
    _, entrada, esperado = CONSULTAS_CON_ESPERADO[0]
    res_mock = {
        "salida": {
            "categoria": "parte_valido",
            "resumen_interpretacion": "Jornada 12h + Franco Gozado.",
            "requiere_humano": False,
            "confianza": 0.95,
            "alertas_hitl": [],
            "filas_diarias": [
                {
                    "fecha": "2026-10-16",
                    "h_inicio": "08:00",
                    "h_hasta": "20:00",
                    "hs_trab": 12.0,
                    "e_50": 0.0,
                    "equipo": "EQ-101",
                    "adicional_por_zona": True,
                },
                {
                    "fecha": "2026-10-17",
                    "hs_trab": 0.0,
                    "franco": "Franco Gozado",
                },
            ],
        },
        "intentos": 1,
    }
    ev = evaluar_respuesta_contra_esperado(entrada, res_mock, esperado)
    assert ev["esquema_ok"] is True
    assert ev["reintentos_ok"] is True
    assert ev["exactitud_extraccion_pct"] == 100.0
    assert ev["exactitud_reglas_pct"] == 100.0


def test_exportador_excel_3_hojas_y_csv_con_hitl(tmp_path: Path) -> None:
    entrada = _entrada_base()
    salida = Salida(
        categoria=CategoriaParte.PARTE_VALIDO,
        resumen_interpretacion="Parte completo con diurna 12h, franco gozado, feriado y permanencia.",
        requiere_humano=False,
        confianza=0.97,
        filas_diarias=[
            FilaCargaParte(
                fecha=date(2026, 10, 16),
                h_inicio="08:00",
                h_hasta="20:00",
                hs_trab=12.0,
                e_50=4.0,
                equipo="EQ-101",
                adicional_por_zona=True,
                comentario="Diurna 12h",
            ),
            FilaCargaParte(
                fecha=date(2026, 10, 17),
                hs_trab=0.0,
                franco=EstadoFranco.FRANCO_GOZADO,
                equipo="EQ-101",
                comentario="Franco Gozado",
            ),
            FilaCargaParte(
                fecha=date(2026, 10, 18),
                h_inicio="20:00",
                h_hasta="08:00",
                hs_trab=12.0,
                fdo_ft=FeriadoOFrancoTrabajado.FERIADO,
                desar_perm=DesarraigoOPermanencia.PERMANENCIA,
                equipo="EQ-102",
                viaje=1.5,
                traslado_temporario=TipoTrasladoTemporario.PORC_20,
                comentario="Feriado nocturno con permanencia",
            ),
        ],
    )

    xlsx_path = tmp_path / "salida.xlsx"
    csv_path = tmp_path / "salida.csv"

    with pytest.raises(PermissionError, match="aprobación humana"):
        exportar_excel_3_hojas(entrada, salida, xlsx_path, csv_path=csv_path, aprobado_hitl=False)

    exportar_excel_3_hojas(entrada, salida, xlsx_path, csv_path=csv_path, aprobado_hitl=True)
    assert xlsx_path.exists()
    assert csv_path.exists()

    wb = load_workbook(xlsx_path)
    assert wb.sheetnames == ["Parte_Digitalizado", "Export", "Resumen_Variables"]

    ws_export = wb["Export"]
    assert ws_export["A1"].value == "CAR_ROL_TAREAS_JOB"
    assert ws_export["A5"].value == "CAR_MNG_PARTES_DIARIOS"
    headers_23 = [ws_export.cell(row=6, column=c).value for c in range(1, 24)]
    assert headers_23 == COLUMNAS_CAR_MNG_PARTES_DIARIOS
    assert headers_23[15] == "Adicional por Zona"
    assert headers_23[16] == "Traslado"

    # Fila de cabecera CAR_MNG_CABECERA_PARTE_DIARIO
    assert ws_export["A11"].value == "CAR_MNG_CABECERA_PARTE_DIARIO"
    headers_8 = [ws_export.cell(row=12, column=c).value for c in range(1, 9)]
    assert headers_8 == COLUMNAS_CAR_MNG_CABECERA

    _, resumen = transformar_salida_a_export_y_resumen(entrada, salida)
    assert resumen.horas_extras_50 == pytest.approx(4.0)
    assert resumen.feriado_nacional_pago == pytest.approx(12.0)
    assert resumen.horas_extras_nocturnas_100 == pytest.approx(12.0)
    assert resumen.vianda_alm_cena == pytest.approx(2.0)
    assert resumen.vianda_acta == pytest.approx(2.0)
    assert resumen.vianda_desayuno == pytest.approx(0.5)
    assert resumen.traslado_temporario_20 == pytest.approx(1.0)
    assert resumen.tiempo_de_viaje == pytest.approx(1.5)
    assert resumen.adicional_por_zona_dias == pytest.approx(1.0)
    assert resumen.permanencia_dias == pytest.approx(1.0)

    ws_vars = wb["Resumen_Variables"]
    etiquetas_vars = {ws_vars.cell(row=r, column=1).value for r in range(5, 20)}
    assert "Tiempo de Viaje" in etiquetas_vars
    assert "Traslado Temporario 20%" in etiquetas_vars
    assert "Feriado Nacional Pago" in etiquetas_vars

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == COLUMNAS_CAR_MNG_PARTES_DIARIOS
    assert len(rows) == 4  # header + 3 filas
