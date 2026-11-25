import { useEffect, useState } from 'react'
import {
  apiAdminCrearUsuario,
  apiAdminEliminarUsuario,
  apiAdminReportes,
  apiAdminAsignarRevisor,
  apiAdminRegistrarOpcionesRevisor
} from '../../utils/api.js'
import { downloadCsv } from '../../utils/helpers.js'

const FORM_INICIAL = {
  nombre: '',
  email: '',
  password: '',
  rol: 'estudiante',
  semestre: 8,
  cursos_dictados: '',
  especialidades: ''
}

function escaparHtml(valor) {
  return String(valor ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function ExportarReporte({ nombreArchivo, titulo, encabezados, filas }) {
  const exportarPdf = () => {
    const ventana = window.open('', '_blank')
    if (!ventana) {
      window.alert('Permite las ventanas emergentes para imprimir o guardar el reporte como PDF.')
      return
    }

    const encabezadoHtml = encabezados.map((valor) => `<th>${escaparHtml(valor)}</th>`).join('')
    const filasHtml = filas.map((fila) => (
      `<tr>${fila.map((valor) => `<td>${escaparHtml(valor)}</td>`).join('')}</tr>`
    )).join('')
    ventana.document.write(`<!doctype html>
      <html lang="es">
        <head>
          <meta charset="utf-8">
          <title>${escaparHtml(titulo)}</title>
          <style>
            body { font: 12px Arial, sans-serif; color: #172033; padding: 24px; }
            h1 { font-size: 20px; margin-bottom: 16px; }
            table { width: 100%; border-collapse: collapse; }
            th, td { border: 1px solid #aeb8c7; padding: 7px; text-align: left; vertical-align: top; }
            th { background: #e8edf5; }
            @media print { body { padding: 0; } }
          </style>
        </head>
        <body>
          <h1>${escaparHtml(titulo)}</h1>
          <table><thead><tr>${encabezadoHtml}</tr></thead><tbody>${filasHtml}</tbody></table>
        </body>
      </html>`)
    ventana.document.close()
    ventana.setTimeout(() => {
      ventana.focus()
      ventana.print()
    }, 250)
  }

  return (
    <div className="flex flex-wrap gap-2">
      <button
        type="button"
        className="btn btn-ghost !py-1.5 text-xs"
        onClick={() => downloadCsv(`${nombreArchivo}.csv`, [encabezados, ...filas])}
      >
        Exportar Excel (.csv)
      </button>
      <button type="button" className="btn btn-ghost !py-1.5 text-xs" onClick={exportarPdf}>
        Imprimir / Guardar PDF
      </button>
    </div>
  )
}

function Tabla({ columnas, filas, vacio }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-left text-sm">
        <thead className="text-bone/60">
          <tr>{columnas.map((columna) => <th key={columna.titulo} className="p-2 font-medium">{columna.titulo}</th>)}</tr>
        </thead>
        <tbody>
          {filas.length ? filas.map((fila) => (
            <tr key={fila.id} className="border-t border-bone/10">
              {columnas.map((columna) => <td key={columna.titulo} className="p-2">{columna.valor(fila)}</td>)}
            </tr>
          )) : (
            <tr><td className="p-4 text-center text-bone/50" colSpan={columnas.length}>{vacio}</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}

export default function DerPanel({ me }) {
  const [reportes, setReportes] = useState(null)
  const [formulario, setFormulario] = useState(FORM_INICIAL)
  const [cargando, setCargando] = useState(true)
  const [guardando, setGuardando] = useState(false)
  const [confirmandoProyecto, setConfirmandoProyecto] = useState(null)
  const [registrandoOpcionesProyecto, setRegistrandoOpcionesProyecto] = useState(null)
  const [posibleRevisorSeleccionado, setPosibleRevisorSeleccionado] = useState({})
  const [mensaje, setMensaje] = useState('')

  const cargarReportes = async () => {
    setCargando(true)
    const respuesta = await apiAdminReportes()
    if (respuesta.exito) {
      setReportes(respuesta.datos)
      setMensaje('')
    } else {
      setMensaje(respuesta.error || 'No se pudieron cargar los reportes.')
    }
    setCargando(false)
  }

  useEffect(() => { cargarReportes() }, [])

  const crearUsuario = async (evento) => {
    evento.preventDefault()
    setGuardando(true)
    setMensaje('')
    const respuesta = await apiAdminCrearUsuario(formulario)
    if (respuesta.exito) {
      setFormulario(FORM_INICIAL)
      setMensaje('Usuario agregado correctamente.')
      await cargarReportes()
    } else {
      setMensaje(respuesta.error || 'No se pudo agregar el usuario.')
    }
    setGuardando(false)
  }

  const eliminarUsuario = async (usuario) => {
    if (!window.confirm(`¿Eliminar a ${usuario.nombre}? Esta acción no se puede deshacer.`)) return
    const respuesta = await apiAdminEliminarUsuario(usuario.id)
    setMensaje(respuesta.exito
      ? 'Usuario eliminado correctamente.'
      : respuesta.error || 'No se pudo eliminar el usuario.')
    if (respuesta.exito) await cargarReportes()
  }

  const confirmarRevisor = async (proyectoId, revisorId) => {
    setConfirmandoProyecto(proyectoId)
    setMensaje('')
    const respuesta = await apiAdminAsignarRevisor(proyectoId, revisorId)
    if (respuesta.exito) {
      setMensaje('Revisor confirmado correctamente.')
      await cargarReportes()
    } else {
      setMensaje(respuesta.error || 'No se pudo confirmar el revisor.')
    }
    setConfirmandoProyecto(null)
  }

  const registrarOpcionesRevisor = async (proyectoId) => {
    const revisorEstudianteId = Number(posibleRevisorSeleccionado[proyectoId])
    if (!revisorEstudianteId) {
      setMensaje('Selecciona el docente que el estudiante indicó como posible revisor.')
      return
    }

    setRegistrandoOpcionesProyecto(proyectoId)
    setMensaje('')
    const respuesta = await apiAdminRegistrarOpcionesRevisor(proyectoId, revisorEstudianteId)
    if (respuesta.exito) {
      setMensaje('Opción del estudiante registrada y recomendación del algoritmo generada. Ahora puedes confirmar al revisor definitivo.')
      setPosibleRevisorSeleccionado((actual) => {
        const siguiente = { ...actual }
        delete siguiente[proyectoId]
        return siguiente
      })
      await cargarReportes()
    } else {
      setMensaje(respuesta.error || 'No se pudieron registrar las opciones de revisor.')
    }
    setRegistrandoOpcionesProyecto(null)
  }

  const acciones = {
    titulo: 'Acciones',
    valor: (usuario) => (
      <button
        type="button"
        onClick={() => eliminarUsuario(usuario)}
        className="rounded-lg border border-rose-400/30 px-3 py-1 text-xs font-bold text-rose-300 hover:bg-rose-500/10"
      >
        Eliminar
      </button>
    )
  }
  const columnasUsuarios = [
    { titulo: 'Nombre', valor: (u) => u.nombre },
    { titulo: 'Correo', valor: (u) => u.email },
    { titulo: 'Semestre', valor: (u) => u.semestre || '—' },
    acciones
  ]
  const filasEstudiantes = (reportes?.estudiantes || []).map((estudiante) => [
    estudiante.nombre,
    estudiante.email,
    '8vo'
  ])
  const filasDocentes = (reportes?.docentes || []).flatMap((docente) => {
    const estadoCupo = docente.pupilos_asignados >= docente.cupo_maximo
      ? 'Cupo completo'
      : 'Disponible'
    const revisoresAsignados = docente.revisores_asignados || 0
    const estadoRevisores = revisoresAsignados >= 4 ? 'Límite completo' : 'Disponible'
    return docente.pupilos?.length
      ? docente.pupilos.map((pupilo) => [
          docente.nombre,
          docente.email,
          `${docente.pupilos_asignados}/${docente.cupo_maximo}`,
          estadoCupo,
          `${revisoresAsignados}/4`,
          estadoRevisores,
          pupilo.estudiante,
          pupilo.tema
        ])
      : [[
          docente.nombre,
          docente.email,
          `${docente.pupilos_asignados}/${docente.cupo_maximo}`,
          estadoCupo,
          `${revisoresAsignados}/4`,
          estadoRevisores,
          'Sin pupilos',
          ''
        ]]
  })
  const filasProyectos = (reportes?.proyectos_asignados || []).map((proyecto) => [
    proyecto.estudiante,
    proyecto.tema,
    proyecto.tutor,
    proyecto.revisor,
    proyecto.fecha_respuesta ? new Date(proyecto.fecha_respuesta).toLocaleDateString() : '—'
  ])

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3 border-b border-bone/10 pb-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-azul">Administración DER</p>
          <h1 className="text-2xl font-black">Panel del sistema</h1>
          <p className="mt-1 text-sm text-bone/60">{me.name} · Docente de Educación Regular</p>
        </div>
        <button type="button" className="btn btn-ghost !py-2 text-sm" onClick={cargarReportes}>
          Actualizar reportes
        </button>
      </header>

      <section className="panel space-y-4">
        <div>
          <h2 className="text-xl font-extrabold">Agregar una cuenta</h2>
          <p className="mt-1 text-xs text-bone/60">
            Escoge un solo tipo de cuenta. El correo y la contraseña los define el DER.
          </p>
        </div>
        <form onSubmit={crearUsuario} className="grid gap-3 md:grid-cols-2">
          <fieldset className="space-y-2 md:col-span-2">
            <legend className="mb-1 text-xs font-semibold uppercase tracking-wider text-bone/70">Tipo de cuenta</legend>
            <div className="grid gap-2 sm:grid-cols-2">
              {[
                ['estudiante', 'Estudiante'],
                ['docente', 'Docente']
              ].map(([rol, etiqueta]) => (
                <label key={rol} className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3 ${
                  formulario.rol === rol ? 'border-azul bg-azul/10' : 'border-bone/15 bg-black/20'
                }`}>
                  <input
                    type="checkbox"
                    checked={formulario.rol === rol}
                    onChange={() => setFormulario({ ...formulario, rol })}
                    className="h-4 w-4 accent-cyan-400"
                    aria-label={`Agregar ${etiqueta.toLowerCase()}`}
                  />
                  <span className="font-semibold">{etiqueta}</span>
                </label>
              ))}
            </div>
          </fieldset>
          <input required className="input" placeholder="Nombre completo" value={formulario.nombre}
            onChange={(e) => setFormulario({ ...formulario, nombre: e.target.value })} />
          <input required type="email" className="input" placeholder="Correo institucional" value={formulario.email}
            onChange={(e) => setFormulario({ ...formulario, email: e.target.value })} />
          <input required type="password" minLength="8" autoComplete="new-password" className="input"
            placeholder="Contraseña (mínimo 8 caracteres)" value={formulario.password}
            onChange={(e) => setFormulario({ ...formulario, password: e.target.value })} />
          {formulario.rol === 'estudiante' && (
            <div className="input flex items-center justify-between" aria-label="Semestre fijo">
              <span>Semestre académico</span>
              <strong className="text-azul">8vo (fijo)</strong>
            </div>
          )}
          {formulario.rol === 'docente' && (
            <>
              <input required className="input" placeholder="Especialidades (separadas por coma)" value={formulario.especialidades}
                onChange={(e) => setFormulario({ ...formulario, especialidades: e.target.value })} />
              <input className="input" placeholder="Cursos dictados (opcional)" value={formulario.cursos_dictados}
                onChange={(e) => setFormulario({ ...formulario, cursos_dictados: e.target.value })} />
            </>
          )}
          <button className="btn btn-primary" disabled={guardando}>
            {guardando ? 'Guardando…' : `Agregar ${formulario.rol}`}
          </button>
        </form>
        {mensaje && <p role="status" className="rounded-lg border border-azul/20 bg-azul/10 p-3 text-sm text-bone/80">{mensaje}</p>}
      </section>

      {cargando && <p className="text-sm text-bone/60">Cargando reportes…</p>}
      {reportes && (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ['Estudiantes', reportes.estudiantes.length],
              ['Docentes', reportes.docentes.length],
              ['Pendientes de revisor DER', (reportes.proyectos_pendientes_revisor || []).length],
              ['Proyectos sin opciones de revisor', (reportes.proyectos_sin_opciones_revisor || []).length],
              ['Proyectos con tutor y revisor', reportes.proyectos_asignados.length]
            ].map(([titulo, total]) => (
              <article key={titulo} className="panel">
                <p className="text-xs uppercase tracking-wide text-bone/60">{titulo}</p>
                <p className="mt-1 text-3xl font-black text-azul">{total}</p>
              </article>
            ))}
          </section>

          <section className="panel space-y-3">
            <h2 className="text-xl font-extrabold">Elegir revisor definitivo</h2>
            <p className="text-sm text-bone/60">
              Revisa las dos opciones y confirma una. La otra quedará descartada.
            </p>
            {(reportes.proyectos_pendientes_revisor || []).length ? (
              reportes.proyectos_pendientes_revisor.map((proyecto) => (
                <article key={proyecto.proyecto_id} className="rounded-xl border border-bone/10 bg-black/20 p-4">
                  <div className="mb-3">
                    <h3 className="font-bold">{proyecto.tema}</h3>
                    <p className="text-xs text-bone/60">
                      Estudiante: {proyecto.estudiante} · Tutor: {proyecto.tutor}
                    </p>
                  </div>
                  <div className="grid gap-2 md:grid-cols-2">
                    {proyecto.opciones_revisor.map((opcion) => (
                      <div key={opcion.revisor_id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-bone/10 p-3">
                        <div>
                          <p className="font-semibold">{opcion.revisor}</p>
                          <p className="text-xs text-bone/60">{opcion.revisor_email}</p>
                          <p className={`mt-1 text-[11px] ${opcion.cupos_revisoria_disponibles > 0 ? 'text-emerald-300' : 'text-rose-300'}`}>
                            Revisiones asignadas: {opcion.revisores_asignados}/4
                          </p>
                          <p className="mt-1 text-[11px] text-azul">
                            {opcion.origen === 'algoritmo' ? 'Recomendación del algoritmo' : 'Posible revisor elegido por el estudiante'}
                            {opcion.afinidad_score != null && ` · Afinidad: ${opcion.afinidad_score}%`}
                          </p>
                        </div>
                        <button
                          type="button"
                          disabled={
                            confirmandoProyecto === proyecto.proyecto_id ||
                            opcion.cupos_revisoria_disponibles <= 0
                          }
                          onClick={() => confirmarRevisor(proyecto.proyecto_id, opcion.revisor_id)}
                          className="btn btn-primary !py-2 !px-3 text-xs disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {confirmandoProyecto === proyecto.proyecto_id
                            ? 'Confirmando…'
                            : opcion.cupos_revisoria_disponibles <= 0
                              ? 'Límite alcanzado'
                              : 'Confirmar revisor'}
                        </button>
                      </div>
                    ))}
                  </div>
                </article>
              ))
            ) : (
              <p className="text-sm text-bone/50">No hay proyectos pendientes de confirmar revisor.</p>
            )}
          </section>

          <section className="panel space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-xl font-extrabold">Lista completa de estudiantes</h2>
              <ExportarReporte
                nombreArchivo="estudiantes-tutormatch"
                titulo="Lista completa de estudiantes"
                encabezados={['Nombre', 'Correo', 'Semestre']}
                filas={filasEstudiantes}
              />
            </div>
            <Tabla columnas={columnasUsuarios} filas={reportes.estudiantes} vacio="No hay estudiantes registrados." />
          </section>

          <section className="panel space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-xl font-extrabold">Docentes y pupilos asignados</h2>
              <ExportarReporte
                nombreArchivo="docentes-y-pupilos"
                titulo="Docentes, pupilos y temas"
                encabezados={['Docente', 'Correo', 'Pupilos / cupo', 'Estado de cupo de tutor', 'Revisores / límite', 'Estado de revisión', 'Pupilo', 'Tema de proyecto']}
                filas={filasDocentes}
              />
            </div>
            <Tabla
              columnas={[
                { titulo: 'Docente', valor: (d) => d.nombre },
                { titulo: 'Correo', valor: (d) => d.email },
                { titulo: 'Especialidades', valor: (d) => d.especialidades || 'Sin especificar' },
                { titulo: 'Pupilos / cupo', valor: (d) => `${d.pupilos_asignados} / ${d.cupo_maximo}` },
                { titulo: 'Revisores / límite', valor: (d) => `${d.revisores_asignados || 0} / 4` },
                {
                  titulo: 'Pupilos y temas',
                  valor: (d) => d.pupilos?.length
                    ? <ul className="min-w-52 space-y-1">{d.pupilos.map((pupilo, indice) => (
                        <li key={`${d.id}-${indice}`}><b>{pupilo.estudiante}</b>: {pupilo.tema}</li>
                      ))}</ul>
                    : 'Sin pupilos asignados'
                },
                {
                  titulo: 'Disponibilidad',
                  valor: (d) => d.pupilos_asignados >= d.cupo_maximo
                    ? <span className="font-bold text-rose-300">Cupo completo</span>
                    : <span className="text-emerald-300">Disponible</span>
                },
                acciones
              ]}
              filas={reportes.docentes}
              vacio="No hay docentes registrados."
            />
          </section>

          <section className="panel space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-xl font-extrabold">Proyectos con tutor y revisor asignados</h2>
              <ExportarReporte
                nombreArchivo="proyectos-con-tutor-y-revisor"
                titulo="Proyectos con tutor y revisor asignados"
                encabezados={['Estudiante', 'Tema', 'Tutor', 'Revisor', 'Aceptado']}
                filas={filasProyectos}
              />
            </div>
            <Tabla
              columnas={[
                { titulo: 'Estudiante', valor: (p) => p.estudiante },
                { titulo: 'Tema', valor: (p) => p.tema },
                { titulo: 'Tutor', valor: (p) => p.tutor },
                { titulo: 'Revisor', valor: (p) => p.revisor },
                { titulo: 'Aceptado', valor: (p) => p.fecha_respuesta ? new Date(p.fecha_respuesta).toLocaleDateString() : '—' }
              ]}
              filas={reportes.proyectos_asignados.map((proyecto) => ({ ...proyecto, id: proyecto.proyecto_id }))}
              vacio="Aún no hay proyectos con tutor y revisor asignados."
            />
          </section>

          <section className="panel space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-xl font-extrabold">Proyectos pendientes de revisor DER</h2>
              <ExportarReporte
                nombreArchivo="proyectos-pendientes-revisor"
                titulo="Proyectos pendientes de confirmación de revisor"
                encabezados={['Estudiante', 'Tema', 'Tutor', 'Opciones de revisor']}
                filas={(reportes.proyectos_pendientes_revisor || []).map((proyecto) => [
                  proyecto.estudiante,
                  proyecto.tema,
                  proyecto.tutor,
                  proyecto.opciones_revisor.map((opcion) => (
                    `${opcion.revisor} (${opcion.origen}${opcion.afinidad_score == null ? '' : `, ${opcion.afinidad_score}%`})`
                  )).join(' | ')
                ])}
              />
            </div>
            <Tabla
              columnas={[
                { titulo: 'Estudiante', valor: (p) => p.estudiante },
                { titulo: 'Tema', valor: (p) => p.tema },
                { titulo: 'Tutor', valor: (p) => p.tutor },
                { titulo: 'Opciones', valor: (p) => p.opciones_revisor.map((opcion) => opcion.revisor).join(' / ') }
              ]}
              filas={(reportes.proyectos_pendientes_revisor || []).map((proyecto) => ({ ...proyecto, id: proyecto.proyecto_id }))}
              vacio="No hay revisores pendientes de selección."
            />
          </section>

          <section className="panel space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-xl font-extrabold">Proyectos sin opciones de revisor</h2>
                <p className="text-xs text-bone/60">
                  Requieren las opciones reales de revisión antes de que el DER pueda confirmar una.
                </p>
              </div>
              <ExportarReporte
                nombreArchivo="proyectos-sin-opciones-revisor"
                titulo="Proyectos aceptados sin opciones de revisor"
                encabezados={['Estudiante', 'Correo', 'Tema', 'Tutor']}
                filas={(reportes.proyectos_sin_opciones_revisor || []).map((proyecto) => [
                  proyecto.estudiante,
                  proyecto.estudiante_email,
                  proyecto.tema,
                  proyecto.tutor
                ])}
              />
            </div>
            <Tabla
              columnas={[
                { titulo: 'Estudiante', valor: (p) => p.estudiante },
                { titulo: 'Correo', valor: (p) => p.estudiante_email },
                { titulo: 'Tema', valor: (p) => p.tema },
                { titulo: 'Tutor', valor: (p) => p.tutor },
                {
                  titulo: 'Registrar opciones',
                  valor: (p) => (
                    <div className="flex min-w-64 flex-col gap-2">
                      <select
                        className="input"
                        aria-label={`Docente elegido como posible revisor por ${p.estudiante}`}
                        value={posibleRevisorSeleccionado[p.proyecto_id] || ''}
                        onChange={(evento) => setPosibleRevisorSeleccionado((actual) => ({
                          ...actual,
                          [p.proyecto_id]: evento.target.value
                        }))}
                      >
                        <option value="">Selecciona la opción indicada por el estudiante</option>
                        {(reportes.docentes || [])
                          .filter((docente) => (
                            docente.rol === 'docente'
                            && docente.id !== p.tutor_id
                            && docente.activo_como_revisor
                          ))
                          .map((docente) => (
                            <option key={docente.id} value={docente.id}>
                              {docente.nombre}
                            </option>
                          ))}
                      </select>
                      <button
                        type="button"
                        disabled={
                          registrandoOpcionesProyecto === p.proyecto_id
                          || !posibleRevisorSeleccionado[p.proyecto_id]
                        }
                        onClick={() => registrarOpcionesRevisor(p.proyecto_id)}
                        className="btn btn-primary !py-2 !px-3 text-xs"
                      >
                        {registrandoOpcionesProyecto === p.proyecto_id
                          ? 'Generando opciones…'
                          : 'Guardar y generar opción del algoritmo'}
                      </button>
                    </div>
                  )
                }
              ]}
              filas={(reportes.proyectos_sin_opciones_revisor || []).map((proyecto) => ({ ...proyecto, id: proyecto.proyecto_id }))}
              vacio="Todos los proyectos aceptados tienen opciones de revisor o una asignación final."
            />
          </section>
        </>
      )}
    </div>
  )
}
