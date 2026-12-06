import os
import tempfile
import unittest

import app as app_module


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        app_module.DATABASE = os.path.join(self.temp_dir.name, "test.db")
        app_module.app.config.update(TESTING=True)
        self.client = app_module.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def login(self, username="operador", password="operador123"):
        return self.client.post(
            "/login",
            data={"username": username, "password": password},
            follow_redirects=True,
        )

    def test_login_and_dashboard(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Painel principal", response.data)

    def test_create_question(self):
        self.login()
        response = self.client.post(
            "/questoes/nova",
            data={
                "texto": "Quanto vale 2 + 2?",
                "tipo": "multipla-escolha",
                "opcoes": ["3", "4"],
                "resposta_correta": "4",
                "dificuldade": "facil",
                "disciplina": "Matematica",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Quanto vale 2 + 2?", response.data)

    def test_objective_answer_is_graded(self):
        self.login()
        response = self.client.post(
            "/exames/1/realizar",
            data={"aluno_id": "1", "resposta_1": "Python", "resposta_2": "Verdadeiro", "resposta_3": "Armazena dados"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Resultado da prova", response.data)
        self.assertIn(b"7.0", response.data)


if __name__ == "__main__":
    unittest.main()
