"""Recordatorios de pago que reciben los apoderados por correo."""

import sqlite3
from datetime import date, timedelta
from typing import Literal

from typing_extensions import TypedDict

from app.alertas import revisar_pagos_en_proceso

AVISO_PREVIO = timedelta(days=3)
ATRASO_MAXIMO = timedelta(days=30)

Tipo = Literal["por_vencer", "vencida"]


class DetalleCuota(TypedDict):
    cuota_id: int
    alumno: str
    periodo: str
    monto_clp: int
    vencimiento: date
    tipo: Tipo


class Recordatorio(TypedDict):
    apoderado_id: int
    apoderado: str
    email: str
    colegio_id: int
    colegio: str
    remitente: str
    link_pago: str
    cuotas: list[DetalleCuota]
    total_clp: int
    tipo: Tipo


CONSULTA = """
    SELECT c.id AS cuota_id,
           ap.id AS apoderado_id,
           ap.nombre AS apoderado,
           ap.email,
           al.nombre AS alumno,
           co.id AS colegio_id,
           co.nombre AS colegio,
           co.remitente,
           co.link_pago,
           c.periodo,
           c.monto_clp,
           c.vencimiento
      FROM cuotas c
      JOIN alumnos al ON al.id = c.alumno_id
      JOIN apoderados ap ON ap.id = al.apoderado_id
      JOIN colegios co ON co.id = al.colegio_id
     WHERE c.estado = 'pendiente'
       AND c.vencimiento BETWEEN ? AND ?
     ORDER BY ap.nombre, ap.id, co.id, c.vencimiento, al.nombre, c.id
"""


def recordatorios_para(conn: sqlite3.Connection, fecha: date) -> list[Recordatorio]:
    """Revisa cargos sin respuesta y arma un correo por apoderado y colegio."""
    revisar_pagos_en_proceso(conn, fecha)
    filas = conn.execute(CONSULTA, (fecha - ATRASO_MAXIMO, fecha + AVISO_PREVIO))
    grupos: dict[tuple[int, int], Recordatorio] = {}
    for fila in filas:
        # Cada colegio cobra desde una cuenta distinta, incluso dentro de la red.
        clave = (fila["apoderado_id"], fila["colegio_id"])
        if clave not in grupos:
            grupos[clave] = {
                "apoderado_id": fila["apoderado_id"],
                "apoderado": fila["apoderado"],
                "email": fila["email"],
                "colegio_id": fila["colegio_id"],
                "colegio": fila["colegio"],
                "remitente": fila["remitente"],
                "link_pago": fila["link_pago"],
                "cuotas": [],
                "total_clp": 0,
                "tipo": "por_vencer",
            }

        grupo = grupos[clave]
        tipo: Tipo = "vencida" if fila["vencimiento"] < fecha else "por_vencer"
        grupo["cuotas"].append({
            "cuota_id": fila["cuota_id"],
            "alumno": fila["alumno"],
            "periodo": fila["periodo"],
            "monto_clp": fila["monto_clp"],
            "vencimiento": fila["vencimiento"],
            "tipo": tipo,
        })
        grupo["total_clp"] += fila["monto_clp"]
        if tipo == "vencida":
            grupo["tipo"] = "vencida"

    return list(grupos.values())
