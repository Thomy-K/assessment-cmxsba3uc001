# Colegios Cordillera Azul · Recordatorios de pago

**De 11 a 5 avisos (−55 %)** en la demo del 1 de diciembre de 2026. Se excluyeron 3 cuotas en proceso y 1 anulada. Al agrupar las 7 restantes se evitaron otros 2 avisos.

| Resultado de la API | Antes | Ahora |
|---|---:|---:|
| Avisos generados | 11 | 5 |
| Cuotas incluidas | 11 | 7 |
| Monto solicitado (CLP) | $1.968.000 | $1.253.000 |
| Alertas de pago a Operaciones | 0 | 1 |

## Cambios por estado

| Estado | Aviso antes | Aviso ahora | Acción actual |
|---|---|---|---|
| `pendiente`, incluso tras rechazo | Sí | Sí | Incluir desde 3 días antes hasta 30 días después del vencimiento |
| `pagada` | No | No | Excluir |
| `anulada` | Sí | No | Excluir |
| `en_proceso` hasta el 3.er día hábil | Sí | No | Esperar al banco |
| `en_proceso` desde el 4.º día hábil | Sí | No | Alertar a Operaciones |
| `en_proceso` sin fecha de inicio | Sí | No | Alertar de inmediato |

Los avisos dependen del vencimiento. Las alertas se generan incluso fuera de esa ventana. El plazo bancario se cuenta desde el día siguiente al cargo, sin fines de semana ni feriados chilenos. Una respuesta tardía puede corresponder a un pago exitoso. Operaciones debe verificarlo antes de reintentar el cobro.

## Un resumen por apoderado y colegio

| Apoderado | Antes → ahora | Resultado del 1 de diciembre |
|---|---:|---|
| Paula Muñoz | 1 → 0 | Cargo del 27/11 con 2 días hábiles transcurridos. Alerta el 03/12 si sigue en proceso. |
| Rodrigo Soto | 3 → 2 | La Florida agrupa a Lucas y Martina ($370.000). Ñuñoa incluye a Emilia ($210.000). |
| Jorge Pino | 2 → 1 | Dos cuotas del mismo colegio por $336.000 en total. |
| Marcela Díaz | 1 → 0 | Una alerta por la cuota 21, en proceso desde el 17/11. |

Cada colegio conserva su cuenta, remitente y enlace de pago. La API pasó de una fila por cuota a un resumen por `apoderado_id` y `colegio_id`. Cada resumen incluye `total_clp` y `cuotas[]` con alumno, periodo, monto, vencimiento y tipo. Si alguna cuota está vencida, el resumen se marca como `vencida`.

## Verificación

Repetir la [consulta del README](README.md#cómo-levantarlo) y comparar con la primera tabla. Ejecutar `python -m pytest -q` y `psql -X -d BASE_DE_PRUEBAS -f tests/alertas_postgresql.sql` en una base de prueba.

## Sugerencias para el equipo

- **Envíos.** Procesar el lote dos veces en pruebas y confirmar 5 entregas en total, con los enlaces y remitentes correctos.
- **Pagos.** Usar un ID por intento. Hoy se genera una alerta por cuota y fecha de inicio, lo que agrupa intentos del mismo día o sin fecha.
- **PostgreSQL.** Confirmar que la base real genere automáticamente `alertas_operaciones.id`.
- **Rebotes.** Verificar que repetir un rebote no duplique alertas ni confirme cambios ajenos.
- **Calendario.** Probar el cambio de año con el feriado del 1 de enero de 2027.
