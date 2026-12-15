"""Evaluación de las 5 consultas reales/sintéticas para Pre-Entrega 2."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.contracts.parte_personal import ConvenioTipo, DiagramaTrabajo, Entrada, RolTitular, Salida
from src.exporters.excel_exporter import exportar_excel_3_hojas
from src.motor import PRECIOS_POR_MILLON_TOKENS, crear_proveedor_desde_env, motor

CONSULTAS_PE2: list[tuple[str, Entrada]] = [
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
    ),
]


def ejecutar_evaluacion(*, exportar: bool = False, json_out: Path | None = None) -> None:
    """Corre las 5 consultas PE2 e imprime la tabla de medición + promedios."""
    proveedor = crear_proveedor_desde_env()
    p_in, p_out = PRECIOS_POR_MILLON_TOKENS.get(proveedor.nombre_modelo, (0.0, 0.0))
    print(
        f"Proveedor activo: {proveedor.nombre_proveedor} | Modelo: {proveedor.nombre_modelo} | "
        f"Tarifa publicada: ${p_in:.2f} / ${p_out:.2f} USD por 1M tokens"
    )

    filas_tabla: list[str] = []
    registros_json: list[dict] = []
    tokens_in_tot = 0
    tokens_out_tot = 0
    costo_tot = 0.0
    latencias: list[float] = []
    validaciones_ok = 0

    export_dir = _REPO_ROOT / "data" / "synthetic" / "pe2_runs"

    for idx, (nombre, entrada) in enumerate(CONSULTAS_PE2, start=1):
        res = motor(entrada, proveedor=proveedor)
        valido = "salida" in res
        if valido:
            validaciones_ok += 1
        t_in = res["tokens"]["tokens_entrada"]
        t_out = res["tokens"]["tokens_salida"]
        costo = res["costo_usd"]
        lat = res["latencia_ms"]

        tokens_in_tot += t_in
        tokens_out_tot += t_out
        costo_tot += costo
        latencias.append(lat)

        categoria = res["salida"]["categoria"] if valido else res["error"]["tipo"]
        filas_tabla.append(
            f"| {idx} | {nombre} | {'Sí' if valido else 'No'} ({categoria}) | "
            f"{t_in} / {t_out} | ${costo:.6f} | {lat:.1f} |"
        )
        registros_json.append(
            {
                "id": idx,
                "consulta": nombre,
                "valido": valido,
                "categoria": categoria,
                "tokens_entrada": t_in,
                "tokens_salida": t_out,
                "costo_usd": costo,
                "latencia_ms": lat,
                "intentos": res.get("intentos", 0),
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

    n = len(CONSULTAS_PE2)
    prom_in = tokens_in_tot / n
    prom_out = tokens_out_tot / n
    prom_costo = costo_tot / n
    prom_lat = sum(latencias) / n

    if json_out is not None:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "proveedor": proveedor.nombre_proveedor,
            "modelo": proveedor.nombre_modelo,
            "precio_entrada_usd_1m": p_in,
            "precio_salida_usd_1m": p_out,
            "validaciones_ok": validaciones_ok,
            "total_consultas": n,
            "promedios": {
                "tasa_validacion": validaciones_ok / n,
                "tokens_entrada": round(prom_in, 1),
                "tokens_salida": round(prom_out, 1),
                "costo_usd": round(prom_costo, 6),
                "latencia_ms": round(prom_lat, 1),
            },
            "consultas": registros_json,
        }
        json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n| # | Consulta | ¿Validó? | Tokens (entrada / salida) | Costo USD | Latencia ms |")
    print("| --- | --- | --- | --- | --- | --- |")
    for f in filas_tabla:
        print(f)
    print(
        f"| **Prom.** | **5 consultas ({validaciones_ok}/5 válidas)** | "
        f"**{validaciones_ok / n:.0%}** | **{prom_in:.0f} / {prom_out:.0f}** | "
        f"**${prom_costo:.6f}** | **{prom_lat:.1f}** |"
    )
    print(
        "\nReferencia KPI técnico PE1: meta >= 95% exactitud visual, "
        "100% reglas determinísticas y <= 1 reintento por parte."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluación de 5 consultas PE2")
    parser.add_argument("--export", action="store_true", help="Exporta Excel 3 hojas y CSV para casos válidos")
    parser.add_argument("--json-out", type=Path, default=None, help="Guarda métricas reales de evaluación en JSON")
    args = parser.parse_args()
    ejecutar_evaluacion(exportar=args.export, json_out=args.json_out)
