"""Notificações do aluno (HU-024), guardadas no banco.

Antes os eventos ficavam numa fila em memória do processo (perdida no reinício e diferente
em cada processo) e o cursor misturava ids de aviso e de realocação. Agora cada evento é uma
linha de `notificacao`, com `id` único e crescente para todos os tipos.
"""
from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.modulos.avisos.model.entities.aviso import AvisoORM, NotificacaoORM

APP_NOME_NOTIFICACAO = "GOUOCE"
TIPO_AVISO = "aviso"
TIPO_REALOCACAO = "realocacao"
LIMITE_MIN, LIMITE_MAX = 1, 50


class NotificacaoPushService:
    """Registra e consulta os eventos de notificação no PostgreSQL."""

    def __init__(self, session: Session):
        self.session = session

    def registrar_aviso(self, aviso_id: int, titulo: str, descricao: str) -> NotificacaoORM:
        """Cria o evento de um aviso recém-publicado, na mesma transação do aviso."""
        evento = NotificacaoORM(
            tipo=TIPO_AVISO,
            aviso_id=aviso_id,
            destinatario_id=None,
            titulo=titulo,
            mensagem=descricao,
        )
        self.session.add(evento)
        return evento

    def registrar_realocacao(
        self,
        aluno_id: int,
        numero_onibus: str,
        titulo: str = "Você foi realocado",
    ) -> NotificacaoORM:
        """Cria o evento de realocação, visível só para o aluno afetado."""
        evento = NotificacaoORM(
            tipo=TIPO_REALOCACAO,
            aviso_id=None,
            destinatario_id=aluno_id,
            titulo=titulo.strip() or "Você foi realocado",
            mensagem=(
                f"Seu ônibus para hoje é o ônibus {numero_onibus.strip()}. "
                "Toque para ver os detalhes."
            ),
        )
        self.session.add(evento)
        return evento

    def listar_para_aluno(
        self,
        aluno_id: int,
        apos_id: int | None = None,
        limite: int = 10,
    ) -> list[dict]:
        """Eventos do mais recente ao mais antigo: avisos (para todos) e realocações do aluno."""
        query = self.session.query(NotificacaoORM).filter(
            or_(
                NotificacaoORM.destinatario_id.is_(None),
                NotificacaoORM.destinatario_id == aluno_id,
            )
        )
        # Aviso inativado deixa de ser entregue (AC-05); realocações não têm aviso.
        query = query.filter(
            or_(
                NotificacaoORM.aviso_id.is_(None),
                NotificacaoORM.aviso_id.in_(
                    self.session.query(AvisoORM.id).filter(AvisoORM.ativo.is_(True))
                ),
            )
        )
        if apos_id is not None:
            query = query.filter(NotificacaoORM.id > apos_id)
        itens = (
            query.order_by(NotificacaoORM.id.desc())
            .limit(max(LIMITE_MIN, min(limite, LIMITE_MAX)))
            .all()
        )
        return [self._serializar(item) for item in itens]

    @staticmethod
    def _serializar(evento: NotificacaoORM) -> dict:
        return {
            "id": evento.id,
            "tipo": evento.tipo,
            "app_nome": APP_NOME_NOTIFICACAO,
            "titulo": evento.titulo,
            "mensagem": evento.mensagem,
            "aviso_id": evento.aviso_id,
            "data_criacao": evento.data_criacao,
        }
