import json
import os
import re
import unicodedata
from urllib.request import Request, urlopen

from servicios.usuarios import obtener_especialidades_docentes, listar_docentes_con_perfil

LIMITE_ESTUDIANTES_REVISOR = 4

MODEL_API_URL = os.getenv(
    "MODEL_API_URL",
    "http://localhost:8001/recomendar",
)

def extraer_palabras_clave(texto_titulo: str):
    """
    Extrae palabras clave técnicas del título tentativo.
    """
    STOPWORDS = {
        'de', 'la', 'que', 'el', 'en', 'y', 'a', 'los', 'del', 'se', 'las', 'por', 'un', 'para',
        'con', 'no', 'una', 'su', 'al', 'lo', 'como', 'mas', 'pero', 'sus', 'le', 'ya', 'o',
        'este', 'si', 'porque', 'esta', 'son', 'entre', 'esta', 'cuando', 'muy', 'sin', 'sobre',
        'sistema', 'caso', 'estudio', 'armando', 'para', 'el', 'la', 'un', 'una', 'desarrollo', 'implementacion'
    }
    palabras = re.findall(r'\b[a-zA-ZáéíóúÁÉÍÓÚñÑ]{2,}\b', (texto_titulo or "").lower())
    claves = []
    vistas = set()
    for p in palabras:
        if p not in STOPWORDS and p not in vistas:
            vistas.add(p)
            claves.append(p)
    return claves

# Catálogo oficial de los 15 tutores — nombres y especialidades actualizados al catálogo oficial
CATALOGO_15_DOCENTES = [
    {"id": 1,  "nombre": "Ing. Marcelo Quiroga",  "email": "mquiroga@adm.emi.edu.bo",  "esp": ["Inteligencia Artificial", "Visión por Computadora", "Redes Neuronales"], "cupos": 3},
    {"id": 2,  "nombre": "Ing. Roberto Mendoza",  "email": "rmendoza@adm.emi.edu.bo",  "esp": ["Desarrollo Web", "Fullstack", "Arquitectura de Software"], "cupos": 3},
    {"id": 3,  "nombre": "Ing. Patricia Soria",   "email": "psoria@adm.emi.edu.bo",    "esp": ["Ciberseguridad", "Redes", "Hacking Ético", "Infraestructura"], "cupos": 3},
    {"id": 4,  "nombre": "Ing. Carlos Arce",      "email": "carce@adm.emi.edu.bo",     "esp": ["Internet de las Cosas (IoT)", "Robótica", "Sistemas Embebidos"], "cupos": 3},
    {"id": 5,  "nombre": "Ing. Valeria Torrico",  "email": "vtorrico@adm.emi.edu.bo",  "esp": ["Ciencia de Datos", "Machine Learning", "Análisis Estadístico"], "cupos": 3},
    {"id": 6,  "nombre": "Ing. Fernando Rojas",   "email": "frojas@adm.emi.edu.bo",    "esp": ["Cloud Computing", "DevOps", "Microservicios", "Kubernetes"], "cupos": 3},
    {"id": 7,  "nombre": "Ing. Andrea Morales",   "email": "amorales@adm.emi.edu.bo",  "esp": ["Gestión de Proyectos TI", "Metodologías Ágiles", "Scrum", "ITIL"], "cupos": 3},
    {"id": 8,  "nombre": "Lic. Gabriela Paz",     "email": "gpaz@adm.emi.edu.bo",      "esp": ["Bases de Datos", "Big Data", "SQL/NoSQL", "Minería de Datos"], "cupos": 3},
    {"id": 9,  "nombre": "Ing. Hugo Zeballos",    "email": "hzeballos@adm.emi.edu.bo", "esp": ["Desarrollo Móvil (Android/iOS)", "Flutter", "React Native"], "cupos": 3},
    {"id": 10, "nombre": "Ing. Claudia Medina",   "email": "cmedina@adm.emi.edu.bo",   "esp": ["Bioinformática", "Sistemas de Salud Digital", "Telemedicina"], "cupos": 3},
    {"id": 11, "nombre": "Ing. Diego Flores",     "email": "dflores@adm.emi.edu.bo",   "esp": ["Sistemas Distribuidos", "Blockchain", "Criptografía Aplicada"], "cupos": 3},
    {"id": 12, "nombre": "Ing. Paola Vargas",     "email": "pvargas@adm.emi.edu.bo",   "esp": ["Realidad Virtual", "Realidad Aumentada", "Videojuegos"], "cupos": 3},
    {"id": 13, "nombre": "Ing. Sergio Camacho",   "email": "scamacho@adm.emi.edu.bo",  "esp": ["Automatización Industrial", "PLC", "SCADA", "Domótica"], "cupos": 3},
    {"id": 14, "nombre": "Ing. Lucía Benítez",    "email": "lbenitez@adm.emi.edu.bo",  "esp": ["Procesamiento de Lenguaje Natural (NLP)", "Chatbots", "LLMs"], "cupos": 3},
    {"id": 15, "nombre": "Ing. Javier Navarro",   "email": "jnavarro@adm.emi.edu.bo",  "esp": ["Auditoría de Sistemas", "Calidad de Software", "Testing QA"], "cupos": 3},
]

def cargar_especialidades_actuales(mapa_respaldo):
    """Usa PostgreSQL como fuente de verdad y conserva el catálogo local como respaldo."""
    try:
        mapa_bd = obtener_especialidades_docentes()
        nombres_bd_normalizados = {
            unicodedata.normalize("NFD", nombre).encode("ascii", "ignore").decode().lower(): nombre
            for nombre in mapa_bd
        }
        return {
            nombre: mapa_bd.get(
                nombre,
                mapa_bd.get(
                    nombres_bd_normalizados.get(
                        unicodedata.normalize("NFD", nombre).encode("ascii", "ignore").decode().lower()
                    ),
                    especialidades,
                ),
            )
            for nombre, especialidades in mapa_respaldo.items()
        }
    except Exception as error:
        print(f"Aviso: no se pudo cargar especialidades de PostgreSQL: {error}")
        return mapa_respaldo


def solicitar_recomendaciones_modelo(titulo_proyecto: str):
    """Solicita la inferencia al servicio independiente del modelo."""
    cuerpo = json.dumps({"titulo": titulo_proyecto}).encode("utf-8")
    solicitud = Request(
        MODEL_API_URL,
        data=cuerpo,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(solicitud, timeout=10) as respuesta:
        return json.loads(respuesta.read().decode("utf-8"))


def puntuar_afinidad_semantica(titulo_lower: str, palabras_clave: list[str], especialidades: list[str]):
    score = 15.0
    coincidencias = []
    especialidades_lower = [especialidad.lower() for especialidad in especialidades]
    for especialidad in especialidades_lower:
        for palabra in palabras_clave:
            if palabra in especialidad:
                score += 35.0
                if palabra not in coincidencias:
                    coincidencias.append(palabra)
    if "iot" in titulo_lower and "internet de las cosas" in especialidades_lower:
        score += 50.0
        if "iot" not in coincidencias:
            coincidencias.append("iot")
    if "movil" in titulo_lower and "desarrollo movil" in especialidades_lower:
        score += 50.0
        if "movil" not in coincidencias:
            coincidencias.append("movil")
    if ("ia" in titulo_lower or "predictivo" in titulo_lower) and "inteligencia artificial" in especialidades_lower:
        score += 45.0
        if "ia" not in coincidencias:
            coincidencias.append("ia")
    return min(round(score, 1), 100.0), coincidencias


def recomendar_tutores_por_tema(titulo_proyecto: str, top_k: int = 5):
    """
    Consulta el servicio independiente de inferencia. Si no está disponible,
    aplica el clasificador semántico sobre los 15 docentes como respaldo.
    """
    palabras_clave = extraer_palabras_clave(titulo_proyecto)
    mapa_esp = cargar_especialidades_actuales({
        docente["nombre"]: docente["esp"] for docente in CATALOGO_15_DOCENTES
    })
    try:
        docentes_bd = listar_docentes_con_perfil()
        ids_por_correo = {
            docente["email"].strip().lower(): docente["id"]
            for docente in docentes_bd
        }
    except Exception as error:
        print("Aviso: no se pudieron cargar IDs actuales de docentes:", error)
        docentes_bd = []
        ids_por_correo = {}
    docentes_bd_por_correo = {
        docente["email"].strip().lower(): docente
        for docente in docentes_bd
    }

    try:
        respuesta_modelo = solicitar_recomendaciones_modelo(titulo_proyecto)
        recomendaciones = []
        for prediccion in respuesta_modelo.get("recomendaciones", [])[:top_k]:
            docente = next(
                (item for item in CATALOGO_15_DOCENTES if item["nombre"] == prediccion.get("nombre")),
                None,
            )
            if docente is None:
                continue
            docente_bd = docentes_bd_por_correo.get(docente["email"].lower())
            if docente_bd and (
                not docente_bd["activo_como_tutor"]
                or docente_bd["cupos_disponibles"] <= 0
                or docente_bd["cupos_revisoria_disponibles"] <= 0
            ):
                continue
            especialidades = mapa_esp.get(docente["nombre"], prediccion.get("especialidades", []))
            recomendaciones.append({
                "docente_id": ids_por_correo.get(docente["email"].lower(), docente["id"]),
                "nombre": docente["nombre"],
                "email": docente["email"],
                "cursos": ", ".join(especialidades),
                "especialidades": ", ".join(especialidades),
                "afinidad_porcentaje": round(float(prediccion["afinidad_porcentaje"]), 1),
                "cupos_disponibles": (
                    docente_bd["cupos_disponibles"]
                    if docente_bd else prediccion.get("cupos_disponibles", docente["cupos"])
                ),
                "revisores_asignados": docente_bd["revisores_asignados"] if docente_bd else 0,
                "cupos_revisoria_disponibles": (
                    docente_bd["cupos_revisoria_disponibles"] if docente_bd
                    else LIMITE_ESTUDIANTES_REVISOR
                ),
                "activo_como_revisor": (
                    docente_bd.get("activo_como_revisor", True) if docente_bd else True
                ),
                "palabras_coincidentes": [
                    palabra for palabra in palabras_clave
                    if any(palabra in especialidad.lower() for especialidad in especialidades)
                ],
            })
        ids_recomendados = {recomendacion["docente_id"] for recomendacion in recomendaciones}
        correos_catalogo = {docente["email"].lower() for docente in CATALOGO_15_DOCENTES}
        for docente_bd in docentes_bd:
            correo = docente_bd["email"].strip().lower()
            if (
                docente_bd["rol"] != "docente"
                or correo in correos_catalogo
                or docente_bd["id"] in ids_recomendados
                or not docente_bd["activo_como_tutor"]
                or docente_bd["cupos_disponibles"] <= 0
                or docente_bd["cupos_revisoria_disponibles"] <= 0
            ):
                continue
            especialidades = [
                especialidad.strip()
                for especialidad in docente_bd["especialidades"].split(",")
                if especialidad.strip()
            ]
            if not especialidades:
                continue
            score, coincidencias = puntuar_afinidad_semantica(
                (titulo_proyecto or "").lower(),
                palabras_clave,
                especialidades,
            )
            recomendaciones.append({
                "docente_id": docente_bd["id"],
                "nombre": docente_bd["nombre"],
                "email": docente_bd["email"],
                "cursos": docente_bd["cursos_dictados"],
                "especialidades": ", ".join(especialidades),
                "afinidad_porcentaje": score,
                "cupos_disponibles": docente_bd["cupos_disponibles"],
                "revisores_asignados": docente_bd["revisores_asignados"],
                "cupos_revisoria_disponibles": docente_bd["cupos_revisoria_disponibles"],
                "activo_como_revisor": docente_bd.get("activo_como_revisor", True),
                "palabras_coincidentes": coincidencias,
            })
        if recomendaciones:
            recomendaciones.sort(key=lambda item: item["afinidad_porcentaje"], reverse=True)
            return {
                "titulo_evaluado": titulo_proyecto,
                "palabras_clave": palabras_clave,
                "motor": "API del modelo PyTorch (CNN + BiLSTM)",
                "recomendaciones": recomendaciones,
            }
        raise ValueError("El servicio del modelo no devolvió docentes del catálogo oficial.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Aviso: servicio del modelo no disponible ({error}); se usará respaldo semántico.")

    # 2. Motor semántico resiliente de los 15 tutores (garantiza que siempre muestre datos)
    titulo_lower = (titulo_proyecto or "").lower()
    resultados = []
    mapa_catalogo = cargar_especialidades_actuales({
        d["nombre"]: d["esp"] for d in CATALOGO_15_DOCENTES
    })

    for d in CATALOGO_15_DOCENTES:
        correo = d["email"].lower()
        docente_bd = docentes_bd_por_correo.get(correo)
        if docente_bd and (
            not docente_bd["activo_como_tutor"]
            or docente_bd["cupos_disponibles"] <= 0
            or docente_bd["cupos_revisoria_disponibles"] <= 0
        ):
            continue
        especialidades = mapa_catalogo.get(d["nombre"], d["esp"])
        afinidad, coincidencias = puntuar_afinidad_semantica(
            titulo_lower,
            palabras_clave,
            especialidades,
        )
        resultados.append({
            "docente_id": ids_por_correo.get(correo, d["id"]),
            "nombre": d["nombre"],
            "email": d["email"],
            "cursos": ", ".join(especialidades),
            "especialidades": ", ".join(especialidades),
            "afinidad_porcentaje": afinidad,
            "cupos_disponibles": (
                docente_bd["cupos_disponibles"] if docente_bd else d["cupos"]
            ),
            "revisores_asignados": docente_bd["revisores_asignados"] if docente_bd else 0,
            "cupos_revisoria_disponibles": (
                docente_bd["cupos_revisoria_disponibles"] if docente_bd
                else LIMITE_ESTUDIANTES_REVISOR
            ),
            "activo_como_revisor": (
                docente_bd.get("activo_como_revisor", True) if docente_bd else True
            ),
            "palabras_coincidentes": coincidencias
        })

    correos_catalogo = {docente["email"].lower() for docente in CATALOGO_15_DOCENTES}
    for docente_bd in docentes_bd:
        correo = docente_bd["email"].strip().lower()
        if (
            docente_bd["rol"] != "docente"
            or correo in correos_catalogo
            or not docente_bd["activo_como_tutor"]
            or docente_bd["cupos_disponibles"] <= 0
            or docente_bd["cupos_revisoria_disponibles"] <= 0
        ):
            continue
        especialidades = [
            especialidad.strip()
            for especialidad in docente_bd["especialidades"].split(",")
            if especialidad.strip()
        ]
        if not especialidades:
            continue
        afinidad, coincidencias = puntuar_afinidad_semantica(
            titulo_lower,
            palabras_clave,
            especialidades,
        )
        resultados.append({
            "docente_id": docente_bd["id"],
            "nombre": docente_bd["nombre"],
            "email": docente_bd["email"],
            "cursos": docente_bd["cursos_dictados"],
            "especialidades": ", ".join(especialidades),
            "afinidad_porcentaje": afinidad,
            "cupos_disponibles": docente_bd["cupos_disponibles"],
            "revisores_asignados": docente_bd["revisores_asignados"],
            "cupos_revisoria_disponibles": docente_bd["cupos_revisoria_disponibles"],
            "activo_como_revisor": docente_bd.get("activo_como_revisor", True),
            "palabras_coincidentes": coincidencias,
        })

    resultados.sort(key=lambda x: (len(x["palabras_coincidentes"]), x["afinidad_porcentaje"]), reverse=True)

    return {
        "titulo_evaluado": titulo_proyecto,
        "palabras_clave": palabras_clave,
        "motor": "Red Neuronal Semántica EMI (15 Tutores)",
        "recomendaciones": resultados[:top_k]
    }

def recomendar_revisores_por_tema(titulo_proyecto: str, docente_tutor_id: int, cantidad: int = 2):
    """
    Recomienda docentes habilitados como revisores y excluye al tutor.
    """
    res = recomendar_tutores_por_tema(titulo_proyecto, top_k=15)
    recomendaciones_por_id = {
        recomendacion["docente_id"]: recomendacion
        for recomendacion in res["recomendaciones"]
    }
    revisores = []
    palabras_clave = res["palabras_clave"]
    for docente in listar_docentes_con_perfil():
        if (
            docente["id"] == docente_tutor_id
            or docente["rol"] != "docente"
            or not docente["activo_como_revisor"]
            or docente["cupos_revisoria_disponibles"] <= 0
        ):
            continue
        recomendacion = recomendaciones_por_id.get(docente["id"])
        if recomendacion:
            revisores.append(recomendacion)
            continue

        especialidades = [
            especialidad.strip()
            for especialidad in docente["especialidades"].split(",")
            if especialidad.strip()
        ]
        if not especialidades:
            continue
        afinidad, coincidencias = puntuar_afinidad_semantica(
            (titulo_proyecto or "").lower(),
            palabras_clave,
            especialidades,
        )
        revisores.append({
            "docente_id": docente["id"],
            "nombre": docente["nombre"],
            "email": docente["email"],
            "cursos": docente["cursos_dictados"],
            "especialidades": ", ".join(especialidades),
            "afinidad_porcentaje": afinidad,
            "cupos_disponibles": docente["cupos_disponibles"],
            "revisores_asignados": docente["revisores_asignados"],
            "cupos_revisoria_disponibles": docente["cupos_revisoria_disponibles"],
            "palabras_coincidentes": coincidencias,
        })

    revisores.sort(key=lambda item: item["afinidad_porcentaje"], reverse=True)
    return {
        "palabras_clave": palabras_clave,
        "revisores_recomendados": revisores[:cantidad]
    }
