import base64
import binascii
import hashlib
import hmac
import os

from conexion import obtener_conexion

# ==============================================================
# GESTIÓN DE USUARIOS Y AUTENTICACIÓN INSTITUCIONAL EMI
# Login: Correo institucional (ej: ipinayav@est.emi.edu.bo)
# Password: Código SAGA (ej: C11368-9)
# ==============================================================

def buscar_usuario_por_email(email: str):
    """
    Busca un usuario por su correo institucional.
    """
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    
    query = """
        SELECT id, nombre, email, codigo_saga, password_hash, rol, carrera, semestre 
        FROM usuarios 
        WHERE LOWER(email) = %s;
    """
    cursor.execute(query, (email.strip().lower(),))
    usuario = cursor.fetchone()
    
    cursor.close()
    conexion.close()
    return usuario

def verificar_credenciales_saga(email: str, codigo_saga: str):
    """
    Valida credenciales según el documento:
    email = correo institucional
    password = código SAGA
    """
    correo_der = os.getenv("DER_ADMIN_EMAIL", "favio.ayala@adm.emi.edu.bo").strip().lower()
    contrasena_der = os.getenv("DER_ADMIN_PASSWORD")
    email_normalizado = email.strip().lower()
    usuario = buscar_usuario_por_email(email_normalizado)
    if not usuario:
        if (
            email_normalizado != correo_der
            or not contrasena_der
            or not hmac.compare_digest(codigo_saga, contrasena_der)
        ):
            return None
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        try:
            cursor.execute("""
                INSERT INTO usuarios (nombre, email, codigo_saga, password_hash, rol, semestre)
                VALUES ('Ing. Favio Ayala', %s, 'DER-ADMIN',
                        '!configurado-por-DER_ADMIN_PASSWORD!', 'der', 10)
                ON CONFLICT (email) DO NOTHING;
            """, (correo_der,))
            conexion.commit()
        finally:
            cursor.close()
            conexion.close()
        usuario = buscar_usuario_por_email(email_normalizado)
        if not usuario or usuario["rol"] != "der":
            return None

    if usuario["rol"] == "der":
        if (
            usuario["email"].strip().lower() != correo_der
            or not contrasena_der
            or not hmac.compare_digest(codigo_saga, contrasena_der)
        ):
            return None
        usuario["password_hash"] = _hash_password(contrasena_der)
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        try:
            cursor.execute(
                "UPDATE usuarios SET password_hash = %s WHERE id = %s AND rol = 'der';",
                (usuario["password_hash"], usuario["id"]),
            )
            conexion.commit()
        finally:
            cursor.close()
            conexion.close()
        del usuario["password_hash"]
        return usuario
    
    # Comprobamos con código SAGA o password
    if (
        usuario["codigo_saga"].strip()
        and usuario["codigo_saga"].strip().upper() == codigo_saga.strip().upper()
    ) or _verificar_password(codigo_saga, usuario["password_hash"]):
        del usuario["password_hash"]
        return usuario
    
    return None


def _hash_password(contrasena: str) -> str:
    iteraciones = 310000
    sal = os.urandom(16)
    derivada = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, iteraciones)
    return "pbkdf2_sha256${}${}${}".format(
        iteraciones,
        base64.urlsafe_b64encode(sal).decode("ascii"),
        base64.urlsafe_b64encode(derivada).decode("ascii"),
    )


def _verificar_password(contrasena: str, password_hash: str) -> bool:
    if not password_hash.startswith("pbkdf2_sha256$"):
        return hmac.compare_digest(password_hash, contrasena)
    try:
        algoritmo, iteraciones, sal_codificada, hash_codificado = password_hash.split("$")
        if algoritmo != "pbkdf2_sha256":
            return False
        sal = base64.urlsafe_b64decode(sal_codificada.encode("ascii"))
        hash_esperado = base64.urlsafe_b64decode(hash_codificado.encode("ascii"))
        hash_recibido = hashlib.pbkdf2_hmac(
            "sha256", contrasena.encode("utf-8"), sal, int(iteraciones)
        )
    except (ValueError, TypeError, UnicodeEncodeError, binascii.Error):
        return False
    return hmac.compare_digest(hash_recibido, hash_esperado)


def registrar_usuario(nombre: str, email: str, codigo_saga: str, rol: str, semestre: int = 8):
    """
    Registra un nuevo estudiante o docente en el sistema.
    """
    if rol not in ("estudiante", "docente"):
        raise ValueError("Solo se pueden registrar estudiantes o docentes.")
    if rol == "estudiante" and semestre != 8:
        raise ValueError("Todos los estudiantes deben estar registrados en 8vo semestre.")
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    
    query = """
        INSERT INTO usuarios (nombre, email, codigo_saga, password_hash, rol, semestre)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id, nombre, email, codigo_saga, rol, carrera, semestre;
    """
    cursor.execute(query, (nombre, email.strip().lower(), codigo_saga.strip().upper(), codigo_saga, rol, semestre))
    nuevo_usuario = cursor.fetchone()
    
    conexion.commit()
    cursor.close()
    conexion.close()
    return nuevo_usuario


def crear_usuario_administrado(
    nombre: str,
    email: str,
    password: str,
    rol: str,
    semestre: int = 8,
    cursos_dictados: str = "",
    especialidades: str = "",
):
    if rol not in ("estudiante", "docente"):
        raise ValueError("El rol debe ser estudiante o docente.")
    if not password or len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")
    if semestre != 8:
        raise ValueError("Todos los usuarios agregados por el DER deben registrarse en 8vo semestre.")
    if rol == "docente" and not especialidades.strip():
        raise ValueError("Debes registrar al menos una especialidad para el docente.")
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            INSERT INTO usuarios (nombre, email, codigo_saga, password_hash, rol, semestre)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, nombre, email, rol, carrera, semestre;
        """, (
            nombre.strip(),
            email.strip().lower(),
            "",
            _hash_password(password),
            rol,
            8,
        ))
        usuario = cursor.fetchone()
        if rol == "docente":
            cursor.execute("""
                INSERT INTO docente_perfiles (docente_id, cursos_dictados, especialidades)
                VALUES (%s, %s, %s)
                ON CONFLICT (docente_id) DO NOTHING;
            """, (usuario["id"], cursos_dictados.strip(), especialidades.strip()))
        conexion.commit()
        return usuario
    except Exception:
        conexion.rollback()
        raise
    finally:
        cursor.close()
        conexion.close()


def eliminar_usuario_administrado(usuario_id: int):
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT id, rol, nombre
            FROM usuarios
            WHERE id = %s AND rol IN ('estudiante', 'docente');
        """, (usuario_id,))
        usuario = cursor.fetchone()
        if not usuario:
            return None

        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM proyectos_grado
                WHERE estudiante_id = %s OR docente_tutor_id = %s
            ) OR EXISTS (
                SELECT 1 FROM proyecto_revisores
                WHERE revisor_id = %s
            ) AS tiene_proyectos;
        """, (usuario_id, usuario_id, usuario_id))
        if cursor.fetchone()["tiene_proyectos"]:
            raise ValueError(
                "No se puede eliminar: el usuario tiene propuestas o asignaciones registradas."
            )

        cursor.execute("DELETE FROM usuarios WHERE id = %s RETURNING id;", (usuario_id,))
        eliminado = cursor.fetchone()
        conexion.commit()
        return eliminado
    except Exception:
        conexion.rollback()
        raise
    finally:
        cursor.close()
        conexion.close()


def obtener_reportes_der():
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            SELECT id, nombre, email, rol, semestre, creado_en
            FROM usuarios
            WHERE rol = 'estudiante'
            ORDER BY nombre;
        """)
        estudiantes = cursor.fetchall()
        cursor.execute("""
            SELECT u.id, u.nombre, u.email, u.rol, u.semestre,
                   COALESCE(dp.especialidades, '') AS especialidades,
                   COALESCE(dp.cupo_maximo, 3) AS cupo_maximo,
                   COALESCE(dp.activo_como_revisor, TRUE) AS activo_como_revisor,
                   COALESCE(revisiones.revisores_asignados, 0) AS revisores_asignados,
                   GREATEST(4 - COALESCE(revisiones.revisores_asignados, 0), 0)
                       AS cupos_revisoria_disponibles,
                   COUNT(DISTINCT p.id) FILTER (WHERE p.estado = 'aceptado') AS pupilos_asignados
            FROM usuarios u
            LEFT JOIN docente_perfiles dp ON dp.docente_id = u.id
            LEFT JOIN proyectos_grado p ON p.docente_tutor_id = u.id
            LEFT JOIN (
                SELECT pr.revisor_id, COUNT(DISTINCT pr.proyecto_id) AS revisores_asignados
                FROM proyecto_revisores pr
                JOIN proyectos_grado pg
                  ON pg.id = pr.proyecto_id AND pg.estado = 'aceptado'
                WHERE pr.estado = 'asignado'
                GROUP BY pr.revisor_id
            ) revisiones ON revisiones.revisor_id = u.id
            WHERE u.rol IN ('docente', 'revisor')
            GROUP BY u.id, dp.especialidades, dp.cupo_maximo, dp.activo_como_revisor,
                     revisiones.revisores_asignados
            ORDER BY u.nombre;
        """)
        docentes = cursor.fetchall()
        cursor.execute("""
            SELECT p.docente_tutor_id, e.nombre AS estudiante,
                   p.titulo_tentativo AS tema
            FROM proyectos_grado p
            JOIN usuarios e ON e.id = p.estudiante_id
            WHERE p.estado = 'aceptado'
            ORDER BY p.docente_tutor_id, e.nombre;
        """)
        pupilos_por_docente = {}
        for pupilo in cursor.fetchall():
            pupilos_por_docente.setdefault(pupilo["docente_tutor_id"], []).append({
                "estudiante": pupilo["estudiante"],
                "tema": pupilo["tema"],
            })
        for docente in docentes:
            docente["pupilos"] = pupilos_por_docente.get(docente["id"], [])

        cursor.execute("""
            SELECT p.id AS proyecto_id, p.titulo_tentativo AS tema,
                   e.id AS estudiante_id, e.nombre AS estudiante,
                   t.nombre AS tutor,
                   r.nombre AS revisor,
                   p.fecha_respuesta
            FROM proyectos_grado p
            JOIN usuarios e ON e.id = p.estudiante_id
            JOIN usuarios t ON t.id = p.docente_tutor_id
            JOIN proyecto_revisores pr ON pr.proyecto_id = p.id AND pr.estado = 'asignado'
            JOIN usuarios r ON r.id = pr.revisor_id
            WHERE p.estado = 'aceptado'
            ORDER BY p.fecha_respuesta DESC NULLS LAST, e.nombre;
        """)
        proyectos_asignados = cursor.fetchall()
        cursor.execute("""
            SELECT p.id AS proyecto_id, p.titulo_tentativo AS tema,
                   e.id AS estudiante_id, e.nombre AS estudiante,
                   t.nombre AS tutor,
                   pr.revisor_id, r.nombre AS revisor, r.email AS revisor_email,
                   pr.afinidad_score, pr.origen,
                   COALESCE(revisiones.revisores_asignados, 0) AS revisores_asignados,
                   GREATEST(4 - COALESCE(revisiones.revisores_asignados, 0), 0)
                       AS cupos_revisoria_disponibles
            FROM proyectos_grado p
            JOIN usuarios e ON e.id = p.estudiante_id
            JOIN usuarios t ON t.id = p.docente_tutor_id
            JOIN proyecto_revisores pr
              ON pr.proyecto_id = p.id AND pr.estado = 'propuesto'
            JOIN usuarios r ON r.id = pr.revisor_id
            LEFT JOIN LATERAL (
                SELECT COUNT(DISTINCT pg.id) AS revisores_asignados
                FROM proyecto_revisores asignado
                JOIN proyectos_grado pg
                  ON pg.id = asignado.proyecto_id AND pg.estado = 'aceptado'
                WHERE asignado.revisor_id = r.id AND asignado.estado = 'asignado'
            ) revisiones ON TRUE
            WHERE p.estado = 'aceptado'
            ORDER BY p.fecha_respuesta DESC NULLS LAST, e.nombre, pr.afinidad_score DESC;
        """)
        filas_opciones_revisor = cursor.fetchall()
        proyectos_pendientes_revisor = {}
        for fila in filas_opciones_revisor:
            proyecto_id = fila["proyecto_id"]
            if proyecto_id not in proyectos_pendientes_revisor:
                proyectos_pendientes_revisor[proyecto_id] = {
                    "proyecto_id": proyecto_id,
                    "tema": fila["tema"],
                    "estudiante_id": fila["estudiante_id"],
                    "estudiante": fila["estudiante"],
                    "tutor": fila["tutor"],
                    "opciones_revisor": [],
                }
            proyectos_pendientes_revisor[proyecto_id]["opciones_revisor"].append({
                "revisor_id": fila["revisor_id"],
                "revisor": fila["revisor"],
                "revisor_email": fila["revisor_email"],
                "afinidad_score": fila["afinidad_score"],
                "origen": fila["origen"],
                "revisores_asignados": fila["revisores_asignados"],
                "cupos_revisoria_disponibles": fila["cupos_revisoria_disponibles"],
            })
        cursor.execute("""
            SELECT p.id AS proyecto_id, p.titulo_tentativo AS tema,
                   e.nombre AS estudiante, e.email AS estudiante_email,
                   p.docente_tutor_id AS tutor_id, t.nombre AS tutor
            FROM proyectos_grado p
            JOIN usuarios e ON e.id = p.estudiante_id
            JOIN usuarios t ON t.id = p.docente_tutor_id
            WHERE p.estado = 'aceptado'
              AND NOT EXISTS (
                  SELECT 1
                  FROM proyecto_revisores pr
                  WHERE pr.proyecto_id = p.id
                    AND pr.estado IN ('propuesto', 'asignado')
              )
            ORDER BY p.fecha_respuesta DESC NULLS LAST, e.nombre;
        """)
        proyectos_sin_opciones_revisor = cursor.fetchall()
        return {
            "estudiantes": estudiantes,
            "docentes": docentes,
            "proyectos_asignados": proyectos_asignados,
            "proyectos_pendientes_revisor": list(proyectos_pendientes_revisor.values()),
            "proyectos_sin_opciones_revisor": proyectos_sin_opciones_revisor,
        }
    finally:
        cursor.close()
        conexion.close()

def listar_docentes_con_perfil():
    """
    Obtiene todos los docentes y revisores junto con sus especialidades y cursos dictados.
    """
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    
    query = """
        SELECT 
            u.id, 
            u.nombre, 
            u.email, 
            u.rol, 
            COALESCE(p.cursos_dictados, 'No especificado') AS cursos_dictados,
            COALESCE(p.especialidades, '') AS especialidades,
            COALESCE(p.experiencia_anios, 0) AS experiencia_anios,
            COALESCE(p.activo_como_tutor, true) AS activo_como_tutor,
            COALESCE(p.activo_como_revisor, true) AS activo_como_revisor,
            COALESCE(p.cupo_maximo, 3) AS cupo_maximo,
            COALESCE(revisiones.revisores_asignados, 0) AS revisores_asignados,
            GREATEST(4 - COALESCE(revisiones.revisores_asignados, 0), 0)
                AS cupos_revisoria_disponibles,
            GREATEST(
                COALESCE(p.cupo_maximo, 3) - (
                    SELECT COUNT(*)
                    FROM proyectos_grado pg
                    WHERE pg.docente_tutor_id = u.id AND pg.estado = 'aceptado'
                ),
                0
            ) AS cupos_disponibles
        FROM usuarios u
        LEFT JOIN docente_perfiles p ON u.id = p.docente_id
        LEFT JOIN LATERAL (
            SELECT COUNT(DISTINCT pg.id) AS revisores_asignados
            FROM proyecto_revisores pr
            JOIN proyectos_grado pg
              ON pg.id = pr.proyecto_id AND pg.estado = 'aceptado'
            WHERE pr.revisor_id = u.id AND pr.estado = 'asignado'
        ) revisiones ON TRUE
        WHERE u.rol IN ('docente', 'revisor')
        ORDER BY u.nombre ASC;
    """
    cursor.execute(query)
    docentes = cursor.fetchall()
    
    cursor.close()
    conexion.close()
    return docentes

def obtener_especialidades_docentes():
    """
    Obtiene el catálogo vigente de especialidades desde PostgreSQL.
    La clave del resultado es el nombre oficial del docente.
    """
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    cursor.execute("""
        SELECT u.nombre, COALESCE(p.especialidades, '') AS especialidades
        FROM usuarios u
        LEFT JOIN docente_perfiles p ON p.docente_id = u.id
        WHERE u.rol IN ('docente', 'revisor')
    """)
    resultado = {
        fila["nombre"]: [
            especialidad.strip()
            for especialidad in fila["especialidades"].split(",")
            if especialidad.strip()
        ]
        for fila in cursor.fetchall()
    }
    cursor.close()
    conexion.close()
    return resultado

def actualizar_especialidades_docente(docente_id: int, cursos: str, especialidades: str):
    """
    Permite al docente actualizar sus cursos dictados y especialidades desde su perfil.
    """
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    
    query = """
        INSERT INTO docente_perfiles (docente_id, cursos_dictados, especialidades)
        VALUES (%s, %s, %s)
        ON CONFLICT (docente_id) DO UPDATE 
        SET cursos_dictados = EXCLUDED.cursos_dictados,
            especialidades = EXCLUDED.especialidades
        RETURNING docente_id, cursos_dictados, especialidades;
    """
    cursor.execute(query, (docente_id, cursos, especialidades))
    resultado = cursor.fetchone()
    
    conexion.commit()
    cursor.close()
    conexion.close()
    return resultado
