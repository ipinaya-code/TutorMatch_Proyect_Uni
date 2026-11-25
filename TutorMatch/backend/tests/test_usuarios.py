import unittest
from unittest.mock import Mock, patch

from servicios.usuarios import (
    _hash_password,
    crear_usuario_administrado,
    verificar_credenciales_saga,
)


class UsuarioDerTests(unittest.TestCase):
    @patch("servicios.usuarios.buscar_usuario_por_email")
    def test_der_created_password_is_verified_without_exposing_hash(self, buscar_usuario):
        buscar_usuario.return_value = {
            "id": 42,
            "nombre": "Estudiante Demo",
            "email": "estudiante@est.emi.edu.bo",
            "codigo_saga": "",
            "password_hash": _hash_password("password-segura"),
            "rol": "estudiante",
        }

        usuario = verificar_credenciales_saga(
            "estudiante@est.emi.edu.bo",
            "password-segura",
        )

        self.assertEqual(usuario["id"], 42)
        self.assertNotIn("password_hash", usuario)

    @patch("servicios.usuarios.buscar_usuario_por_email")
    def test_existing_saga_login_remains_supported(self, buscar_usuario):
        buscar_usuario.return_value = {
            "id": 43,
            "nombre": "Estudiante EMI",
            "email": "saga@est.emi.edu.bo",
            "codigo_saga": "C12345-6",
            "password_hash": "C12345-6",
            "rol": "estudiante",
        }

        usuario = verificar_credenciales_saga("saga@est.emi.edu.bo", "C12345-6")

        self.assertEqual(usuario["id"], 43)
        self.assertNotIn("password_hash", usuario)

    @patch("servicios.usuarios.obtener_conexion")
    def test_admin_created_account_stores_hashed_password_and_fixed_semester(
        self, obtener_conexion
    ):
        cursor = Mock()
        conexion = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.return_value = {
            "id": 42,
            "nombre": "Estudiante Demo",
            "email": "estudiante@est.emi.edu.bo",
            "rol": "estudiante",
            "carrera": "Ingeniería de Sistemas",
            "semestre": 8,
        }
        obtener_conexion.return_value = conexion

        usuario = crear_usuario_administrado(
            nombre="Estudiante Demo",
            email="Estudiante@Est.EMI.edu.bo",
            password="password-segura",
            rol="estudiante",
            semestre=8,
        )

        parametros = cursor.execute.call_args.args[1]
        self.assertEqual(parametros[2], "")
        self.assertTrue(parametros[3].startswith("pbkdf2_sha256$"))
        self.assertEqual(parametros[5], 8)
        self.assertEqual(usuario["semestre"], 8)
        conexion.commit.assert_called_once()

    @patch("servicios.usuarios.obtener_conexion")
    def test_admin_rejects_non_eighth_semester(self, obtener_conexion):
        with self.assertRaisesRegex(ValueError, "8vo semestre"):
            crear_usuario_administrado(
                nombre="Estudiante Demo",
                email="estudiante@est.emi.edu.bo",
                password="password-segura",
                rol="estudiante",
                semestre=9,
            )
        obtener_conexion.assert_not_called()


if __name__ == "__main__":
    unittest.main()
