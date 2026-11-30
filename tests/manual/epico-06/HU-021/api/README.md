# Como executar os testes manuais de API — HU-021

Execução pela **LLM**, com revisão de **Cauan Ricardo**. [Suíte de API: 11 casos](API-HU-021.md). A [UI tem 10 casos](../ui/UI-HU-021.md) para execução manual por Cauan. Nenhum caso foi executado nesta entrega.

## Base e fontes

Planejamento na branch `test/planejamento-api-ui-hu-021`, com entrega para `develop`. Código analisado: `develop` `ec494a6e` (back da presença do PR #553 em `backend/src/modulos/alocacao_diaria/`: `alocacao_routes.py`, `lista_embarque_service.py`, `alocacao_dto.py`, colunas `presenca_status`, `presenca_registrada_em` e `presenca_registrada_por` no agendamento, migration `86_registrar_presenca_hu021`) e o front do [PR #554](https://github.com/GOUOCE/GOUCE-app/pull/554), branch `feature/hu-021-registro-embarque-frequencia`, commit `4d764886`, que **não está na `develop`**. Ler os [requisitos, seção 7.7.1](../../../../../docs/requisitos.md), o [BDD da HU-021](../../../../../bdd/features/epico-06/HU-021.feature), o [README do BDD do épico 06](../../../../../bdd/features/epico-06/README.md) e as decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537).

## 1. Preparar a execução

1. Quando a execução for solicitada, criar a branch própria de testes e registrar o commit exato do build.
2. Usar API e PostgreSQL reais em stack isolada com as migrations da `develop` (head `87_indice_relatorio_transporte`). Anotar URL, SHA, data/fuso e revisão aplicada.
3. Confirmar no OpenAPI as rotas `PATCH /alocacao-diaria/lista-embarque/frequencia`, `GET /alocacao-diaria/lista-embarque` e `GET /alocacao-diaria/rotas-do-dia`, por HTTP.
4. Obter os tokens em `POST /auth/login` e manter fora do Git.

## 2. Preparar a massa

Cadastrar pela API administrativa as IES UFC e IFCE, as rotas P1/P2, os ônibus V1/V2/V3 e os motoristas M1/M2/M3 descritos na suíte e promover os representantes R1 (UFC) e R2 (IFCE) pela API da HU-030. **A chamada só vale na data de hoje (T)** e a API da HU-013 só aceita reservas a partir de D+1: criar as reservas e a distribuição (HU-016) para D+1 e executar no dia seguinte, ou mover no banco isolado a data do agendamento e da alocação para T, registrando a fixture no caso. A mesma técnica vale para T-1 e T+1. Registrar o mapa de ids de aluno, agendamento e alocação. Sem rodízio configurado.

## 3. Executar e conferir

- Conferir cada PATCH em nova conexão: `agendamento.presenca_status`, `presenca_registrada_em` e `presenca_registrada_por`; depois conferir a lista (`alunos`, `status_presenca`, `total_presentes`, `total_faltas`, `total_pendentes`, `somente_leitura`).
- Provar a ausência de efeito das recusas comparando o banco antes e depois.
- Conferir a mensagem de cada recusa com o texto do código; o texto dos requisitos prevalece quando divergir, e a divergência é registrada.
- Medição básica do tempo de resposta da lista e do registro, sem substituir teste de carga.
- Ao fim de cada caso devolver os agendamentos de T a `PENDENTE` e registrar a limpeza.

## 4. Registrar e entregar

Preencher ambiente/commit, última execução, resultado obtido por variação, status, resumo, totais e defeitos. Usar ✅ passou, ❌ falhou, ⚠️ parcial, 🚫 bloqueado e ⏳ pendente; registrar a dependência específica quando impedir uma parte.

Guardar a evidência da execução em **um JSON simples**, quando houver resultados reais. Não criar pastas de executor/evidências nem incluir credenciais, tokens ou dados pessoais. Preparar relatos reproduzidos em `api/issues/` pelo [modelo de API](../../../modelos/ISSUE-BUG-API.md), vinculando a issue quando publicada. Os esperados não devem ser ajustados para fazer um caso passar.

Commits seguem o [CONTRIBUTING](../../../../../docs/CONTRIBUTING.md), com autoria de Cauan e sem coautoria. Depois da revisão e integração do planejamento em `develop`, criar a branch própria de execução da HU; não registrar aprovação de caso por leitura do código.

## Riscos mapeados no código

Os riscos abaixo vêm da leitura do código e orientam a execução. **Não são defeitos reproduzidos**: cada um só vira defeito depois de confirmado por HTTP ou na tela, com relato e issue.

| Risco | Evidência de leitura | Cobertura |
| --- | --- | --- |
| A presença é um valor por reserva, não por trecho, rota ou faculdade | `presenca_status` é coluna do `agendamento`; `registrar_presenca` grava no agendamento e a lista devolve o mesmo valor na ida e na volta. A marcação de um representante pode sobrescrever a do outro e a ida marcada aparece como volta marcada | API-006; UI-001 |
| A data de “hoje” é a do servidor | `payload.data != date.today()` e `somente_leitura = target != date.today()`; o app calcula a data pelo aparelho (`dataLocalIso`). Perto da meia-noite ou com fuso diferente a aceitação pode divergir | API-004; UI-004 |
| O último registro sobrescreve autor e instante e não há histórico nem auditoria da correção | `registrar_presenca` atualiza `presenca_status`, `presenca_registrada_em` e `presenca_registrada_por` e faz `commit`, sem escrever em `log_auditoria` e sem versão | API-002, API-008 |
| Reserva cancelada depois do check-in preserva a presença | a lista filtra `status == "ATIVO"`, mas o `presenca_status` do cancelado fica no banco; o relatório da HU-022 lê `presenca_status` | API-007; UI-006 |
| Não existe como voltar o aluno ao estado Pendente | o DTO aceita só `PRESENTE` e `FALTA` | API-003 |
| O indicador de atualização é um texto fixo | `indicador_sincronizacao` devolve sempre “Atualizado agora” | API-009; UI-005 |
| A fila offline descarta marcações recusadas sem avisar | `sincronizarFrequenciasPendentes` remove o item em qualquer 4xx (aluno cancelado, data diferente, representante revogado) | UI-008 |
| Entrar ou sair da conta apaga a fila offline | `setUserAndToken` e `signOut` chamam `limparCacheFrequencia` | UI-008 |
| A API ignora a ordem de marcação enviada pela fila | o PATCH não recebe o instante da marcação; vale a ordem de chegada | API-008; UI-005, UI-008 |
| O PR #554 altera muitas telas além da chamada | perfil do representante e do aluno, Rota do Dia, troca de visão e Distribuição Logística; a troca de visão grava o papel no `AsyncStorage` sem consultar o servidor | UI-010 |
| O README do BDD do épico 06 está desatualizado | diz que não existe back da presença | observação |

## Dependências e critérios de bloqueio

- **UI:** exige o build do PR #554; na `develop` a chamada de presença da tela não existe. Se o PR mudar, registrar o novo SHA.
- **Massa:** HU-013 (reservas), HU-016 (distribuição), HU-014 (cancelamento), HU-030 (representantes) e cadastros de frota, rotas e motoristas. A HU-018 fornece a lista usada para conferir.
- A HU-022 depende da presença desta HU para contar embarques; os dados desta execução servem de base para ela.
- Registrar cada parte verificada, falha ou impedimento; não aprovar caso inteiro quando houver impedimento.
