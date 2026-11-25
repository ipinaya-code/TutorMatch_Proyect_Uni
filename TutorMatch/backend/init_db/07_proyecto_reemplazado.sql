ALTER TABLE proyectos_grado
    DROP CONSTRAINT IF EXISTS proyectos_grado_estado_check;

ALTER TABLE proyectos_grado
    ADD CONSTRAINT proyectos_grado_estado_check
    CHECK (estado IN (
        'borrador',
        'enviado_a_tutor',
        'aceptado',
        'rechazado',
        'expirado_72h',
        'revisor_asignado',
        'posible_revisor',
        'reemplazado'
    ));
