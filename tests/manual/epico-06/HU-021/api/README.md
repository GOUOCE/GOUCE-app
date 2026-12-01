# Como executar os testes manuais de API — HU-021

Execução pela **LLM**, com revisão de **Cauan Ricardo**. Em **30/11/2026**, os [11 casos de API](API-HU-021.md) foram abordados: **7 passaram e 4 ficaram parciais**, sem falha de backend confirmada nas verificações executadas. Os [10 casos de UI](../ui/UI-HU-021.md) continuam pendentes de execução manual por Cauan.

## Base e fontes

Planejamento na branch `test/planejamento-api-ui-hu-021`, com entrega para `develop`. Código analisado: `develop` `ec494a6e` (back da presença do PR #553 em `backend/src/modulos/alocacao_diaria/`: `alocacao_routes.py`, `lista_embarque_service.py`, `alocacao_dto.py`, colunas `presenca_status`, `presenca_registrada_em` e `presenca_registrada_por` no agendamento, migration `86_registrar_presenca_hu021`) e o front do [PR #554](https://github.com/GOUOCE/GOUCE-app/pull/554), branch `feature/hu-021-registro-embarque-frequencia`, commit `4d764886`, que **não está na `develop`**. Ler os [requisitos, seção 7.7.1](../../../../../docs/requisitos.md), o [BDD da HU-021](../../../../../bdd/features/epico-06/HU-021.feature), o [README do BDD do épico 06](../../../../../bdd/features/epico-06/README.md) e as decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537).

## 1. Preparar a execução

1. Quando a execução for solicitada, criar a branch própria de testes e registrar o commit exato do build.
2. Usar API e PostgreSQL reais em stack isolada com as migrations da `develop`. O planejamento usou head `87_indice_relatorio_transporte`; a execução de `5615e10d` aplicou `88_create_avisos`. Anotar URL, SHA, data/fuso e revisão aplicada.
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

Registrar **somente evidências de falhas confirmadas**, em JSON simples diretamente no corpo da issue do GitHub, seguindo o [modelo de API](../../../modelos/ISSUE-BUG-API.md). Por solicitação de Cauan, não criar `api/issues/`, pastas de execução/evidências ou arquivos JSON de evidência no repositório. Não incluir credenciais, tokens ou dados pessoais. Sem falha confirmada, não publicar evidência nem abrir defeito com base apenas em risco ou esperado inferido. Os esperados não devem ser ajustados para fazer um caso passar.

Commits seguem o [CONTRIBUTING](../../../../../docs/CONTRIBUTING.md), com autoria de Cauan e sem coautoria. Depois da revisão e integração do planejamento em `develop`, criar a branch própria de execução da HU; não registrar aprovação de caso por leitura do código.

## Riscos mapeados no código

Os riscos abaixo vêm da leitura do planejamento. A execução real observou presença única por reserva, ausência de histórico e indicador fixo; esses comportamentos não foram classificados automaticamente como defeitos. As pendências específicas estão no registro de execução ao fim deste guia.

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

## Execução real — 30/11/2026

Branch `test/execucao-api-hu-021`, criada da develop atualizada `5615e10deaf52cd3728f741c3215a7fb020b3dd4`. Stack isolada `atu-qa-hu021`, HTTP real na porta 8121, PostgreSQL 15.17, banco `hu021_qa`, MinIO e segredos próprios, Alembic `88_create_avisos`, America/Fortaleza. A imagem da mesma revisão foi reaproveitada sem alterar a imagem compartilhada ou outras stacks. Sem mocks, `create_all`, ajuste do relógio ou mudança de código do produto.

Foram **189 chamadas HTTP reais**, incluindo autenticação, preparação, controles e reconstituição de massa. Usuários aprovados/documentos sintéticos foram semeados; cadastros, promoções/revogação, reservas, distribuição e cancelamentos usaram a API. A fixture legada R0 sem faculdade existiu apenas para validar a recusa 403.

T = 30/11/2026. Reservas e alocações criadas para 01/12 foram movidas para T conforme PC-04; o controle de ontem foi criado para 02/12 e movido para 29/11. G/IFCE foi movido para a volta de P1 conforme PC-05. H teve ida UFC/P1 e volta IFCE/P2 confirmadas pela API. Não houve alteração do relógio. Após CT-007, restaurar a reserva não recria a alocação removida pelo cancelamento: a distribuição foi refeita pela API antes de prosseguir. A tentativa com massa incompleta foi invalidada; os 422 estavam corretos e não viraram defeito.

Cada PATCH aceito foi conferido em conexão nova e as recusas/leituras compararam seis tabelas. Concorrência: duas rodadas realmente sobrepostas, quatro PATCH 200, seguidas de cinco correções 200; estado/autor/timestamp e lista consistentes. Na consulta imediata do administrador, os tempos foram 22,19/21,88/20,76 ms (sem turno/ida/volta). Após 201,1 s sem novas marcações, a lista permaneceu consistente; resposta em 22,20 ms, timestamp da consulta avançado e indicador fixo “Atualizado agora”. Medição funcional local, sem representar teste de carga ou atualização automática da UI.

| Caso parcial | Parte validada | Parte pendente |
| --- | --- | --- |
| 004 | Hoje aceito; ontem/amanhã recusados com mensagem exata, inclusive administrador; modo de leitura e fuso corretos | Rodada real antes/depois da meia-noite não observada |
| 006 | Status único, autor final e escopo das IES observados nos dois trechos, sem 500 | PO definir se a presença deve ser independente por trecho; R2 sobrescreveu o status de R1 na reserva compartilhada |
| 008 | Concorrência e correções persistidas consistentemente | PO confirmar histórico/auditoria do check-in; log_auditoria permaneceu em 48 linhas. RNF-012 trata integridade; auditoria é RNF-013 |
| 010 | Datas vazias com mensagem exata e totais zero; rota escalada sem passageiros com mensagem específica; PATCH recusados | Alinhar o esperado de rotas-do-dia vazio com o fallback atual de rotas ativas usado pelo seletor; a mensagem AC-04 foi atendida |

**Nenhuma issue de defeito foi aberta e nenhum JSON de evidência foi publicado**, pois não houve falha de backend confirmada. As quatro parciais não representam aprovação integral. A presença preservada na reserva cancelada foi registrada no CT-007; contagem dos relatórios HU-022 e funcionalidades offline/visuais não foram homologadas nesta execução.

Ao fim, presença de T foi restabelecida em PENDENTE/sem autor/sem instante (PC-06), A/C restaurados para a revisão e distribuição recomposta, R1 promovido novamente pela API e nenhum rodízio ativo. Scripts, estado e credenciais temporários ficaram fora do Git; apenas três documentos de QA compõem a entrega. Commits com autoria de Cauan Ricardo, sem coautoria.
