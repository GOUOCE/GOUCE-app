"""HU-024 — notificações push: cliente do Expo Push, dispatcher, aparelhos e gatilho de realocação."""
import json
import os
import unittest
import urllib.error
from datetime import date, datetime, time, timedelta, timezone
from unittest import mock
from urllib.parse import urlsplit

os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")

from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Os modelos abaixo só precisam estar importados para o SQLAlchemy resolver as chaves estrangeiras.
from src.modulos.arquivos.model.entities.arquivo import ArquivoORM  # noqa: F401
from src.modulos.crud_basicos.domain.entities.bairro import BairroORM  # noqa: F401
from src.modulos.crud_basicos.domain.entities.faculdade import FaculdadeORM  # noqa: F401
from src.modulos.crud_basicos.domain.entities.onibus import OnibusORM  # noqa: F401
from src.modulos.crud_basicos.domain.entities.ponto_de_parada import PontoDeParadaORM  # noqa: F401
from src.modulos.motoristas.model.entities.motorista import MotoristaORM  # noqa: F401
from src.modulos.rotas.model.entities.rota_complementar import RotaComplementarORM  # noqa: F401

from src.modulos.agendamentos.model.entities.agendamento import AgendamentoORM
from src.modulos.alocacao_diaria.application.services.alocacao_service import AlocacaoService
from src.modulos.alocacao_diaria.model.entities.alocacao import (
    AlocacaoAlunoORM,
    AlocacaoDiariaORM,
)
from src.modulos.avisos.infrastructure.services.expo_push_client import (
    ExpoPushClient,
    PushProviderError,
)
from src.modulos.avisos.infrastructure.services.notificacao_push_service import (
    NotificacaoPushService,
)
from src.modulos.avisos.infrastructure.services.push_dispatcher import (
    PushDispatcher,
    alunos_elegiveis,
    get_dispatcher,
)
from src.modulos.avisos.interface.http import aviso_routes
from src.modulos.avisos.model.entities.aviso import (
    AvisoORM,
    DispositivoPushORM,
    NotificacaoEnvioORM,
    NotificacaoORM,
)
from src.modulos.rotas.model.entities.rota_principal import RotaPrincipalORM
from src.modulos.usuarios.model.entities.aluno import AlunoORM
from src.modulos.usuarios.model.entities.usuario import UsuarioORM
from src.shared.auth.dependencies import get_current_user
from src.shared.enums.cargo_enum import CargoEnum
from src.shared.infrastructure.audit_model import LogAuditoriaORM
from src.shared.infrastructure.db import Base, get_session

TOKEN_A = "ExponentPushToken[aaaaaaaaaaaaaaaaaaaaaa]"
TOKEN_B = "ExponentPushToken[bbbbbbbbbbbbbbbbbbbbbb]"
TOKEN_C = "ExpoPushToken[cccccccccccccccccccccc]"

TABELAS = [
    UsuarioORM.__table__,
    AlunoORM.__table__,
    AvisoORM.__table__,
    NotificacaoORM.__table__,
    DispositivoPushORM.__table__,
    NotificacaoEnvioORM.__table__,
    LogAuditoriaORM.__table__,
    AgendamentoORM.__table__,
    RotaPrincipalORM.__table__,
    AlocacaoDiariaORM.__table__,
    AlocacaoAlunoORM.__table__,
]


def criar_banco():
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine, tables=TABELAS)
    return engine, sessionmaker(bind=engine)


def criar_aluno(session, usuario_id, status="ativado", validade=None, nome="Aluno"):
    session.add(
        UsuarioORM(
            id=usuario_id,
            nome_completo=f"{nome} {usuario_id}",
            email=f"aluno{usuario_id}@aluno.ufc.br",
            senha="x",
            ativo=True,
        )
    )
    session.add(
        AlunoORM(
            aluno_id=usuario_id,
            status_cadastro=status,
            faculdade_id=1,
            id_comprovante_matricula="a",
            id_comprovante_residencia="b",
            identificacao_genero="Mulher",
            tem_filhos=False,
            curso="Computação",
            raca="Parda",
            transgenero="Não",
            termos_de_uso=True,
            validade_acesso=validade,
        )
    )
    session.commit()


def registrar_aparelho(session, usuario_id, token, plataforma="android", ativo=True):
    dispositivo = DispositivoPushORM(
        usuario_id=usuario_id, token=token, plataforma=plataforma, ativo=ativo
    )
    session.add(dispositivo)
    session.commit()
    return dispositivo


def criar_aviso(session, titulo="Manutenção na Rota Centro", descricao="A saída muda de horário.", ativo=True):
    aviso = AvisoORM(titulo=titulo, descricao=descricao, autor_id=1, ativo=ativo)
    session.add(aviso)
    session.flush()
    evento = NotificacaoPushService(session).registrar_aviso(aviso.id, titulo, descricao)
    session.commit()
    return aviso, evento


class ClienteFalso:
    """Responde como o Expo Push: `ok` por mensagem, ou o resultado definido para o token."""

    def __init__(self, resultados_por_token=None, erro=None):
        self.resultados_por_token = resultados_por_token or {}
        self.erro = erro
        self.chamadas: list[list[dict]] = []

    def enviar(self, mensagens):
        self.chamadas.append(mensagens)
        if self.erro:
            raise self.erro
        return [
            self.resultados_por_token.get(m["to"], {"status": "ok", "id": f"ticket-{i}"})
            for i, m in enumerate(mensagens)
        ]

    @property
    def mensagens(self):
        return [m for chamada in self.chamadas for m in chamada]


class RespostaHttpFalsa:
    def __init__(self, corpo):
        self._corpo = json.dumps(corpo).encode("utf-8")

    def read(self):
        return self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class ExpoPushClientTest(unittest.TestCase):
    def test_envia_as_mensagens_e_devolve_um_resultado_por_mensagem(self):
        capturado = {}

        def falso_urlopen(requisicao, timeout=None):
            capturado["url"] = requisicao.full_url
            capturado["corpo"] = json.loads(requisicao.data.decode("utf-8"))
            capturado["cabecalhos"] = {k.lower(): v for k, v in requisicao.header_items()}
            capturado["timeout"] = timeout
            return RespostaHttpFalsa({"data": [{"status": "ok", "id": "t1"}, {"status": "ok", "id": "t2"}]})

        cliente = ExpoPushClient(url="https://push.exemplo/send", access_token="segredo", timeout=3)
        with mock.patch("urllib.request.urlopen", falso_urlopen):
            resultados = cliente.enviar([{"to": TOKEN_A, "title": "A"}, {"to": TOKEN_B, "title": "B"}])

        self.assertEqual([r["id"] for r in resultados], ["t1", "t2"])
        self.assertEqual(capturado["url"], "https://push.exemplo/send")
        self.assertEqual([m["to"] for m in capturado["corpo"]], [TOKEN_A, TOKEN_B])
        self.assertEqual(capturado["cabecalhos"]["authorization"], "Bearer segredo")
        self.assertEqual(capturado["timeout"], 3)

    def test_sem_token_de_acesso_nao_envia_cabecalho_de_autorizacao(self):
        capturado = {}

        def falso_urlopen(requisicao, timeout=None):
            capturado["cabecalhos"] = {k.lower() for k, _ in requisicao.header_items()}
            return RespostaHttpFalsa({"data": [{"status": "ok", "id": "t1"}]})

        with mock.patch.dict(os.environ, {"EXPO_ACCESS_TOKEN": ""}), mock.patch("urllib.request.urlopen", falso_urlopen):
            ExpoPushClient().enviar([{"to": TOKEN_A}])

        self.assertNotIn("authorization", capturado["cabecalhos"])

    def test_divide_em_lotes_de_100_mensagens(self):
        tamanhos = []

        def falso_urlopen(requisicao, timeout=None):
            lote = json.loads(requisicao.data.decode("utf-8"))
            tamanhos.append(len(lote))
            return RespostaHttpFalsa({"data": [{"status": "ok", "id": str(i)} for i in range(len(lote))]})

        with mock.patch("urllib.request.urlopen", falso_urlopen):
            resultados = ExpoPushClient().enviar([{"to": TOKEN_A}] * 230)

        self.assertEqual(tamanhos, [100, 100, 30])
        self.assertEqual(len(resultados), 230)

    def test_falhas_de_rede_ou_resposta_invalida_viram_erro_do_provedor(self):
        casos = {
            "http": urllib.error.HTTPError("u", 503, "indisponível", {}, None),
            "rede": urllib.error.URLError("sem rota"),
            "tempo": TimeoutError("demorou"),
        }
        for nome, erro in casos.items():
            with self.subTest(nome), mock.patch("urllib.request.urlopen", side_effect=erro):
                with self.assertRaises(PushProviderError):
                    ExpoPushClient().enviar([{"to": TOKEN_A}])

        with self.subTest("quantidade diferente"), mock.patch(
            "urllib.request.urlopen", return_value=RespostaHttpFalsa({"data": []})
        ):
            with self.assertRaises(PushProviderError):
                ExpoPushClient().enviar([{"to": TOKEN_A}])


class PushDispatcherTest(unittest.TestCase):
    def setUp(self):
        self.engine, self.fabrica = criar_banco()
        self.session = self.fabrica()
        self.cliente = ClienteFalso()
        self.dispatcher = PushDispatcher(self.fabrica, self.cliente)
        # Maria (1), João (2), pendente (3), reprovado (4), vínculo vencido (5), renovação em análise (6)
        criar_aluno(self.session, 1)
        criar_aluno(self.session, 2)
        criar_aluno(self.session, 3, status="pendente")
        criar_aluno(self.session, 4, status="rejeitado")
        criar_aluno(self.session, 5, validade=datetime.now(timezone.utc) - timedelta(days=1))
        criar_aluno(self.session, 6, status="analise_renovacao")
        for usuario_id, token in [(1, TOKEN_A), (2, TOKEN_B), (3, TOKEN_C)]:
            registrar_aparelho(self.session, usuario_id, token)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def _envios(self, **filtro):
        self.session.expire_all()
        return self.session.query(NotificacaoEnvioORM).filter_by(**filtro).all()

    def test_so_alunos_aprovados_com_vinculo_valido_sao_elegiveis(self):
        self.assertEqual(alunos_elegiveis(self.session), [1, 2, 6])
        self.assertEqual(alunos_elegiveis(self.session, [1, 3, 4, 5]), [1])

    def test_aviso_notifica_todos_os_aprovados_e_nao_o_pendente(self):
        aviso, _ = criar_aviso(self.session)

        resumo = self.dispatcher.enviar_do_aviso(aviso.id)

        self.assertEqual({m["to"] for m in self.cliente.mensagens}, {TOKEN_A, TOKEN_B})
        self.assertEqual(resumo, {"enviadas": 2, "falhas": 0, "sem_dispositivo": 1})
        # o aluno 6 é aprovado e ainda não registrou aparelho: fica registrado, sem envio
        self.assertEqual([e.usuario_id for e in self._envios(status="SEM_DISPOSITIVO")], [6])
        self.assertEqual({e.usuario_id for e in self._envios(status="ENVIADO")}, {1, 2})
        self.assertEqual(self._envios(usuario_id=3), [])

    def test_mensagem_leva_titulo_texto_e_dados_para_abrir_o_mural(self):
        aviso, evento = criar_aviso(self.session, titulo="Alteração no horário da Rota Centro - UFC")

        self.dispatcher.enviar_do_aviso(aviso.id)

        mensagem = next(m for m in self.cliente.mensagens if m["to"] == TOKEN_A)
        self.assertEqual(mensagem["title"], "Alteração no horário da Rota Centro - UFC")
        self.assertEqual(mensagem["body"], "A saída muda de horário.")
        self.assertEqual(
            mensagem["data"], {"notificacao_id": evento.id, "tipo": "aviso", "aviso_id": aviso.id}
        )
        self.assertEqual(mensagem["channelId"], "avisos")
        self.assertEqual(mensagem["priority"], "high")
        self.assertGreater(mensagem["ttl"], 24 * 3600)  # o provedor retém para aparelho offline

    def test_texto_longo_e_resumido_na_notificacao(self):
        aviso, _ = criar_aviso(self.session, descricao="palavra " * 300)

        self.dispatcher.enviar_do_aviso(aviso.id)

        corpo = self.cliente.mensagens[0]["body"]
        self.assertLessEqual(len(corpo), 180)
        self.assertTrue(corpo.endswith("…"))

    def test_aviso_inativado_antes_do_envio_nao_notifica(self):
        aviso, _ = criar_aviso(self.session)
        aviso.ativo = False
        self.session.commit()

        resumo = self.dispatcher.enviar_do_aviso(aviso.id)

        self.assertEqual(self.cliente.chamadas, [])
        self.assertEqual(resumo["enviadas"], 0)
        self.assertEqual(self._envios(), [])

    def test_varios_aparelhos_do_mesmo_aluno_e_aparelho_desativado(self):
        registrar_aparelho(self.session, 1, "ExponentPushToken[dddddddddddddddddddddd]", plataforma="ios")
        registrar_aparelho(self.session, 1, "ExponentPushToken[eeeeeeeeeeeeeeeeeeeeee]", ativo=False)
        aviso, _ = criar_aviso(self.session)

        self.dispatcher.enviar_do_aviso(aviso.id)

        destinos = [m["to"] for m in self.cliente.mensagens]
        self.assertIn("ExponentPushToken[dddddddddddddddddddddd]", destinos)
        self.assertNotIn("ExponentPushToken[eeeeeeeeeeeeeeeeeeeeee]", destinos)
        ios = next(m for m in self.cliente.mensagens if m["to"].startswith("ExponentPushToken[ddd"))
        self.assertNotIn("channelId", ios)  # canal só existe no Android

    def test_aparelho_nao_registrado_no_provedor_e_desativado(self):
        self.cliente.resultados_por_token[TOKEN_A] = {
            "status": "error",
            "message": "token inválido",
            "details": {"error": "DeviceNotRegistered"},
        }
        aviso, _ = criar_aviso(self.session)

        resumo = self.dispatcher.enviar_do_aviso(aviso.id)

        self.session.expire_all()
        self.assertEqual(resumo["falhas"], 1)
        self.assertFalse(self.session.query(DispositivoPushORM).filter_by(token=TOKEN_A).one().ativo)
        self.assertTrue(self.session.query(DispositivoPushORM).filter_by(token=TOKEN_B).one().ativo)
        self.assertEqual([e.status for e in self._envios(usuario_id=1)], ["FALHOU"])

    def test_falha_do_provedor_fica_registrada_e_nao_levanta_erro(self):
        self.cliente.erro = PushProviderError("O serviço de mensageria respondeu 503.")
        aviso, _ = criar_aviso(self.session)

        resumo = self.dispatcher.enviar_do_aviso(aviso.id)

        self.assertEqual(resumo["falhas"], 2)
        self.assertEqual({e.status for e in self._envios(dispositivo_id=1)}, {"FALHOU"})
        self.assertIn("503", self._envios(usuario_id=1)[0].detalhe)

    def test_erro_inesperado_nao_derruba_quem_dispara(self):
        def fabrica_quebrada():
            raise RuntimeError("banco fora do ar")

        resumo = PushDispatcher(fabrica_quebrada, self.cliente).enviar_do_aviso(1)

        self.assertEqual(resumo, {"enviadas": 0, "falhas": 0, "sem_dispositivo": 0})

    def test_realocacao_notifica_so_o_aluno_afetado(self):
        evento = NotificacaoPushService(self.session).registrar_realocacao(
            aluno_id=1, numero_onibus="XYZ9K87", data_referencia=date(2026, 11, 17)
        )
        self.session.commit()

        self.dispatcher.enviar(evento.id)

        self.assertEqual([m["to"] for m in self.cliente.mensagens], [TOKEN_A])
        mensagem = self.cliente.mensagens[0]
        self.assertEqual(mensagem["title"], "Você foi realocado")
        self.assertEqual(mensagem["data"]["tipo"], "realocacao")
        self.assertEqual(mensagem["data"]["data"], "2026-11-17")
        self.assertIsNone(mensagem["data"]["aviso_id"])
        self.assertIn("17/11/2026", mensagem["body"])

    def test_realocacao_de_aluno_sem_vinculo_valido_nao_notifica(self):
        evento = NotificacaoPushService(self.session).registrar_realocacao(aluno_id=5, numero_onibus="X")
        self.session.commit()
        registrar_aparelho(self.session, 5, "ExponentPushToken[ffffffffffffffffffffff]")

        self.dispatcher.enviar(evento.id)

        self.assertEqual(self.cliente.chamadas, [])

    def test_envio_desligado_por_configuracao(self):
        aviso, _ = criar_aviso(self.session)

        with mock.patch.dict(os.environ, {"PUSH_HABILITADO": "false"}):
            self.dispatcher.enviar_do_aviso(aviso.id)

        self.assertEqual(self.cliente.chamadas, [])
        self.assertEqual(self._envios(), [])


class ASGIResposta:
    def __init__(self, status_code, corpo):
        self.status_code = status_code
        self._corpo = corpo

    def json(self):
        return json.loads(self._corpo.decode("utf-8"))


async def chamar(app, metodo, caminho, corpo=None):
    parsed = urlsplit(caminho)
    conteudo = b"" if corpo is None else json.dumps(corpo).encode("utf-8")
    cabecalhos = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(conteudo)).encode("ascii")),
    ]
    mensagens = []
    enviado = False

    async def receive():
        nonlocal enviado
        if enviado:
            return {"type": "http.disconnect"}
        enviado = True
        return {"type": "http.request", "body": conteudo, "more_body": False}

    async def send(mensagem):
        mensagens.append(mensagem)

    await app(
        {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": metodo,
            "scheme": "http",
            "path": parsed.path,
            "raw_path": parsed.path.encode("ascii"),
            "query_string": parsed.query.encode("ascii"),
            "root_path": "",
            "headers": cabecalhos,
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
        },
        receive,
        send,
    )
    inicio = next(m for m in mensagens if m["type"] == "http.response.start")
    return ASGIResposta(
        inicio["status"],
        b"".join(m.get("body", b"") for m in mensagens if m["type"] == "http.response.body"),
    )


class DispatcherFalso:
    def __init__(self):
        self.avisos, self.notificacoes = [], []

    def enviar_do_aviso(self, aviso_id):
        self.avisos.append(aviso_id)

    def enviar(self, notificacao_id):
        self.notificacoes.append(notificacao_id)


class AparelhosRotasTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.engine, self.fabrica = criar_banco()
        self.session = self.fabrica()
        criar_aluno(self.session, 7)
        criar_aluno(self.session, 8)
        self.app = FastAPI()
        self.app.include_router(aviso_routes.router)
        self.dispatcher = DispatcherFalso()
        self.contexto = {}
        self.app.dependency_overrides[get_session] = lambda: self.session
        self.app.dependency_overrides[get_dispatcher] = lambda: self.dispatcher
        self.app.dependency_overrides[get_current_user] = lambda: self.contexto
        self.como_aluno(7)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.session.close()
        self.engine.dispose()

    def como_aluno(self, usuario_id, **extra):
        self.contexto.clear()
        self.contexto.update(
            {
                "sub": str(usuario_id),
                "type": "access",
                "role": CargoEnum.ALUNO.value,
                "current_role": CargoEnum.ALUNO.value,
                "current_roles": [CargoEnum.ALUNO.value],
                "current_user_id": usuario_id,
                "current_status": "ativado",
                **extra,
            }
        )

    def como_admin(self):
        self.contexto.clear()
        self.contexto.update(
            {
                "sub": "42",
                "type": "access",
                "role": CargoEnum.ADMINISTRADOR.value,
                "current_role": CargoEnum.ADMINISTRADOR.value,
                "current_roles": [CargoEnum.ADMINISTRADOR.value],
                "current_user_id": 42,
            }
        )

    def _aparelhos(self):
        self.session.expire_all()
        return {
            d.token: (d.usuario_id, d.ativo)
            for d in self.session.query(DispositivoPushORM).all()
        }

    async def test_aluno_registra_o_aparelho(self):
        resposta = await chamar(
            self.app, "POST", "/avisos/notificacoes/dispositivos", {"token": TOKEN_A, "plataforma": "android"}
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["message"], "Aparelho registrado para receber notificações")
        self.assertEqual(resposta.json()["data"]["plataforma"], "android")
        self.assertEqual(self._aparelhos(), {TOKEN_A: (7, True)})

    async def test_registrar_de_novo_nao_duplica_e_reativa(self):
        corpo = {"token": TOKEN_A, "plataforma": "android"}
        await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", corpo)
        await chamar(self.app, "DELETE", "/avisos/notificacoes/dispositivos", {"token": TOKEN_A})
        await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", corpo)

        self.assertEqual(self._aparelhos(), {TOKEN_A: (7, True)})

    async def test_outra_conta_no_mesmo_aparelho_fica_com_o_token(self):
        corpo = {"token": TOKEN_A, "plataforma": "ios"}
        await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", corpo)
        self.como_aluno(8)
        await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", corpo)

        self.assertEqual(self._aparelhos(), {TOKEN_A: (8, True)})

    async def test_validacao_do_token_e_da_plataforma_em_portugues(self):
        casos = [
            ({"token": "abc", "plataforma": "android"}, "Token do aparelho inválido."),
            ({"plataforma": "android"}, "Token do aparelho é obrigatório."),
            ({"token": TOKEN_A, "plataforma": "web"}, "A plataforma deve ser android ou ios."),
            ({"token": TOKEN_A}, "Plataforma é obrigatória."),
        ]
        for corpo, mensagem in casos:
            with self.subTest(corpo):
                resposta = await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", corpo)
                self.assertEqual(resposta.status_code, 422)
                self.assertEqual(resposta.json()["error"]["details"][0]["message"], mensagem)
        self.assertEqual(self._aparelhos(), {})

    async def test_so_aluno_aprovado_com_vinculo_valido_registra(self):
        corpo = {"token": TOKEN_A, "plataforma": "android"}
        casos = {
            "pendente": lambda: self.como_aluno(7, current_status="pendente"),
            "reprovado": lambda: self.como_aluno(7, current_status="rejeitado"),
            "vínculo vencido": lambda: self.como_aluno(7, access_expired=True),
            "administrador": self.como_admin,
        }
        for nome, preparar in casos.items():
            with self.subTest(nome):
                preparar()
                resposta = await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", corpo)
                self.assertEqual(resposta.status_code, 403)
        self.assertEqual(self._aparelhos(), {})

    async def test_remover_desativa_o_aparelho_e_e_idempotente(self):
        await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", {"token": TOKEN_A, "plataforma": "android"})

        primeira = await chamar(self.app, "DELETE", "/avisos/notificacoes/dispositivos", {"token": TOKEN_A})
        segunda = await chamar(self.app, "DELETE", "/avisos/notificacoes/dispositivos", {"token": TOKEN_A})

        self.assertEqual((primeira.status_code, segunda.status_code), (200, 200))
        self.assertEqual(self._aparelhos(), {TOKEN_A: (7, False)})

    async def test_aluno_nao_remove_o_aparelho_de_outra_conta(self):
        await chamar(self.app, "POST", "/avisos/notificacoes/dispositivos", {"token": TOKEN_A, "plataforma": "android"})
        self.como_aluno(8)

        await chamar(self.app, "DELETE", "/avisos/notificacoes/dispositivos", {"token": TOKEN_A})

        self.assertEqual(self._aparelhos(), {TOKEN_A: (7, True)})

    async def test_so_a_publicacao_dispara_o_push_edicao_e_inativacao_nao(self):
        self.como_admin()
        self.app.dependency_overrides[aviso_routes.get_use_case] = lambda: aviso_routes.GerenciarAvisosUseCase(
            aviso_routes.AvisoRepository(self.session)
        )

        criado = await chamar(self.app, "POST", "/avisos", {"titulo": "Aviso Oficial", "descricao": "Comunicado."})
        aviso_id = criado.json()["data"]["id"]
        await chamar(self.app, "PATCH", f"/avisos/{aviso_id}", {"titulo": "Aviso Oficial 2"})
        await chamar(self.app, "DELETE", f"/avisos/{aviso_id}")

        self.assertEqual(self.dispatcher.avisos, [aviso_id])
        self.assertEqual(self.dispatcher.notificacoes, [])


class GatilhoDeRealocacaoTest(unittest.TestCase):
    """Alterar o ônibus ou a rota de quem já tinha lugar gera a notificação do aluno (decisão 4)."""

    DIA = date(2026, 11, 17)

    def setUp(self):
        self.engine, self.fabrica = criar_banco()
        self.session = self.fabrica()
        for usuario_id in (1, 2):
            criar_aluno(self.session, usuario_id)
        self.session.add_all(
            [
                RotaPrincipalORM(id=1, nome="Rota Centro - UFC", horario_saida=time(6), horario_retorno=time(18)),
                RotaPrincipalORM(id=2, nome="Rota Bairro", horario_saida=time(6, 30), horario_retorno=time(18)),
            ]
        )
        for agendamento_id, aluno_id in ((1, 1), (2, 2)):
            self.session.add(
                AgendamentoORM(
                    id=agendamento_id, aluno_id=aluno_id, data=self.DIA, usa_ida=True, usa_volta=True, status="ATIVO"
                )
            )
        self.session.commit()
        self.service = AlocacaoService(self.session)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    @staticmethod
    def _linha(rota_id, onibus, alunos, turno="ida"):
        return {
            "rota_id": rota_id,
            "onibus_id": onibus,
            "motorista_id": 10 + rota_id,
            "turno": turno,
            "alunos": [{"agendamento_id": a, "tipo_lugar": "sentado"} for a in alunos],
        }

    def _confirmar(self, alocacoes):
        self.service._persistir(self.DIA, alocacoes, usuario_executor_id=None)
        self.session.commit()
        return self.service.notificacoes_realocacao

    def _eventos(self):
        self.session.expire_all()
        return self.session.query(NotificacaoORM).filter_by(tipo="realocacao").order_by(NotificacaoORM.id).all()

    def test_primeira_distribuicao_nao_notifica(self):
        ids = self._confirmar([self._linha(1, "ABC1D23", [1, 2])])

        self.assertEqual(ids, [])
        self.assertEqual(self._eventos(), [])

    def test_confirmar_a_mesma_alocacao_de_novo_nao_notifica(self):
        self._confirmar([self._linha(1, "ABC1D23", [1, 2])])

        ids = self._confirmar([self._linha(1, "ABC1D23", [1, 2])])

        self.assertEqual(ids, [])

    def test_mudar_o_onibus_de_um_aluno_notifica_so_ele(self):
        self._confirmar([self._linha(1, "ABC1D23", [1, 2])])

        ids = self._confirmar([self._linha(1, "ABC1D23", [2]), self._linha(2, "XYZ9K87", [1])])

        eventos = self._eventos()
        self.assertEqual(ids, [e.id for e in eventos])
        self.assertEqual([e.destinatario_id for e in eventos], [1])
        self.assertEqual(eventos[0].titulo, "Você foi realocado")
        self.assertEqual(eventos[0].data_referencia, self.DIA)
        self.assertEqual(
            eventos[0].mensagem,
            "Sua viagem de 17/11/2026 foi alterada. Ida: ônibus XYZ9K87, rota Rota Bairro. Toque para ver os detalhes.",
        )

    def test_mudar_so_o_onibus_na_mesma_rota_tambem_notifica(self):
        self._confirmar([self._linha(1, "ABC1D23", [1, 2])])

        self._confirmar([self._linha(1, "QWE5R67", [1, 2])])

        self.assertEqual(sorted(e.destinatario_id for e in self._eventos()), [1, 2])

    def test_ida_e_volta_alteradas_geram_uma_so_notificacao_por_aluno(self):
        self._confirmar(
            [self._linha(1, "ABC1D23", [1], "ida"), self._linha(1, "ABC1D23", [1], "volta")]
        )

        self._confirmar(
            [self._linha(2, "XYZ9K87", [1], "ida"), self._linha(2, "XYZ9K87", [1], "volta")]
        )

        eventos = self._eventos()
        self.assertEqual(len(eventos), 1)
        self.assertIn("Ida: ônibus XYZ9K87, rota Rota Bairro.", eventos[0].mensagem)
        self.assertIn("Volta: ônibus XYZ9K87, rota Rota Bairro.", eventos[0].mensagem)

    def test_aluno_que_nao_tinha_lugar_antes_nao_e_notificado_como_realocado(self):
        self._confirmar([self._linha(1, "ABC1D23", [1])])

        ids = self._confirmar([self._linha(1, "ABC1D23", [1, 2])])

        self.assertEqual(ids, [])


if __name__ == "__main__":
    unittest.main()
