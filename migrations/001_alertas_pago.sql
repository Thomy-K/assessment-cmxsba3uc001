ALTER TABLE alertas_operaciones ADD COLUMN clave_incidente TEXT;
CREATE UNIQUE INDEX alertas_por_incidente
    ON alertas_operaciones (cuota_id, clave_incidente);
