import os
import unittest

os.environ.setdefault("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/gouce_test")

from main import app  # noqa: E402


@app.get("/__teste_erro_interno_nao_tratado")
async def _rota_que_estoura():
    raise RuntimeError("falha inesperada")


async def _get(path: str, origin: str):
    resposta = {"headers": {}}
    enviado = False

    async def receive():
        nonlocal enviado
        if enviado:
            return {"type": "http.disconnect"}
        enviado = True
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(mensagem):
        if mensagem["type"] == "http.response.start":
            resposta["status"] = mensagem["status"]
            resposta["headers"] = {k.decode().lower(): v.decode() for k, v in mensagem["headers"]}
        elif mensagem["type"] == "http.response.body":
            resposta["body"] = resposta.get("body", b"") + mensagem.get("body", b"")

    escopo = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [(b"origin", origin.encode()), (b"host", b"testserver")],
        "client": ("127.0.0.1", 1234),
        "server": ("testserver", 80),
    }
    await app(escopo, receive, send)
    return resposta


class ErroInternoComCorsTest(unittest.IsolatedAsyncioTestCase):
    async def test_erro_nao_tratado_responde_500_em_json_com_cabecalho_cors(self):
        # Issue #558: sem isso o navegador mostrava "erro de conexão" em vez do erro de servidor.
        resposta = await _get("/__teste_erro_interno_nao_tratado", "http://localhost:3000")

        self.assertEqual(resposta["status"], 500)
        self.assertEqual(resposta["headers"].get("content-type"), "application/json")
        self.assertIn(b"Erro interno do servidor", resposta["body"])
        self.assertIn("access-control-allow-origin", resposta["headers"])


if __name__ == "__main__":
    unittest.main()
