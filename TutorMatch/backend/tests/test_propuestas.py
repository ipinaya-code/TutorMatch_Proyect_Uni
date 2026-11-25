import unittest
from unittest.mock import Mock, patch

from servicios.proyectos import (
    asignar_revisor_der,
    crear_propuesta_proyecto,
    listar_proyectos_de_estudiante,
    obtener_revisores_de_proyecto,
    registrar_opciones_revisor_der,
    responder_propuesta_docente,
)


class CrearPropuestaTests(unittest.TestCase):
    @patch("servicios.proyectos.obtener_conexion")
    def test_requires_exactly_two_different_teachers(self, obtener_conexion):
        for docente_ids in ([5], [5, 6, 7], [5, 5]):
            with self.subTest(docente_ids=docente_ids):
                with self.assertRaises(ValueError):
                    crear_propuesta_proyecto(
                        estudiante_id=10,
                        titulo_tentativo="Proyecto de prueba",
                        docente_tutor_ids=docente_ids,
                    )
        obtener_conexion.assert_not_called()

    @patch("servicios.proyectos.recomendar_tutores_por_tema")
    @patch("servicios.proyectos.obtener_conexion")
    def test_both_teachers_must_be_enabled_as_possible_reviewers(
        self, obtener_conexion, recomendar_tutores
    ):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        recomendar_tutores.return_value = {"recomendaciones": []}
        cursor.fetchone.side_effect = [
            {"id": 20},
            None,
            {
                "id": 11,
                "activo_como_tutor": True,
                "activo_como_revisor": True,
                "cupo_maximo": 3,
                "revisores_asignados": 0,
                "pupilos": 0,
            },
            {
                "id": 12,
                "activo_como_tutor": True,
                "activo_como_revisor": False,
                "cupo_maximo": 3,
                "revisores_asignados": 0,
                "pupilos": 0,
            },
        ]
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "posibles revisores"):
            crear_propuesta_proyecto(20, "Tema de prueba", [11, 12])

        conexion.rollback.assert_called_once()

    @patch("servicios.proyectos.recomendar_tutores_por_tema")
    @patch("servicios.proyectos.obtener_conexion")
    def test_student_cannot_submit_another_project_while_one_is_accepted(
        self, obtener_conexion, recomendar_tutores
    ):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        recomendar_tutores.return_value = {"recomendaciones": []}
        cursor.fetchone.side_effect = [
            {"id": 20},
            {"id": 9},
        ]
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "Ya tienes un tutor asignado"):
            crear_propuesta_proyecto(20, "Segundo tema", [11, 12])

        conexion.rollback.assert_called_once()

    @patch("servicios.proyectos.recomendar_revisores_por_tema")
    @patch("servicios.proyectos.obtener_conexion")
    def test_acceptance_creates_two_pending_reviewer_options(
        self, obtener_conexion, recomendar_revisores
    ):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        recomendar_revisores.return_value = {
            "revisores_recomendados": [
                {"docente_id": 13, "afinidad_porcentaje": 79}
            ]
        }
        cursor.fetchall.return_value = [
            {
                "id": 5,
                "docente_tutor_id": 11,
                "afinidad_score": 91,
                "estado": "enviado_a_tutor",
            },
            {
                "id": 6,
                "docente_tutor_id": 12,
                "afinidad_score": 83,
                "estado": "rechazado",
            },
        ]
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema",
                "docente_nombre": "Ing. Tutor",
                "grupo_propuesta_id": "grupo-1",
                "estado": "enviado_a_tutor",
            },
            {"id": 6, "docente_tutor_id": 12},
            {"id": 20},
            None,
            {"cupo_maximo": 3, "activo_como_tutor": True},
            {"pupilos": 0},
        ]
        obtener_conexion.return_value = conexion

        resultado = responder_propuesta_docente(5, 11, "aceptar")

        self.assertEqual(resultado["opciones_revisor"], [
            {"revisor_id": 12, "afinidad_score": 83, "origen": "seleccion_estudiante"},
            {"revisor_id": 13, "afinidad_score": 79, "origen": "algoritmo"},
        ])
        inserts = [
            llamada for llamada in cursor.execute.call_args_list
            if "INSERT INTO proyecto_revisores" in llamada.args[0]
        ]
        self.assertEqual(len(inserts), 2)
        self.assertTrue(all("'propuesto'" in llamada.args[0] for llamada in inserts))
        self.assertTrue(any("'posible_revisor'" in llamada.args[0] for llamada in cursor.execute.call_args_list))
        notificacion_estudiante = next(
            llamada for llamada in cursor.execute.call_args_list
            if (
                "INSERT INTO notificaciones" in llamada.args[0]
                and len(llamada.args) > 1
                and len(llamada.args[1]) == 4
                and llamada.args[1][2] == "Respuesta de Tutoría: ACEPTADO"
            )
        )
        self.assertIn("Ing. Tutor aceptó tu propuesta", notificacion_estudiante.args[1][3])
        self.assertNotIn("segundo docente", notificacion_estudiante.args[1][3])
        conexion.commit.assert_called_once()

    @patch("servicios.proyectos.recomendar_revisores_por_tema")
    @patch("servicios.proyectos.obtener_conexion")
    def test_student_cannot_accept_a_second_active_project(
        self, obtener_conexion, recomendar_revisores
    ):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        recomendar_revisores.return_value = {"revisores_recomendados": []}
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema nuevo",
                "grupo_propuesta_id": "grupo-2",
                "estado": "enviado_a_tutor",
            },
            {"id": 6, "docente_tutor_id": 12},
            {"id": 20},
            {"id": 3},
        ]
        cursor.fetchall.return_value = [
            {
                "id": 5,
                "docente_tutor_id": 11,
                "afinidad_score": 91,
                "estado": "enviado_a_tutor",
            },
            {
                "id": 6,
                "docente_tutor_id": 12,
                "afinidad_score": 83,
                "estado": "rechazado",
            },
        ]
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "ya tiene un tutor asignado"):
            responder_propuesta_docente(5, 11, "aceptar")

        conexion.commit.assert_not_called()
        conexion.rollback.assert_called_once()

    @patch("servicios.proyectos.obtener_conexion")
    def test_der_can_assign_only_a_pending_option(self, obtener_conexion):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema",
                "grupo_propuesta_id": "grupo-1",
            },
            {"id": 23, "revisor_nombre": "Ing. Revisor"},
            {"id": 13},
            {"revisores_asignados": 3},
        ]
        obtener_conexion.return_value = conexion

        resultado = asignar_revisor_der(5, 13)

        self.assertEqual(resultado, {
            "proyecto_id": 5,
            "revisor_id": 13,
            "estado": "asignado",
        })
        self.assertTrue(any(
            "estado = CASE WHEN revisor_id = %s THEN 'asignado' ELSE 'descartado' END" in llamada.args[0]
            for llamada in cursor.execute.call_args_list
        ))
        notificacion_estudiante = next(
            llamada for llamada in cursor.execute.call_args_list
            if (
                "INSERT INTO notificaciones" in llamada.args[0]
                and len(llamada.args) > 1
                and len(llamada.args[1]) == 3
                and llamada.args[1][2].startswith("El DER eligió a ")
            )
        )
        self.assertIn("Ing. Revisor", notificacion_estudiante.args[1][2])
        conexion.commit.assert_called_once()

    @patch("servicios.proyectos.obtener_conexion")
    def test_der_cannot_assign_a_fifth_reviewer_student(self, obtener_conexion):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema",
                "grupo_propuesta_id": "grupo-1",
            },
            {"id": 23, "revisor_nombre": "Ing. Revisor"},
            {"id": 13},
            {"revisores_asignados": 4},
        ]
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "límite de 4"):
            asignar_revisor_der(5, 13)

        conexion.commit.assert_not_called()
        conexion.rollback.assert_called_once()

    @patch("servicios.proyectos.obtener_conexion")
    def test_der_cannot_assign_a_teacher_outside_the_pending_options(self, obtener_conexion):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema",
                "grupo_propuesta_id": "grupo-1",
            },
            None,
        ]
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "opción válida"):
            asignar_revisor_der(5, 99)

        conexion.commit.assert_not_called()
        conexion.rollback.assert_called_once()


class OpcionesRevisorDerTests(unittest.TestCase):
    @patch("servicios.proyectos.recomendar_revisores_por_tema")
    @patch("servicios.proyectos.obtener_conexion")
    def test_der_registers_student_choice_and_distinct_algorithm_option(
        self, obtener_conexion, recomendar_revisores
    ):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema",
                "docente_tutor_id": 11,
            },
            None,
            {"id": 12, "revisores_asignados": 0},
        ]
        recomendar_revisores.return_value = {
            "revisores_recomendados": [
                {"docente_id": 12, "afinidad_porcentaje": 87},
                {"docente_id": 13, "afinidad_porcentaje": 79},
            ]
        }
        obtener_conexion.return_value = conexion

        resultado = registrar_opciones_revisor_der(5, 12)

        self.assertEqual(resultado["opciones_revisor"], [
            {"revisor_id": 12, "afinidad_score": None, "origen": "seleccion_estudiante"},
            {"revisor_id": 13, "afinidad_score": 79, "origen": "algoritmo"},
        ])
        inserts = [
            llamada for llamada in cursor.execute.call_args_list
            if "INSERT INTO proyecto_revisores" in llamada.args[0]
        ]
        self.assertEqual(len(inserts), 2)
        conexion.commit.assert_called_once()

    @patch("servicios.proyectos.recomendar_revisores_por_tema")
    @patch("servicios.proyectos.obtener_conexion")
    def test_der_cannot_register_options_without_distinct_algorithm_candidate(
        self, obtener_conexion, recomendar_revisores
    ):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema",
                "docente_tutor_id": 11,
            },
            None,
            {"id": 12, "revisores_asignados": 0},
        ]
        recomendar_revisores.return_value = {
            "revisores_recomendados": [
                {"docente_id": 12, "afinidad_porcentaje": 87},
            ]
        }
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "no encontró otra opción"):
            registrar_opciones_revisor_der(5, 12)

        self.assertFalse(any(
            "INSERT INTO proyecto_revisores" in llamada.args[0]
            for llamada in cursor.execute.call_args_list
        ))
        conexion.commit.assert_not_called()
        conexion.rollback.assert_called_once()

    @patch("servicios.proyectos.obtener_conexion")
    def test_der_cannot_register_the_tutor_as_possible_reviewer(self, obtener_conexion):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.return_value = {
            "id": 5,
            "estudiante_id": 20,
            "titulo_tentativo": "Tema",
            "docente_tutor_id": 11,
        }
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "no puede ser el tutor"):
            registrar_opciones_revisor_der(5, 11)

        conexion.commit.assert_not_called()
        conexion.rollback.assert_called_once()

    @patch("servicios.proyectos.obtener_conexion")
    def test_der_cannot_register_a_full_reviewer_as_an_option(self, obtener_conexion):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.side_effect = [
            {
                "id": 5,
                "estudiante_id": 20,
                "titulo_tentativo": "Tema",
                "docente_tutor_id": 11,
            },
            None,
            {"id": 12, "revisores_asignados": 4},
        ]
        obtener_conexion.return_value = conexion

        with self.assertRaisesRegex(ValueError, "límite de 4"):
            registrar_opciones_revisor_der(5, 12)

        conexion.commit.assert_not_called()
        conexion.rollback.assert_called_once()


class VisibilidadRevisorTests(unittest.TestCase):
    @patch("servicios.proyectos.obtener_conexion")
    def test_student_project_list_hides_the_second_teacher_after_acceptance(self, obtener_conexion):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchall.return_value = []
        obtener_conexion.return_value = conexion

        listar_proyectos_de_estudiante(20)

        consulta = cursor.execute.call_args.args[0]
        self.assertIn("p.estado NOT IN ('posible_revisor', 'revisor_asignado')", consulta)
        self.assertIn("aceptado.grupo_propuesta_id = p.grupo_propuesta_id", consulta)
        self.assertIn("p.estado = 'reemplazado'", consulta)

    @patch("servicios.proyectos.obtener_conexion")
    def test_student_and_tutor_only_receive_the_final_reviewer(self, obtener_conexion):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchall.return_value = []
        obtener_conexion.return_value = conexion

        obtener_revisores_de_proyecto(5)

        consulta = cursor.execute.call_args.args[0]
        self.assertIn("r.estado = 'asignado'", consulta)
        self.assertNotIn("r.estado IN ('propuesto', 'asignado')", consulta)


if __name__ == "__main__":
    unittest.main()
