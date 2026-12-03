# Confirmar a distribuição do dia ao mesmo tempo devolve erro 500 em parte das chamadas

| Campo | Valor |
|---|---|
| **Tipo** | Bug funcional (concorrência) |
| **Severidade** | 🟡 Média |
| **Ambiente** | `develop` `bcfe8e4f3`, stack isolada, `http://localhost:8160` |
| **Caso relacionado** | `CT-HU016-API-007` (confirmação) e Critério de Sucesso 1 |
| **Documentação** | [Critérios de Sucesso — README](../README.md#1-teste-de-estresse-de-capacidade) |
| **Issue relacionada** | [#586](https://github.com/GOUOCE/GOUCE-app/issues/586) |

---

### Pré-condição

Administrador autenticado. 60 reservas ativas no mesmo dia e 1 ônibus (46 lugares). Prévia de `GET /alocacao-diaria/distribuicao-automatica` já obtida.

### Passos para reproduzir

1. Montar o corpo de confirmação a partir da prévia (`modo: "automatico"`).
2. Enviar `POST /alocacao-diaria/distribuicao` **5 vezes ao mesmo tempo** (dois administradores clicando em "Confirmar", ou duplo clique).
3. Conferir os status e as linhas gravadas.

### ✅ Resultado esperado

Uma confirmação vence (201) e as demais são atendidas de forma controlada: ou também 201 (a distribuição é substituída com o mesmo conteúdo) ou um 409 com mensagem clara. Nunca 500.

### ❌ Resultado obtido

Status nas 2 execuções: `[500, 500, 201, 500, 201]` (cenário A) e `[500, 201, 500, 201, 201]` (cenário B). No log da API:

```
sqlalchemy.exc.IntegrityError: (psycopg2.errors.UniqueViolation)
duplicate key value violates unique constraint "uq_alocacao_diaria_onibus"
```

### ⚠️ Impacto

- O administrador vê "erro interno" ao confirmar, mesmo com a distribuição tendo sido gravada por outra chamada.
- **A capacidade não é violada:** o banco ficou com 46 alocados (0 acima da capacidade) e nenhum aluno duplicado. O defeito é o tratamento do conflito, não a integridade.

### Causa aparente

`AlocacaoService.persist` apaga as linhas do dia e regrava; duas chamadas concorrentes colidem na restrição única `uq_alocacao_diaria_onibus (data, onibus_id, turno)` e o `IntegrityError` não é capturado.

### Critérios de aceite

- 5 confirmações simultâneas do mesmo dia: nenhuma 5xx; ocupação final igual à da prévia.
- Reexecutar `estresse_capacidade.py`: verificação C-01 passa.

### 📎 Evidência

Reproduzido em 02/12/2026, ambiente local isolado. Detalhe nos JSONs de [evidencias/](../evidencias/) (verificação `C-01`).
