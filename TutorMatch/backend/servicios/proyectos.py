from datetime import datetime, timedelta
from uuid import uuid4

from conexion import obtener_conexion
from servicios.recomendador_neuronal import (
    extraer_palabras_clave,
    recomendar_tutores_por_tema,
    recomendar_revisores_por_tema,
)

LIMITE_ESTUDIANTES_REVISOR = 4


def crear_propuesta_proyecto(
    estudiante_id: int,
    titulo_tentativo: str,
    docente_tutor_ids: list[int],
    pdf_url: str = ""
):
    docentes = list(docente_tutor_ids)
    if len(docentes) != 2 or len(set(docentes)) != 2:
        raise ValueError("Debes seleccionar exactamente dos docentes diferentes.")
    if estudiante_id in docentes:
        raise ValueError("El estudiante no puede seleccionarse como docente.")

    palabras_str = ", ".join(extraer_palabras_clave(titulo_tentativo))
    resultado_ia = recomendar_tutores_por_tema(titulo_tentativo, top_k=15)
    afinidad_por_docente = {
        recomendacion["docente_id"]: recomendacion["afinidad_porcentaje"]
        for recomendacion in resultado_ia["recomendaciones"]
    }
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute(
            "SELECT id FROM usuarios WHERE id = %s AND rol = 'estudiante' FOR UPDATE;",
            (estudiante_id,),
        )
        if not cursor.fetchone():
            raise ValueError("El usuario indicado no es un estudiante registrado.")
        cursor.execute("""
            SELECT id
            FROM proyectos_grado
            WHERE estudiante_id = %s AND estado = 'aceptado'
            LIMIT 1;
        """, (estudiante_id,))
        if cursor.fetchone():
            raise ValueError("Ya tienes un tutor asignado a un proyecto activo.")

        for docente_id in docentes:
            cursor.execute("""
                SELECT u.id,
                       COALESCE(dp.activo_como_tutor, TRUE) AS activo_como_tutor,
                       COALESCE(dp.activo_como_revisor, TRUE) AS activo_como_revisor,
                       COALESCE(dp.cupo_maximo, 3) AS cupo_maximo,
                       (SELECT COUNT(DISTINCT pg.id)
                        FROM proyecto_revisores pr
                        JOIN proyectos_grado pg
                          ON pg.id = pr.proyecto_id AND pg.estado = 'aceptado'
                        WHERE pr.revisor_id = u.id AND pr.estado = 'asignado')
                           AS revisores_asignados,
                       (SELECT COUNT(*) FROM proyectos_grado p
                        WHERE p.docente_tutor_id = u.id AND p.estado = 'aceptado') AS pupilos
                FROM usuarios u
                LEFT JOIN docente_perfiles dp ON dp.docente_id = u.id
                WHERE u.id = %s AND u.rol = 'docente';
            """, (docente_id,))
            docente = cursor.fetchone()
            if not docente:
                raise ValueError("Los dos seleccionados deben ser docentes registrados.")
            if not docente["activo_como_tutor"]:
                raise ValueError("Uno de los docentes no está disponible como tutor.")
            if not docente["activo_como_revisor"]:
                raise ValueError("Los dos docentes deben estar habilitados como posibles revisores.")
            if docente["revisores_asignados"] >= LIMITE_ESTUDIANTES_REVISOR:
                raise ValueError("Uno de los docentes ya alcanzó el límite de 4 estudiantes como revisor.")
            if docente["pupilos"] >= docente["cupo_maximo"]:
                raise ValueError("Uno de los docentes ya alcanzó su cupo máximo de pupilos.")

        ahora = datetime.now()
        limite_72h = ahora + timedelta(hours=72)
        grupo_propuesta_id = str(uuid4())
        proyectos = []

        for docente_tutor_id in docentes:
            cursor.execute("""
                INSERT INTO proyectos_grado (
                    estudiante_id, titulo_tentativo, palabras_clave, pdf_documento_url,
                    grupo_propuesta_id, docente_tutor_id, afinidad_score, estado,
                    fecha_envio, fecha_limite_72h
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'enviado_a_tutor', %s, %s)
                RETURNING id, estudiante_id, titulo_tentativo, palabras_clave,
                          grupo_propuesta_id, docente_tutor_id, afinidad_score, estado,
                          fecha_envio, fecha_limite_72h;
            """, (
                estudiante_id, titulo_tentativo, palabras_str, pdf_url,
                grupo_propuesta_id, docente_tutor_id,
                afinidad_por_docente.get(docente_tutor_id, 0), ahora, limite_72h
            ))
            proyecto = cursor.fetchone()
            proyectos.append(proyecto)
            cursor.execute("""
                INSERT INTO notificaciones (usuario_id, proyecto_id, asunto, mensaje)
                VALUES (%s, %s, 'Nueva propuesta de Proyecto de Grado',
                        'Un estudiante ha enviado su propuesta para revisión. Tienes 72 horas para responder.');
            """, (docente_tutor_id, proyecto["id"]))

        conexion.commit()
        return proyectos
    except Exception:
        conexion.rollback()
        raise
    finally:
        cursor.close()
        conexion.close()


def listar_proyectos_de_estudiante(estudiante_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT p.id, p.titulo_tentativo, p.palabras_clave, p.pdf_documento_url,
                   p.grupo_propuesta_id, p.estado, p.fecha_envio,
                   p.fecha_limite_72h, p.observacion_tutor,
                   d.nombre AS docente_nombre, d.email AS docente_email
            FROM proyectos_grado p
            LEFT JOIN usuarios d ON p.docente_tutor_id = d.id
            WHERE p.estudiante_id = %s
              AND p.estado NOT IN ('posible_revisor', 'revisor_asignado')
              AND NOT (
                  p.estado = 'rechazado'
                  AND p.grupo_propuesta_id IS NOT NULL
                  AND EXISTS (
                      SELECT 1
                      FROM proyectos_grado aceptado
                      WHERE aceptado.grupo_propuesta_id = p.grupo_propuesta_id
                        AND aceptado.estado IN ('aceptado', 'revisor_asignado')
                  )
              )
              AND NOT (
                  p.estado = 'reemplazado'
                  AND EXISTS (
                      SELECT 1
                      FROM proyectos_grado activo
                      WHERE activo.estudiante_id = p.estudiante_id
                        AND activo.estado = 'aceptado'
                  )
              )
            ORDER BY p.creado_en DESC;
        """, (estudiante_id,))
        proyectos = cursor.fetchall()
        ahora = datetime.now()
        for proyecto in proyectos:
            if (
                proyecto["estado"] == "enviado_a_tutor"
                and proyecto["fecha_limite_72h"]
                and ahora > proyecto["fecha_limite_72h"]
            ):
                proyecto["estado"] = "expirado_72h"
                proyecto["observacion_tutor"] = (
                    "El docente no respondió en 72 horas. Debes buscar otro tutor."
                )
        return proyectos
    finally:
        cursor.close()
        conexion.close()


def buzon_proyectos_docente(docente_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT p.id, p.titulo_tentativo, p.palabras_clave, p.pdf_documento_url,
                   p.grupo_propuesta_id, p.estado, p.fecha_envio,
                   p.fecha_limite_72h, e.id AS estudiante_id,
                   e.nombre AS estudiante_nombre, e.email AS estudiante_email,
                   e.codigo_saga AS estudiante_saga,
                   (pr.revisor_id IS NOT NULL) AS es_revisor
            FROM proyectos_grado p
            JOIN usuarios e ON p.estudiante_id = e.id
            LEFT JOIN proyecto_revisores pr
              ON pr.proyecto_id = p.id
             AND pr.revisor_id = %s
             AND pr.estado = 'asignado'
            WHERE p.docente_tutor_id = %s OR pr.revisor_id IS NOT NULL
            ORDER BY p.fecha_envio DESC;
        """, (docente_id, docente_id))
        return cursor.fetchall()
    finally:
        cursor.close()
        conexion.close()


def responder_propuesta_docente(
    proyecto_id: int,
    docente_id: int,
    accion: str,
    observacion: str = ""
):
    if accion not in ("aceptar", "rechazar"):
        raise ValueError("La acción debe ser aceptar o rechazar.")

    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT p.id, p.estudiante_id, p.titulo_tentativo,
                   p.grupo_propuesta_id, p.estado, u.nombre AS docente_nombre
            FROM proyectos_grado p
            JOIN usuarios u ON u.id = p.docente_tutor_id
            WHERE p.id = %s AND p.docente_tutor_id = %s;
        """, (proyecto_id, docente_id))
        proyecto = cursor.fetchone()
        if not proyecto:
            return None

        alternativa_previa = None
        recomendaciones_revisor = []
        if accion == "aceptar" and proyecto["grupo_propuesta_id"]:
            cursor.execute("""
                SELECT id, docente_tutor_id
                FROM proyectos_grado
                WHERE grupo_propuesta_id = %s AND id <> %s
                ORDER BY id
                LIMIT 1;
            """, (proyecto["grupo_propuesta_id"], proyecto_id))
            alternativa_previa = cursor.fetchone()
            if alternativa_previa:
                resultado_revisores = recomendar_revisores_por_tema(
                    proyecto["titulo_tentativo"],
                    docente_id,
                    cantidad=15,
                )
                recomendaciones_revisor = [
                    recomendacion
                    for recomendacion in resultado_revisores["revisores_recomendados"]
                    if recomendacion["docente_id"] != alternativa_previa["docente_tutor_id"]
                ][:1]

        if proyecto["grupo_propuesta_id"]:
            cursor.execute("""
                SELECT id, docente_tutor_id, afinidad_score, estado
                FROM proyectos_grado
                WHERE grupo_propuesta_id = %s
                ORDER BY id
                FOR UPDATE;
            """, (proyecto["grupo_propuesta_id"],))
            grupo = cursor.fetchall()
            proyecto_bloqueado = next((fila for fila in grupo if fila["id"] == proyecto_id), None)
            if not proyecto_bloqueado:
                return None
            proyecto = {**proyecto, **proyecto_bloqueado}
        else:
            cursor.execute("""
                SELECT id, docente_tutor_id, afinidad_score, estado
                FROM proyectos_grado WHERE id = %s FOR UPDATE;
            """, (proyecto_id,))
            grupo = cursor.fetchall()

        if proyecto["estado"] != "enviado_a_tutor":
            raise ValueError("Esta propuesta ya fue respondida.")

        nuevo_estado = "aceptado" if accion == "aceptar" else "rechazado"
        ahora = datetime.now()
        if nuevo_estado == "aceptado":
            cursor.execute(
                "SELECT id FROM usuarios WHERE id = %s FOR UPDATE;",
                (proyecto["estudiante_id"],),
            )
            cursor.fetchone()
            cursor.execute("""
                SELECT id
                FROM proyectos_grado
                WHERE estudiante_id = %s
                  AND estado = 'aceptado'
                  AND id <> %s
                LIMIT 1
                FOR UPDATE;
            """, (proyecto["estudiante_id"], proyecto_id))
            if cursor.fetchone():
                raise ValueError(
                    "Este estudiante ya tiene un tutor asignado a otro proyecto activo."
                )

            cursor.execute("SELECT id FROM usuarios WHERE id = %s FOR UPDATE;", (docente_id,))
            cursor.execute("""
                SELECT COALESCE(dp.cupo_maximo, 3) AS cupo_maximo,
                       COALESCE(dp.activo_como_tutor, TRUE) AS activo_como_tutor
                FROM usuarios u
                LEFT JOIN docente_perfiles dp ON dp.docente_id = u.id
                WHERE u.id = %s AND u.rol = 'docente';
            """, (docente_id,))
            perfil = cursor.fetchone()
            if not perfil:
                raise ValueError("El usuario ya no está registrado como docente.")
            if not perfil["activo_como_tutor"]:
                raise ValueError("Tu perfil ya no está activo para recibir tutorías.")
            cursor.execute("""
                SELECT COUNT(*) AS pupilos
                FROM proyectos_grado
                WHERE docente_tutor_id = %s AND estado = 'aceptado';
            """, (docente_id,))
            if cursor.fetchone()["pupilos"] >= perfil["cupo_maximo"]:
                raise ValueError("Ya alcanzaste el cupo máximo de pupilos.")

        cursor.execute("""
            UPDATE proyectos_grado
            SET estado = %s, fecha_respuesta = %s, observacion_tutor = %s
            WHERE id = %s;
        """, (nuevo_estado, ahora, observacion, proyecto_id))
        proyecto["estado"] = nuevo_estado

        opciones_revisor = []
        if nuevo_estado == "aceptado":
            cursor.execute("""
                UPDATE docente_perfiles
                SET pupilos_asignados = (
                    SELECT COUNT(*)
                    FROM proyectos_grado
                    WHERE docente_tutor_id = %s AND estado = 'aceptado'
                )
                WHERE docente_id = %s;
            """, (docente_id, docente_id))
            alternativa = next((fila for fila in grupo if fila["id"] != proyecto_id), None)
            if alternativa:
                cursor.execute("""
                    UPDATE proyectos_grado
                    SET estado = 'posible_revisor', fecha_respuesta = %s,
                        observacion_tutor = %s
                    WHERE id = %s;
                """, (
                    ahora,
                    "Posible revisor seleccionado por el estudiante; la asignación final la confirma el DER.",
                    alternativa["id"]
                ))
                cursor.execute("""
                    INSERT INTO proyecto_revisores
                        (proyecto_id, revisor_id, afinidad_score, estado, origen, asignado_en)
                    VALUES (%s, %s, %s, 'propuesto', 'seleccion_estudiante', NULL)
                    ON CONFLICT (proyecto_id, revisor_id) DO UPDATE
                    SET afinidad_score = EXCLUDED.afinidad_score,
                        estado = 'propuesto',
                        origen = EXCLUDED.origen,
                        asignado_en = NULL;
                """, (
                    proyecto_id,
                    alternativa["docente_tutor_id"],
                    alternativa["afinidad_score"] or 0,
                ))
                cursor.execute("""
                    INSERT INTO notificaciones (usuario_id, proyecto_id, asunto, mensaje)
                    VALUES (%s, %s, 'Posible asignación como revisor',
                            'Has sido seleccionado como posible revisor. El DER confirmará la asignación final.');
                """, (alternativa["docente_tutor_id"], proyecto_id))
                opciones_revisor.append({
                    "revisor_id": alternativa["docente_tutor_id"],
                    "afinidad_score": alternativa["afinidad_score"] or 0,
                    "origen": "seleccion_estudiante",
                })

            for recomendacion in recomendaciones_revisor:
                revisor_id = recomendacion["docente_id"]
                afinidad = recomendacion["afinidad_porcentaje"]
                cursor.execute("""
                    INSERT INTO proyecto_revisores
                        (proyecto_id, revisor_id, afinidad_score, estado, origen, asignado_en)
                    VALUES (%s, %s, %s, 'propuesto', 'algoritmo', NULL)
                    ON CONFLICT (proyecto_id, revisor_id) DO NOTHING;
                """, (proyecto_id, revisor_id, afinidad))
                if cursor.rowcount:
                    opciones_revisor.append({
                        "revisor_id": revisor_id,
                        "afinidad_score": afinidad,
                        "origen": "algoritmo",
                    })
                    cursor.execute("""
                        INSERT INTO notificaciones (usuario_id, proyecto_id, asunto, mensaje)
                        VALUES (%s, %s, 'Posible asignación como revisor',
                                'El algoritmo te recomienda como posible revisor. El DER confirmará la asignación final.');
                    """, (revisor_id, proyecto_id))

        if nuevo_estado == "aceptado":
            mensaje = (
                f"{proyecto['docente_nombre']} aceptó tu propuesta "
                f"'{proyecto['titulo_tentativo']}'. El DER te notificará cuando confirme el revisor."
            )
        else:
            cursor.execute("""
                SELECT COUNT(*) AS pendientes
                FROM proyectos_grado
                WHERE grupo_propuesta_id = %s AND estado = 'enviado_a_tutor';
            """, (proyecto["grupo_propuesta_id"],))
            pendientes = cursor.fetchone()["pendientes"]
            mensaje = (
                "Un docente rechazó tu propuesta. El otro docente seleccionado aún puede responder."
                if pendientes else
                "Los docentes rechazaron tu propuesta. Debes volver al recomendador para buscar otro tutor."
            )

        cursor.execute("""
            INSERT INTO notificaciones (usuario_id, proyecto_id, asunto, mensaje)
            VALUES (%s, %s, %s, %s);
        """, (
            proyecto["estudiante_id"],
            proyecto_id,
            f"Respuesta de Tutoría: {nuevo_estado.upper()}",
            mensaje
        ))
        conexion.commit()
        return {"proyecto": proyecto, "opciones_revisor": opciones_revisor}
    except Exception:
        conexion.rollback()
        raise
    finally:
        cursor.close()
        conexion.close()


def registrar_opciones_revisor_der(proyecto_id: int, revisor_estudiante_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT id, estudiante_id, titulo_tentativo, docente_tutor_id
            FROM proyectos_grado
            WHERE id = %s AND estado = 'aceptado'
            FOR UPDATE;
        """, (proyecto_id,))
        proyecto = cursor.fetchone()
        if not proyecto:
            return None

        if revisor_estudiante_id == proyecto["docente_tutor_id"]:
            raise ValueError("El posible revisor no puede ser el tutor asignado.")

        cursor.execute("""
            SELECT id
            FROM proyecto_revisores
            WHERE proyecto_id = %s AND estado IN ('propuesto', 'asignado')
            LIMIT 1
            FOR UPDATE;
        """, (proyecto_id,))
        if cursor.fetchone():
            raise ValueError("Este proyecto ya tiene opciones o un revisor asignado.")

        cursor.execute("""
            SELECT u.id,
                   (SELECT COUNT(DISTINCT pg.id)
                    FROM proyecto_revisores pr
                    JOIN proyectos_grado pg
                      ON pg.id = pr.proyecto_id AND pg.estado = 'aceptado'
                    WHERE pr.revisor_id = u.id AND pr.estado = 'asignado')
                       AS revisores_asignados
            FROM usuarios u
            LEFT JOIN docente_perfiles dp ON dp.docente_id = u.id
            WHERE u.id = %s
              AND u.rol = 'docente'
              AND COALESCE(dp.activo_como_revisor, TRUE) = TRUE;
        """, (revisor_estudiante_id,))
        docente = cursor.fetchone()
        if not docente:
            raise ValueError("El docente seleccionado por el estudiante no está habilitado como revisor.")
        if docente["revisores_asignados"] >= LIMITE_ESTUDIANTES_REVISOR:
            raise ValueError("El docente seleccionado ya alcanzó el límite de 4 estudiantes como revisor.")

        resultado_revisores = recomendar_revisores_por_tema(
            proyecto["titulo_tentativo"],
            proyecto["docente_tutor_id"],
            cantidad=15,
        )
        recomendacion_algoritmo = next(
            (
                recomendacion
                for recomendacion in resultado_revisores["revisores_recomendados"]
                if recomendacion["docente_id"] != revisor_estudiante_id
            ),
            None,
        )
        if not recomendacion_algoritmo:
            raise ValueError("El algoritmo no encontró otra opción habilitada para revisor.")

        opciones = [
            {
                "revisor_id": revisor_estudiante_id,
                "afinidad_score": None,
                "origen": "seleccion_estudiante",
            },
            {
                "revisor_id": recomendacion_algoritmo["docente_id"],
                "afinidad_score": recomendacion_algoritmo["afinidad_porcentaje"],
                "origen": "algoritmo",
            },
        ]
        for opcion in opciones:
            cursor.execute("""
                INSERT INTO proyecto_revisores
                    (proyecto_id, revisor_id, afinidad_score, estado, origen, asignado_en)
                VALUES (%s, %s, %s, 'propuesto', %s, NULL)
                ON CONFLICT (proyecto_id, revisor_id) DO UPDATE
                SET afinidad_score = EXCLUDED.afinidad_score,
                    estado = 'propuesto',
                    origen = EXCLUDED.origen,
                    asignado_en = NULL;
            """, (
                proyecto_id,
                opcion["revisor_id"],
                opcion["afinidad_score"],
                opcion["origen"],
            ))
            cursor.execute("""
                INSERT INTO notificaciones (usuario_id, proyecto_id, asunto, mensaje)
                VALUES (%s, %s, 'Posible asignación como revisor',
                        'El DER registró esta opción para el proyecto. La asignación final queda pendiente de confirmación.');
            """, (opcion["revisor_id"], proyecto_id))

        conexion.commit()
        return {"proyecto_id": proyecto_id, "opciones_revisor": opciones}
    except Exception:
        conexion.rollback()
        raise
    finally:
        cursor.close()
        conexion.close()


def asignar_revisor_der(proyecto_id: int, revisor_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT p.id, p.estudiante_id, p.titulo_tentativo,
                   p.grupo_propuesta_id
            FROM proyectos_grado p
            WHERE p.id = %s AND p.estado = 'aceptado'
            FOR UPDATE OF p;
        """, (proyecto_id,))
        proyecto = cursor.fetchone()
        if not proyecto:
            return None

        cursor.execute("""
            SELECT pr.id, u.nombre AS revisor_nombre
            FROM proyecto_revisores pr
            JOIN usuarios u ON u.id = pr.revisor_id
            LEFT JOIN docente_perfiles dp ON dp.docente_id = u.id
            WHERE pr.proyecto_id = %s
              AND pr.revisor_id = %s
              AND pr.estado = 'propuesto'
              AND u.rol = 'docente'
              AND COALESCE(dp.activo_como_revisor, TRUE) = TRUE
            FOR UPDATE OF pr;
        """, (proyecto_id, revisor_id))
        opcion = cursor.fetchone()
        if not opcion:
            raise ValueError("El docente seleccionado no es una opción válida de revisor.")

        cursor.execute("""
            SELECT id
            FROM usuarios
            WHERE id = %s AND rol = 'docente'
            FOR UPDATE;
        """, (revisor_id,))
        if not cursor.fetchone():
            raise ValueError("El docente seleccionado ya no está disponible.")
        cursor.execute("""
            SELECT COUNT(DISTINCT pg.id) AS revisores_asignados
            FROM proyecto_revisores pr
            JOIN proyectos_grado pg
              ON pg.id = pr.proyecto_id AND pg.estado = 'aceptado'
            WHERE pr.revisor_id = %s AND pr.estado = 'asignado';
        """, (revisor_id,))
        if cursor.fetchone()["revisores_asignados"] >= LIMITE_ESTUDIANTES_REVISOR:
            raise ValueError("El docente ya alcanzó el límite de 4 estudiantes como revisor.")

        cursor.execute("""
            UPDATE proyecto_revisores
            SET estado = CASE WHEN revisor_id = %s THEN 'asignado' ELSE 'descartado' END,
                asignado_en = CASE WHEN revisor_id = %s THEN CURRENT_TIMESTAMP ELSE asignado_en END
            WHERE proyecto_id = %s AND estado = 'propuesto';
        """, (revisor_id, revisor_id, proyecto_id))

        if proyecto["grupo_propuesta_id"]:
            cursor.execute("""
                UPDATE proyectos_grado
                SET estado = CASE
                        WHEN docente_tutor_id = %s THEN 'revisor_asignado'
                        ELSE 'rechazado'
                    END,
                    observacion_tutor = CASE
                        WHEN docente_tutor_id = %s THEN 'Revisor confirmado por el DER.'
                        ELSE 'No seleccionado como revisor; el DER confirmó otra opción.'
                    END
                WHERE grupo_propuesta_id = %s AND estado = 'posible_revisor';
            """, (
                revisor_id, revisor_id, proyecto["grupo_propuesta_id"]
            ))

        cursor.execute("""
            INSERT INTO notificaciones (usuario_id, proyecto_id, asunto, mensaje)
            VALUES (%s, %s, 'Asignación definitiva como revisor',
                    'El DER confirmó tu asignación como revisor del proyecto.');
        """, (revisor_id, proyecto_id))
        cursor.execute("""
            INSERT INTO notificaciones (usuario_id, proyecto_id, asunto, mensaje)
            VALUES (%s, %s, 'Revisor confirmado',
                    %s);
        """, (
            proyecto["estudiante_id"],
            proyecto_id,
            f"El DER eligió a {opcion['revisor_nombre']} como revisor de tu proyecto "
            f"'{proyecto['titulo_tentativo']}'.",
        ))
        conexion.commit()
        return {
            "proyecto_id": proyecto_id,
            "revisor_id": revisor_id,
            "estado": "asignado",
        }
    except Exception:
        conexion.rollback()
        raise
    finally:
        cursor.close()
        conexion.close()


def listar_notificaciones(usuario_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT id, proyecto_id, asunto, mensaje, leido, creado_en
            FROM notificaciones
            WHERE usuario_id = %s
            ORDER BY creado_en DESC;
        """, (usuario_id,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conexion.close()


def marcar_notificacion_leida(usuario_id: int, notificacion_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            UPDATE notificaciones
            SET leido = TRUE
            WHERE id = %s AND usuario_id = %s
            RETURNING id;
        """, (notificacion_id, usuario_id))
        resultado = cursor.fetchone()
        conexion.commit()
        return resultado
    finally:
        cursor.close()
        conexion.close()


def obtener_revisores_de_proyecto(proyecto_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT r.id, u.id AS revisor_id, u.nombre AS revisor_nombre,
                   u.email AS revisor_email, r.afinidad_score, r.estado,
                   r.asignado_en, r.origen
            FROM proyecto_revisores r
            JOIN usuarios u ON r.revisor_id = u.id
            WHERE r.proyecto_id = %s AND r.estado = 'asignado';
        """, (proyecto_id,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conexion.close()
