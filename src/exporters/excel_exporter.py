"""Motor determinístico y exportador Excel 3 hojas (.xlsx) + CSV (23 columnas)."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from src.contracts.parte_personal import (
    CabeceraParteDiarioExport,
    ConfigReglasLiquidacion,
    DesarraigoOPermanencia,
    DiagramaTrabajo,
    Entrada,
    EstadoFranco,
    ExportMeta4Bloques,
    FeriadoOFrancoTrabajado,
    FilaCargaParte,
    FilaParteDiarioExport,
    ResumenVariables,
    RolTareasJob,
    Salida,
    TipoTrasladoTemporario,
)

COLUMNAS_CAR_MNG_PARTES_DIARIOS: list[str] = [
    "Fecha de Parte Diario",
    "Horas Trabajadas",
    "Horas extras al 50",
    "Horas extras al 100",
    "Horas Nocturnas",
    "Horas Nocturna al 50",
    "Horas Nocturna al 100",
    "Horas Franco",
    "Feriado Nacional",
    "Dias de Franco",
    "Franco Gozado",
    "Id Rol de Tarea",
    "Vianda Desayuno",
    "Vianda Alm/Cena",
    "Vianda Acta",
    "Adicional por Zona",
    "Traslado",
    "Guardia Pasiva",
    "Id Equipo",
    "Id Yacimiento",
    "Tiempo de Viaje",
    "Id Cliente",
    "Comentario",
]

COLUMNAS_CAR_MNG_CABECERA: list[str] = [
    "Fecha Inicio Periodo",
    "Fecha Fin Periodo",
    "Id Legajo",
    "Apellido y Nombre",
    "Id Periodo",
    "Fecha de Inicio",
    "Puesto",
    "Centro de coste",
]

_FILL_HEADER = PatternFill(start_color="00CCFF", end_color="00CCFF", fill_type="solid")
_FILL_SECTION = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
_FILL_HIGHLIGHT = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
_FONT_BOLD = Font(bold=True)
_FONT_WHITE_BOLD = Font(bold=True, color="FFFFFF")


def _hhmm_a_minutos(hhmm: str) -> int:
    hh, mm = hhmm.split(":")
    return int(hh) * 60 + int(mm)


def calcular_horas_diurnas_nocturnas(
    h_inicio: Optional[str],
    h_hasta: Optional[str],
    hs_trab: float,
    config: ConfigReglasLiquidacion,
) -> tuple[float, float]:
    """Separa determinísticamente las horas trabajadas en diurnas (08-20) y nocturnas (20-08)."""
    if hs_trab <= 0.0:
        return 0.0, 0.0
    if not h_inicio or not h_hasta:
        return round(hs_trab, 2), 0.0

    ini = _hhmm_a_minutos(h_inicio)
    fin = _hhmm_a_minutos(h_hasta)
    if fin <= ini:
        fin += 24 * 60

    diurna_min = 0
    nocturna_min = 0
    ini_diurna = config.hora_inicio_diurna * 60
    fin_diurna = config.hora_fin_diurna * 60

    for minuto in range(ini, fin):
        mod_dia = minuto % (24 * 60)
        if ini_diurna <= mod_dia < fin_diurna:
            diurna_min += 1
        else:
            nocturna_min += 1

    total_min = diurna_min + nocturna_min
    if total_min == 0:
        return round(hs_trab, 2), 0.0

    # Escala proporcional al hs_trab validado si hubo pausas declaradas
    factor = hs_trab / (total_min / 60.0)
    diurnas = round((diurna_min / 60.0) * factor, 2)
    nocturnas = round(hs_trab - diurnas, 2)
    return diurnas, max(0.0, nocturnas)


def _calcular_viandas(
    fila: FilaCargaParte,
    diagrama: DiagramaTrabajo,
    config: ConfigReglasLiquidacion,
) -> tuple[Optional[float], Optional[float], Optional[float]]:
    if fila.franco == EstadoFranco.FRANCO_GOZADO or fila.hs_trab <= 0.0:
        return None, None, None

    es_permanencia = (
        fila.desar_perm == DesarraigoOPermanencia.PERMANENCIA
        or diagrama == DiagramaTrabajo.D7X7_PERMANENCIA
    )
    if es_permanencia:
        # Regla PO: Permanencia 7x7 cobra 2 viandas + 0.5 Vianda Des/Mer = 2.5
        return config.vianda_des_mer_unidad, 1.0, 1.0
    if fila.hs_trab > 10.0:
        return None, 1.0, 1.0
    if fila.hs_trab >= 8.0:
        return None, 1.0, None
    return None, None, None


def transformar_salida_a_export_y_resumen(
    entrada: Entrada,
    salida: Salida,
    config: Optional[ConfigReglasLiquidacion] = None,
) -> tuple[ExportMeta4Bloques, ResumenVariables]:
    """Transforma la salida validada del LLM en los 3 bloques Export y ResumenVariables."""
    cfg = config or ConfigReglasLiquidacion()
    filas_export: list[FilaParteDiarioExport] = []
    resumen = ResumenVariables()

    for fila in sorted(salida.filas_diarias, key=lambda f: f.fecha):
        es_franco_gozado = fila.franco == EstadoFranco.FRANCO_GOZADO
        es_feriado = fila.fdo_ft == FeriadoOFrancoTrabajado.FERIADO
        es_fco_trab = fila.fdo_ft == FeriadoOFrancoTrabajado.FRANCO_TRABAJADO

        v_des, v_alm, v_acta = _calcular_viandas(fila, entrada.diagrama, cfg)
        resumen.vianda_desayuno += v_des or 0.0
        resumen.vianda_alm_cena += v_alm or 0.0
        resumen.vianda_acta += v_acta or 0.0

        adicional_zona_val = 1.0 if fila.adicional_por_zona else None
        if fila.adicional_por_zona:
            resumen.adicional_por_zona_dias += 1.0

        traslado_val = 1.0 if fila.traslado_temporario != TipoTrasladoTemporario.NINGUNO else None
        if fila.traslado_temporario == TipoTrasladoTemporario.PORC_10:
            resumen.traslado_temporario_10 += 1.0
        elif fila.traslado_temporario == TipoTrasladoTemporario.PORC_20:
            resumen.traslado_temporario_20 += 1.0

        if fila.desar_perm == DesarraigoOPermanencia.DESARRAIGO:
            resumen.desarraigo_dias += 1.0
        elif (
            fila.desar_perm == DesarraigoOPermanencia.PERMANENCIA
            or (not es_franco_gozado and entrada.diagrama == DiagramaTrabajo.D7X7_PERMANENCIA)
        ):
            resumen.permanencia_dias += 1.0

        guardia_val = fila.guardia_pasiva if fila.guardia_pasiva > 0 else None
        resumen.tiempo_de_viaje += fila.viaje

        if es_franco_gozado:
            filas_export.append(
                FilaParteDiarioExport(
                    fecha_parte_diario=fila.fecha,
                    franco_gozado=1.0,
                    id_rol_tarea=entrada.codigo_puesto,
                    adicional_por_zona=adicional_zona_val,
                    traslado=traslado_val,
                    guardia_pasiva=guardia_val,
                    id_equipo=fila.equipo or "0",
                    tiempo_de_viaje=fila.viaje,
                    comentario=fila.comentario or "Franco Gozado",
                )
            )
            continue

        hs_diurnas, hs_nocturnas = calcular_horas_diurnas_nocturnas(
            fila.h_inicio, fila.h_hasta, fila.hs_trab, cfg
        )

        he_50: Optional[float] = None
        he_100: Optional[float] = None
        hn_base: Optional[float] = None
        hn_50: Optional[float] = None
        hn_100: Optional[float] = None
        hs_franco: Optional[float] = None
        feriado_nac: Optional[float] = None
        dias_franco: Optional[float] = None

        if es_feriado:
            feriado_nac = 1.0
            if hs_diurnas > 0:
                he_100 = round(hs_diurnas, 2)
                resumen.horas_extras_100 += he_100
            if hs_nocturnas > 0:
                hn_100 = round(hs_nocturnas, 2)
                resumen.horas_extras_nocturnas_100 += hn_100
            resumen.feriado_nacional_pago += round(fila.hs_trab, 2)
        elif es_fco_trab:
            hs_franco = round(fila.hs_trab, 2)
            dias_franco = 1.0
            resumen.hs_franco_trabajado += hs_franco
        else:
            excedente = max(0.0, round(fila.hs_trab - cfg.hs_basico_implicito, 2))
            if fila.hs_trab > 0:
                base_noc = min(hs_nocturnas, max(0.0, cfg.hs_basico_implicito - hs_diurnas))
                if base_noc > 0:
                    hn_base = round(base_noc, 2)
                extra_noc = round(max(0.0, hs_nocturnas - base_noc), 2)
                extra_diu = round(max(0.0, excedente - extra_noc), 2)
                if extra_diu > 0:
                    he_50 = extra_diu
                    resumen.horas_extras_50 += extra_diu
                if extra_noc > 0:
                    hn_50 = extra_noc
                    resumen.horas_extras_nocturnas_50 += extra_noc

        filas_export.append(
            FilaParteDiarioExport(
                fecha_parte_diario=fila.fecha,
                horas_trabajadas=round(fila.hs_trab, 2) if fila.hs_trab > 0 else None,
                horas_extras_50=he_50,
                horas_extras_100=he_100,
                horas_nocturnas=hn_base,
                horas_nocturna_50=hn_50,
                horas_nocturna_100=hn_100,
                horas_franco=hs_franco,
                feriado_nacional=feriado_nac,
                dias_de_franco=dias_franco,
                franco_gozado=None,
                id_rol_tarea=entrada.codigo_puesto,
                vianda_desayuno=v_des,
                vianda_alm_cena=v_alm,
                vianda_acta=v_acta,
                adicional_por_zona=adicional_zona_val,
                traslado=traslado_val,
                guardia_pasiva=guardia_val,
                id_equipo=fila.equipo or "0",
                id_yacimiento="000",
                tiempo_de_viaje=fila.viaje,
                id_cliente="0",
                comentario=fila.comentario,
            )
        )

    bloque_export = ExportMeta4Bloques(
        rol_tareas_job=RolTareasJob(
            codigo_puesto=entrada.codigo_puesto,
            id_centro_coste=entrada.id_centro_coste,
        ),
        partes_diarios=filas_export,
        cabecera=CabeceraParteDiarioExport(
            fecha_inicio_periodo=entrada.fecha_inicio_periodo,
            fecha_fin_periodo=entrada.fecha_fin_periodo,
            id_legajo=entrada.id_legajo,
            apellido_y_nombre=f"{entrada.apellido.upper()}, {entrada.nombres.upper()}",
            id_periodo=1,
            fecha_de_inicio=entrada.fecha_inicio_periodo,
            puesto=entrada.puesto,
            centro_de_coste=entrada.centro_coste,
        ),
    )
    return bloque_export, resumen


def _escribir_hoja_parte_digitalizado(wb: Workbook, entrada: Entrada, salida: Salida) -> None:
    ws = wb.active
    ws.title = "Parte_Digitalizado"

    ws.append(["FORMULARIO SFI-PD-001 · PARTE DIGITALIZADO (ETAPA 1)"])
    ws["A1"].font = _FONT_WHITE_BOLD
    ws["A1"].fill = _FILL_SECTION

    ws.append(["Legajo", entrada.id_legajo, "Apellido", entrada.apellido, "Nombres", entrada.nombres])
    ws.append(
        [
            "Puesto",
            f"{entrada.codigo_puesto} - {entrada.puesto}",
            "Centro de coste",
            f"{entrada.id_centro_coste} - {entrada.centro_coste}",
            "Estado HITL",
            "APROBADO",
        ]
    )
    ws.append(
        [
            "Categoría LLM",
            salida.categoria.value,
            "Confianza",
            salida.confianza,
            "Alertas HITL",
            " | ".join(salida.alertas_hitl) if salida.alertas_hitl else "Sin alertas",
        ]
    )
    ws.append([])

    headers = [
        "Fecha",
        "H. Inicio",
        "H. Hasta",
        "hs Trab",
        "E 50",
        "Fdo/FT",
        "Franco",
        "Desar/Perm",
        "Equipo",
        "Viaje",
        "Comentario",
    ]
    ws.append(headers)
    row_hdr = ws.max_row
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=row_hdr, column=col)
        cell.font = _FONT_BOLD
        cell.fill = _FILL_HEADER

    for fila in sorted(salida.filas_diarias, key=lambda f: f.fecha):
        ws.append(
            [
                fila.fecha.strftime("%d/%m/%Y"),
                fila.h_inicio or "",
                fila.h_hasta or "",
                fila.hs_trab,
                fila.e_50,
                fila.fdo_ft.value if fila.fdo_ft else "",
                fila.franco.value if fila.franco else "",
                fila.desar_perm.value if fila.desar_perm else "",
                fila.equipo or "",
                fila.viaje,
                fila.comentario or "",
            ]
        )


def _fila_export_a_lista(fila: FilaParteDiarioExport) -> list[object]:
    dt_str = datetime(
        fila.fecha_parte_diario.year,
        fila.fecha_parte_diario.month,
        fila.fecha_parte_diario.day,
    ).strftime("%d/%m/%Y 00:00:00")
    return [
        dt_str,
        fila.horas_trabajadas,
        fila.horas_extras_50,
        fila.horas_extras_100,
        fila.horas_nocturnas,
        fila.horas_nocturna_50,
        fila.horas_nocturna_100,
        fila.horas_franco,
        fila.feriado_nacional,
        fila.dias_de_franco,
        fila.franco_gozado,
        fila.id_rol_tarea,
        fila.vianda_desayuno,
        fila.vianda_alm_cena,
        fila.vianda_acta,
        fila.adicional_por_zona,
        fila.traslado,
        fila.guardia_pasiva,
        fila.id_equipo,
        fila.id_yacimiento,
        fila.tiempo_de_viaje,
        fila.id_cliente,
        fila.comentario,
    ]


def _escribir_hoja_export(wb: Workbook, export_data: ExportMeta4Bloques) -> None:
    ws = wb.create_sheet("Export")

    # Bloque 1: CAR_ROL_TAREAS_JOB
    ws.append(["CAR_ROL_TAREAS_JOB"])
    ws.cell(row=1, column=1).font = _FONT_BOLD
    ws.append(["Código puesto", "Id centro coste"])
    for col in (1, 2):
        ws.cell(row=2, column=col).font = _FONT_BOLD
        ws.cell(row=2, column=col).fill = _FILL_HEADER
    ws.append([export_data.rol_tareas_job.codigo_puesto, export_data.rol_tareas_job.id_centro_coste])
    for col in (1, 2):
        ws.cell(row=3, column=col).fill = _FILL_HIGHLIGHT
    ws.append([])

    # Bloque 2: CAR_MNG_PARTES_DIARIOS (23 columnas exactas)
    ws.append(["CAR_MNG_PARTES_DIARIOS"])
    ws.cell(row=ws.max_row, column=1).font = _FONT_BOLD
    ws.append(COLUMNAS_CAR_MNG_PARTES_DIARIOS)
    row_hdr = ws.max_row
    for col in range(1, len(COLUMNAS_CAR_MNG_PARTES_DIARIOS) + 1):
        cell = ws.cell(row=row_hdr, column=col)
        cell.font = _FONT_BOLD
        cell.fill = _FILL_HEADER

    for fila in export_data.partes_diarios:
        ws.append(_fila_export_a_lista(fila))

    ws.append([])

    # Bloque 3: CAR_MNG_CABECERA_PARTE_DIARIO (8 columnas exactas)
    ws.append(["CAR_MNG_CABECERA_PARTE_DIARIO"])
    ws.cell(row=ws.max_row, column=1).font = _FONT_BOLD
    ws.append(COLUMNAS_CAR_MNG_CABECERA)
    row_cab_hdr = ws.max_row
    for col in range(1, len(COLUMNAS_CAR_MNG_CABECERA) + 1):
        cell = ws.cell(row=row_cab_hdr, column=col)
        cell.font = _FONT_BOLD
        cell.fill = _FILL_HEADER

    cab = export_data.cabecera
    ws.append(
        [
            cab.fecha_inicio_periodo.strftime("%m/%d/%Y"),
            cab.fecha_fin_periodo.strftime("%m/%d/%Y"),
            cab.id_legajo,
            cab.apellido_y_nombre,
            cab.id_periodo,
            cab.fecha_de_inicio.strftime("%d/%m/%Y 00:00:00"),
            cab.puesto,
            cab.centro_de_coste,
        ]
    )


def _escribir_hoja_resumen_variables(
    wb: Workbook,
    entrada: Entrada,
    resumen: ResumenVariables,
    config: ConfigReglasLiquidacion,
) -> None:
    ws = wb.create_sheet("Resumen_Variables")
    ws.append(["VARIABLES (RESUMEN DE NÓMINA - ETAPA 3)"])
    ws["A1"].font = _FONT_WHITE_BOLD
    ws["A1"].fill = _FILL_SECTION

    ws.append(
        [
            "Legajo",
            entrada.id_legajo,
            "Empleado",
            f"{entrada.apellido}, {entrada.nombres}",
            "Período",
            f"{entrada.fecha_inicio_periodo:%d/%m/%Y} al {entrada.fecha_fin_periodo:%d/%m/%Y}",
        ]
    )
    ws.append([])
    ws.append(["Descripción", "Unidades", "Observación / Regla"])
    row_hdr = ws.max_row
    for col in (1, 2, 3):
        cell = ws.cell(row=row_hdr, column=col)
        cell.font = _FONT_BOLD
        cell.fill = _FILL_HEADER

    filas_variables = [
        ("Tiempo de Viaje", resumen.tiempo_de_viaje, "Horas acumuladas en columna Viaje"),
        ("Traslado Temporario 20%", resumen.traslado_temporario_20, "Días marcados con traslado 20% (factor editable)"),
        ("Traslado Temporario 10%", resumen.traslado_temporario_10, "Días marcados con traslado 10% (factor editable)"),
        ("Horas Extras al 50%", resumen.horas_extras_50, f"Excedente diurno sobre {config.hs_basico_implicito} hs básicas"),
        ("Horas extras nocturnas al 50%", resumen.horas_extras_nocturnas_50, "Excedente en franja 20:00–08:00"),
        ("Horas Extras Nocturnas al 100%", resumen.horas_extras_nocturnas_100, "Horas nocturnas en feriado (pago doble)"),
        ("Horas Extras al 100%", resumen.horas_extras_100, "Horas diurnas en feriado (pago doble)"),
        ("Feriado Nacional Pago", resumen.feriado_nacional_pago, "Total horas trabajadas en feriado nacional"),
        ("Hs Franco trabajado", resumen.hs_franco_trabajado, "Total horas en Fco Trabajado"),
        ("Vianda Desayuno", resumen.vianda_desayuno, "0.5 en Permanencia 7x7"),
        ("Vianda Alm/Cena", resumen.vianda_alm_cena, "1 por jornada >= 8 hs"),
        ("Vianda Acta", resumen.vianda_acta, "1 adicional en jornadas > 10 hs o Permanencia"),
        ("Adicional por Zona", resumen.adicional_por_zona_dias, "Días con adicional por zona activo"),
        ("Desarraigo", resumen.desarraigo_dias, "Días consignados como Desarraigo"),
        ("Permanencia", resumen.permanencia_dias, "Días en régimen Permanencia 7x7"),
    ]
    for desc, unidades, obs in filas_variables:
        ws.append([desc, round(unidades, 2), obs])
        ws.cell(row=ws.max_row, column=2).alignment = Alignment(horizontal="right")

    ws.append([])
    ws.append(["Nota técnica:", config.nota_calibracion_rrhh, ""])


def exportar_excel_3_hojas(
    entrada: Entrada,
    salida: Salida,
    xlsx_path: Path,
    *,
    csv_path: Optional[Path] = None,
    aprobado_hitl: bool = False,
    config: Optional[ConfigReglasLiquidacion] = None,
) -> tuple[Path, Optional[Path]]:
    """Genera el Excel .xlsx de 3 hojas (y CSV opcional) únicamente tras aprobación HITL."""
    if not aprobado_hitl:
        raise PermissionError(
            "Exportación bloqueada: se requiere aprobación humana (HITL) del Supervisor o Jefe de Área."
        )

    cfg = config or ConfigReglasLiquidacion()
    export_data, resumen = transformar_salida_a_export_y_resumen(entrada, salida, cfg)

    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    _escribir_hoja_parte_digitalizado(wb, entrada, salida)
    _escribir_hoja_export(wb, export_data)
    _escribir_hoja_resumen_variables(wb, entrada, resumen, cfg)
    wb.save(xlsx_path)

    if csv_path is not None:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(COLUMNAS_CAR_MNG_PARTES_DIARIOS)
            for fila in export_data.partes_diarios:
                writer.writerow(_fila_export_a_lista(fila))

    return xlsx_path, csv_path
