"""Tests unitarios para el contrato de partes de personal y el generador sintético."""

import json
import pytest
from pydantic import ValidationError

from src.contracts.parte_personal import (
    ConvenioTipo,
    PartePersonalContrato,
    Quincena,
    RagChunkContrato,
    RegistroDiario,
)
from src.synthetic.generar_partes import (
    generar_parte_ficticio,
    guardar_dataset_sintetico,
    parte_a_chunks_rag,
)


def _crear_parte_base(**overrides) -> PartePersonalContrato:
    datos = {
        "documento_id": "DOC-TEST0001",
        "empleado_nombre": "Juan Pérez",
        "legajo": "1234",
        "sector": "Mantenimiento",
        "convenio": ConvenioTipo.BASE,
        "quincena": Quincena.PRIMERA,
        "mes": 7,
        "anio": 2026,
        "registros_diarios": [
            RegistroDiario(dia_mes=1, estado_jornada="TRABAJADO", horas_normales=8.0),
            RegistroDiario(dia_mes=15, estado_jornada="TRABAJADO", horas_normales=8.0),
        ],
    }
    datos.update(overrides)
    return PartePersonalContrato(**datos)


def test_parte_valido_primera_y_segunda_quincena() -> None:
    parte_1ra = _crear_parte_base(
        quincena=Quincena.PRIMERA,
        registros_diarios=[
            RegistroDiario(dia_mes=1, estado_jornada="TRABAJADO", horas_normales=8.0),
            RegistroDiario(dia_mes=15, estado_jornada="FRANCO"),
        ],
    )
    parte_2da = _crear_parte_base(
        quincena=Quincena.SEGUNDA,
        mes=7,
        registros_diarios=[
            RegistroDiario(dia_mes=16, estado_jornada="TRABAJADO", horas_normales=8.0),
            RegistroDiario(dia_mes=31, estado_jornada="TRABAJADO", horas_extra_50=2.0),
        ],
    )
    assert len(parte_1ra.registros_diarios) == 2
    assert len(parte_2da.registros_diarios) == 2


def test_rechaza_dia_16_en_primera_quincena() -> None:
    with pytest.raises(ValidationError, match="1ra quincena"):
        _crear_parte_base(
            quincena=Quincena.PRIMERA,
            registros_diarios=[RegistroDiario(dia_mes=16, estado_jornada="TRABAJADO")],
        )


def test_rechaza_dia_15_en_segunda_quincena() -> None:
    with pytest.raises(ValidationError, match="2da quincena"):
        _crear_parte_base(
            quincena=Quincena.SEGUNDA,
            registros_diarios=[RegistroDiario(dia_mes=15, estado_jornada="TRABAJADO")],
        )


@pytest.mark.parametrize(
    ("mes", "dia_mes"),
    [
        (2, 30),
        (4, 31),
    ],
)
def test_rechaza_fechas_inexistentes_en_calendario(mes: int, dia_mes: int) -> None:
    with pytest.raises(ValidationError, match="no existe"):
        _crear_parte_base(
            quincena=Quincena.SEGUNDA,
            mes=mes,
            anio=2026,
            registros_diarios=[RegistroDiario(dia_mes=dia_mes, estado_jornada="TRABAJADO")],
        )


@pytest.mark.parametrize("legajo_invalido", ["AB12", "12", "1234567"])
def test_rechaza_legajo_invalido(legajo_invalido: str) -> None:
    with pytest.raises(ValidationError):
        _crear_parte_base(legajo=legajo_invalido)


@pytest.mark.parametrize("horas_invalidas", [25.0, -1.0])
def test_rechaza_horas_fuera_de_rango(horas_invalidas: float) -> None:
    with pytest.raises(ValidationError):
        RegistroDiario(dia_mes=1, estado_jornada="TRABAJADO", horas_normales=horas_invalidas)


def test_generador_ficticio_es_reproducible() -> None:
    parte_a = generar_parte_ficticio(seed=42)
    parte_b = generar_parte_ficticio(seed=42)
    assert parte_a == parte_b
    assert parte_a.documento_id == parte_b.documento_id


def test_parte_a_chunks_rag_calcula_totales_y_metadatos() -> None:
    parte = _crear_parte_base(
        registros_diarios=[
            RegistroDiario(
                dia_mes=2,
                estado_jornada="TRABAJADO",
                horas_normales=8.0,
                horas_extra_50=2.5,
                horas_extra_100=1.0,
                observacion="Mantenimiento preventivo.",
            ),
            RegistroDiario(
                dia_mes=3,
                estado_jornada="TRABAJADO",
                horas_normales=8.0,
                horas_extra_50=1.5,
            ),
        ]
    )
    chunks = parte_a_chunks_rag(parte)
    assert len(chunks) == 1
    chunk = chunks[0]
    assert isinstance(chunk, RagChunkContrato)
    assert chunk.chunk_id == f"{parte.documento_id}_resumen"
    assert "16.0h normales" in chunk.content
    assert "4.0h extra al 50%" in chunk.content
    assert "1.0h extra al 100%" in chunk.content
    assert "Mantenimiento preventivo." in chunk.content
    for value in chunk.metadata.values():
        assert isinstance(value, (str, int, float, bool))


def test_guardar_dataset_sintetico_escribe_archivos_validos(tmp_path) -> None:
    partes, chunks = guardar_dataset_sintetico(output_dir=tmp_path, cantidad=3)
    assert len(partes) == 3
    assert len(chunks) == 3

    partes_json = json.loads((tmp_path / "partes_ficticios.json").read_text(encoding="utf-8"))
    assert len(partes_json) == 3
    for item in partes_json:
        PartePersonalContrato.model_validate(item)

    lineas_jsonl = (tmp_path / "rag_chunks.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lineas_jsonl) == 3
    for linea in lineas_jsonl:
        RagChunkContrato.model_validate(json.loads(linea))


def test_datos_sinteticos_usan_identidad_ficticia() -> None:
    parte = generar_parte_ficticio(seed=42)
    assert parte.empresa_o_base == "SAN FRANCISCO"
    assert parte.formulario_codigo == "SFI-PD-001"
    for r in parte.registros_diarios:
        assert r.equipo_o_zona in {"SFI-101", "BASE-NORTE", "ZONA-A"}

    chunks = parte_a_chunks_rag(parte)
    assert len(chunks) == 1
    assert "SFI-PD-001" in chunks[0].content
