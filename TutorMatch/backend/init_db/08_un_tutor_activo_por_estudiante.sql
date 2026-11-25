DO $$
BEGIN
    IF EXISTS (
        SELECT estudiante_id
        FROM proyectos_grado
        WHERE estado = 'aceptado'
        GROUP BY estudiante_id
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Hay estudiantes con varios proyectos aceptados. Conserva uno y marca los demás como reemplazado antes de aplicar esta migración.';
    END IF;
END
$$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_proyectos_un_tutor_activo_estudiante
    ON proyectos_grado(estudiante_id)
    WHERE estado = 'aceptado';
