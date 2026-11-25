import unittest
from unittest.mock import patch

from servicios.recomendador_neuronal import (
    recomendar_revisores_por_tema,
    recomendar_tutores_por_tema,
)


class RecomendadorTests(unittest.TestCase):
    @patch("servicios.recomendador_neuronal.solicitar_recomendaciones_modelo")
    @patch("servicios.recomendador_neuronal.cargar_especialidades_actuales")
    @patch("servicios.recomendador_neuronal.listar_docentes_con_perfil")
    def test_includes_available_der_added_teachers_and_skips_full_teachers(
        self,
        listar_docentes,
        cargar_especialidades,
        solicitar_modelo,
    ):
        listar_docentes.return_value = [
            {
                "id": 16,
                "nombre": "Ing. Docente Nuevo",
                "email": "nuevo@adm.emi.edu.bo",
                "rol": "docente",
                "cursos_dictados": "Seguridad",
                "especialidades": "Ciberseguridad, Redes",
                "activo_como_tutor": True,
                "activo_como_revisor": True,
                "cupos_disponibles": 2,
                "revisores_asignados": 0,
                "cupos_revisoria_disponibles": 4,
            },
            {
                "id": 17,
                "nombre": "Ing. Sin Cupo",
                "email": "sincupo@adm.emi.edu.bo",
                "rol": "docente",
                "cursos_dictados": "Bases de datos",
                "especialidades": "Bases de datos",
                "activo_como_tutor": True,
                "activo_como_revisor": True,
                "cupos_disponibles": 0,
                "revisores_asignados": 0,
                "cupos_revisoria_disponibles": 4,
            },
            {
                "id": 18,
                "nombre": "Ing. Revisor sin cupos",
                "email": "revisor-lleno@adm.emi.edu.bo",
                "rol": "docente",
                "cursos_dictados": "Seguridad",
                "especialidades": "Ciberseguridad",
                "activo_como_tutor": True,
                "activo_como_revisor": True,
                "cupos_disponibles": 2,
                "revisores_asignados": 4,
                "cupos_revisoria_disponibles": 0,
            },
        ]
        cargar_especialidades.side_effect = lambda mapa: mapa
        solicitar_modelo.return_value = {"recomendaciones": []}

        resultado = recomendar_tutores_por_tema("Sistema de Ciberseguridad")

        docentes = resultado["recomendaciones"]
        self.assertIn("nuevo@adm.emi.edu.bo", [docente["email"] for docente in docentes])
        self.assertNotIn("sincupo@adm.emi.edu.bo", [docente["email"] for docente in docentes])
        self.assertNotIn("revisor-lleno@adm.emi.edu.bo", [docente["email"] for docente in docentes])
        nuevo = next(docente for docente in docentes if docente["email"] == "nuevo@adm.emi.edu.bo")
        self.assertEqual(nuevo["docente_id"], 16)
        self.assertEqual(nuevo["cupos_disponibles"], 2)

    @patch("servicios.recomendador_neuronal.recomendar_tutores_por_tema")
    @patch("servicios.recomendador_neuronal.listar_docentes_con_perfil")
    def test_reviewer_recommendation_can_include_a_teacher_without_tutor_capacity(
        self, listar_docentes, recomendar_tutores
    ):
        recomendar_tutores.return_value = {
            "palabras_clave": ["seguridad"],
            "recomendaciones": [],
        }
        listar_docentes.return_value = [
            {
                "id": 31,
                "nombre": "Docente sin cupos",
                "email": "sin-cupos@adm.emi.edu.bo",
                "rol": "docente",
                "activo_como_revisor": True,
                "especialidades": "Ciberseguridad, Redes",
                "cursos_dictados": "Seguridad",
                "cupos_disponibles": 0,
                "revisores_asignados": 1,
                "cupos_revisoria_disponibles": 3,
            },
            {
                "id": 32,
                "nombre": "Tutor actual",
                "email": "tutor@adm.emi.edu.bo",
                "rol": "docente",
                "activo_como_revisor": True,
                "especialidades": "Ciberseguridad",
                "cursos_dictados": "Seguridad",
                "cupos_disponibles": 1,
                "revisores_asignados": 0,
                "cupos_revisoria_disponibles": 4,
            },
            {
                "id": 33,
                "nombre": "Revisor al límite",
                "email": "revisor-lleno@adm.emi.edu.bo",
                "rol": "docente",
                "activo_como_revisor": True,
                "especialidades": "Ciberseguridad",
                "cursos_dictados": "Seguridad",
                "cupos_disponibles": 1,
                "revisores_asignados": 4,
                "cupos_revisoria_disponibles": 0,
            },
        ]

        resultado = recomendar_revisores_por_tema("Sistema de seguridad", 32, cantidad=1)

        self.assertEqual(
            [docente["docente_id"] for docente in resultado["revisores_recomendados"]],
            [31],
        )


if __name__ == "__main__":
    unittest.main()
