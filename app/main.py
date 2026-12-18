from datetime import date

from fastapi import FastAPI

from app.db import cargar_datos_demo, conectar
from app.recordatorios import Recordatorio, recordatorios_para

app = FastAPI(title="recordatorios")


@app.get("/recordatorios")
def listar_recordatorios(fecha: date | None = None) -> list[Recordatorio]:
    """Un recordatorio por apoderado y colegio para `fecha` (por defecto, hoy)."""
    conn = conectar()
    try:
        cargar_datos_demo(conn)
        return recordatorios_para(conn, fecha or date.today())
    finally:
        conn.close()
