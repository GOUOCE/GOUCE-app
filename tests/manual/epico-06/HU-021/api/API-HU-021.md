# Testes manuais de API — HU-021 — Registro de Embarque e Frequência

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Frequência e Relatórios Gerenciais (EP-006) |
| Funcionalidade | HU-021 — Registro de Embarque e Frequência |
| Camada | API |
| Tipo de teste | Funcional manual essencial, integração com a lista de embarque, regras de data, escopo por faculdade, integridade e autorização — baseado em risco |
| Endpoints | `PATCH /alocacao-diaria/lista-embarque/frequencia` e `GET /alocacao-diaria/lista-embarque` (e `GET /alocacao-diaria/rotas-do-dia`). Apoio: `POST /alocacao-diaria/distribuicao` (HU-016), HU-013/014 (reservas), `POST /representantes/promover` e cadastros de frota, rotas e motoristas. |
| Base do planejamento | `develop` `ec494a6e` (back da presença do PR #553: `lista_embarque_service.py`, `alocacao_routes.py`, `alocacao_dto.py`, colunas `presenca_*` do agendamento e migration `86_registrar_presenca_hu021`); front do [PR #554](https://github.com/GOUOCE/GOUCE-app/pull/554), branch `feature/hu-021-registro-embarque-frequencia`, commit `4d764886`, ainda aberto |
| Branch de planejamento | `test/planejamento-api-ui-hu-021`, com entrega para `develop` |
| Revisão do planejamento | 30/11/2026 — requisitos 7.7.1 (HU-021), BDD `HU-021.feature` e leitura do código da `develop` |
| Ambiente | HTTP real `http://127.0.0.1:8121`; develop `5615e10deaf52cd3728f741c3215a7fb020b3dd4`; stack `atu-qa-hu021`, PostgreSQL 15.17, banco `hu021_qa`, Alembic `88_create_avisos`; `America/Fortaleza` |
| Total de casos | 11 |
| Última execução | 30/11/2026 — `test/execucao-api-hu-021`, criada da develop atualizada |
| Testador | LLM — execução de API; Cauan Ricardo — revisão |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Executada com pendências específicas | 11 | 7 | 0 | 4 | 0 | 0 |

## Pré-condições

| ID | Descrição |
| --- | --- |
| PC-01 | API e PostgreSQL reais em stack isolada, com as migrations da `develop` até a head `87_indice_relatorio_transporte`. Registrar URL, SHA, data/fuso e acesso de leitura às tabelas `agendamento` (colunas `presenca_status`, `presenca_registrada_em` e `presenca_registrada_por`), `alocacao_diaria`, `alocacao_aluno` e `log_auditoria`. Sem `create_all` nem mock no lugar da integração HTTP. [Guia](README.md). |
| PC-02 | Tokens reais: administrador (seed `admin@gouce.app`); representante R1 da UFC e R2 da IFCE (promovidos pela API da HU-030); alunos A, B, C, E, F da UFC e D e G da IFCE aprovados e com vínculo válido; aluno sem permissão administrativa; representante revogado. Credenciais fora do Git. |
| PC-03 | Cadastros pela API administrativa: IES UFC e IFCE; **P1 Rota Centro - UFC** e **P2 Rota Campo - IFCE** (cada uma atende a própria IES na ida e na volta); ônibus **V1 `ABC1D23`** (3 assentos e 2 em pé), **V2 `DEF4G56`** (2 e 1) e **V3 `HIJ7K89`** (4 e 0); motoristas M1, M2 e M3 ativos. |
| PC-04 | **T = hoje** (data local do servidor, `America/Fortaleza`); anotar a data, a hora e o fuso. A chamada só vale em T (RN-014) e a API da HU-013 só aceita reservas a partir de D+1: criar as reservas e a distribuição para D+1 e executar no dia seguinte, ou, no banco isolado, mover a data do agendamento e da alocação para T (fixture documentada no caso). Usar a mesma técnica para ontem (T-1) e amanhã (T+1). Sem alterar o relógio do host. |
| PC-05 | Massa base em T: P1 com A, B (ida e volta), C e E; P2 com D e G; distribuição confirmada pela API da HU-016 (V1/M1 em P1 ida, V3/M3 em P1 volta e V2/M2 em P2 ida). Registrar o mapa de ids de agendamento, de aluno e de alocação. Sem rodízio configurado (HU-020). |
| PC-06 | Antes de cada caso, devolver os agendamentos de T a `presenca_status = 'PENDENTE'` (e `presenca_registrada_em` e `presenca_registrada_por` nulos) no banco isolado, registrando a limpeza no caso; conferir sempre o banco em nova conexão depois de cada PATCH. |

## Contrato de referência

- Lista: `GET /alocacao-diaria/lista-embarque?data=&rota_id=&turno=` (administrador e representante) devolve `alunos` com `status_presenca` (`PENDENTE`, `PRESENTE` ou `FALTA`), `total_presentes`, `total_faltas`, `total_pendentes`, `somente_leitura` (verdadeiro quando a data não é hoje), `ultima_sincronizacao` e `indicador_sincronizacao`. O representante vê só os trechos da própria faculdade.
- Registro: `PATCH /alocacao-diaria/lista-embarque/frequencia` com `data`, `rota_id`, `agendamento_id` e `status_presenca` (`PRESENTE` ou `FALTA`) responde 200 com `agendamento_id`, `status_presenca` e `presenca_registrada_em`; grava `presenca_status`, `presenca_registrada_em` e `presenca_registrada_por` no agendamento.
- Recusas: `LISTA_EMBARQUE_ERRO` com 422 (data diferente de hoje, agendamento sem alocação ativa na rota e na data) e 403 (representante de outra faculdade, sem vínculo ativo ou sem faculdade); 403 “Acesso negado” para aluno e 401 sem token. Status fora de `PRESENTE` e `FALTA` e campos malformados vêm da validação do FastAPI com 422.
- Banco: a presença é uma coluna do **agendamento** (um valor por reserva, não por trecho); `PENDENTE` é o padrão e nenhum processo muda o status sozinho.

## Resumo da execução

Todas as chamadas usam o token indicado em cada caso. Os códigos HTTP refletem o contrato analisado; as regras vêm dos requisitos (seção 7.7.1), do BDD e das decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537). Os pontos em que os requisitos são omissos estão marcados como esperado inferido para confirmação com o PO.

### Seção A — Lista do dia e escopo

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-API-001 | Lista do dia: status inicial neutro, totais e escopo por faculdade | Massa base em T; GET da lista da P1 com R1, com R2 e com o administrador; aluno G da IFCE alocado em P1 na volta. | R1 vê só os alunos da UFC, todos `PENDENTE`, com totais 0/0/N; R2 e o administrador veem o que lhes cabe. | ✅ PASSOU | BDD: opções, status inicial, escopo; risco: um status único por reserva. |

### Seção B — Registro da presença

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-API-002 | Registrar Presente e Falta, corrigir e persistir | R1 marca PRESENTE para A e FALTA para B e corrige B para PRESENTE; o administrador marca FALTA para C; repetir o mesmo status. | 200 com o status e a data/hora; banco com `presenca_status`, `presenca_registrada_em` e `presenca_registrada_por`; a lista reflete e os totais mudam. | ✅ PASSOU | BDD: presente, falta, correção, administrador altera; AC-02, AC-03 e AC-06. |

### Seção C — Regras de data, status e integridade

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-API-003 | Validação do status e do corpo da requisição | `PRESENTE`, `FALTA`, `ATRASADO`, `PENDENTE`, `presente` (minúsculas), vazio e ausente; `agendamento_id` e `rota_id` 0, `-1` e texto; `data` `2026-02-30`, `15-12-2026` e ausente; corpo vazio e JSON inválido. | Só PRESENTE e FALTA gravam; os demais respondem 422 sem erro 500 e sem alterar o banco. | ✅ PASSOU | BDD: API valida o status; risco: voltar a Pendente não é possível. |
| CT-HU021-API-004 | Restrição de data: somente o dia exato da viagem (RN-014) | PATCH para T-1, T e T+1 com R1 e com o administrador; GET da lista de T-1 e T+1; registro perto da meia-noite local. | 422 para ontem e amanhã, inclusive para o administrador; hoje aceito; as listas de outras datas trazem `somente_leitura` verdadeiro. | ⚠️ PARCIAL | Risco de leitura: a data de hoje é a do servidor (`date.today()`). |
| CT-HU021-API-005 | Agendamentos que não podem ser marcados: fora da rota, de outra faculdade, cancelado, inexistente | PATCH com agendamento de P2 usando `rota_id` de P1; aluno da IFCE com R1; reserva cancelada; agendamento ATIVO sem alocação; id inexistente `999999`; trecho de volta com a rota da ida. | 422 e 403 com as mensagens do código; nada gravado. | ✅ PASSOU | BDD: não alocado na rota, de outra faculdade, cancelado. |
| CT-HU021-API-006 | Presença é por reserva: aluno com ida e volta, faculdades distintas e rotas diferentes | B com ida e volta na UFC (P1); aluno H com ida na UFC (P1) e volta na IFCE (P2); R1 e R2 marcam o mesmo aluno; marcar na lista da ida e consultar a lista da volta. | O status deve valer para o trecho/rota marcado; o aluno com dois trechos não pode ter a marcação de um sobrescrita pelo outro. | ⚠️ PARCIAL | Risco de leitura: `presenca_status` é uma coluna do agendamento, compartilhada entre ida, volta e faculdades. |
| CT-HU021-API-007 | Aluno sem check-in continua Pendente e cancelamento depois do check-in (RN-005) | Pendente: reservas de ontem (T-1) sem marcação, consultadas hoje; cancelamento: A marcado PRESENTE e depois cancelado pela HU-014; C cancelado antes de qualquer marcação. | Pendente não vira Falta sozinho e não conta como presença; o cancelado sai da lista e dos totais e não pode mais ser marcado. | ✅ PASSOU | Decisão do PO (#537, item 1); BDD: aluno que cancelou deixa de aparecer; RN-005. |
| CT-HU021-API-008 | Marcações simultâneas e histórico da correção | A marcado PRESENTE pelo representante e FALTA pelo administrador ao mesmo tempo; duas marcações iguais enviadas juntas; corrigir o status cinco vezes seguidas; conferir `log_auditoria`. | Sem erro 500, status final válido e consistente com a última gravação; todas as marcações deixam rastro. | ⚠️ PARCIAL | Risco de leitura: o último registro sobrescreve autor e instante e não há histórico nem auditoria da correção. |

### Seção D — Acompanhamento e acesso

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-API-009 | Acompanhamento em tempo real: o administrador vê as marcações do representante | R1 marca A, B e C; o administrador consulta a lista da rota logo depois, com e sem `turno`; medir o tempo; consultar `ultima_sincronizacao` e `indicador_sincronizacao` duas vezes. | A lista do administrador mostra o status e os totais atualizados imediatamente; resposta em até 3 s. | ✅ PASSOU | BDD: painel do administrador reflete as marcações; AC-05; risco: o indicador diz sempre “Atualizado agora”. |
| CT-HU021-API-010 | Data sem viagens e rota sem alunos | Fim de semana ou feriado sem reservas; dia útil sem distribuição; rota sem alunos em um dia com distribuição; administrador e R1; `rotas-do-dia` desses dias. | Mensagem “Não há registros de viagens ou agendamentos para a data selecionada.” e total 0, sem erro. | ⚠️ PARCIAL | BDD: data sem viagens para o administrador e o representante; AC-04 e FA-004. |
| CT-HU021-API-011 | Autenticação e perfis sem acesso ao registro de presença | PATCH e GET da lista sem token, com token inválido, aluno, representante de outra faculdade, representante revogado ou sem faculdade e administrador (controle). | 401 sem credencial válida; 403 para aluno e representante sem vínculo ou de outra faculdade; administrador com acesso; nada gravado. | ✅ PASSOU | BDD: API nega o registro para aluno e representante de outra faculdade; sem token 401. |

## Detalhamento dos casos

### Seção A — Lista do dia e escopo

#### CT-HU021-API-001 — Lista do dia: status inicial neutro, totais e escopo por faculdade

**Técnica/tipo:** Partição por perfil (representante UFC, representante IFCE, administrador) e por estado (pendente); consistência com o banco (RN-015).

**Dados de entrada:** `GET /alocacao-diaria/lista-embarque?data=<T>&rota_id=<P1>` com os tokens de R1, R2 e administrador; uma variação com `turno=ida` e outra com `turno=volta`. A (ida), B (ida e volta), C (ida), E (ida), G da IFCE (volta, alocado em P1 por fixture) e a reserva cancelada de F.

**Passos**

1. Contar no banco as alocações ativas de P1 em T e os `presenca_status` (todos `PENDENTE`).
2. Consultar a lista com R1, R2 e o administrador e guardar HTTP e corpo.
3. Comparar `alunos`, `status_presenca`, `total_presentes`, `total_faltas`, `total_pendentes` e `somente_leitura` com o banco.
4. Repetir com `turno=ida` e `turno=volta`; conferir que F (reserva cancelada) não aparece.

**Resultado esperado**

- HTTP 200; todos os alunos com `status_presenca` `PENDENTE` (nunca `FALTA` por padrão, AC-07), `total_presentes` 0, `total_faltas` 0 e `total_pendentes` igual ao número de alunos listados; `somente_leitura` falso em T.
- R1 vê somente alunos com trecho da UFC; o aluno G (IFCE) não aparece para R1; R2 vê só os trechos da IFCE; o administrador vê todos os trechos da rota (RN-015).
- Com filtro de turno os totais refletem só a lista filtrada; o aluno com reserva cancelada não entra na lista nem nos totais (RN-005).
- Cada aluno traz os campos de ônibus, motorista e trecho já conhecidos da HU-018 sem expor dados da outra faculdade; se aparecerem, registrar a referência à #481.

**Resultado obtido**

- Nove consultas reais (administrador, R1/UFC e R2/IFCE; sem turno, ida e volta) retornaram 200. Todos os alunos iniciaram PENDENTE, totais 0/0/N e somente_leitura:false. R1 viu somente A/B/C/E da UFC; R2 viu G/IFCE na volta da P1; administrador viu os cinco. F cancelado não apareceu. Os filtros de turno ocultaram os campos do outro trecho, e os GETs não alteraram as seis tabelas conferidas. A fixture de G alocado em P1 foi aplicada conforme PC-05.
- Status: ✅ Passou.

---

### Seção B — Registro da presença

#### CT-HU021-API-002 — Registrar Presente e Falta, corrigir e persistir

**Técnica/tipo:** Transição de estado (PENDENTE → PRESENTE/FALTA → PRESENTE) e persistência verificada no banco (RNF-012).

**Dados de entrada:** PATCH com `data` T, `rota_id` de P1, o `agendamento_id` de cada aluno e `status_presenca`; R1 e administrador; repetição do mesmo status e correção FALTA→PRESENTE.

**Passos**

1. Registrar PRESENTE para A com R1 e guardar HTTP e corpo; consultar o banco e a lista.
2. Registrar FALTA para B, depois PRESENTE para B (correção); comparar `presenca_registrada_em` antes e depois.
3. Registrar FALTA para C com o administrador e conferir `presenca_registrada_por`.
4. Repetir PRESENTE para A e conferir que o resultado continua consistente; consultar os totais da lista.

**Resultado esperado**

- HTTP 200 com `agendamento_id`, `status_presenca` e `presenca_registrada_em`; o banco grava `presenca_status`, `presenca_registrada_em` (data e hora) e `presenca_registrada_por` (usuário que marcou) na hora, e uma nova consulta devolve o mesmo status.
- A correção de FALTA para PRESENTE no mesmo dia é aceita, atualiza o status e os totais voltam a refletir só um presente; o último registro vale.
- O administrador registra e altera a presença no dia (AC-06); `presenca_registrada_por` mostra o administrador.
- Repetir o mesmo status não gera erro 500; registrar se a data e a hora do registro mudam (o último registro sobrescreve o autor e o instante).

**Resultado obtido**

- Cinco PATCH 200: R1 marcou A PRESENTE, B FALTA, corrigiu B para PRESENTE; administrador marcou C FALTA; R1 repetiu PRESENTE para A. Após cada gravação, nova conexão confirmou status, timestamp e autor iguais à resposta, e uma nova lista refletiu a mudança. Timestamp mudou também ao repetir o mesmo status. Totais finais de R1: 2 presentes, 1 falta e 1 pendente.
- Status: ✅ Passou.

---

### Seção C — Regras de data, status e integridade

#### CT-HU021-API-003 — Validação do status e do corpo da requisição

**Técnica/tipo:** Partição de entradas inválidas e valor-limite dos ids.

**Dados de entrada:** PATCH com cada valor de `status_presenca`; `agendamento_id` 0 e `-1`; `rota_id` `abc`; `data` `2026-02-30` e `15-12-2026`; corpo sem `data`; corpo `{}`; texto que não é JSON.

**Passos**

1. Enviar cada variação com o token de R1 e guardar HTTP e corpo.
2. Comparar `presenca_status` do agendamento antes e depois de cada envio.
3. Conferir que nenhuma variação gera erro 500.

**Resultado esperado**

- `PRESENTE` e `FALTA` respondem 200 e gravam; `ATRASADO`, `PENDENTE`, `presente`, vazio e ausente respondem 422 de validação (AC-02, status restrito a duas opções) e o status do aluno permanece inalterado.
- Ids menores ou iguais a zero, `rota_id` com texto, `data` inexistente (`2026-02-30`), em formato errado ou ausente, corpo vazio e JSON inválido: 422, sem erro 500 e sem gravar.
- Não existe ação para voltar o aluno ao status `PENDENTE` depois de marcado; se o requisito do produto pedir o desfazer, registrar a divergência (esperado inferido, confirmar com o PO).

**Resultado obtido**

- PRESENTE e FALTA aceitos com 200. ATRASADO, PENDENTE, presente, vazio e status ausente recusados com 422; ids 0/-1/abc nos dois campos, data inexistente/mal formatada/ausente, corpo vazio e JSON malformado também retornaram 422. Nenhuma recusa alterou reservas, alocações, auditoria ou rodízio; nenhum 500. PENDENTE não é uma ação suportada pelo contrato; necessidade de desfazer não foi presumida.
- Status: ✅ Passou.

---

#### CT-HU021-API-004 — Restrição de data: somente o dia exato da viagem (RN-014)

**Técnica/tipo:** Valor-limite de data (ontem, hoje, amanhã) e partição por perfil (representante e administrador); fuso.

**Dados de entrada:** Alocações com reservas em T-1, T e T+1 (fixture documentada para T-1 e T); PATCH com cada data e o mesmo aluno; GET da lista nas três datas; uma rodada com o horário do servidor entre 21:00 e 23:59 (America/Fortaleza) e outra logo depois da meia-noite.

**Passos**

1. Registrar PRESENTE para o aluno de T-1 e de T+1 com R1 e depois com o administrador; guardar HTTP e corpo.
2. Registrar PRESENTE em T e conferir o banco.
3. Consultar a lista de T-1, T e T+1 e anotar `somente_leitura` e os botões/dados devolvidos.
4. Repetir perto da virada do dia, anotando a hora do servidor, o fuso e a data aceita.

**Resultado esperado**

- T-1 e T+1: 422 com “A chamada só pode ser realizada no dia exato da viagem.” e código `LISTA_EMBARQUE_ERRO`, também para o administrador; o status do aluno permanece inalterado (AC-08).
- T: 200 e gravação normal.
- Listas de T-1 e T+1 abrem em modo de leitura: `somente_leitura` verdadeiro; a lista de T traz falso.
- A virada do dia segue a data local do servidor (America/Fortaleza). Se o servidor estiver em outro fuso e aceitar ou recusar a chamada na hora errada, registrar a hora, o fuso e a data aceita.

**Resultado obtido**

- R1 e administrador receberam 422/LISTA_EMBARQUE_ERRO com a mensagem exata de RN-014 para reservas efetivamente alocadas em T-1 (29/11/2026) e T+1 (01/12/2026), sem qualquer gravação. Hoje (30/11/2026) os PATCH retornaram 200. As consultas de ontem/amanhã foram somente leitura e hoje editável. Fuso real America/Fortaleza conferido. A rodada perto/depois da meia-noite não foi observada nesta sessão: permanece pendente, sem alterar relógio ou usar mocks.
- Status: ⚠️ Parcial.

---

#### CT-HU021-API-005 — Agendamentos que não podem ser marcados: fora da rota, de outra faculdade, cancelado, inexistente

**Técnica/tipo:** Partição de entradas inválidas por escopo (rota, faculdade, estado do agendamento); autorização por dado (RN-015, FA-002).

**Dados de entrada:** R1 (UFC) marcando D (IFCE, P2), A com `rota_id` de P2, F (reserva cancelada), H (reserva ativa sem distribuição) e `999999`; R2 (IFCE) marcando A (UFC).

**Passos**

1. Enviar cada PATCH e guardar HTTP e corpo.
2. Comparar `presenca_status` de cada agendamento antes e depois.
3. Conferir o `rota_id` aceito para um aluno com ida em P1 e volta em P2.

**Resultado esperado**

- Agendamento de outra rota, cancelado, sem alocação ou inexistente: 422 “O aluno não possui agendamento ativo na rota e data selecionadas.”
- Aluno de outra faculdade: 403 “O representante não é responsável pela faculdade deste aluno.” (RN-015); R2 não marca aluno da UFC.
- Nenhuma recusa grava `presenca_status`, `presenca_registrada_em` ou `presenca_registrada_por`.
- O administrador pode marcar qualquer aluno alocado na rota do dia; fora da rota informada ele também recebe 422.

**Resultado obtido**

- Nove recusas verificadas: reserva fora da rota, cancelada, ativa sem alocação e inexistente retornaram 422; outra faculdade retornou 403. Mensagens exatas do contrato e snapshots integrais sem alteração. Administrador marcou D/IFCE em P2 com 200, mas também foi recusado fora da rota e sem alocação. H foi testado sem alocação antes de preparar os dois trechos no CT-006; PATCH não recebe turno.
- Status: ✅ Passou.

---

#### CT-HU021-API-006 — Presença é por reserva: aluno com ida e volta, faculdades distintas e rotas diferentes

**Técnica/tipo:** Tabela de decisão trecho × faculdade × rota; integridade (RNF-012).

**Dados de entrada:** B (ida e volta, P1/UFC); H com ida em P1 (UFC) e volta em P2 (IFCE), por fixture ou reserva com IES distintas; PATCH de R1 em P1 e de R2 em P2 para o mesmo agendamento de H; PATCH de R1 para B na lista de ida e consulta da volta.

**Passos**

1. Marcar B como PRESENTE na lista da ida e consultar a lista da volta de B.
2. Com R1, marcar H como PRESENTE na P1 (ida); com R2, marcar H como FALTA na P2 (volta); consultar as duas listas e o banco.
3. Comparar o banco: quantos valores de `presenca_status` existem para H e qual ficou.

**Resultado esperado**

- Esperado inferido do BDD e do AC-03: cada representante registra a presença do aluno no trecho e na rota da sua faculdade, e uma marcação não altera a do outro trecho (ida e volta são viagens distintas).
- Se `presenca_status` é um só por reserva: a marcação da ida aparece como presença na volta e a marcação de R2 sobrescreve a de R1; registrar os valores e o `presenca_registrada_por` final e confirmar com o PO se a presença deve ser por trecho antes de abrir defeito.
- Em nenhum caso a API responde 500; o status final é sempre um dos três valores válidos.

**Resultado obtido**

- B marcado PRESENTE na lista da ida apareceu PRESENTE na volta. H tem uma reserva com ida UFC/P1 e volta IFCE/P2: R1 marcou PRESENTE e R2 marcou FALTA, ambos 200. A segunda marcação sobrescreveu status, autor e instante da primeira; as duas listas passaram a mostrar FALTA e o autor final foi R2. Os campos das IES permaneceram restritos ao trecho visível, sem 500. A presença é única por reserva no contrato atual; o esperado independente por trecho é inferido e aguarda definição do PO antes de classificar como defeito.
- Status: ⚠️ Parcial.

---

#### CT-HU021-API-007 — Aluno sem check-in continua Pendente e cancelamento depois do check-in (RN-005)

**Técnica/tipo:** Transição de estado ao longo do dia e partição por momento do cancelamento.

**Dados de entrada:** Alocações de T-1 sem presença (fixture) e consulta em T; A marcado PRESENTE em T e depois cancelado pela API da HU-014; C cancelado antes da marcação; PATCH para C depois de cancelado.

**Passos**

1. Consultar a lista de T-1 e o banco: o `presenca_status` das reservas sem check-in.
2. Marcar A como PRESENTE, cancelar a reserva de A (`DELETE /transporte/agendamentos/{id}`) e consultar a lista e o banco.
3. Tentar marcar C depois do cancelamento e A depois do cancelamento.
4. Anotar `presenca_status` das reservas canceladas e o que a lista devolve.

**Resultado esperado**

- Sem check-in a reserva continua `PENDENTE` no banco e na lista de qualquer data posterior; nenhum processo converte para `FALTA` e a reserva não é contada como presença (AC-07, decisão do PO).
- A reserva cancelada sai da lista e dos totais (RN-005); marcar a presença dela responde 422 e não grava.
- A reserva cancelada depois da presença preserva a presença no banco ou a limpa de forma consistente; registrar o valor de `presenca_status` do cancelado, pois o relatório da HU-022 conta presenças. Esperado inferido: o cancelado não conta como embarque; confirmar com o PO se divergir.

**Resultado obtido**

- A reserva alocada de ontem, sem check-in, permaneceu PENDENTE no banco e na lista, com zero presentes e faltas. Hoje A foi marcado PRESENTE e cancelado pela HU-014; C foi cancelado antes da marcação. Ambos saíram das listas/totais de R1 e administrador e novos PATCH foram recusados com 422 sem gravação. A preservou PRESENTE no banco cancelado e C permaneceu PENDENTE, comportamento permitido pelo roteiro; relatórios HU-022 não foram executados. Para independência dos casos seguintes, ATIVO/PENDENTE foi restaurado no banco isolado e a distribuição foi refeita pela API, pois o cancelamento remove corretamente as alocações.
- Status: ✅ Passou.

---

#### CT-HU021-API-008 — Marcações simultâneas e histórico da correção

**Técnica/tipo:** Concorrência e integridade; verificação de auditoria.

**Dados de entrada:** Duas conexões enviando PATCH ao mesmo instante para o mesmo agendamento com status diferentes; duas iguais; uma sequência PRESENTE/FALTA/PRESENTE/FALTA/PRESENTE; leitura de `log_auditoria` antes e depois.

**Passos**

1. Disparar os PATCH simultâneos e guardar HTTP e corpo de cada chamada.
2. Consultar o banco e a lista logo depois e anotar `presenca_status`, `presenca_registrada_por` e o instante.
3. Repetir a sequência de correções e contar as linhas de `log_auditoria` do usuário e da ação.

**Resultado esperado**

- Todas as chamadas respondem 200 (nenhuma 500 ou 409 de banco) e o status final é o da última gravação concluída; o banco e a lista mostram o mesmo valor.
- `presenca_registrada_por` e `presenca_registrada_em` correspondem ao último registro.
- A correção de presença deve deixar rastro (RNF-012, rastreabilidade das ações do administrador). Se não houver registro em `log_auditoria` nem histórico das mudanças, registrar a observação; é esperado inferido, confirmar com o PO se a auditoria da presença é exigida.

**Resultado obtido**

- Duas rodadas com sobreposição real: status distintos e status iguais, quatro PATCH 200. Estado final, autor e timestamp corresponderam a uma gravação aceita e a lista refletiu o banco. Cinco correções sequenciais do administrador também retornaram 200, prevalecendo a última. Não se usou ordem de chegada da resposta HTTP para presumir ordem de commit. log_auditoria permaneceu com 48 linhas antes/depois; não houve histórico da presença. Essa exigência é inferida no roteiro: RNF-012 trata integridade, enquanto auditoria é RNF-013; falta confirmar a exigência para o check-in. Parte funcional passou; auditoria permanece pendente do PO.
- Status: ⚠️ Parcial.

---

### Seção D — Acompanhamento e acesso

#### CT-HU021-API-009 — Acompanhamento em tempo real: o administrador vê as marcações do representante

**Técnica/tipo:** Integração entre perfis; tempo de resposta (RNF-001).

**Dados de entrada:** R1 registra três presenças; o administrador faz GET da lista da P1 em seguida e após 60 s sem novas marcações.

**Passos**

1. Registrar três presenças com R1 e anotar a hora de cada uma.
2. Consultar a lista com o administrador logo depois e medir o tempo da resposta.
3. Consultar de novo depois de 60 s sem marcar e comparar `ultima_sincronizacao` e `indicador_sincronizacao`.
4. Conferir os totais da lista contra a contagem no banco.

**Resultado esperado**

- A lista do administrador traz `PRESENTE` ou `FALTA` para cada aluno marcado e os totais iguais à contagem do banco, na primeira consulta depois do PATCH (AC-05).
- A resposta chega em até 3 s (RNF-001).
- `ultima_sincronizacao` acompanha o instante da consulta; `indicador_sincronizacao` é um texto fixo “Atualizado agora”; registrar se ele continua igual mesmo quando o dado não mudou (o indicador não distingue dado novo).

**Resultado obtido**

- Administrador consultou sem turno, ida e volta logo após R1 marcar A PRESENTE, B FALTA e C PRESENTE: status e totais atualizados na primeira leitura. Segunda consulta após intervalo real de pelo menos 60 s, sem nova marcação: banco inalterado, ultima_sincronizacao avançou e indicador_sincronizacao permaneceu “Atualizado agora”, conforme contrato. Tempos medidos abaixo; todos inferiores a 3 s. Verificação por HTTP não homologa atualização automática da tela ou fila offline.
- Medição: Consultas locais sem turno/ida/volta: [22.19, 21.88, 20.76] ms; consulta após 201.1s: 22.2 ms. Indicador permaneceu Atualizado agora e timestamp avançou; dados não mudaram.
- Status: ✅ Passou.

---

#### CT-HU021-API-010 — Data sem viagens e rota sem alunos

**Técnica/tipo:** Partição por data (com e sem viagens) e por perfil.

**Dados de entrada:** GET da lista e de `rotas-do-dia` de um sábado, de um dia útil sem distribuição e de um dia com a P2 sem alunos, com o administrador e com R1.

**Passos**

1. Consultar a lista da P1 em um sábado com o administrador e com R1 e guardar HTTP e corpo.
2. Consultar `GET /alocacao-diaria/rotas-do-dia` desse dia e de um dia útil sem distribuição.
3. Consultar a lista de uma rota sem alunos em um dia com distribuição.
4. Tentar registrar presença nessas datas.

**Resultado esperado**

- Sem viagens: 200 com `alunos` vazio, `total_alunos_alocados` 0 e `mensagem` “Não há registros de viagens ou agendamentos para a data selecionada.” (AC-04); `rotas-do-dia` devolve a lista vazia.
- Rota sem alunos em dia com distribuição: mensagem “Essa rota não possui nenhum aluno alocado para este dia.” e totais 0.
- Registrar presença nessas datas recusa com 422 (data fora de hoje) ou “O aluno não possui agendamento ativo…” e não grava.

**Resultado obtido**

- Sábado 05/12 e dia útil 04/12 sem reservas/distribuição retornaram listas vazias, totais zero e a mensagem exata “Não há registros de viagens ou agendamentos para a data selecionada.”, com administrador e R1. PATCH nessas datas recusado com 422 sem gravação. Em 03/12, somente P1 tinha distribuição: P2 sem alocação mostrou a mensagem de ausência de registros; depois de escalar veículo vazio em P2 pela API, mostrou “Essa rota não possui nenhum aluno alocado para este dia.”. rotas-do-dia retorna rotas ativas como fallback (admin P1/P2; R1 P1), divergente do esperado vazio do roteiro. AC-04 exige mensagem de ausência de viagens, atendida; o contrato do seletor precisa ser alinhado antes de abrir defeito. Caso parcial por divergência de oráculo, sem aprovação integral nem bug presumido.
- Status: ⚠️ Parcial.

---

#### CT-HU021-API-011 — Autenticação e perfis sem acesso ao registro de presença

**Técnica/tipo:** Partição por perfil; autorização (RN-006, RN-015).

**Dados de entrada:** PATCH válido enviado com cada credencial; representante revogado pela API (`PATCH /representantes/{id}/revogar`) e token antigo ainda válido; GET da lista com os mesmos perfis.

**Passos**

1. Enviar o PATCH e o GET com cada credencial e guardar HTTP e corpo.
2. Revogar R1 e repetir com o token antigo e com um novo login.
3. Comparar `presenca_status` antes e depois dos envios negados.

**Resultado esperado**

- Sem token ou token inválido: 401. Aluno: 403 “Acesso negado”. Representante de outra faculdade: 403 “O representante não é responsável pela faculdade deste aluno.”. Representante sem vínculo ativo: 403 “Usuário sem vínculo de representante ativo.”.
- Administrador: 200 no GET e no PATCH.
- Representante revogado com token antigo: 403 (sem vínculo ativo) e, depois de novo login, sem acesso; registrar o que a API devolve no GET da lista.
- Nenhum PATCH negado altera `presenca_status`.

**Resultado obtido**

- PATCH e GET: sem token/inválido retornaram 401; aluno e representante legado sem faculdade retornaram 403. R2/IFCE não marcou aluno UFC (403), e seu GET continuou 200 restrito aos próprios trechos, sem dados UFC. R1 foi revogado pela API e teve PATCH/GET recusados com 403 tanto com token antigo quanto após novo login. Administrador teve GET/PATCH 200. Recusas sem alterações nas seis tabelas. R1 foi promovido novamente pela API ao fim; credenciais permaneceram fora do Git.
- Status: ✅ Passou.

---

## Rastreabilidade

| Critério/regra | Casos API | Complemento |
| --- | --- | --- |
| AC-01 / AC-02 — lista do dia com Presente e Falta, só da faculdade do representante | 001, 002, 003 | UI-001, UI-002 |
| AC-03 — totais de presentes e faltas | 001, 002, 010 | UI-003 |
| AC-04 / FA-004 — data sem viagens | 010 | UI-006 |
| AC-05 — acompanhamento em tempo real | 009, 008 | UI-005 |
| AC-06 / RN-006 — somente representante responsável e administrador | 002, 011 | UI-010 |
| AC-07 / decisão do PO #537 — Pendente nunca vira Falta sozinho | 001, 007 | UI-001, UI-003 |
| AC-08 / RN-014 / FA-001 — somente no dia da viagem | 004 | UI-004 |
| FA-002 — aluno não listado | 005 | UI-003 |
| FA-003 — perda de conexão (fila e sincronização) | — (cliente) | UI-007, UI-008 |
| RN-005 — reserva cancelada | 001, 007 | UI-006 |
| RN-015 — representante só da própria faculdade | 001, 005, 006, 011 | UI-001, UI-010 |
| RNF-012 — persistência, atomicidade e rastreabilidade | 002, 003, 006, 008 | UI-002 |
| RNF-001 — resposta em até 3 s | 009 | — |

## Defeitos encontrados

| Caso | Defeito | Issue |
| --- | --- | --- |
| 001–011 | Sem defeito de backend confirmado nesta etapa; partes não concluídas identificadas nos casos e no [guia](README.md). | Nenhuma issue aberta nesta etapa |

## Observações gerais

- Referências: [requisitos, seção 7.7.1](../../../../../docs/requisitos.md), [BDD HU-021](../../../../../bdd/features/epico-06/HU-021.feature) e [README do BDD do épico 06](../../../../../bdd/features/epico-06/README.md). Mensagens de API vêm do código; as de interface vêm dos requisitos ou das telas.
- O README do BDD do épico 06 ainda diz que o back da presença não existe; o back está na `develop` (PR #553) e o front no PR #554. Quando houver divergência, o requisito prevalece e a divergência é registrada.
- A chamada só vale em T (hoje): a LLM prepara a massa para T com a fixture documentada em PC-04 e registra cada ajuste direto no banco isolado.
- Execução real em 30/11/2026. Resultados por variação acima; pendências de regra e de observação temporal não foram convertidas em aprovação nem defeito presumido.

## Registro desta execução

Base executada: develop `5615e10deaf52cd3728f741c3215a7fb020b3dd4`, na branch própria `test/execucao-api-hu-021`. Imagem da mesma revisão, com dependências declaradas; API e PostgreSQL reais em stack própria na porta 8121, migrada pelo Alembic até `88_create_avisos`. O head 87 do planejamento foi superado pela develop. Sem `create_all`, mock, alteração do backend ou relógio do host. O checkout principal e outras stacks foram preservados.

Cadastros, promoção/revogação dos representantes, reservas, distribuição e cancelamentos foram exercitados pelos endpoints. Somente usuários aprovados/documentos sintéticos e o vínculo legado sem faculdade foram semeados no banco. T = 30/11/2026: as reservas de 01/12 e suas alocações foram movidas para T por fixture PC-04; uma reserva e sua alocação de 02/12 foram movidas para 29/11 para o controle histórico. G/IFCE foi alocado na volta de P1 por fixture PC-05 para validar o escopo. H teve ida UFC/P1 e volta IFCE/P2 confirmadas pela API no CT-006.

Antes dos casos, presença de T foi restabelecida em PENDENTE/sem autor/sem instante no banco isolado, conforme PC-06. Leituras e recusas compararam snapshots em novas conexões de `agendamento`, `alocacao_diaria`, `alocacao_aluno`, `log_auditoria`, `rodizio_frota` e `rodizio_frota_item`. Após o cancelamento do CT-007, a preparação independente recompôs a distribuição pela API; os 422 da primeira tentativa com reserva sem alocação eram corretos, foram excluídos da classificação de falhas e não geraram issue. O CT-008 foi reiniciado com as pré-condições completas.

Somente falhas confirmadas devem ter JSON diretamente no corpo de issues do GitHub. Não há pasta de execução/evidência, arquivo JSON de evidência ou relato de defeito no repositório. Scripts/credenciais temporários ficaram fora do Git. Os 10 casos de UI não foram executados; o relatório HU-022 também não foi executado.

Foram realizadas **189 chamadas HTTP reais**, incluindo preparação, autenticação, controles, reconstituição de massa e limpeza. Nenhum defeito de backend confirmado nesta execução; quatro casos parciais mantêm limites explícitos, sem aprovação integral.
