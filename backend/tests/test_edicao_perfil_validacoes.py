import json
import os
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/gouce_test",
)

from fastapi import FastAPI
from jose import JWTError

from src.modulos.usuarios.interface.http.usuario_routes import (
    get_arquivo_repository,
    get_hasher,
    get_repository,
    router,
)
from src.shared.auth import dependencies as auth_dependencies
from src.shared.auth.dependencies import get_current_user
from src.shared.enums.cargo_enum import CargoEnum
from src.shared.security.lgpd_encryption import hash_email
from src.shared.validators.telefone_validator import TelefoneValidator


class FakeEditRepository:
    def __init__(self):
        self.usuario = SimpleNamespace(
            id=1,
            nome_completo="Maria da Silva",
            email="atual@example.com",
            email_hash=hash_email("atual@example.com"),
            telefone="85999990000",
            data_criacao=datetime(2026, 9, 30, 12, 0, tzinfo=timezone.utc),
            senha="hash-da-senha",
        )
        self.aluno = SimpleNamespace(
            aluno_id=1,
            status_cadastro="ativado",
            faculdade_id=1,
            faculdade_rel=SimpleNamespace(nome_faculdade="faculdade-1", campus_faculdade="Campus Central"),
            bairro_id=1,
            bairro_rel=SimpleNamespace(nome="Centro"),
            curso="Direito",
            semestre_atual=3,
            periodo_ingresso="2024.1",
            turno_curso="Noturno",
            data_nascimento=2000,
            identificacao_genero="Prefiro não dizer",
            transgenero="Prefiro não dizer",
            raca="Prefiro não dizer",
            identificacao_sexual="Prefiro não dizer",
            tem_filhos=False,
            id_foto_aluno=None,
            validade_acesso=None,
            motivo_reprovacao=None,
            id_comprovante_matricula="matricula-1",
            id_comprovante_residencia="residencia-1",
        )
        self.email_ocupado = "ocupado@example.com"
        self.update_calls = []
        self.email_update_calls = []
        self.profile_calls = []
        self.commit_count = 0
        self.internal_error = None
        self.profile_not_found = False

    def _raise_internal_error(self):
        if self.internal_error:
            raise self.internal_error

    def buscar_com_detalhes_por_id(self, user_id):
        self._raise_internal_error()
        self.profile_calls.append(user_id)
        if self.profile_not_found:
            return None, None
        if user_id != self.usuario.id:
            return None, None
        return self.usuario, self.aluno

    def atualizar_dados_parciais(self, user_id, telefone=None, bairro_id=None):
        self._raise_internal_error()
        self.update_calls.append(
            {"user_id": user_id, "telefone": telefone, "bairro_id": bairro_id}
        )
        if telefone is not None:
            self.usuario.telefone = telefone
        if bairro_id is not None:
            self.aluno.bairro_id = bairro_id
        self.commit_count += 1
        return self.usuario, self.aluno

    def buscar_bairro_ativo(self, bairro_id):
        self._raise_internal_error()
        return SimpleNamespace(bairro_id=bairro_id) if bairro_id in {1, 2} else None

    def buscar_por_email(self, email):
        self._raise_internal_error()
        if email == self.email_ocupado:
            return SimpleNamespace(id=2)
        return None

    def atualizar_email(self, user_id, novo_email):
        self._raise_internal_error()
        self.email_update_calls.append({"user_id": user_id, "email": novo_email})
        self.usuario.email = novo_email
        self.usuario.email_hash = hash_email(novo_email)
        self.commit_count += 1
        return self.usuario


class FakeHasher:
    def verify(self, senha, senha_hash):
        return senha == "Senha123" and senha_hash == "hash-da-senha"


class InvalidTokenService:
    def decode(self, token):
        raise JWTError("token inválido")


class EdicaoPerfilValidacoesTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.repository = FakeEditRepository()
        self.app.dependency_overrides[get_repository] = lambda: self.repository
        arquivo_repository = SimpleNamespace(buscar_por_id=lambda arquivo_id: None)
        self.app.dependency_overrides[get_arquivo_repository] = (
            lambda: arquivo_repository
        )
        self.app.dependency_overrides[get_hasher] = FakeHasher
        self.app.dependency_overrides[get_current_user] = lambda: {
            "sub": "1",
            "type": "access",
            "role": CargoEnum.ALUNO.value,
            "current_role": CargoEnum.ALUNO.value,
            "current_user_id": 1,
        }

    def tearDown(self):
        self.app.dependency_overrides.clear()

    async def asgi_request(self, path, payload=None, method="PATCH", headers=None):
        raw_body = json.dumps(payload or {}).encode("utf-8")
        messages = []
        received = False

        request_headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(raw_body)).encode("ascii")),
        ]
        for name, value in (headers or {}).items():
            request_headers.append((name.lower().encode("ascii"), value.encode("ascii")))

        async def receive():
            nonlocal received
            if not received:
                received = True
                return {"type": "http.request", "body": raw_body, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("utf-8"),
            "query_string": b"",
            "headers": request_headers,
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
            "root_path": "",
            "state": {},
        }

        await self.app(scope, receive, send)

        start = next(message for message in messages if message["type"] == "http.response.start")
        body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )
        return start["status"], json.loads(body)

    @staticmethod
    def assert_error_response(test_case, body, code):
        test_case.assertIs(body["success"], False)
        test_case.assertEqual(body["error"]["code"], code)
        test_case.assertIsInstance(body["error"]["message"], str)
        test_case.assertTrue(body["error"]["message"])

    async def test_get_me_retorna_o_proprio_perfil_sem_dados_sensiveis(self):
        status, body = await self.asgi_request("/usuarios/me", {}, method="GET")

        self.assertEqual(status, 200)
        self.assertEqual(body["id"], 1)
        self.assertEqual(body["email"], "atual@example.com")
        self.assertEqual(body["bairro"], "Centro")
        self.assertEqual(body["data_criacao"], "2026-09-30T12:00:00Z")
        self.assertEqual(self.repository.profile_calls, [1])
        for campo in ("senha", "senha_hash", "password", "email_hash", "token", "token_acesso"):
            self.assertNotIn(campo, body)

    async def test_get_me_sem_autenticacao_retorna_401_padronizado(self):
        self.app.dependency_overrides.pop(get_current_user, None)

        status, body = await self.asgi_request("/usuarios/me", {}, method="GET")

        self.assertEqual(status, 401)
        self.assert_error_response(self, body, "UNAUTHORIZED")

    async def test_get_me_token_invalido_retorna_401_padronizado(self):
        self.app.dependency_overrides.pop(get_current_user, None)
        self.app.dependency_overrides[auth_dependencies.get_jwt_service] = (
            lambda: InvalidTokenService()
        )

        status, body = await self.asgi_request(
            "/usuarios/me",
            {},
            method="GET",
            headers={"Authorization": "Bearer token-invalido"},
        )

        self.assertEqual(status, 401)
        self.assert_error_response(self, body, "UNAUTHORIZED")

    async def test_get_me_permite_aluno_com_vinculo_vencido_e_informa_acesso_expirado(self):
        # HU-028: o aluno vencido precisa ver o próprio perfil para renovar o vínculo.
        self.app.dependency_overrides[get_current_user] = lambda: {
            "sub": "1",
            "type": "access",
            "role": CargoEnum.ALUNO.value,
            "current_role": CargoEnum.ALUNO.value,
            "current_roles": [CargoEnum.ALUNO.value],
            "current_user_id": 1,
            "current_status": "ativado",
            "access_expired": True,
        }

        status, body = await self.asgi_request("/usuarios/me", {}, method="GET")

        self.assertEqual(status, 200)
        self.assertIs(body["acesso_expirado"], True)

    async def test_get_me_aluno_em_dia_retorna_acesso_expirado_falso(self):
        status, body = await self.asgi_request("/usuarios/me", {}, method="GET")

        self.assertEqual(status, 200)
        self.assertIs(body["acesso_expirado"], False)

    async def test_get_me_role_incorreta_retorna_403_padronizado(self):
        self.app.dependency_overrides[get_current_user] = lambda: {
            "sub": "1",
            "type": "access",
            "role": CargoEnum.ADMINISTRADOR.value,
            "current_role": CargoEnum.ADMINISTRADOR.value,
            "current_user_id": 1,
        }

        status, body = await self.asgi_request("/usuarios/me", {}, method="GET")

        self.assertEqual(status, 403)
        self.assert_error_response(self, body, "FORBIDDEN")

    async def test_get_me_usuario_nao_encontrado_retorna_404_padronizado(self):
        self.repository.profile_not_found = True

        status, body = await self.asgi_request("/usuarios/me", {}, method="GET")

        self.assertEqual(status, 404)
        self.assert_error_response(self, body, "RESOURCE_NOT_FOUND")

    async def test_get_me_erro_interno_retorna_500_sem_detalhes_tecnicos(self):
        detalhe_interno = "SQL secret_table constraint senha=segredo"
        self.repository.internal_error = RuntimeError(detalhe_interno)

        status, body = await self.asgi_request("/usuarios/me", {}, method="GET")

        self.assertEqual(status, 500)
        self.assert_error_response(self, body, "INTERNAL_ERROR")
        self.assertNotIn(detalhe_interno, json.dumps(body))

    def test_telefone_validator_aceita_formatos_mascarado_e_numerico(self):
        validator = TelefoneValidator()

        self.assertTrue(validator.validar_telefone("(85) 98888-1111"))
        self.assertTrue(validator.validar_telefone("85988881111"))

    def test_telefone_validator_rejeita_caracteres_e_regras_invalidas(self):
        validator = TelefoneValidator()

        for telefone in (
            "8598888111",
            "85a988881111",
            "(00) 98888-1111",
            "85688881111",
        ):
            with self.subTest(telefone=telefone):
                self.assertFalse(validator.validar_telefone(telefone))

    async def test_patch_telefone_mascarado_e_numerico_retorna_200(self):
        for telefone in ("(85) 98888-1111", "85988881111"):
            with self.subTest(telefone=telefone):
                status, body = await self.asgi_request("/usuarios/me", {"telefone": telefone})

                self.assertEqual(status, 200)
                self.assertEqual(body["telefone"], telefone)
                self.assertEqual(self.repository.update_calls[-1]["telefone"], telefone)

    async def test_telefone_invalido_nao_chega_a_persistencia(self):
        for telefone in (
            "8598888111",
            "85a988881111",
            "(00) 98888-1111",
            "85688881111",
        ):
            with self.subTest(telefone=telefone):
                status, body = await self.asgi_request("/usuarios/me", {"telefone": telefone})

                self.assertEqual(status, 400)
                self.assert_error_response(self, body, "VALIDATION_ERROR")
                self.assertEqual(body["error"]["details"][0]["field"], "telefone")
                self.assertEqual(self.repository.update_calls, [])
                self.assertEqual(self.repository.commit_count, 0)

    async def test_patch_somente_bairro_preserva_atualizacao_parcial(self):
        status, body = await self.asgi_request("/usuarios/me", {"bairro_id": 2})

        self.assertEqual(status, 200)
        self.assertEqual(body["bairro_id"], 2)
        self.assertEqual(body["telefone"], "85999990000")
        self.assertEqual(self.repository.update_calls[0]["user_id"], 1)
        self.assertEqual(self.repository.update_calls[0]["telefone"], None)
        self.assertEqual(self.repository.update_calls[0]["bairro_id"], 2)

    async def test_patch_bairro_como_texto_numerico_grava_o_id_inteiro(self):
        # Issue #556: "2" vira o inteiro 2, e a resposta devolve o id como número.
        status, body = await self.asgi_request("/usuarios/me", {"bairro_id": "2"})

        self.assertEqual(status, 200)
        self.assertEqual(body["bairro_id"], 2)
        self.assertEqual(self.repository.update_calls[0]["bairro_id"], 2)

    async def test_bairro_invalido_e_rejeitado_com_422_antes_da_persistencia(self):
        # Issue #556: texto não numérico, vazio e id inexistente não gravam nada.
        for valor in ("Croatá", "   ", "99999", 99999, 0, -3, True, 1.5, [2]):
            with self.subTest(bairro_id=valor):
                self.repository.update_calls.clear()
                status, body = await self.asgi_request("/usuarios/me", {"bairro_id": valor})

                self.assertEqual(status, 422)
                self.assert_error_response(self, body, "VALIDATION_ERROR")
                self.assertEqual(body["error"]["details"][0]["field"], "bairro_id")
                self.assertEqual(
                    body["error"]["details"][0]["message"],
                    "Bairro inválido. Selecione um bairro ativo da lista.",
                )
                self.assertEqual(self.repository.update_calls, [])
                self.assertEqual(self.repository.commit_count, 0)

    async def test_get_me_devolve_o_id_do_bairro(self):
        # Issue #556: o front precisa do id numérico para preencher o seletor.
        status, body = await self.asgi_request("/usuarios/me", method="GET")

        self.assertEqual(status, 200)
        self.assertEqual(body["bairro_id"], 1)

    async def test_get_me_aceita_genero_legado_gravado_como_masculino_ou_feminino(self):
        # Issue #555: dado antigo ou de seed não derruba o perfil com 400.
        for gravado, esperado in (("Masculino", "Homem"), ("Feminino", "Mulher"), ("Outro valor antigo", "Outro valor antigo")):
            with self.subTest(gravado=gravado):
                self.repository.aluno.identificacao_genero = gravado
                status, body = await self.asgi_request("/usuarios/me", method="GET")

                self.assertEqual(status, 200)
                self.assertEqual(body["identificacao_genero"], esperado)

    async def test_patch_vazio_mantem_contrato_parcial_atual(self):
        status, body = await self.asgi_request("/usuarios/me", {})

        self.assertEqual(status, 200)
        self.assertEqual(body["telefone"], "85999990000")
        self.assertEqual(body["bairro_id"], 1)

    async def test_campos_nao_editaveis_sao_rejeitados_sem_persistencia(self):
        for campo, valor in (
            ("status_cadastro", "ativado"),
            ("nome", "Outro Nome"),
            ("curso", "Outro Curso"),
            ("user_id", 2),
        ):
            with self.subTest(campo=campo):
                status, body = await self.asgi_request("/usuarios/me", {campo: valor})

                self.assertEqual(status, 422)
                self.assert_error_response(self, body, "REQUEST_VALIDATION_ERROR")
                self.assertEqual(body["error"]["details"][0]["field"], campo)
                self.assertEqual(self.repository.update_calls, [])

    async def test_email_valido_e_persistido(self):
        status, body = await self.asgi_request(
            "/usuarios/me/email",
            {"novo_email": "novo@example.com", "senha": "Senha123"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(body["email"], "novo@example.com")
        self.assertEqual(self.repository.email_update_calls[0]["email"], "novo@example.com")
        self.assertEqual(
            self.repository.usuario.email_hash,
            hash_email("novo@example.com"),
        )

    async def test_email_com_formato_invalido_retorna_envelope_padronizado(self):
        status, body = await self.asgi_request(
            "/usuarios/me/email",
            {"novo_email": "nao-e-email", "senha": "Senha123"},
        )

        self.assertEqual(status, 422)
        self.assert_error_response(self, body, "REQUEST_VALIDATION_ERROR")
        self.assertEqual(body["error"]["details"][0]["field"], "novo_email")
        self.assertEqual(self.repository.email_update_calls, [])

    async def test_email_duplicado_retorna_409_sem_persistir(self):
        status, body = await self.asgi_request(
            "/usuarios/me/email",
            {"novo_email": "ocupado@example.com", "senha": "Senha123"},
        )

        self.assertEqual(status, 409)
        self.assert_error_response(self, body, "EMAIL_ALREADY_REGISTERED")
        self.assertEqual(self.repository.email_update_calls, [])
        self.assertEqual(self.repository.commit_count, 0)

    async def test_email_igual_ao_atual_retorna_400_sem_persistir(self):
        status, body = await self.asgi_request(
            "/usuarios/me/email",
            {"novo_email": "atual@example.com", "senha": "Senha123"},
        )

        self.assertEqual(status, 400)
        self.assert_error_response(self, body, "VALIDATION_ERROR")
        self.assertEqual(body["error"]["details"][0]["field"], "novo_email")
        self.assertEqual(self.repository.email_update_calls, [])

    async def test_senha_incorreta_retorna_400_sem_persistir(self):
        status, body = await self.asgi_request(
            "/usuarios/me/email",
            {"novo_email": "novo@example.com", "senha": "senha-errada"},
        )

        self.assertEqual(status, 400)
        self.assert_error_response(self, body, "VALIDATION_ERROR")
        self.assertEqual(body["error"]["details"][0]["field"], "senha")
        self.assertEqual(self.repository.email_update_calls, [])

    async def test_email_com_campos_obrigatorios_ausentes_retorna_422(self):
        for payload in ({}, {"novo_email": "novo@example.com"}, {"senha": "Senha123"}):
            with self.subTest(payload=payload):
                status, body = await self.asgi_request("/usuarios/me/email", payload)

                self.assertEqual(status, 422)
                self.assert_error_response(self, body, "REQUEST_VALIDATION_ERROR")
                self.assertTrue(body["error"]["details"])
                self.assertEqual(self.repository.email_update_calls, [])

    async def test_email_com_campo_extra_e_rejeitado(self):
        status, body = await self.asgi_request(
            "/usuarios/me/email",
            {
                "novo_email": "novo@example.com",
                "senha": "Senha123",
                "nome": "Não editável",
            },
        )

        self.assertEqual(status, 422)
        self.assert_error_response(self, body, "REQUEST_VALIDATION_ERROR")
        self.assertEqual(body["error"]["details"][0]["field"], "nome")
        self.assertEqual(self.repository.email_update_calls, [])

    async def test_erro_interno_retorna_500_sem_detalhes_tecnicos(self):
        detalhe_interno = "SQL secret_table constraint senha=segredo"
        self.repository.internal_error = RuntimeError(detalhe_interno)

        status, body = await self.asgi_request("/usuarios/me", {"telefone": "85988881111"})

        self.assertEqual(status, 500)
        self.assert_error_response(self, body, "INTERNAL_ERROR")
        self.assertNotIn(detalhe_interno, json.dumps(body))


if __name__ == "__main__":
    unittest.main()
