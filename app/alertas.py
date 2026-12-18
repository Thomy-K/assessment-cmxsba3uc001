import sqlite3
from contextlib import nullcontext
from datetime import date

from app.calendario import dias_habiles_entre

PLAZO_BANCO_DIAS_HABILES = 3


def avisar_operaciones(
    conn: sqlite3.Connection,
    cuota_id: int,
    motivo: str,
    *,
    clave_incidente: str | None = None,
) -> None:
    """Registra una alerta. Los rebotes sin clave siguen siendo independientes."""
    # Solo las alertas de pago se integran en la transacción de recordatorios.
    transaccion_de_pago = clave_incidente is not None and conn.in_transaction
    with nullcontext() if transaccion_de_pago else conn:
        conn.execute(
            """INSERT INTO alertas_operaciones (cuota_id, motivo, clave_incidente)
               VALUES (?, ?, ?)
               ON CONFLICT (cuota_id, clave_incidente) DO NOTHING""",
            (cuota_id, motivo, clave_incidente),
        )


def revisar_pagos_en_proceso(conn: sqlite3.Connection, fecha: date) -> None:
    """Un atraso del banco exige revisión, incluso fuera de la ventana de cobranza."""
    filas = conn.execute("SELECT id, en_proceso_desde FROM cuotas WHERE estado = 'en_proceso'")
    for fila in filas:
        desde = fila["en_proceso_desde"]
        if desde is None:
            motivo = "Pago en_proceso sin fecha de inicio. Verificar el cargo con el banco."
            clave = "pago:sin_fecha"
        elif dias_habiles_entre(desde, fecha) > PLAZO_BANCO_DIAS_HABILES:
            motivo = f"Pago en_proceso desde {desde}. Verificar el cargo con el banco."
            clave = f"pago:{desde}"
        else:
            continue

        avisar_operaciones(conn, fila["id"], motivo, clave_incidente=clave)
