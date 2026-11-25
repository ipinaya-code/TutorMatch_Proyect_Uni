ALTER TABLE usuarios DROP CONSTRAINT IF EXISTS usuarios_rol_check;
ALTER TABLE usuarios
    ADD CONSTRAINT usuarios_rol_check
    CHECK (rol IN ('estudiante', 'docente', 'revisor', 'tutor', 'coordinador', 'der'));

ALTER TABLE proyectos_grado
    ADD COLUMN IF NOT EXISTS afinidad_score NUMERIC(5, 2) DEFAULT 0.0;

INSERT INTO usuarios (
    nombre, email, codigo_saga, password_hash, rol, semestre
)
VALUES (
    'Ing. Favio Ayala',
    'favio.ayala@adm.emi.edu.bo',
    'DER-ADMIN',
    '!configurado-por-DER_ADMIN_PASSWORD!',
    'der',
    10
)
ON CONFLICT (email) DO NOTHING;

UPDATE docente_perfiles dp
SET pupilos_asignados = (
    SELECT COUNT(*)
    FROM proyectos_grado p
    WHERE p.docente_tutor_id = dp.docente_id
      AND p.estado = 'aceptado'
);

CREATE INDEX IF NOT EXISTS idx_proyectos_estado_tutor
    ON proyectos_grado(estado, docente_tutor_id);
CREATE INDEX IF NOT EXISTS idx_proyectos_estudiante
    ON proyectos_grado(estudiante_id, creado_en DESC);
