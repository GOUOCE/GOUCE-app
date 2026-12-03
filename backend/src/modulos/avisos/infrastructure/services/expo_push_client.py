"""Cliente do serviço de mensageria (Expo Push) usado nas notificações push (HU-024).

O Expo Push Service recebe a mensagem da API e a entrega ao aparelho pelo Firebase Cloud
Messaging (Android) ou pelo APNs (iOS). Se o aparelho estiver sem conexão, o serviço de
mensageria retém a mensagem e a entrega quando ele voltar (FA-001, RNF-014).
"""
import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

URL_PADRAO = "https://exp.host/--/api/v2/push/send"
LOTE_MAXIMO = 100  # limite do Expo por requisição


class PushProviderError(Exception):
    """O serviço de mensageria não respondeu como esperado."""


def push_habilitado() -> bool:
    """`PUSH_HABILITADO=false` desliga o envio (ambientes sem acesso ao serviço de mensageria)."""
    return os.getenv("PUSH_HABILITADO", "true").strip().lower() not in {"0", "false", "nao", "não"}


class ExpoPushClient:
    def __init__(
        self,
        url: str | None = None,
        access_token: str | None = None,
        timeout: float | None = None,
    ):
        self.url = url or os.getenv("PUSH_EXPO_URL") or URL_PADRAO
        self.access_token = access_token or os.getenv("EXPO_ACCESS_TOKEN") or None
        self.timeout = timeout or float(os.getenv("PUSH_TIMEOUT_SEGUNDOS", "10"))

    def enviar(self, mensagens: list[dict]) -> list[dict]:
        """Envia as mensagens e devolve um resultado por mensagem, na mesma ordem.

        Cada resultado é `{"status": "ok", "id": ...}` ou
        `{"status": "error", "message": ..., "details": {...}}`.
        """
        resultados: list[dict] = []
        for inicio in range(0, len(mensagens), LOTE_MAXIMO):
            lote = mensagens[inicio : inicio + LOTE_MAXIMO]
            resultados.extend(self._enviar_lote(lote))
        return resultados

    def _enviar_lote(self, lote: list[dict]) -> list[dict]:
        cabecalhos = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if self.access_token:
            cabecalhos["Authorization"] = f"Bearer {self.access_token}"
        requisicao = urllib.request.Request(
            self.url,
            data=json.dumps(lote).encode("utf-8"),
            headers=cabecalhos,
            method="POST",
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=self.timeout) as resposta:  # noqa: S310
                corpo = json.loads(resposta.read().decode("utf-8"))
        except urllib.error.HTTPError as erro:
            raise PushProviderError(f"O serviço de mensageria respondeu {erro.code}.") from erro
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as erro:
            raise PushProviderError(f"Falha ao falar com o serviço de mensageria: {erro}") from erro

        dados = corpo.get("data") if isinstance(corpo, dict) else None
        if not isinstance(dados, list) or len(dados) != len(lote):
            raise PushProviderError("Resposta inesperada do serviço de mensageria.")
        return dados
