# TutorMatch

Sistema web para apoyar la asignación de tutores y revisores de proyectos de
grado de Ingeniería de Sistemas de la EMI, Unidad Académica Cochabamba. Analiza
el tema propuesto, presenta recomendaciones por afinidad y permite que el
estudiante, los docentes y el Docente de Educación Regular (DER) completen el
flujo de asignación.

> **Alcance:** TutorMatch facilita la recomendación y administración de
> asignaciones académicas. No reemplaza la evaluación académica ni realiza
> seguimiento de clases entre tutor y estudiante.

## Funcionalidades

### Estudiante

- Inicia sesión con sus credenciales institucionales.
- Ingresa el tema tentativo de su proyecto y consulta palabras clave y docentes
  recomendados con porcentaje de afinidad.
- Elige **exactamente dos docentes distintos** y adjunta la propuesta en PDF.
- Puede tener un solo proyecto aceptado y un solo tutor activo a la vez.
- Consulta el estado de su propuesta y recibe notificaciones sobre la respuesta
  del tutor y la selección final del revisor.
- Después de la aceptación, ve al tutor que aceptó; el segundo docente queda
  como posible revisor y no como otro tutor visible.

### Tutor y docente revisor

- Revisa en su buzón los temas y documentos PDF enviados por estudiantes.
- Acepta o rechaza propuestas; el primero que acepta se convierte en tutor.
- Tiene un máximo de **3 pupilos aceptados como tutor**.
- Puede ser considerado revisor por selección del estudiante o por recomendación
  del algoritmo.
- Tiene un máximo independiente de **4 proyectos con asignación definitiva
  como revisor**. Las opciones pendientes no consumen cupo y las revisiones no
  se cuentan como pupilos.
- Consulta las notificaciones y la información del revisor final cuando el DER
  confirma la asignación.

### DER — Docente de Educación Regular

- Accede a un panel administrativo protegido.
- Crea y elimina cuentas de estudiantes y docentes. El semestre se fija en
  8vo; para docentes registra especialidades y cursos.
- Consulta reportes con estudiantes, docentes, proyectos y pupilos con sus
  temas.
- Ve separadamente el número de pupilos y de estudiantes asignados como
  revisores por docente.
- Para un proyecto aceptado, confirma como revisor una de las dos opciones:
  el segundo docente elegido por el estudiante y otra recomendación del
  algoritmo.
- Si un proyecto histórico no tiene opciones de revisor, registra al docente
  que el estudiante había elegido y solicita una alternativa algorítmica.
- Exporta reportes como CSV compatible con Excel y puede imprimirlos o
  guardarlos como PDF desde el navegador.
- No puede eliminar usuarios que tengan propuestas o asignaciones que deban
  conservarse como historial.

### Flujo de propuesta y asignación

1. El sistema analiza el tema, extrae palabras clave y recomienda docentes.
2. El estudiante selecciona dos docentes y envía el PDF.
3. Las dos propuestas llegan a los buzones de los docentes con un plazo de
   respuesta de 72 horas.
4. El primer docente que acepta queda como tutor. El otro docente queda como
   posible revisor.
5. Se registra una segunda opción de revisor recomendada por el algoritmo.
6. El DER confirma una de las dos opciones. Se descarta la otra y se notifica al
   estudiante quién fue asignado.
7. El sistema valida los límites al crear propuestas y al confirmar la
   asignación final. Un docente sin capacidad de revisión no se recomienda ni
   puede recibir una quinta asignación.

Si los dos docentes rechazan la propuesta, el estudiante puede presentar otra
solicitud seleccionando dos docentes distintos.

## Recomendador

La solución tiene dos partes relacionadas:

- **Servicio de modelo:** servicio independiente basado en PyTorch con
  arquitectura CNN + BiLSTM. Preprocesa texto en español, calcula puntuaciones
  y devuelve un ranking de docentes. El entrenamiento y la inferencia usan los
  datos y artefactos ubicados en
  [`TutorMatch/modelo_de_recomendacion`](TutorMatch/modelo_de_recomendacion).
- **Integración con el sistema:** la API consulta el servicio del modelo y
  relaciona sus resultados con los perfiles y cupos actuales de PostgreSQL.
  Cuando el servicio del modelo no está disponible, utiliza el respaldo
  semántico implementado en el backend.

La afinidad es una puntuación comparativa para ayudar a decidir; no representa
una garantía de aceptación o de idoneidad académica. Los docentes sin cupos de
tutoría o revisión no se ofrecen para el rol correspondiente.

El directorio del modelo también incluye scripts de entrenamiento, datos,
artefactos versionados, pruebas y su documentación técnica independiente.

## Arquitectura

```text
Navegador
   │
   ├── Frontend React/Vite ─────────────── API FastAPI :8000
   │                                           │
   │                                           ├── PostgreSQL :5432
   │                                           └── Modelo PyTorch :8000 (interno)
   │
   └── Service Worker y estado local
       (caché de recursos web / IndexedDB)
```

Los componentes principales son:

| Componente                | Tecnología                                                                        | Responsabilidad                                                                |
| ------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Interfaz web              | React 18, Vite, Tailwind CSS, PostCSS y Autoprefixer                              | Inicio, paneles de estudiante, docente y DER                                   |
| Visualización y animación | Three.js, React Three Fiber, Drei, Framer Motion, Anime.js, GSAP y Lottie         | Elementos visuales e interacción de la interfaz                                |
| Gráficos                  | Recharts                                                                          | Componentes de visualización de datos                                          |
| API del sistema           | Python 3.11, FastAPI, Pydantic, Uvicorn y python-multipart                        | Autenticación, perfiles, propuestas, carga de PDFs, recomendaciones y reportes |
| Acceso a datos            | Psycopg2                                                                          | Comunicación de la API con PostgreSQL                                          |
| Recomendador              | PyTorch, CNN + BiLSTM, NumPy, pandas y scikit-learn; respaldo semántico en Python | Análisis de temas y ranking de docentes                                        |
| Persistencia              | PostgreSQL 15                                                                     | Usuarios, perfiles, proyectos, revisores y notificaciones                      |
| Autorización DER          | PyJWT (HS256)                                                                     | Token firmado para proteger operaciones administrativas                        |
| Contenedores              | Docker y Docker Compose                                                           | Ejecución coordinada de la base de datos, la API y el modelo                   |

El frontend registra un Service Worker en compilaciones de producción y guarda
estado local con IndexedDB. El modo offline no sustituye a la API ni permite
realizar operaciones que requieran guardar cambios en el servidor.

### Diagramas

Las imágenes se pueden abrir para ampliarlas. Se regeneran desde la raíz del
repositorio con `python diagramas/generar_diagramas.py`.

<details>
<summary>Diagrama de despliegue</summary>

![Diagrama de despliegue de TutorMatch](diagramas/Despliegue/diagrama_despliegue.png)

</details>

<details>
<summary>Diagrama de clases</summary>

![Diagrama de clases de TutorMatch](<diagramas/Diagrama de clases/diagrama_clases.png>)

</details>

<details>
<summary>Diagrama entidad-relación</summary>

![Diagrama entidad-relación de TutorMatch](diagramas/Entidad-Relacion/diagrama_entidad_relacion.png)

</details>

<details>
<summary>Diagrama de flujo de datos (DFD nivel 1)</summary>

![Diagrama de flujo de datos de TutorMatch](<diagramas/Flujo de datos/flujo_de_datos.png>)

</details>

## Requisitos

- Windows, macOS o Linux.
- Docker Desktop con Docker Compose.
- Node.js y npm para ejecutar el frontend en desarrollo.
- Python 3.11 si se desea ejecutar pruebas o componentes fuera de Docker.

## Configuración y ejecución local

### 1. Configurar secretos

Desde PowerShell, abre la carpeta de la aplicación y crea el archivo local de
variables de entorno:

```powershell
cd TutorMatch
Copy-Item .env.example .env
```

Edita `TutorMatch/.env` y define:

- `JWT_SECRET_KEY`: una clave secreta aleatoria y privada. Puedes generar una
  con `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- `DER_ADMIN_PASSWORD`: la contraseña que utilizará la cuenta DER.
- `DER_ADMIN_EMAIL`: opcional; si no se define, se usa el correo DER
  configurado por defecto en `.env.example`.

Usa una contraseña robusta y no publiques ni compartas `.env`, claves JWT o
contraseñas.

### 2. Iniciar base de datos, API y recomendador

Desde `TutorMatch/`:

```powershell
docker compose up --build
```

Docker Compose inicia PostgreSQL, la API y el servicio del modelo. La primera
construcción del contenedor del modelo puede tardar más mientras instala
PyTorch; si faltan los artefactos requeridos, el contenedor los genera durante
el inicio.

Direcciones locales:

- Interfaz Swagger de la API: [http://localhost:8000/docs](http://localhost:8000/docs)
- Estado de la API y PostgreSQL:
  [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)
- Servicio de recomendación: puerto `8001`.
- PostgreSQL: puerto `5432`.

### 3. Ejecutar el frontend en desarrollo

En otra terminal, desde la raíz del repositorio:

```powershell
cd TutorMatch\pwa-tutorias
npm install
npm run dev
```

Vite muestra la dirección local en la terminal y abre la interfaz en el
navegador. Para generar una compilación de producción:

```powershell
npm run build
```

## Persistencia y base de datos

PostgreSQL guarda sus datos en el volumen Docker `postgres_data`. Los documentos
PDF se guardan en el directorio de uploads del backend. Los datos locales del
navegador (IndexedDB) son independientes de la base de datos del servidor.

Las migraciones están en
[`TutorMatch/backend/init_db`](TutorMatch/backend/init_db):

1. `01_init.sql` — esquema y cuentas iniciales.
2. `02_sync_especialidades_docentes.sql` — perfiles y especialidades.
3. `03_propuestas_dos_tutores.sql` — propuestas dirigidas a dos docentes y
   estructura de revisores.
4. `04_der_admin_reportes.sql` — rol DER, afinidades y soporte de reportes.
5. `05_confirmacion_revisor_der.sql` — opciones y confirmación de revisores.
6. `06_panel_der_datos.sql` — ajustes de datos del panel y semestre.
7. `07_proyecto_reemplazado.sql` — conservación del historial de propuestas.
8. `08_un_tutor_activo_por_estudiante.sql` — restricción de un proyecto aceptado
   por estudiante.

En una instalación nueva, PostgreSQL ejecuta estos scripts al crear la base de
datos. Si el volumen ya existe, Docker **no vuelve a ejecutar automáticamente**
los scripts de inicialización. Aplica manualmente las migraciones pendientes en
orden y realiza una copia de seguridad antes de modificar una base con datos
importantes. La migración 08 requiere resolver posibles proyectos aceptados
duplicados antes de crear la restricción correspondiente.

Las restricciones de **3 pupilos** y **4 revisiones asignadas** se calculan a
partir de los proyectos vigentes; no requieren una columna adicional que se
actualice manualmente.

## API principal

Todas las rutas de la API del sistema usan el prefijo `/api/v1`.

| Método   | Ruta                                                            | Uso                                               |
| -------- | --------------------------------------------------------------- | ------------------------------------------------- |
| `GET`    | `/health`                                                       | Estado de API y conexión a la base de datos       |
| `POST`   | `/auth/login`                                                   | Inicio de sesión institucional                    |
| `POST`   | `/auth/registro`                                                | Registro de usuario                               |
| `GET`    | `/docentes`                                                     | Listado de docentes, perfiles y capacidades       |
| `PUT`    | `/docentes/{docente_id}/perfil`                                 | Actualización del perfil docente                  |
| `POST`   | `/ia/analizar-tema`                                             | Palabras clave y recomendaciones de tutores       |
| `GET`    | `/ia/recomendar-revisores`                                      | Recomendaciones de revisores para un tema y tutor |
| `POST`   | `/proyectos/enviar`                                             | Envío de propuesta y PDF a dos docentes           |
| `GET`    | `/proyectos/estudiante/{estudiante_id}`                         | Proyectos del estudiante                          |
| `GET`    | `/docentes/{docente_id}/buzon`                                  | Propuestas recibidas por el docente               |
| `POST`   | `/docentes/{docente_id}/proyectos/{proyecto_id}/responder`      | Aceptar o rechazar una propuesta                  |
| `GET`    | `/proyectos/{proyecto_id}/revisores`                            | Consultar la asignación visible del revisor       |
| `GET`    | `/usuarios/{usuario_id}/notificaciones`                         | Consultar notificaciones                          |
| `PATCH`  | `/usuarios/{usuario_id}/notificaciones/{notificacion_id}/leida` | Marcar notificación como leída                    |
| `GET`    | `/admin/reportes`                                               | Reportes DER                                      |
| `POST`   | `/admin/usuarios`                                               | Crear estudiante o docente (DER)                  |
| `DELETE` | `/admin/usuarios/{usuario_id}`                                  | Eliminar usuario elegible (DER)                   |
| `POST`   | `/admin/proyectos/{proyecto_id}/opciones-revisor`               | Registrar opciones para proyecto histórico (DER)  |
| `POST`   | `/admin/proyectos/{proyecto_id}/revisor`                        | Confirmar el revisor definitivo (DER)             |

Las rutas de administración DER requieren el token de acceso firmado. La
documentación interactiva completa, los esquemas de entrada y las respuestas
están disponibles en `/docs` mientras la API está en ejecución.

## Pruebas y validación

Pruebas unitarias del backend:

```powershell
cd TutorMatch\backend
python -m unittest discover -s tests
```

Pruebas unitarias del modelo:

```powershell
cd TutorMatch\modelo_de_recomendacion
python -m unittest discover -s tests -p "test_*.py"
```

Compilación del frontend:

```powershell
cd TutorMatch\pwa-tutorias
npm run build
```

Las pruebas del backend cubren autenticación/autorización, cuentas, propuestas,
recomendaciones y asignación de revisores.

## Estructura del repositorio

```text
Proyect_TutorMatch/
├── README.md
├── README_usuarios.md
└── TutorMatch/
    ├── docker-compose.yml
    ├── .env.example
    ├── backend/
    │   ├── main.py
    │   ├── conexion.py
    │   ├── requirements.txt
    │   ├── init_db/                 # Migraciones PostgreSQL
    │   ├── servicios/               # Usuarios, seguridad, proyectos, recomendaciones
    │   └── tests/                   # Pruebas de API y reglas de negocio
    ├── modelo_de_recomendacion/
    │   ├── app/                     # Modelo, NLP, datos y motor de inferencia
    │   ├── tests/
    │   ├── datos/
    │   ├── artefactos/
    │   ├── entrenar.py
    │   └── recomendar.py
    └── pwa-tutorias/
        ├── package.json
        ├── html/
        ├── css/
        ├── public/sw.js
        └── js/
            ├── components/
            ├── offline/
            ├── pages/
            │   ├── der/
            │   ├── student/
            │   └── tutor/
            ├── store/
            └── utils/
```

## Seguridad y datos

- Los secretos de ejecución se configuran localmente mediante variables de
  entorno; no se deben guardar en Git.
- El token de acceso firmado expira y las operaciones administrativas validan
  el rol DER.
- El sistema conserva proyectos y asignaciones como historial y no genera datos
  académicos ficticios para los reportes.
- Protege los documentos PDF y las copias de seguridad de PostgreSQL con las
  mismas precauciones que los demás datos del proyecto.
