from datetime import datetime, timedelta, timezone
import json
import os
import unittest
from urllib.parse import urlsplit

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://test:test@localhost:5432/test",
)

from fastapi import FastAPI

from src.modulos.avisos.application.use_cases.gerenciar_avisos_use_case import (
    AvisoNaoEncontradoError,
    AvisoValidationError,
    GerenciarAvisosUseCase,
)
from src.modulos.avisos.infrastructure.repositories.aviso_repository import (
    AvisoRepository,
)
from src.modulos.avisos.infrastructure.services.notificacao_push_service import (
    NotificacaoPushService,
)
from src.modulos.avisos.infrastructure.services.push_dispatcher import get_dispatcher
from src.modulos.avisos.interface.http import aviso_routes
from src.modulos.avisos.model.entities.aviso import AvisoORM, NotificacaoORM
from src.modulos.usuarios.model.entities.usuario import UsuarioORM
from src.shared.auth.dependencies import get_current_user
from src.shared.enums.cargo_enum import CargoEnum
from src.shared.infrastructure.audit_model import LogAuditoriaORM
from src.shared.infrastructure.db import Base


class DispatcherFalso:
    """Guarda os envios pedidos, sem falar com o serviço de mensageria."""

    def __init__(self):
        self.avisos: list[int] = []
        self.notificacoes: list[int] = []

    def enviar_do_aviso(self, aviso_id: int):
        self.avisos.append(aviso_id)

    def enviar(self, notificacao_id: int):
        self.notificacoes.append(notificacao_id)


class ASGIResponse:
    def __init__(self, status_code: int, body: bytes):
        self.status_code = status_code
        self._body = body

    def json(self):
        return json.loads(self._body.decode("utf-8"))


async def asgi_request(app, method: str, path: str, body=None) -> ASGIResponse:
    parsed_path = urlsplit(path)
    request_body = b"" if body is None else json.dumps(body).encode("utf-8")
    request_headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(request_body)).encode("ascii")),
    ]
    messages = []
    request_sent = False

    async def receive():
        nonlocal request_sent
        if request_sent:
            return {"type": "http.disconnect"}
        request_sent = True
        return {
            "type": "http.request",
            "body": request_body,
            "more_body": False,
        }

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": parsed_path.path,
        "raw_path": parsed_path.path.encode("utf-8"),
        "query_string": parsed_path.query.encode("ascii"),
        "headers": request_headers,
        "client": ("testclient", 50000),
        "server": ("testserver", 80),
        "root_path": "",
        "state": {},
    }

    await app(scope, receive, send)

    start = next(m for m in messages if m["type"] == "http.response.start")
    response_body = b"".join(
        m.get("body", b"")
        for m in messages
        if m["type"] == "http.response.body"
    )
    return ASGIResponse(start["status"], response_body)


class AvisoUseCaseAndRepositoryTest(unittest.TestCase):
    """Testa repositório, auditoria e caso de uso de avisos com SQLite em memória."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(
            self.engine,
            tables=[
                UsuarioORM.__table__,
                AvisoORM.__table__,
                NotificacaoORM.__table__,
                LogAuditoriaORM.__table__,
            ],
        )
        self.session = sessionmaker(bind=self.engine)()
        self.repository = AvisoRepository(self.session)
        self.use_case = GerenciarAvisosUseCase(self.repository)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_criar_aviso_persiste_autor_e_registra_auditoria(self):
        criado = self.use_case.criar(
            titulo="  Alteração de horário - Linha 02  ",
            descricao="  A saída passa a ser às 06h30 a partir de segunda-feira.  ",
            autor_id=42,
        )

        self.assertEqual(criado["id"], 1)
        self.assertEqual(criado["titulo"], "Alteração de horário - Linha 02")
        self.assertEqual(
            criado["descricao"],
            "A saída passa a ser às 06h30 a partir de segunda-feira.",
        )
        self.assertEqual(criado["conteudo"], criado["descricao"])
        self.assertEqual(criado["autor_id"], 42)
        self.assertIsNotNone(criado["data_criacao"])

        logs = self.session.query(LogAuditoriaORM).all()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].usuario_id, 42)
        self.assertEqual(logs[0].acao, "CRIAR")
        self.assertEqual(logs[0].entidade, "aviso")
        self.assertEqual(logs[0].entidade_id, 1)
        self.assertEqual(logs[0].valor_novo, "Alteração de horário - Linha 02")

    def test_listar_ordena_do_mais_recente_para_o_mais_antigo_e_filtra_por_titulo(self):
        agora = datetime.now(timezone.utc)
        aviso_antigo = AvisoORM(
            titulo="Reajuste no ponto de embarque",
            descricao="O ponto de embarque da Linha 02 foi reajustado.",
            autor_id=10,
            data_criacao=agora - timedelta(days=2),
        )
        aviso_ontem = AvisoORM(
            titulo="Manutenção preventiva no Ônibus 02",
            descricao="O Ônibus 2 passará por manutenção preventiva hoje à noite.",
            autor_id=10,
            data_criacao=agora - timedelta(days=1),
        )
        aviso_hoje = AvisoORM(
            titulo="Alteração de horário - Linha 02 - Bairro Novo",
            descricao="A saída da rota Linha 02 passa a ser às 06h30.",
            autor_id=10,
            data_criacao=agora,
        )
        self.session.add_all([aviso_antigo, aviso_ontem, aviso_hoje])
        self.session.commit()

        todos = self.use_case.listar()
        self.assertEqual(
            [item["titulo"] for item in todos],
            [
                "Alteração de horário - Linha 02 - Bairro Novo",
                "Manutenção preventiva no Ônibus 02",
                "Reajuste no ponto de embarque",
            ],
        )

        filtrados = self.use_case.listar(titulo="manutenção")
        self.assertEqual(len(filtrados), 1)
        self.assertEqual(
            filtrados[0]["titulo"],
            "Manutenção preventiva no Ônibus 02",
        )

    def test_use_case_rejeita_campos_vazios_ou_fora_dos_limites(self):
        with self.assertRaises(AvisoValidationError) as ctx_titulo:
            self.use_case.criar("   ", "Descrição válida do aviso", 1)
        self.assertEqual(ctx_titulo.exception.field, "titulo")

        with self.assertRaises(AvisoValidationError) as ctx_desc:
            self.use_case.criar("Título válido", "  ", 1)
        self.assertEqual(ctx_desc.exception.field, "descricao")

    def test_busca_por_titulo_trata_curingas_como_texto(self):
        # Issue #546: `%` e `_` são texto, e não curingas do ilike.
        for titulo in ("Manutenção na Rota Centro", "Greve de ônibus", "Desconto de 100% no passe_livre"):
            self.use_case.criar(titulo=titulo, descricao="Texto do aviso.", autor_id=42)

        self.assertEqual([a["titulo"] for a in self.use_case.listar(titulo="%")], ["Desconto de 100% no passe_livre"])
        self.assertEqual([a["titulo"] for a in self.use_case.listar(titulo="_")], ["Desconto de 100% no passe_livre"])
        self.assertEqual([a["titulo"] for a in self.use_case.listar(titulo="100%")], ["Desconto de 100% no passe_livre"])
        self.assertEqual([a["titulo"] for a in self.use_case.listar(titulo="passe_")], ["Desconto de 100% no passe_livre"])
        self.assertEqual(self.use_case.listar(titulo="xyz"), [])
        self.assertEqual(len(self.use_case.listar(titulo="manut")), 1)

    def test_publicar_aviso_grava_o_evento_de_notificacao_no_banco(self):
        # Issue #550: o evento fica no banco, e não numa fila em memória do processo.
        primeiro = self.use_case.criar(titulo="Alteração de horário", descricao="A saída passa a ser às 06h30.", autor_id=42)
        segundo = self.use_case.criar(titulo="Manutenção preventiva", descricao="O Ônibus 2 fica parado hoje.", autor_id=42)

        eventos = self.session.query(NotificacaoORM).order_by(NotificacaoORM.id).all()
        self.assertEqual([(e.tipo, e.aviso_id, e.destinatario_id) for e in eventos], [("aviso", primeiro["id"], None), ("aviso", segundo["id"], None)])

        # Um serviço novo (outro processo, depois de um reinício) enxerga os mesmos eventos.
        outro_servico = NotificacaoPushService(self.session)
        lista = outro_servico.listar_para_aluno(aluno_id=7)
        self.assertEqual([e["aviso_id"] for e in lista], [segundo["id"], primeiro["id"]])
        self.assertEqual(lista[0]["app_nome"], "GOUOCE")
        self.assertEqual(lista[0]["titulo"], "Manutenção preventiva")
        self.assertEqual(lista[0]["mensagem"], "O Ônibus 2 fica parado hoje.")

    def test_cursor_unico_entrega_avisos_depois_de_uma_realocacao(self):
        # Issue #549: o cursor passa por avisos e realocações sem esconder os avisos novos.
        self.use_case.criar(titulo="Aviso antes", descricao="Texto antes.", autor_id=42)
        self.use_case.notificacao_service.registrar_realocacao(aluno_id=7, numero_onibus="07")
        self.session.commit()

        vistos = self.use_case.listar_notificacoes(aluno_id=7)
        cursor = max(e["id"] for e in vistos)
        self.assertEqual({e["tipo"] for e in vistos}, {"aviso", "realocacao"})

        novo = self.use_case.criar(titulo="Aviso depois", descricao="Texto depois.", autor_id=42)
        entregues = self.use_case.listar_notificacoes(aluno_id=7, apos_id=cursor)
        self.assertEqual([e["aviso_id"] for e in entregues], [novo["id"]])

    def test_realocacao_e_entregue_so_ao_aluno_afetado(self):
        # HU-024 / decisão 4: só o aluno afetado recebe a notificação de realocação.
        self.use_case.notificacao_service.registrar_realocacao(aluno_id=7, numero_onibus="07")
        self.session.commit()

        do_afetado = self.use_case.listar_notificacoes(aluno_id=7)
        de_outro = self.use_case.listar_notificacoes(aluno_id=8)
        self.assertEqual([e["titulo"] for e in do_afetado], ["Você foi realocado"])
        self.assertIn("ônibus 07", do_afetado[0]["mensagem"])
        self.assertEqual(de_outro, [])

    def test_editar_aviso_troca_so_os_campos_enviados_e_audita(self):
        # AC-04: a edição vale na hora; só a descrição muda e o título fica.
        criado = self.use_case.criar("Rota Centro", "Saída às 06:45.", 42)

        editado = self.use_case.atualizar(
            criado["id"], usuario_id=43, descricao="  A saída será às 07:00.  "
        )

        self.assertEqual(editado["titulo"], "Rota Centro")
        self.assertEqual(editado["descricao"], "A saída será às 07:00.")
        self.assertEqual(editado["autor_id"], 42)  # o autor original continua
        self.assertIsNotNone(editado["data_atualizacao"])
        self.assertEqual(self.use_case.listar()[0]["descricao"], "A saída será às 07:00.")
        log = self.session.query(LogAuditoriaORM).filter_by(acao="EDITAR").one()
        self.assertEqual((log.usuario_id, log.entidade, log.entidade_id), (43, "aviso", criado["id"]))

    def test_editar_aplica_as_mesmas_regras_de_tamanho_da_publicacao(self):
        criado = self.use_case.criar("Rota Centro", "Saída às 06:45.", 42)
        casos = [
            ({"titulo": "ab"}, "titulo"),
            ({"titulo": "x" * 151}, "titulo"),
            ({"titulo": "   "}, "titulo"),
            ({"descricao": "ab"}, "descricao"),
            ({"descricao": "y" * 2001}, "descricao"),
            ({}, "titulo"),
        ]
        for campos, campo in casos:
            with self.subTest(campos={k: len(v) for k, v in campos.items()}):
                with self.assertRaises(AvisoValidationError) as ctx:
                    self.use_case.atualizar(criado["id"], 42, **campos)
                self.assertEqual(ctx.exception.field, campo)
        self.assertEqual(self.use_case.listar()[0]["titulo"], "Rota Centro")

    def test_editar_e_inativar_nao_geram_nova_notificacao(self):
        # HU-024 / decisão 7: só a publicação notifica.
        criado = self.use_case.criar("Rota Centro", "Saída às 06:45.", 42)
        antes = self.session.query(NotificacaoORM).count()

        self.use_case.atualizar(criado["id"], 42, titulo="Rota Centro - UFC")
        self.use_case.inativar(criado["id"], 42)

        self.assertEqual(self.session.query(NotificacaoORM).count(), antes)

    def test_inativar_e_soft_delete_e_some_do_mural_e_das_notificacoes(self):
        # AC-05: o registro fica no banco como inativo; mural e notificações não o devolvem.
        mantido = self.use_case.criar("Aviso que fica", "Continua no mural.", 42)
        removido = self.use_case.criar("Aviso removido", "Sai do mural.", 42)

        resultado = self.use_case.inativar(removido["id"], 43)

        self.assertIs(resultado["ativo"], False)
        self.assertEqual([a["id"] for a in self.use_case.listar()], [mantido["id"]])
        self.assertEqual(self.use_case.listar(titulo="removido"), [])
        linha = self.session.query(AvisoORM).filter_by(id=removido["id"]).one()
        self.assertIs(linha.ativo, False)
        self.assertEqual(linha.titulo, "Aviso removido")
        self.assertEqual(
            [e["aviso_id"] for e in self.use_case.listar_notificacoes(aluno_id=7)],
            [mantido["id"]],
        )
        log = self.session.query(LogAuditoriaORM).filter_by(acao="INATIVAR").one()
        self.assertEqual((log.usuario_id, log.entidade_id), (43, removido["id"]))

    def test_editar_ou_inativar_aviso_inexistente_ou_ja_inativo_da_nao_encontrado(self):
        criado = self.use_case.criar("Rota Centro", "Saída às 06:45.", 42)
        self.use_case.inativar(criado["id"], 42)

        for chamada in (
            lambda: self.use_case.atualizar(999, 42, titulo="Novo título"),
            lambda: self.use_case.inativar(999, 42),
            lambda: self.use_case.atualizar(criado["id"], 42, titulo="Novo título"),
            lambda: self.use_case.inativar(criado["id"], 42),
        ):
            with self.assertRaises(AvisoNaoEncontradoError):
                chamada()
        self.assertEqual(self.session.query(LogAuditoriaORM).filter_by(acao="INATIVAR").count(), 1)

    def test_limite_e_cursor_invalidos_sao_recusados(self):
        with self.assertRaises(AvisoValidationError):
            self.use_case.listar_notificacoes(aluno_id=7, apos_id=-1)


class AvisoRoutesTest(unittest.IsolatedAsyncioTestCase):
    """Testa contrato HTTP, validações (422) e controle de acesso (RBAC) de /avisos."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(
            self.engine,
            tables=[
                UsuarioORM.__table__,
                AvisoORM.__table__,
                NotificacaoORM.__table__,
                LogAuditoriaORM.__table__,
            ],
        )
        self.session = sessionmaker(bind=self.engine)()
        self.repository = AvisoRepository(self.session)
        self.use_case = GerenciarAvisosUseCase(self.repository)

        self.app = FastAPI()
        self.app.include_router(aviso_routes.router)
        self.app.dependency_overrides[aviso_routes.get_use_case] = (
            lambda: self.use_case
        )
        self.app.dependency_overrides[get_current_user] = self._admin_context
        self.dispatcher = DispatcherFalso()
        self.app.dependency_overrides[get_dispatcher] = lambda: self.dispatcher

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.session.close()
        self.engine.dispose()

    @staticmethod
    def _admin_context():
        return {
            "sub": "42",
            "type": "access",
            "role": CargoEnum.ADMINISTRADOR.value,
            "current_role": CargoEnum.ADMINISTRADOR.value,
            "current_roles": [CargoEnum.ADMINISTRADOR.value],
            "current_user_id": 42,
        }

    @staticmethod
    def _student_context():
        return {
            "sub": "7",
            "type": "access",
            "role": CargoEnum.ALUNO.value,
            "current_role": CargoEnum.ALUNO.value,
            "current_roles": [CargoEnum.ALUNO.value],
            "current_user_id": 7,
        }

    async def test_publicar_aviso_como_admin_retorna_201_e_associa_autor(self):
        response = await asgi_request(
            self.app,
            "POST",
            "/avisos",
            {
                "titulo": "Alteração de horário - Linha 02",
                "descricao": "A saída da rota Linha 02 passa a ser às 06h30.",
            },
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertIs(body["success"], True)
        self.assertEqual(body["message"], "Aviso publicado com sucesso")
        self.assertEqual(body["data"]["titulo"], "Alteração de horário - Linha 02")
        self.assertEqual(
            body["data"]["descricao"],
            "A saída da rota Linha 02 passa a ser às 06h30.",
        )
        self.assertEqual(body["data"]["autor_id"], 42)

    async def test_publicar_aviso_aceita_alias_conteudo(self):
        response = await asgi_request(
            self.app,
            "POST",
            "/avisos",
            {
                "titulo": "Desvio temporário na Linha 01",
                "conteudo": "A Linha 01 seguirá por rota alternativa até sexta-feira.",
            },
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(
            body["data"]["descricao"],
            "A Linha 01 seguirá por rota alternativa até sexta-feira.",
        )
        self.assertEqual(body["data"]["conteudo"], body["data"]["descricao"])

    async def test_publicar_aviso_com_campos_vazios_retorna_422_por_campo(self):
        esperado = [
            {"field": "titulo", "message": "Título é obrigatório."},
            {"field": "descricao", "message": "Descrição é obrigatória."},
        ]
        for payload in (
            {"titulo": "", "descricao": ""},
            {"titulo": "   ", "descricao": "   "},
            {},
        ):
            with self.subTest(payload=payload):
                response = await asgi_request(self.app, "POST", "/avisos", payload)
                self.assertEqual(response.status_code, 422)
                body = response.json()
                self.assertIs(body["success"], False)
                self.assertEqual(body["error"]["code"], "REQUEST_VALIDATION_ERROR")
                self.assertEqual(body["error"]["details"], esperado)

    async def test_aluno_pode_listar_avisos_mas_nao_pode_publicar(self):
        await asgi_request(
            self.app,
            "POST",
            "/avisos",
            {
                "titulo": "Aviso Oficial",
                "descricao": "Comunicado importante para todos os estudantes.",
            },
        )

        self.app.dependency_overrides[get_current_user] = self._student_context

        # Aluno pode listar e buscar por título
        get_resp = await asgi_request(self.app, "GET", "/avisos?titulo=Oficial")
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(len(get_resp.json()), 1)

        # Aluno pode consultar notificações recentes (HU-024)
        notif_resp = await asgi_request(self.app, "GET", "/avisos/notificacoes")
        self.assertEqual(notif_resp.status_code, 200)
        notificacoes = notif_resp.json()
        self.assertEqual(len(notificacoes), 1)
        self.assertEqual(notificacoes[0]["app_nome"], "GOUOCE")
        self.assertEqual(notificacoes[0]["titulo"], "Aviso Oficial")
        self.assertEqual(
            notificacoes[0]["mensagem"],
            "Comunicado importante para todos os estudantes.",
        )

        # Aluno NÃO pode publicar (RN-006 -> 403 Forbidden)
        post_resp = await asgi_request(
            self.app,
            "POST",
            "/avisos",
            {
                "titulo": "Tentativa Aluno",
                "descricao": "Não deve ser permitido.",
            },
        )
        self.assertEqual(post_resp.status_code, 403)
        self.assertEqual(post_resp.json()["error"]["code"], "FORBIDDEN")


    async def _publicar(self, titulo="Rota Centro", descricao="Saída às 06:45."):
        resposta = await asgi_request(self.app, "POST", "/avisos", {"titulo": titulo, "descricao": descricao})
        return resposta.json()["data"]["id"]

    async def test_editar_aviso_responde_200_e_o_mural_ja_mostra_o_novo_texto(self):
        aviso_id = await self._publicar()

        resposta = await asgi_request(
            self.app, "PATCH", f"/avisos/{aviso_id}", {"descricao": "A saída será às 07:00."}
        )

        self.assertEqual(resposta.status_code, 200)
        corpo = resposta.json()
        self.assertEqual(corpo["message"], "Aviso atualizado com sucesso")
        self.assertEqual(corpo["data"]["titulo"], "Rota Centro")
        self.assertEqual(corpo["data"]["descricao"], "A saída será às 07:00.")
        lista = (await asgi_request(self.app, "GET", "/avisos")).json()
        self.assertEqual(lista[0]["descricao"], "A saída será às 07:00.")

    async def test_editar_aviso_com_dados_invalidos_responde_422_em_portugues(self):
        aviso_id = await self._publicar()
        casos = [
            ({"titulo": "ab"}, "titulo", "O título deve ter pelo menos 3 caracteres."),
            ({"titulo": "x" * 151}, "titulo", "O título deve ter no máximo 150 caracteres."),
            ({"titulo": "   "}, "titulo", "Título é obrigatório."),
            ({"descricao": "ab"}, "descricao", "A descrição deve ter pelo menos 3 caracteres."),
            ({"descricao": "y" * 2001}, "descricao", "A descrição deve ter no máximo 2000 caracteres."),
            ({}, "titulo", "Informe o título ou a descrição para atualizar o aviso."),
        ]
        for payload, campo, mensagem in casos:
            with self.subTest(payload={k: len(v) for k, v in payload.items()}):
                resposta = await asgi_request(self.app, "PATCH", f"/avisos/{aviso_id}", payload)
                self.assertEqual(resposta.status_code, 422)
                self.assertEqual(
                    resposta.json()["error"]["details"], [{"field": campo, "message": mensagem}]
                )

    async def test_inativar_aviso_responde_200_e_ele_sai_da_lista(self):
        aviso_id = await self._publicar()
        outro_id = await self._publicar("Outro aviso", "Texto do outro aviso.")

        resposta = await asgi_request(self.app, "DELETE", f"/avisos/{aviso_id}")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["message"], "Aviso inativado com sucesso")
        self.assertIs(resposta.json()["data"]["ativo"], False)
        ids = [a["id"] for a in (await asgi_request(self.app, "GET", "/avisos")).json()]
        self.assertEqual(ids, [outro_id])

    async def test_editar_e_inativar_aviso_inexistente_ou_ja_inativo_responde_404(self):
        aviso_id = await self._publicar()
        await asgi_request(self.app, "DELETE", f"/avisos/{aviso_id}")

        for metodo, caminho, corpo in (
            ("PATCH", "/avisos/999", {"titulo": "Novo título"}),
            ("DELETE", "/avisos/999", None),
            ("PATCH", f"/avisos/{aviso_id}", {"titulo": "Novo título"}),
            ("DELETE", f"/avisos/{aviso_id}", None),
        ):
            with self.subTest(metodo=metodo, caminho=caminho):
                resposta = await asgi_request(self.app, metodo, caminho, corpo)
                self.assertEqual(resposta.status_code, 404)
                self.assertEqual(resposta.json()["error"]["message"], "Aviso não encontrado.")

    async def test_aluno_nao_edita_nem_inativa_aviso(self):
        # RN-006: 403 e nada é alterado.
        aviso_id = await self._publicar()
        self.app.dependency_overrides[get_current_user] = self._student_context

        editar = await asgi_request(self.app, "PATCH", f"/avisos/{aviso_id}", {"titulo": "Invasão"})
        inativar = await asgi_request(self.app, "DELETE", f"/avisos/{aviso_id}")

        self.assertEqual((editar.status_code, inativar.status_code), (403, 403))
        lista = (await asgi_request(self.app, "GET", "/avisos")).json()
        self.assertEqual([a["titulo"] for a in lista], ["Rota Centro"])

    async def test_notificacoes_so_para_aluno_aprovado_com_vinculo_valido(self):
        # Issue #548 / decisão 6: pendente, reprovado, vínculo vencido, representante e administrador não recebem.
        await asgi_request(self.app, "POST", "/avisos", {"titulo": "Aviso Oficial", "descricao": "Comunicado importante."})

        def contexto(**extra):
            base = self._student_context()
            base.update(extra)
            return base

        casos = {
            "aluno aprovado": (lambda: contexto(current_status="ativado"), 200),
            "aluno pendente": (lambda: contexto(current_status="pendente"), 403),
            "aluno reprovado": (lambda: contexto(current_status="rejeitado"), 403),
            "aluno com vínculo vencido": (lambda: contexto(access_expired=True), 403),
            "administrador": (self._admin_context, 403),
        }
        for nome, (contexto_fn, esperado) in casos.items():
            with self.subTest(perfil=nome):
                self.app.dependency_overrides[get_current_user] = contexto_fn
                resposta = await asgi_request(self.app, "GET", "/avisos/notificacoes")
                self.assertEqual(resposta.status_code, esperado)

    async def test_parametros_invalidos_das_notificacoes_tem_mensagem_em_portugues(self):
        # Issue #549: as mensagens de apos_id e limite ficam em português.
        self.app.dependency_overrides[get_current_user] = self._student_context
        esperadas = {
            "/avisos/notificacoes?apos_id=-1": "O identificador de referência deve ser um número inteiro não negativo.",
            "/avisos/notificacoes?limite=0": "O limite deve ser um número inteiro de 1 a 50.",
        }
        for caminho, mensagem in esperadas.items():
            with self.subTest(caminho=caminho):
                resposta = await asgi_request(self.app, "GET", caminho)
                self.assertEqual(resposta.status_code, 422)
                detalhes = resposta.json()["error"]["details"]
                self.assertEqual(detalhes[0]["message"], mensagem)


if __name__ == "__main__":
    unittest.main()
