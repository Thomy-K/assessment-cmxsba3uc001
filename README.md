# recordatorios

Este servicio arma la lista de recordatorios de pago que les llegan por correo a los apoderados de Colegios Cordillera Azul, una red de cuatro colegios en Santiago (La Florida, Ñuñoa, Maipú y Puente Alto) que cobra sus mensualidades con Toku.

Cada ejecución diaria genera **un resumen por apoderado y colegio**. Otro servicio envía los correos. Las [decisiones de cobranza y sus consecuencias](docs/recordatorios.md) explican el tratamiento de los pagos sin respuesta y de los apoderados con hijos en distintos colegios.

## Qué cuotas se recuerdan

Se incluyen solo cuotas `pendiente`, incluso si hubo un rechazo. Los límites se calculan en días corridos respecto de la fecha de envío.

- `por_vencer` incluye hoy y los próximos 3 días.
- `vencida` incluye de 1 a 30 días de atraso.

Se excluyen las cuotas pagadas, anuladas y en proceso. La ejecución también registra alertas para Operaciones si un pago sigue en proceso después de tres días hábiles o si falta su fecha de inicio.

## Cambio en la API y despliegue

`GET /recordatorios` devuelve una lista de resúmenes. Los datos de cada cuota pasan a `cuotas[]` y cada resumen incluye `total_clp`. El [ejemplo de respuesta](docs/recordatorios.md#contrato-del-servicio-de-envío) muestra el nuevo formato.

Antes del despliegue, coordinar el formato con el servicio de envío y verificar que PostgreSQL genere automáticamente `alertas_operaciones.id`. En bases con el esquema anterior, aplicar [001_alertas_pago.sql](migrations/001_alertas_pago.sql) una vez. Las instalaciones nuevas con `app/schema.sql` ya incluyen ese cambio.

La demo usa SQLite y cada petición descarta su base en memoria, incluidas las alertas. Para comprobar el comportamiento, consultar las [pruebas y resultados esperados](docs/recordatorios.md#cómo-verificar-el-cambio).

## Cómo levantarlo

Necesitas Python 3.11 o superior.

1. Haz fork de este repositorio en GitHub y clona tu fork.
2. En la carpeta del repositorio, crea un entorno virtual, instala las dependencias y corre los tests:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   pytest
   ```

   En Windows, crea el entorno con `py -m venv .venv` y actívalo con `.venv\Scripts\activate`.

3. Levanta la API:

   ```bash
   uvicorn app.main:app --reload
   ```

   Y en otra terminal:

   ```bash
   curl "http://127.0.0.1:8000/recordatorios?fecha=2026-12-01"
   ```

   Sin `fecha`, usa la de hoy. La documentación interactiva queda en <http://127.0.0.1:8000/docs>.

En cada llamada, la API carga los datos de demo (`app/datos_demo.py`) en una base SQLite en memoria, así que no hay nada que configurar. Los datos tienen cuotas de octubre a diciembre de 2026.

En producción el servicio corre sobre PostgreSQL; acá usamos SQLite para que lo levantes en un minuto. El SQL tiene que funcionar en ambos.

## Módulos

| Archivo | Qué hace |
|---|---|
| `app/main.py` | La API: `GET /recordatorios?fecha=AAAA-MM-DD`. |
| `app/recordatorios.py` | Arma los recordatorios de una fecha. |
| `app/schema.sql` | Las tablas: colegios, apoderados, alumnos, cuotas y alertas para Operaciones. |
| `app/db.py` | Abre la conexión, crea las tablas y carga los datos de demo. |
| `app/datos_demo.py` | Los colegios, apoderados, alumnos y cuotas de demo. |
| `app/calendario.py` | Días hábiles en Chile, con los feriados de 2026. |
| `app/alertas.py` | Deja una alerta para que Operaciones revise una cuota a mano. |
| `app/rebotes.py` | Procesa los correos que rebotan. |
| `tests/` | Los tests, con pytest. |
