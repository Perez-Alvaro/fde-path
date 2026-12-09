"""Generador sintético reproducible de partes de personal y chunks RAG."""

import json
import random
from pathlib import Path

from src.contracts.parte_personal import (
    ConvenioTipo,
    PartePersonalContrato,
    Quincena,
    RagChunkContrato,
    RegistroDiario,
)

NOMBRES_FICTICIOS = [
    ("Martín Ezequiel Gómez", "7104", "Mantenimiento"),
    ("Lucía Fernanda Sosa", "8421", "Mto. Electrico"),
    ("Diego Armando Ríos", "6390", "Soldadura"),
    ("Carla Soledad Vega", "9152", "Mantenimiento Mecánico"),
]

NOVEDADES_FICTICIAS = [
    "Revisión preventiva de bomba hidráulica y cambio de sellos.",
    "Trabajo en iluminación de mástil por lluvia intensa.",
    "Franco compensatorio asignado según programación de turno.",
    "Traslado transitorio entre bases para soporte operativo.",
]


def generar_parte_ficticio(seed: int = 42) -> PartePersonalContrato:
    """Genera un parte de personal sintético y determinístico según la semilla."""
    rng = random.Random(seed)
    nombre, legajo, sector = rng.choice(NOMBRES_FICTICIOS)
    quincena = rng.choice(list(Quincena))
    dias = range(1, 16) if quincena == Quincena.PRIMERA else range(16, 26)

    registros = []
    for d in dias:
        es_franco = rng.random() < 0.25
        registros.append(
            RegistroDiario(
                dia_mes=d,
                estado_jornada="FRANCO" if es_franco else "TRABAJADO",
                equipo_o_zona=rng.choice(["SFI-101", "BASE-NORTE", "ZONA-A"]),
                horas_normales=0.0 if es_franco else 8.0,
                horas_extra_50=0.0 if es_franco else rng.choice([0.0, 2.0, 3.0]),
                horas_extra_100=1.5 if (not es_franco and rng.random() < 0.15) else 0.0,
                es_franco_compensatorio=es_franco,
                observacion=(
                    rng.choice(NOVEDADES_FICTICIAS)
                    if not es_franco and rng.random() < 0.4
                    else None
                ),
            )
        )

    return PartePersonalContrato(
        documento_id=f"DOC-{rng.randrange(16**8):08X}",
        empleado_nombre=nombre,
        legajo=legajo,
        sector=sector,
        convenio=rng.choice(list(ConvenioTipo)),
        quincena=quincena,
        mes=rng.choice([7, 8]),
        anio=2026,
        validado_rrhh=rng.choice([True, False]),
        firma_jefe_directo=True,
        registros_diarios=registros,
        observaciones_generales="Generado sintéticamente para pruebas de contrato y RAG.",
    )


def parte_a_chunks_rag(parte: PartePersonalContrato) -> list[RagChunkContrato]:
    """Convierte un parte validado en chunks estructurados para indexación RAG."""
    total_normales = sum(r.horas_normales for r in parte.registros_diarios)
    total_he_50 = sum(r.horas_extra_50 for r in parte.registros_diarios)
    total_he_100 = sum(r.horas_extra_100 for r in parte.registros_diarios)
    novedades = [
        f"Día {r.dia_mes}: {r.observacion}"
        for r in parte.registros_diarios
        if r.observacion
    ]

    texto_resumen = (
        f"Parte de personal {parte.formulario_codigo} de {parte.empleado_nombre} "
        f"(Legajo {parte.legajo}), sector {parte.sector}, convenio {parte.convenio.value}, "
        f"correspondiente a {parte.quincena.value} del {parte.mes:02d}/{parte.anio}. "
        f"Acumula {total_normales:.1f}h normales, {total_he_50:.1f}h extra al 50% y "
        f"{total_he_100:.1f}h extra al 100%. "
        + ("Novedades: " + " | ".join(novedades) if novedades else "Sin novedades detalladas.")
    )

    base_metadata: dict[str, str | int | float | bool] = {
        "documento_id": parte.documento_id,
        "legajo": parte.legajo,
        "empleado_nombre": parte.empleado_nombre,
        "sector": parte.sector,
        "convenio": parte.convenio.value,
        "quincena": parte.quincena.value,
        "mes": parte.mes,
        "anio": parte.anio,
        "validado_rrhh": parte.validado_rrhh,
    }

    return [
        RagChunkContrato(
            chunk_id=f"{parte.documento_id}_resumen",
            content=texto_resumen,
            metadata=base_metadata,
            source_type="parte_resumen",
        )
    ]


def guardar_dataset_sintetico(
    output_dir: Path = Path("data/synthetic"), cantidad: int = 5
) -> tuple[list[PartePersonalContrato], list[RagChunkContrato]]:
    """Genera y persiste partes sintéticos (JSON) y chunks RAG (JSONL)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    dataset_partes = [generar_parte_ficticio(seed=i) for i in range(cantidad)]
    chunks = [chunk for p in dataset_partes for chunk in parte_a_chunks_rag(p)]

    partes_path = output_dir / "partes_ficticios.json"
    chunks_path = output_dir / "rag_chunks.jsonl"

    partes_path.write_text(
        json.dumps(
            [p.model_dump(mode="json") for p in dataset_partes],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    with chunks_path.open("w", encoding="utf-8") as fh:
        for chunk in chunks:
            fh.write(json.dumps(chunk.model_dump(mode="json"), ensure_ascii=False) + "\n")

    return dataset_partes, chunks


if __name__ == "__main__":
    out_dir = Path("data/synthetic")
    dataset_partes, chunks = guardar_dataset_sintetico(output_dir=out_dir)

    print(f"Fixtures generados en {out_dir / 'partes_ficticios.json'} y {out_dir / 'rag_chunks.jsonl'}")
    print("\nEjemplo JSON validado (1er parte):")
    print(dataset_partes[0].model_dump_json(indent=2)[:900], "...\n")

    print("Ejemplo chunk RAG:")
    print(json.dumps(chunks[0].model_dump(mode="json"), ensure_ascii=False, indent=2))
