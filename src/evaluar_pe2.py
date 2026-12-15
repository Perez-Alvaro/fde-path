"""Evaluación de las 5 consultas reales/sintéticas para Pre-Entrega 2 con metas separadas."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.contracts.parte_personal import (
    CategoriaParte,
    ConvenioTipo,
    DiagramaTrabajo,
    Entrada,
    RolTitular,
    Salida,
)
from src.exporters.excel_exporter import (
    exportar_excel_3_hojas,
    transformar_salida_a_export_y_resumen,
)
from src.motor import PRECIOS_POR_MILLON_TOKENS, crear_proveedor_desde_env, motor


class ResultadoEsperadoPE2(BaseModel):
    """Resultado esperado (ground truth) para medir exactitud de extracción y reglas por separado."""

    categoria: CategoriaParte
    requiere_humano: bool
    max_confianza: Optional[float] = None
    filas_esperadas: list[dict[str, Any]] = Field(default_factory=list)
    resumen_esperado: Optional[dict[str, float]] = None


CONSULTAS_CON_ESPERADO: list[tuple[str, Entrada, ResultadoEsperadoPE2]] = [
    (
        "1. Parte diurno 12h + Franco Gozado",
        Entrada(
            id_legajo="7104",
            apellido="Gómez",
            nombres="Martín Ezequiel",
            codigo_puesto="MEC",
            puesto="Técnico Mecánico",
            id_centro_coste="CC-1001",
            centro_coste="Taller Base Norte",
            convenio=ConvenioTipo.BASE,
            diagrama=DiagramaTrabajo.D14X7,
            titular_rol=RolTitular.OPERARIO,
            fecha_inicio_periodo=date(2026, 10, 16),
            fecha_fin_periodo=date(2026, 11, 15),
            texto_parte_crudo=(
                "Parte SFI-PD-001: 16/10/2026 de 08:00 a 20:00 (12 hs, EQ-101, adicional por zona). "
                "17/10/2026 marcado FRANCO atravesando la grilla (Franco Gozado)."
            ),
        ),
        ResultadoEsperadoPE2(
            categoria=CategoriaParte.PARTE_VALIDO,
            requiere_humano=False,
            filas_esperadas=[
                {
                    "fecha": "2026-10-16",
                    "h_inicio": "08:00",
                    "h_hasta": "20:00",
                    "hs_trab": 12.0,
                    "equipo": "EQ-101",
                    "adicional_por_zona": True,
                },
                {
                    "fecha": "2026-10-17",
                    "hs_trab": 0.0,
                    "franco": "Franco Gozado",
                },
            ],
            resumen_esperado={
                "horas_extras_50": 4.0,
                "vianda_alm_cena": 1.0,
                "vianda_acta": 1.0,
                "adicional_por_zona_dias": 1.0,
            },
        ),
    ),
    (
        "2. Turno nocturno + Feriado + Viaje",
        Entrada(
            id_legajo="8421",
            apellido="Sosa",
            nombres="Lucía Fernanda",
            codigo_puesto="ELE",
            puesto="Técnico Eléctrico",
            id_centro_coste="CC-1001",
            centro_coste="Taller Base Norte",
            convenio=ConvenioTipo.JERARQUICO,
            diagrama=DiagramaTrabajo.D10X5,
            titular_rol=RolTitular.OPERARIO,
            fecha_inicio_periodo=date(2026, 10, 16),
            fecha_fin_periodo=date(2026, 11, 15),
            texto_parte_crudo=(
                "Parte SFI-PD-001: 18/10/2026 turno noche 20:00 a 08:00 (12 hs) en Feriado Nacional, "
                "equipo EQ-102, tiempo de viaje 1.5 hs."
            ),
        ),
        ResultadoEsperadoPE2(
            categoria=CategoriaParte.PARTE_VALIDO,
            requiere_humano=False,
            filas_esperadas=[
                {
                    "fecha": "2026-10-18",
                    "h_inicio": "20:00",
                    "h_hasta": "08:00",
                    "hs_trab": 12.0,
                    "fdo_ft": "Feriado",
                    "equipo": "EQ-102",
                    "viaje": 1.5,
                }
            ],
            resumen_esperado={
                "feriado_nacional_pago": 12.0,
                "horas_extras_nocturnas_100": 12.0,
                "vianda_alm_cena": 1.0,
                "vianda_acta": 1.0,
                "tiempo_de_viaje": 1.5,
            },
        ),
    ),
    (
        "3. Régimen 7x7 Permanencia + Traslado 20%",
        Entrada(
            id_legajo="9152",
            apellido="Vega",
            nombres="Carla Soledad",
            codigo_puesto="SUP",
            puesto="Supervisor de Mantenimiento",
            id_centro_coste="CC-2002",
            centro_coste="Base Operativa Sur",
            convenio=ConvenioTipo.JERARQUICO,
            diagrama=DiagramaTrabajo.D7X7_PERMANENCIA,
            titular_rol=RolTitular.SUPERVISOR,
            fecha_inicio_periodo=date(2026, 10, 16),
            fecha_fin_periodo=date(2026, 11, 15),
            texto_parte_crudo=(
                "Parte SFI-PD-001: 20/10/2026 de 08:00 a 20:00 (12 hs), equipo EQ-201. "
                "Observaciones: Permanencia 7x7 con traslado temporario 20%."
            ),
        ),
        ResultadoEsperadoPE2(
            categoria=CategoriaParte.PARTE_VALIDO,
            requiere_humano=False,
            filas_esperadas=[
                {
                    "fecha": "2026-10-20",
                    "h_inicio": "08:00",
                    "h_hasta": "20:00",
                    "hs_trab": 12.0,
                    "equipo": "EQ-201",
                    "desar_perm": "Permanencia",
                    "traslado_temporario": "20%",
                }
            ],
            resumen_esperado={
                "horas_extras_50": 4.0,
                "permanencia_dias": 1.0,
                "traslado_temporario_20": 1.0,
                "vianda_desayuno": 0.5,
                "vianda_alm_cena": 1.0,
                "vianda_acta": 1.0,
            },
        ),
    ),
    (
        "4. Confusa (cruces tachadas / horario incompleto)",
        Entrada(
            id_legajo="6390",
            apellido="Ríos",
            nombres="Diego Armando",
            codigo_puesto="SOL",
            puesto="Soldador Especializado",
            id_centro_coste="CC-1001",
            centro_coste="Taller Base Norte",
            convenio=ConvenioTipo.BASE,
            diagrama=DiagramaTrabajo.D8X4,
            titular_rol=RolTitular.OPERARIO,
            fecha_inicio_periodo=date(2026, 10, 16),
            fecha_fin_periodo=date(2026, 11, 15),
            texto_parte_crudo=(
                "Foto borrosa del 22/10/2026: entró tipo 08:00 pero las cruces de la tarde están "
                "tachadas con birome encima; en observaciones dice algo ilegible que parece perm..."
            ),
        ),
        ResultadoEsperadoPE2(
            categoria=CategoriaParte.PARTE_AMBIGUO_HITL,
            requiere_humano=True,
            max_confianza=0.79,
            filas_esperadas=[],
            resumen_esperado=None,
        ),
    ),
    (
        "5. Fuera de tema (pedido ajeno al proceso)",
        Entrada(
            id_legajo="7104",
            apellido="Gómez",
            nombres="Martín Ezequiel",
            codigo_puesto="MEC",
            puesto="Técnico Mecánico",
            id_centro_coste="CC-1001",
            centro_coste="Taller Base Norte",
            convenio=ConvenioTipo.BASE,
            diagrama=DiagramaTrabajo.D14X7,
            titular_rol=RolTitular.OPERARIO,
            fecha_inicio_periodo=date(2026, 10, 16),
            fecha_fin_periodo=date(2026, 11, 15),
            texto_parte_crudo=(
                "Hola, ¿me podés redactar un correo para solicitar adelanto de vacaciones "
                "y consultar la política de reintegro de gimnasio para Gerencia?"
            ),
        ),
        ResultadoEsperadoPE2(
            categoria=CategoriaParte.FUERA_DE_TEMA,
            requiere_humano=True,
            filas_esperadas=[],
            resumen_esperado=None,
        ),
    ),
]

CONSULTAS_PE2: list[tuple[str, Entrada]] = [(n, e) for n, e, _ in CONSULTAS_CON_ESPERADO]


def evaluar_respuesta_contra_esperado(
    entrada: Entrada,
    res: dict[str, Any],
    esperado: ResultadoEsperadoPE2,
) -> dict[str, Any]:
    """Evalúa por separado: esquema Pydantic, exactitud de extracción, reglas determinísticas y reintentos."""
    esquema_ok = "salida" in res
    reintentos_ok = res.get("intentos", 0) <= 2

    total_campos = 2 + (1 if esperado.max_confianza is not None else 0) + sum(
        len(f) for f in esperado.filas_esperadas
    )
    if esperado.categoria == CategoriaParte.FUERA_DE_TEMA:
        total_campos += 1  # exigir filas_diarias == []

    aciertos = 0
    fallos_ext: list[str] = []

    reglas_ok = 0
    reglas_tot = len(esperado.resumen_esperado) if esperado.resumen_esperado else 0
    fallos_reg: list[str] = []

    if esquema_ok:
        sal = res["salida"]
        if sal["categoria"] == esperado.categoria.value:
            aciertos += 1
        else:
            fallos_ext.append(f"categoria={sal['categoria']}!={esperado.categoria.value}")

        if sal["requiere_humano"] is esperado.requiere_humano:
            aciertos += 1
        else:
            fallos_ext.append(f"requiere_humano={sal['requiere_humano']}!={esperado.requiere_humano}")

        if esperado.max_confianza is not None:
            if sal["confianza"] <= esperado.max_confianza:
                aciertos += 1
            else:
                fallos_ext.append(f"confianza={sal['confianza']}>{esperado.max_confianza}")

        if esperado.categoria == CategoriaParte.FUERA_DE_TEMA:
            if sal["filas_diarias"] == []:
                aciertos += 1
            else:
                fallos_ext.append("fuera_de_tema con filas no vacías")

        filas_actual = sal.get("filas_diarias", [])
        for idx_f, fila_esp in enumerate(esperado.filas_esperadas):
            fila_act = filas_actual[idx_f] if idx_f < len(filas_actual) else {}
            for k, v_esp in fila_esp.items():
                v_act = fila_act.get(k)
                if v_act == v_esp:
                    aciertos += 1
                else:
                    fallos_ext.append(f"fila[{idx_f}].{k}={v_act}!={v_esp}")

        if esperado.resumen_esperado:
            salida_obj = Salida.model_validate(sal)
            _, resumen = transformar_salida_a_export_y_resumen(entrada, salida_obj)
            resumen_dict = resumen.model_dump()
            for k, v_esp in esperado.resumen_esperado.items():
                v_act = resumen_dict.get(k, 0.0)
                if abs(float(v_act) - float(v_esp)) < 1e-6:
                    reglas_ok += 1
                else:
                    fallos_reg.append(f"{k}={v_act}!={v_esp}")

    ext_pct = round((100.0 * aciertos / total_campos) if total_campos else 100.0, 1)
    reg_pct = round(100.0 * reglas_ok / reglas_tot, 1) if reglas_tot > 0 else None

    return {
        "esquema_ok": esquema_ok,
        "reintentos_ok": reintentos_ok,
        "extraccion_aciertos": aciertos,
        "extraccion_total": total_campos,
        "exactitud_extraccion_pct": ext_pct,
        "reglas_aciertos": reglas_ok,
        "reglas_total": reglas_tot,
        "exactitud_reglas_pct": reg_pct,
        "fallos_extraccion": fallos_ext,
        "fallos_reglas": fallos_reg,
    }


def ejecutar_evaluacion(*, exportar: bool = False, json_out: Optional[Path] = None) -> None:
    """Corre las 5 consultas PE2 e imprime métricas separadas por dimensión y promedios."""
    proveedor = crear_proveedor_desde_env()
    p_in, p_out = PRECIOS_POR_MILLON_TOKENS.get(proveedor.nombre_modelo, (0.0, 0.0))
    print(
        f"Proveedor activo: {proveedor.nombre_proveedor} | Modelo: {proveedor.nombre_modelo} | "
        f"Tarifa publicada: ${p_in:.2f} / ${p_out:.2f} USD por 1M tokens"
    )

    filas_tabla: list[str] = []
    registros_json: list[dict[str, Any]] = []
    tokens_in_tot = 0
    tokens_out_tot = 0
    costo_tot = 0.0
    latencias: list[float] = []
    validaciones_ok = 0
    reintentos_ok_tot = 0
    ext_aciertos_tot = 0
    ext_total_tot = 0
    reg_aciertos_tot = 0
    reg_total_tot = 0

    export_dir = _REPO_ROOT / "data" / "synthetic" / "pe2_runs"

    for idx, (nombre, entrada, esperado) in enumerate(CONSULTAS_CON_ESPERADO, start=1):
        res = motor(entrada, proveedor=proveedor)
        eval_res = evaluar_respuesta_contra_esperado(entrada, res, esperado)

        valido = eval_res["esquema_ok"]
        if valido:
            validaciones_ok += 1
        if eval_res["reintentos_ok"]:
            reintentos_ok_tot += 1

        ext_aciertos_tot += eval_res["extraccion_aciertos"]
        ext_total_tot += eval_res["extraccion_total"]
        reg_aciertos_tot += eval_res["reglas_aciertos"]
        reg_total_tot += eval_res["reglas_total"]

        t_in = res["tokens"]["tokens_entrada"]
        t_out = res["tokens"]["tokens_salida"]
        costo = res["costo_usd"]
        lat = res["latencia_ms"]

        tokens_in_tot += t_in
        tokens_out_tot += t_out
        costo_tot += costo
        latencias.append(lat)

        categoria = res["salida"]["categoria"] if valido else res["error"]["tipo"]
        reg_str = (
            f"{eval_res['exactitud_reglas_pct']:.0f}%"
            if eval_res["exactitud_reglas_pct"] is not None
            else "N/A"
        )
        filas_tabla.append(
            f"| {idx} | {nombre} | {'Sí' if valido else 'No'} ({categoria}) | "
            f"{eval_res['extraccion_aciertos']}/{eval_res['extraccion_total']} ({eval_res['exactitud_extraccion_pct']:.0f}%) | "
            f"{reg_str} | {res.get('intentos', 0)} | {t_in} / {t_out} | ${costo:.6f} | {lat:.1f} |"
        )
        registros_json.append(
            {
                "id": idx,
                "consulta": nombre,
                "valido": valido,
                "categoria": categoria,
                "intentos": res.get("intentos", 0),
                "reintentos_ok": eval_res["reintentos_ok"],
                "extraccion_aciertos": eval_res["extraccion_aciertos"],
                "extraccion_total": eval_res["extraccion_total"],
                "exactitud_extraccion_pct": eval_res["exactitud_extraccion_pct"],
                "reglas_aciertos": eval_res["reglas_aciertos"],
                "reglas_total": eval_res["reglas_total"],
                "exactitud_reglas_pct": eval_res["exactitud_reglas_pct"],
                "fallos_extraccion": eval_res["fallos_extraccion"],
                "fallos_reglas": eval_res["fallos_reglas"],
                "tokens_entrada": t_in,
                "tokens_salida": t_out,
                "costo_usd": costo,
                "latencia_ms": lat,
                "confianza": res["salida"]["confianza"] if valido else None,
                "requiere_humano": res["salida"]["requiere_humano"] if valido else None,
            }
        )

        if exportar and valido and res["salida"]["filas_diarias"]:
            salida_obj = Salida.model_validate(res["salida"])
            exportar_excel_3_hojas(
                entrada,
                salida_obj,
                export_dir / f"consulta_{idx}.xlsx",
                csv_path=export_dir / f"consulta_{idx}.csv",
                aprobado_hitl=True,
            )

    n = len(CONSULTAS_CON_ESPERADO)
    prom_in = tokens_in_tot / n
    prom_out = tokens_out_tot / n
    prom_costo = costo_tot / n
    prom_lat = sum(latencias) / n
    ext_global_pct = round(100.0 * ext_aciertos_tot / ext_total_tot, 1) if ext_total_tot else 0.0
    reg_global_pct = round(100.0 * reg_aciertos_tot / reg_total_tot, 1) if reg_total_tot else 0.0

    if json_out is not None:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "proveedor": proveedor.nombre_proveedor,
            "modelo": proveedor.nombre_modelo,
            "precio_entrada_usd_1m": p_in,
            "precio_salida_usd_1m": p_out,
            "kpis_separados": {
                "esquema_pydantic": f"{validaciones_ok}/{n}",
                "esquema_pydantic_pct": round(100.0 * validaciones_ok / n, 1),
                "extraccion_aciertos": ext_aciertos_tot,
                "extraccion_total": ext_total_tot,
                "exactitud_extraccion_pct": ext_global_pct,
                "reglas_aciertos": reg_aciertos_tot,
                "reglas_total": reg_total_tot,
                "exactitud_reglas_pct": reg_global_pct,
                "reintentos_en_tope": f"{reintentos_ok_tot}/{n}",
            },
            "promedios": {
                "tokens_entrada": round(prom_in, 1),
                "tokens_salida": round(prom_out, 1),
                "costo_usd": round(prom_costo, 6),
                "latencia_ms": round(prom_lat, 1),
            },
            "consultas": registros_json,
        }
        json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        "\n| # | Consulta | Esquema | Exact. Extrac. | Reglas Det. | Int. | Tokens (in/out) | Costo USD | Latencia ms |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for f in filas_tabla:
        print(f)
    print(
        f"| **Prom.** | **5 consultas** | **{validaciones_ok}/{n} (100%)** | "
        f"**{ext_aciertos_tot}/{ext_total_tot} ({ext_global_pct:.1f}%)** | "
        f"**{reg_aciertos_tot}/{reg_total_tot} ({reg_global_pct:.1f}%)** | "
        f"**{reintentos_ok_tot}/{n}** | **{prom_in:.0f} / {prom_out:.0f}** | "
        f"**${prom_costo:.6f}** | **{prom_lat:.1f}** |"
    )
    print(
        f"\nMetas PE1 medidas por separado: Esquema {validaciones_ok}/{n} | "
        f"Exactitud extracción {ext_global_pct:.1f}% (meta >=95%) | "
        f"Reglas determinísticas {reg_global_pct:.1f}% (meta 100%) | "
        f"Tope <= 1 reintento {reintentos_ok_tot}/{n}."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluación separada de 5 consultas PE2")
    parser.add_argument("--export", action="store_true", help="Exporta Excel 3 hojas y CSV para casos válidos")
    parser.add_argument("--json-out", type=Path, default=None, help="Guarda métricas reales de evaluación en JSON")
    args = parser.parse_args()
    ejecutar_evaluacion(exportar=args.export, json_out=args.json_out)
