ALTER TABLE proyectos_grado DROP CONSTRAINT IF EXISTS proyectos_grado_estado_check;
ALTER TABLE proyectos_grado
    ADD CONSTRAINT proyectos_grado_estado_check
    CHECK (estado IN (
        'borrador',
        'enviado_a_tutor',
        'aceptado',
        'rechazado',
        'expirado_72h',
        'revisor_asignado',
        'posible_revisor'
    ));

ALTER TABLE proyecto_revisores
    ADD COLUMN IF NOT EXISTS origen VARCHAR(30) NOT NULL DEFAULT 'seleccion_estudiante';

CREATE INDEX IF NOT EXISTS idx_proyecto_revisores_pendientes
    ON proyecto_revisores(proyecto_id, estado);
