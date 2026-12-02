# A API deixa de responder (mais de 60 s) quando cerca de 60 requisições chegam ao mesmo tempo

| Campo | Valor |
|---|---|
| **Tipo** | Bug de desempenho / escalabilidade (RNF-001) |
| **Severidade** | 🟠 Alta |
| **Ambiente** | `develop` `bcfe8e4f3`, stack isolada (1 contêiner da API, 1 worker uvicorn, PostgreSQL 15), `http://localhost:8160` |
| **Caso relacionado** | Critério de Sucesso 3 (resposta < 3 s) e teste de estresse de 60 alunos |
| **Documentação** | [Critérios de Sucesso — README](../README.md#3-tempo-de-resposta-rnf-001-até-3-s) |
| **Issue relacionada** | [#585](https://github.com/GOUOCE/GOUCE-app/issues/585) |

---

### Pré-condição

Stack da `develop` com banco novo e 60 alunos aprovados (`estresse_capacidade.py` cria a massa). Cada aluno com token válido. Reproduz também com qualquer rota autenticada que abra sessão de banco.

### Passos para reproduzir

1. Fazer login dos 60 alunos e guardar os tokens.
2. Disparar **ao mesmo tempo** (60 threads) `GET /transporte/agendamentos/meus`, um por aluno.
3. Medir o tempo de cada resposta. O mesmo ocorre com `POST /transporte/agendamentos` e com listagens do administrador feitas durante a rajada.
4. Repetir com 40, 41 e 50 simultâneas para achar o ponto de ruptura.

### ✅ Resultado esperado

Todas respondem em até 3 s (RNF-001), ainda que mais devagar do que com uma só requisição. Nenhuma fica pendurada.

### ❌ Resultado obtido

| Simultâneas | Reservas (`POST /transporte/agendamentos`) | Observação |
| --- | --- | --- |
| 40 | todas 200, total 1,5 s | ✅ |
| 41 | todas 200, total 1,0 s | ✅ |
| 50 | todas 200, total 1,1 s | ✅ |
| **60** | **p50 = 61 s, algumas sem resposta em 150 s** (status 0 no cliente) | ❌ |

`GET /transporte/agendamentos/meus` com 60 simultâneas: p50 de **45 s** (limite do teste), com timeouts. Uma requisição sozinha leva ~30 ms. A API **se recupera sozinha** depois da rajada (login em 80 ms logo em seguida). Durante a falha o PostgreSQL mostrou **15 conexões `idle in transaction`**, exatamente o teto do pool padrão do SQLAlchemy (5 + 10 de overflow).

### ⚠️ Impacto

- No horário de pico (muitos alunos reservando ou abrindo a agenda juntos) a API pára de responder por dezenas de segundos, e o app mostra erro de tempo esgotado.
- Quebra o RNF-001 e o critério "resposta < 3 s" justamente na situação de estresse.
- Reservas abandonadas pelo cliente ainda são processadas depois pelo servidor, então o aluno pode tentar de novo e receber 409 "Já existe agendamento ativo para este dia".

### Causa aparente

`backend/src/shared/infrastructure/db.py:13` cria o engine sem dimensionar o pool: `create_engine(DATABASE_URL, pool_pre_ping=True)`, ou seja, `pool_size=5`, `max_overflow=10` e `pool_timeout=30`.

**Teste de confirmação** (feito só no worktree de teste e revertido): com `pool_size=30, max_overflow=60`, as mesmas **60 `GET /meus` simultâneas responderam em 1,2 a 1,9 s** (p50 0,8–1,5 s, todas 200), contra 45 s e timeouts com o pool padrão. A causa exata (sessões presas esperando uma thread livre) merece investigação; o dimensionamento do pool resolve o sintoma.

### Critérios de aceite

- 60 requisições simultâneas de reserva e de consulta respondem em até 3 s, todas com 2xx.
- Nenhuma conexão `idle in transaction` fica retida depois da rajada.
- Reexecutar `estresse_capacidade.py` (cenários A e B): verificações E-01 e T-05 passam.

### 📎 Evidência

Reproduzido em 02/12/2026 na `develop` `bcfe8e4f3`, ambiente local isolado. Números por requisição em [evidencias/](../evidencias/) (`tempos_ms`) e no [README](../README.md).
