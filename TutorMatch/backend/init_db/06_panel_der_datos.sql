UPDATE usuarios
SET semestre = 8
WHERE rol = 'estudiante'
  AND semestre IS DISTINCT FROM 8;

ALTER TABLE usuarios
    DROP CONSTRAINT IF EXISTS usuarios_estudiante_semestre_8_check;

ALTER TABLE usuarios
    ADD CONSTRAINT usuarios_estudiante_semestre_8_check
    CHECK (
        rol <> 'estudiante'
        OR (semestre IS NOT NULL AND semestre = 8)
    );
