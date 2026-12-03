"""Persistência e consulta de comunicados do Mural de Avisos (HU-023)."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.modulos.avisos.infrastructure.services.notificacao_push_service import (
    NotificacaoPushService,
)
from src.modulos.avisos.model.entities.aviso import AvisoORM
from src.shared.infrastructure.audit_model import LogAuditoriaORM


class AvisoRepository:
    """Repository SQLAlchemy para a entidade AvisoORM."""

    def __init__(self, session: Session):
        self.session = session

    def criar(self, titulo: str, descricao: str, autor_id: int) -> dict:
        """Cria um novo aviso e registra o log de auditoria na mesma transação."""
        titulo_limpo = titulo.strip()
        descricao_limpa = descricao.strip()
        try:
            aviso = AvisoORM(
                titulo=titulo_limpo,
                descricao=descricao_limpa,
                autor_id=autor_id,
            )
            self.session.add(aviso)
            self.session.flush()
            self._registrar_auditoria(
                usuario_id=autor_id,
                acao="CRIAR",
                aviso_id=aviso.id,
                valor_anterior=None,
                valor_novo=titulo_limpo,
            )
            # O evento de notificação nasce junto com o aviso, no banco (HU-024).
            NotificacaoPushService(self.session).registrar_aviso(
                aviso_id=aviso.id,
                titulo=titulo_limpo,
                descricao=descricao_limpa,
            )
            self.session.commit()
            self.session.refresh(aviso)
            return self._serializar(aviso)
        except Exception:
            self.session.rollback()
            raise

    def listar(self, titulo: str | None = None) -> list[dict]:
        """Lista os avisos do mais recente para o mais antigo, com busca opcional por título."""
        query = self.session.query(AvisoORM).filter(AvisoORM.ativo.is_(True))

        termo = titulo.strip() if isinstance(titulo, str) else ""
        if termo:
            # `%`, `_` e `\\` na busca valem como texto, e não como curingas do ilike.
            termo_escapado = (
                termo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            query = query.filter(AvisoORM.titulo.ilike(f"%{termo_escapado}%", escape="\\"))

        avisos = query.order_by(
            AvisoORM.data_criacao.desc(),
            AvisoORM.id.desc(),
        ).all()
        return [self._serializar(aviso) for aviso in avisos]

    def obter_ativo(self, aviso_id: int) -> dict | None:
        aviso = self._buscar_ativo(aviso_id)
        return self._serializar(aviso) if aviso else None

    def atualizar(
        self,
        aviso_id: int,
        usuario_id: int,
        titulo: str | None = None,
        descricao: str | None = None,
    ) -> dict | None:
        """Edita um aviso ativo e audita a alteração; não gera nova notificação (HU-024)."""
        try:
            aviso = self._buscar_ativo(aviso_id)
            if aviso is None:
                return None
            anterior = aviso.titulo
            if titulo is not None:
                aviso.titulo = titulo.strip()
            if descricao is not None:
                aviso.descricao = descricao.strip()
            aviso.data_atualizacao = datetime.now(timezone.utc)
            self._registrar_auditoria(
                usuario_id=usuario_id,
                acao="EDITAR",
                aviso_id=aviso.id,
                valor_anterior=anterior,
                valor_novo=aviso.titulo,
            )
            self.session.commit()
            self.session.refresh(aviso)
            return self._serializar(aviso)
        except Exception:
            self.session.rollback()
            raise

    def inativar(self, aviso_id: int, usuario_id: int) -> dict | None:
        """Soft delete: o aviso fica no banco, inativo, e sai do mural (AC-05)."""
        try:
            aviso = self._buscar_ativo(aviso_id)
            if aviso is None:
                return None
            aviso.ativo = False
            aviso.data_atualizacao = datetime.now(timezone.utc)
            self._registrar_auditoria(
                usuario_id=usuario_id,
                acao="INATIVAR",
                aviso_id=aviso.id,
                valor_anterior="ativo",
                valor_novo="inativo",
            )
            self.session.commit()
            self.session.refresh(aviso)
            return self._serializar(aviso)
        except Exception:
            self.session.rollback()
            raise

    def _buscar_ativo(self, aviso_id: int) -> AvisoORM | None:
        return (
            self.session.query(AvisoORM)
            .filter(AvisoORM.id == aviso_id, AvisoORM.ativo.is_(True))
            .first()
        )

    def _registrar_auditoria(
        self,
        usuario_id: int,
        acao: str,
        aviso_id: int,
        valor_anterior: str | None,
        valor_novo: str | None,
    ) -> None:
        self.session.add(
            LogAuditoriaORM(
                usuario_id=usuario_id,
                acao=acao,
                entidade="aviso",
                entidade_id=aviso_id,
                valor_anterior=valor_anterior,
                valor_novo=valor_novo,
            )
        )

    @staticmethod
    def _serializar(aviso: AvisoORM) -> dict:
        return {
            "id": aviso.id,
            "titulo": aviso.titulo,
            "descricao": aviso.descricao,
            "conteudo": aviso.descricao,
            "autor_id": aviso.autor_id,
            "data_criacao": aviso.data_criacao,
            "data_atualizacao": aviso.data_atualizacao,
            "ativo": bool(aviso.ativo),
        }
