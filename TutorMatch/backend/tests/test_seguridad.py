import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from servicios.seguridad import crear_token_acceso, requerir_der


class SeguridadTests(unittest.TestCase):
    def test_der_token_is_accepted_and_other_roles_are_rejected(self):
        with patch.dict(os.environ, {"JWT_SECRET_KEY": "test-key"}):
            token_der = crear_token_acceso({"id": 1, "rol": "der"})
            credenciales = HTTPAuthorizationCredentials(
                scheme="Bearer",
                credentials=token_der,
            )
            self.assertEqual(requerir_der(credenciales)["rol"], "der")

            token_estudiante = crear_token_acceso({"id": 2, "rol": "estudiante"})
            credenciales_estudiante = HTTPAuthorizationCredentials(
                scheme="Bearer",
                credentials=token_estudiante,
            )
            with self.assertRaises(HTTPException) as error:
                requerir_der(credenciales_estudiante)
            self.assertEqual(error.exception.status_code, 403)

    def test_der_routes_require_a_token(self):
        with patch.dict(os.environ, {"JWT_SECRET_KEY": "test-key"}):
            with self.assertRaises(HTTPException) as error:
                requerir_der(None)
            self.assertEqual(error.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
