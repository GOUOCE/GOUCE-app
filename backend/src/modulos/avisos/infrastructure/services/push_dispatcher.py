"""Disparo das notificações push aos aparelhos dos alunos (HU-024).

Roda depois que o evento (aviso publicado ou realocação) já foi gravado: nunca faz a
publicação ou a distribuição falhar, e cada disparo fica registrado em `notificacao_envio`
com o evento, o aluno destinatário e o resultado (RNF-014).
"""
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.modulos.avisos.infrastructure.services.expo_push_client import (
    ExpoPushClient,
    PushProviderError,
    push_habilitado,
)
from src.modulos.avisos.model.entities.aviso import (
    AvisoORM,
    DispositivoPushORM,
    NotificacaoEnvioORM,
    NotificacaoORM,
)
from src.modulos.usuarios.model.entities.aluno import AlunoORM
from src.modulos.usuarios.model.entities.usuario import UsuarioORM
from src.shared.infrastructure.db import SessionLocal

logger = logging.getLogger(__name__)

# Mesma regra de `verify_student_standard_access`: cadastro aprovado (ou renovação em análise)
# e vínculo dentro da validade. Pendente, reprovado e vínculo vencido não recebem (decisão 6).
STATUS_ELEGIVEIS = {"ativado", "analise_renovacao"}
TAMANHO_MAXIMO_CORPO = 180
TTL_AVISO_SEGUNDOS = 7 * 24 * 3600
TTL_REALOCACAO_SEGUNDOS = 24 * 3600
CANAL_ANDROID = "avisos"


def _normalizar_status(valor) -> str:
    return str(getattr(valor, "value", valor) or "").lower().strip()


def _resumir(texto: str, limite: int = TAMANHO_MAXIMO_CORPO) -> str:
    texto = " ".join((texto or "").split())
    return texto if len(texto) <= limite else texto[: limite - 1].rstrip() + "…"


def alunos_elegiveis(session: Session, ids: list[int] | None = None) -> list[int]:
    """Ids dos alunos que podem receber notificação agora."""
    consulta = (
        session.query(AlunoORM.aluno_id, AlunoORM.status_cadastro, AlunoORM.validade_acesso)
        .join(UsuarioORM, UsuarioORM.id == AlunoORM.aluno_id)
        .filter(UsuarioORM.ativo.is_(True))
    )
    if ids is not None:
        if not ids:
            return []
        consulta = consulta.filter(AlunoORM.aluno_id.in_(ids))
    agora = datetime.now(timezone.utc)
    elegiveis = []
    for aluno_id, status, validade in consulta.all():
        if _normalizar_status(status) not in STATUS_ELEGIVEIS:
            continue
        if validade is not None:
            if validade.tzinfo is None:
                validade = validade.replace(tzinfo=timezone.utc)
            if agora >= validade:
                continue
        elegiveis.append(aluno_id)
    return sorted(elegiveis)


class PushDispatcher:
    """Envia ao serviço de mensageria as notificações já gravadas."""

    def __init__(self, session_factory, client: ExpoPushClient | None = None):
        self.session_factory = session_factory
        self.client = client or ExpoPushClient()

    def enviar_do_aviso(self, aviso_id: int) -> dict:
        """Dispara a notificação do aviso recém-publicado (nunca levanta erro)."""
        try:
            with self.session_factory() as session:
                notificacao_id = session.execute(
                    select(NotificacaoORM.id)
                    .where(NotificacaoORM.aviso_id == aviso_id, NotificacaoORM.tipo == "aviso")
                    .order_by(NotificacaoORM.id.desc())
                ).scalar()
        except Exception:  # noqa: BLE001 - o disparo nunca pode derrubar quem o chamou
            logger.exception("Falha ao localizar a notificação do aviso %s.", aviso_id)
            return {"enviadas": 0, "falhas": 0, "sem_dispositivo": 0}
        if notificacao_id is None:
            return {"enviadas": 0, "falhas": 0, "sem_dispositivo": 0}
        return self.enviar(notificacao_id)

    def enviar(self, notificacao_id: int) -> dict:
        """Dispara uma notificação. Nunca levanta erro: a falha fica registrada e em log."""
        resumo = {"enviadas": 0, "falhas": 0, "sem_dispositivo": 0}
        if not push_habilitado():
            logger.info("Push desligado (PUSH_HABILITADO=false); notificação %s não enviada.", notificacao_id)
            return resumo
        try:
            with self.session_factory() as session:
                self._enviar(session, notificacao_id, resumo)
        except Exception:  # noqa: BLE001 - o disparo nunca pode derrubar quem o chamou
            logger.exception("Falha ao disparar a notificação %s.", notificacao_id)
        return resumo

    def _enviar(self, session: Session, notificacao_id: int, resumo: dict) -> None:
        notificacao = session.get(NotificacaoORM, notificacao_id)
        if notificacao is None:
            return
        if notificacao.aviso_id is not None:
            aviso = session.get(AvisoORM, notificacao.aviso_id)
            if aviso is None or not aviso.ativo:
                return  # aviso inativado antes do envio: não notifica (AC-05)

        if notificacao.destinatario_id is not None:
            destinatarios = alunos_elegiveis(session, [notificacao.destinatario_id])
        else:
            destinatarios = alunos_elegiveis(session)
        if not destinatarios:
            return

        dispositivos = (
            session.query(DispositivoPushORM)
            .filter(
                DispositivoPushORM.usuario_id.in_(destinatarios),
                DispositivoPushORM.ativo.is_(True),
            )
            .order_by(DispositivoPushORM.id)
            .all()
        )
        por_usuario: dict[int, list[DispositivoPushORM]] = {}
        for dispositivo in dispositivos:
            por_usuario.setdefault(dispositivo.usuario_id, []).append(dispositivo)

        for aluno_id in destinatarios:
            if aluno_id not in por_usuario:
                session.add(
                    NotificacaoEnvioORM(
                        notificacao_id=notificacao.id,
                        usuario_id=aluno_id,
                        status="SEM_DISPOSITIVO",
                        detalhe="Nenhum aparelho registrado; o aluno vê o aviso ao abrir o aplicativo.",
                    )
                )
                resumo["sem_dispositivo"] += 1

        if dispositivos:
            mensagens = [self._montar_mensagem(notificacao, d) for d in dispositivos]
            try:
                resultados = self.client.enviar(mensagens)
            except PushProviderError as erro:
                resultados = [
                    {"status": "error", "message": str(erro), "details": {"error": "ProviderError"}}
                ] * len(dispositivos)
            agora = datetime.now(timezone.utc)
            for dispositivo, resultado in zip(dispositivos, resultados):
                if resultado.get("status") == "ok":
                    status, detalhe = "ENVIADO", resultado.get("id")
                    resumo["enviadas"] += 1
                else:
                    status = "FALHOU"
                    detalhe = resultado.get("message") or "Falha no envio."
                    resumo["falhas"] += 1
                    erro = (resultado.get("details") or {}).get("error")
                    if erro == "DeviceNotRegistered":
                        # O aparelho desinstalou o app ou o token expirou: não tenta de novo.
                        dispositivo.ativo = False
                        dispositivo.data_atualizacao = agora
                session.add(
                    NotificacaoEnvioORM(
                        notificacao_id=notificacao.id,
                        usuario_id=dispositivo.usuario_id,
                        dispositivo_id=dispositivo.id,
                        status=status,
                        detalhe=detalhe,
                    )
                )
        session.commit()

    @staticmethod
    def _montar_mensagem(notificacao: NotificacaoORM, dispositivo: DispositivoPushORM) -> dict:
        dados = {
            "notificacao_id": notificacao.id,
            "tipo": notificacao.tipo,
            "aviso_id": notificacao.aviso_id,
        }
        if notificacao.data_referencia is not None:
            dados["data"] = notificacao.data_referencia.isoformat()
        mensagem = {
            "to": dispositivo.token,
            "title": notificacao.titulo,
            "body": _resumir(notificacao.mensagem),
            "data": dados,
            "sound": "default",
            "priority": "high",
            "ttl": TTL_AVISO_SEGUNDOS if notificacao.tipo == "aviso" else TTL_REALOCACAO_SEGUNDOS,
        }
        if dispositivo.plataforma == "android":
            mensagem["channelId"] = CANAL_ANDROID
        return mensagem


def get_dispatcher() -> PushDispatcher:
    """Dependência do FastAPI; os testes a trocam por um dispatcher falso."""
    return PushDispatcher(SessionLocal)
