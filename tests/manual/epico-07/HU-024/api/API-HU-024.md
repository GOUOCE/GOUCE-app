# Testes manuais de API — HU-024 — Recebimento de Notificações Push

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Comunicação e Mural de Avisos (EP-007) |
| Funcionalidade | HU-024 — Recebimento de Notificações Push |
| Camada | API |
| Tipo de teste | Funcional manual essencial, integração, autorização, resiliência e confiabilidade — baseado em risco |
| Endpoints | `GET /avisos/notificacoes`, `POST /avisos/notificacoes/dispositivos`, `DELETE /avisos/notificacoes/dispositivos`. Apoio: `POST /avisos`, `PATCH /avisos/{id}`, `DELETE /avisos/{id}` ([HU-023](../../HU-023/api/API-HU-023.md)), `POST /alocacao-diaria/distribuicao` e `GET /alocacao-diaria/minha-viagem` (HU-016 e HU-019), `POST /auth/login`. |
| Base | Implementação nova da HU-024 sobre a `develop` `e30e58834` (que já inclui a HU-023), branch `feat/hu-024-notificacoes-avisos`; substitui o [PR #383](https://github.com/GOUOCE/GOUCE-app/pull/383), que ficou defasado. Migration `91_dispositivos_push`. |
| Planejamento | 25/11/2026, revisado em 02/12/2026 para o build novo (requisitos 7.8 com as decisões do PO da [#539](https://github.com/GOUOCE/GOUCE-app/issues/539), BDD do épico 07) |
| Ambiente | HTTP real `http://localhost:8180`; Docker `atu-hu024`; PostgreSQL 15 em banco novo com a massa `povoar_quixada.py` mais três alunos de apoio; Alembic `91_dispositivos_push` (head única); um processo da API; `America/Fortaleza`. O serviço de mensageria é um **servidor falso** (`pushmock`, porta 8182) que guarda cada requisição recebida, para conferir o conteúdo enviado. |
| Total de casos | 10 |
| Última execução | 02/12/2026, cerca de 12h (America/Fortaleza) — 10/10 concluídos |
| Código executado | `feat/hu-024-notificacoes-avisos` no commit `5e2aba197`, sem alteração fora do repositório |
| Testador | LLM — execução de API; Cauan Ricardo — revisão |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ✅ Concluída | 10 | 10 | 0 | 0 | 0 | 0 |

## Pré-condições

| ID | Descrição |
| --- | --- |
| PC-01 | Build com a HU-023 e a HU-024 (migration `91_dispositivos_push`). Registrar o SHA. |
| PC-02 | API e PostgreSQL reais em stack isolada, com migrations até a head única; leitura de `aviso`, `notificacao`, `notificacao_envio`, `dispositivo_push`, `agendamento` e `alocacao_diaria`. |
| PC-03 | Serviço de mensageria falso na variável `PUSH_EXPO_URL`, que registra as mensagens, responde `DeviceNotRegistered` para token com “morto”, erro para token com “falha” e 503 quando ligado o modo “indisponível”. O envio real (FCM e APNs) só se verifica em aparelho com build nativo ([guia](../../../../../docs/notificacoes-push.md)). |
| PC-04 | Tokens reais por `POST /auth/login`: administrador, alunos aprovados (Maria, João, Lucas), representante (que também é aluno aprovado), aluno pendente, aluno reprovado e aluno com vínculo vencido. |
| PC-05 | Para a realocação: reservas de Maria e João no mesmo dia, distribuição manual confirmada e depois outra que mude o ônibus de Maria. |

## Contrato de referência

- `GET /avisos/notificacoes?apos_id=&limite=`: só **aluno aprovado com vínculo válido**; `403` para os demais perfis e situações. Eventos do mais novo ao mais antigo; `apos_id` inteiro maior ou igual a zero; `limite` de 1 a 50 (padrão 10). Item: `{id, tipo, app_nome, titulo, mensagem, aviso_id, data_referencia, data_criacao}`, com `tipo` `aviso` ou `realocacao`. Os ids são únicos e crescentes para os dois tipos (um só cursor).
- Os eventos ficam na tabela `notificacao`, no banco. Aviso vale para todos os elegíveis; realocação traz o `destinatario_id` e só aparece para ele.
- `POST /avisos/notificacoes/dispositivos` `{token, plataforma}` (`android` ou `ios`; token `ExponentPushToken[...]`): aluno aprovado com vínculo válido registra o aparelho (201). O token é único: se outra conta entra no mesmo aparelho, ele passa para ela. `DELETE` com `{token}` desativa o aparelho da conta (200, idempotente).
- Ao publicar um aviso, e depois da resposta, o dispatcher envia ao serviço de mensageria uma mensagem por aparelho ativo dos alunos elegíveis: `title` = título, `body` = descrição resumida em 180 caracteres, `data` = `{notificacao_id, tipo, aviso_id, data}`, `priority` alta, `ttl` de 7 dias (aviso) ou 1 dia (realocação) e `channelId` `avisos` no Android. Cada envio vira uma linha de `notificacao_envio` (`ENVIADO`, `FALHOU` ou `SEM_DISPOSITIVO`). Editar e inativar não notificam.
- Ao confirmar a distribuição, quem **já tinha lugar** e mudou de ônibus ou de rota recebe uma notificação de realocação (“Você foi realocado”, com o dia, o ônibus e a rota). A primeira distribuição do dia e a confirmação sem mudança não notificam.

## Resumo da execução

| ID | Cenário | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- |
| CT-HU024-API-001 | Publicar um aviso gera o evento e o envio ao serviço de mensageria | Um evento `aviso` com título, mensagem, `aviso_id` e `app_nome`, sem duplicar; mensagem enviada com título, texto, dados de toque, prioridade alta e `ttl`. | ✅ PASSOU | AC-01; passos 7 a 10 do fluxo principal. |
| CT-HU024-API-002 | Destinatários do aviso | Só aluno aprovado com vínculo válido recebe o push e consulta as notificações; pendente, reprovado e vencido recebem 403; administrador 403; sem token 401. | ✅ PASSOU | Decisão 6 do PO (#548). |
| CT-HU024-API-003 | Editar ou inativar não notifica de novo | A contagem de eventos e de pushes não muda; o aviso inativado deixa de ser entregue. | ✅ PASSOU | Decisão 7 do PO. |
| CT-HU024-API-004 | Alteração de alocação notifica somente o aluno afetado | A primeira distribuição e a repetição sem mudança não notificam; ao mudar o ônibus de Maria, só ela recebe, com o dia e o novo ônibus. | ✅ PASSOU | AC-01; decisão 4 do PO. |
| CT-HU024-API-005 | Dados atualizados (RN-009) | Cada troca gera a sua notificação; o ônibus citado é o mesmo de `minha-viagem`. | ✅ PASSOU | AC-06 e RN-009. A primeira tentativa usou um motorista inativo (422) e foi refeita com motorista ativo; não foi defeito do produto. |
| CT-HU024-API-006 | Cursor `apos_id`, limite e validação | Parâmetros inválidos recusados em português; `apos_id` devolve só os posteriores; ordem do mais novo ao mais antigo; a realocação de outro aluno não aparece. | ✅ PASSOU | #549: o cursor único passa por avisos e realocações. |
| CT-HU024-API-007 | Persistência dos eventos | Os eventos sobrevivem ao reinício da API (banco, não memória). | ✅ PASSOU | #550. Vários processos usam o mesmo banco, então a resposta não depende do processo. |
| CT-HU024-API-008 | Acesso e erros da consulta | Sem token e token inválido 401; administrador e aluno pendente 403; representante que é aluno aprovado 200. | ✅ PASSOU | RN-006. |
| CT-HU024-API-009 | Cadastro e remoção do aparelho | Aluno aprovado registra (201) sem duplicar; token inválido e plataforma inválida 422 em português; pendente, reprovado, vencido e administrador 403; sem token 401; troca de conta mantém um só token; aluno não remove aparelho de outra conta; remover é idempotente. | ✅ PASSOU | AC-02 (registro para push nativo). |
| CT-HU024-API-010 | Resiliência e registro do disparo (RNF-014) | Cada envio fica em `notificacao_envio`; `DeviceNotRegistered` desativa o aparelho; falha do provedor e provedor fora do ar não desfazem a publicação e ficam registrados. | ✅ PASSOU | FA-001 só até o servidor de mensageria: a retenção com o aparelho offline é do Firebase e do APNs e se verifica no aparelho ([UI-006](../ui/UI-HU-024.md)). |

## Detalhamento dos casos

#### CT-HU024-API-001 — Publicar um aviso gera o evento e o envio

**Passos:** registrar os aparelhos de Maria, João e Lucas; limpar o registro do serviço de mensageria; publicar “Manutenção na Rota Centro” como administrador; consultar `/avisos/notificacoes?apos_id=<último id>` como Maria; ler o registro do serviço de mensageria.

**Resultado obtido:** 201 “Aviso publicado com sucesso”; um evento `aviso` com `aviso_id` do aviso, título “Manutenção na Rota Centro” e `app_nome` “GOUOCE”. O serviço de mensageria recebeu uma mensagem por aparelho com `title` igual ao título, `body` igual ao texto, `data` `{notificacao_id, tipo: "aviso", aviso_id}`, `priority` `high`, `ttl` 604800 e `channelId` `avisos`. Status: ✅ PASSOU.

#### CT-HU024-API-002 — Destinatários do aviso

**Resultado obtido:** o push foi para Maria, João e Lucas. Em `notificacao_envio`: Maria, João e Lucas `ENVIADO`; Juliana (representante que também é aluna aprovada, sem aparelho) `SEM_DISPOSITIVO`; nenhuma linha para o pendente, o reprovado e o vencido. `GET /avisos/notificacoes`: aluno aprovado 200; pendente, reprovado e vencido 403 “Acesso negado”; administrador 403; sem token 401. Status: ✅ PASSOU.

#### CT-HU024-API-003 — Editar ou inativar não notifica de novo

**Resultado obtido:** depois de `PATCH` e `DELETE` no aviso, a contagem de linhas de `notificacao` não mudou, o serviço de mensageria não recebeu nada e a consulta com `apos_id` anterior não devolve o aviso inativado. Status: ✅ PASSOU.

#### CT-HU024-API-004 — Alteração de alocação notifica somente o aluno afetado

**Resultado obtido:** com Maria e João alocados no mesmo ônibus, a primeira confirmação e a segunda, idêntica, não criaram notificação de realocação. Ao mover só Maria para o ônibus `QXD5A82`, foi criada uma notificação `realocacao` com `data_referencia` do dia e o texto “Sua viagem de 04/12/2026 foi alterada. Ida: ônibus QXD5A82, rota Quixadá ➔ Fortaleza (Manhã). Toque para ver os detalhes.”; o push foi só para Maria; João e Lucas continuaram vendo só o aviso. Status: ✅ PASSOU.

#### CT-HU024-API-005 — Dados atualizados (RN-009)

**Resultado obtido:** Maria foi movida para `PNX7K19` e depois para `QXD5A82`. Cada troca gerou uma notificação (ids 9 e 10) citando o ônibus novo, e `minha-viagem` devolveu o mesmo ônibus (`placa`) logo depois de cada uma. Status: ✅ PASSOU.

#### CT-HU024-API-006 — Cursor, limite e validação

**Resultado obtido:** `apos_id=-1` 422 “O identificador de referência deve ser um número inteiro não negativo.”; `apos_id=abc` e `1.5` 422 “Informe um número válido.”; `limite=0` 422 “O limite deve ser um número inteiro de 1 a 50.”; `limite=51` 422 “O valor informado excede o limite máximo permitido (máximo 50).”; `limite=1`, `limite=50` e `apos_id=0` 200. Ordem do mais novo ao mais antigo; `apos_id` devolve só os posteriores. A realocação de Maria não aparece para Lucas. Status: ✅ PASSOU.

#### CT-HU024-API-007 — Persistência dos eventos

**Resultado obtido:** depois de reiniciar o contêiner da API, a consulta de Lucas devolveu exatamente os mesmos ids de antes. Status: ✅ PASSOU.

#### CT-HU024-API-008 — Acesso e erros da consulta

**Resultado obtido:** sem token 401; token inválido 401; administrador 403; aluno pendente 403 “Acesso negado”; representante que também é aluno aprovado 200. `POST /avisos/notificacoes/dispositivos` sem token 401. Status: ✅ PASSOU.

#### CT-HU024-API-009 — Cadastro e remoção do aparelho

**Resultado obtido:** aluno aprovado 201 e segundo registro do mesmo token sem duplicar; pendente, reprovado, vencido e administrador 403; token `abc` 422 “Token do aparelho inválido.”; plataforma `web` 422 “A plataforma deve ser android ou ios.”; sem token 401. Token registrado por Maria e depois por João: uma só linha, agora de João. Maria não consegue remover o aparelho de João (continua ativo); João remove (200) e remove de novo (200), com o aparelho desativado. Status: ✅ PASSOU.

#### CT-HU024-API-010 — Resiliência e registro do disparo

**Resultado obtido:** com um aparelho “morto” de Maria e um “falha” de João, a publicação respondeu 201; o aparelho morto foi desativado (`DeviceNotRegistered`); as duas falhas ficaram como `FALHOU` em `notificacao_envio`. Com o serviço de mensageria respondendo 503, a publicação respondeu 201, o aviso está no mural e os envios ficaram `FALHOU` com “O serviço de mensageria respondeu 503.”. Totais no banco depois da suíte: 10 notificações e 25 envios (15 `ENVIADO`, 6 `FALHOU`, 4 `SEM_DISPOSITIVO`). Status: ✅ PASSOU.

## Rastreabilidade

| Critério/regra | Casos |
| --- | --- |
| AC-01 — disparo por aviso e por alteração de alocação | API-001, API-004 |
| AC-02 e AC-04 — push com o app fechado e retenção offline | API-009, API-010 (serviço); UI-005 e UI-006 (aparelho) |
| AC-03 — dados para abrir a tela correta | API-001, API-004 (`data` da mensagem) |
| AC-06 / RN-009 — dados atualizados | API-005 |
| Decisões 4, 6 e 7 do PO | API-004, API-002, API-003 |
| RNF-014 — confiabilidade | API-007, API-010 |

## Defeitos encontrados

Nenhum defeito do produto nesta execução. Os defeitos da execução de 25/11/2026 sobre o PR #383 ([#548](https://github.com/GOUOCE/GOUCE-app/issues/548), [#549](https://github.com/GOUOCE/GOUCE-app/issues/549), [#550](https://github.com/GOUOCE/GOUCE-app/issues/550)) estão corrigidos neste build (CT-002, CT-006 e CT-007).

## Limites desta execução

- O envio real pelo Firebase e pelo APNs, a exibição com o aplicativo fechado e a retenção com o aparelho offline só se verificam em aparelho físico com build de desenvolvimento e credenciais; aqui o serviço de mensageria é um servidor falso. Ver o [guia de configuração](../../../../../docs/notificacoes-push.md) e os casos de UI 005 e 006.
- Não foi medida a latência do Expo Push, nem a entrega de recibos (`getReceipts`): o app trata apenas o resultado imediato do envio.
