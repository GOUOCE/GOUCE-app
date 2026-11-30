# Como executar os testes manuais de API — HU-020

Execução pela **LLM**, com revisão de **Cauan Ricardo**. [Suíte de API: 11 casos](API-HU-020.md). A [UI tem 10 casos](../ui/UI-HU-020.md) para execução manual por Cauan. Nenhum caso foi executado nesta entrega.

## Base e fontes

Planejamento na branch `test/planejamento-api-ui-hu-020`, com entrega para `develop`. Código analisado: `develop` `75269513` (backend em `backend/src/modulos/alocacao_diaria/`: `rodizio_routes.py`, `rodizio_service.py`, `rodizio_dto.py`, `rodizio_frota.py` e a influência em `alocacao_service.py` e `distribuicao.py`; migration `83_create_rodizio_frota`) e o front da branch `feature/front-hu020`, commit `b7e7df6c` (telas `rodizio` e `configurar-rodizio`, `rodizioService`), que **não está na `develop`**. Ler os [requisitos, seção 7.6.5](../../../../../docs/requisitos.md), o [BDD da HU-020](../../../../../bdd/features/epico-05/HU-020.feature) e o [README do BDD do épico 05](../../../../../bdd/features/epico-05/README.md).

## 1. Preparar a execução

1. Quando a execução for solicitada, criar a branch própria de testes e registrar o commit exato do build.
2. Usar API e PostgreSQL reais em stack isolada com as migrations da `develop` (head `87_indice_relatorio_transporte`). Anotar URL, SHA, data/fuso e revisão aplicada.
3. Confirmar no OpenAPI as rotas `/rodizio-frota`, `/rodizio-frota/preview` e `/rodizio-frota/confirmar`, por HTTP.
4. Obter os tokens em `POST /auth/login` e manter fora do Git.

## 2. Preparar a massa

Cadastrar pela API administrativa as IES, as rotas P1/P2 (e P3, a ser inativada), os ônibus V1/V2/V3/V4 e os motoristas M1/M2/M3/M4 descritos na suíte. Criar as reservas por `POST /transporte/agendamentos` da HU-013, dentro da janela de 30 dias, e registrar o mapa de ids, datas, donos e trechos. Definir S1, S2 e S3 (segundas-feiras) a partir da data da execução. O rodízio ativo é único: **ao fim de cada caso, desativar o rodízio criado (`ativo = false` no banco isolado, registrando a limpeza no caso)** e devolver a frota ao estado base. Sem presumir ids fixos.

## 3. Executar e conferir

- Comparar cada resposta com o banco em nova conexão: `rodizio_frota` (`data_inicio`, `semanas`, `ativo`, `usuario_id`) e `rodizio_frota_item` (rota, ônibus e turno).
- Provar a ausência de efeito na prévia contando as linhas antes e depois, e a atomicidade das recusas comparando o rodízio vigente.
- Conferir o efeito na distribuição diária com `GET /alocacao-diaria/distribuicao-automatica` e `POST /alocacao-diaria/distribuicao` (`modo` manual), em datas dentro e fora da vigência.
- Conferir a mensagem de cada recusa com o texto do código; o texto dos requisitos prevalece quando divergir, e a divergência é registrada.
- Medição básica do tempo de resposta da prévia (inclusive com 52 semanas), sem substituir teste de carga.

## 4. Registrar e entregar

Preencher ambiente/commit, última execução, resultado obtido por variação, status, resumo, totais e defeitos. Usar ✅ passou, ❌ falhou, ⚠️ parcial, 🚫 bloqueado e ⏳ pendente; registrar a dependência específica quando impedir uma parte.

Guardar a evidência da execução em **um JSON simples**, quando houver resultados reais. Não criar pastas de executor/evidências nem incluir credenciais, tokens ou dados pessoais. Preparar relatos reproduzidos em `api/issues/` pelo [modelo de API](../../../modelos/ISSUE-BUG-API.md), vinculando a issue quando publicada. Os esperados não devem ser ajustados para fazer um caso passar.

Commits seguem o [CONTRIBUTING](../../../../../docs/CONTRIBUTING.md), com autoria de Cauan e sem coautoria. Depois da revisão e integração do planejamento em `develop`, criar a branch própria de execução da HU; não registrar aprovação de caso por leitura do código.

## Riscos mapeados no código

Os riscos abaixo vêm da leitura do código e orientam a execução. **Não são defeitos reproduzidos**: cada um só vira defeito depois de confirmado por HTTP ou na tela, com relato e issue.

| Risco | Evidência de leitura | Cobertura |
| --- | --- | --- |
| A prévia ignora o ônibus escolhido e a semana 1 sai trocada | `RodizioService.preview` calcula o ônibus como `pool[(índice da rota + semana) % len(pool)]` e não usa o índice do ônibus configurado (`base_bus_index`); com a troca do BDD (P1→V2 e P2→V1) a semana 1 mostra P1→V1 e P2→V2. A distribuição diária (`_rodizio_para`) usa a mesma fórmula | API-002, API-009; UI-004, UI-009 |
| Alerta e validação manual comparam com o ônibus configurado, sem a rotação das semanas | `_onibus_do_rodizio_na_semana` devolve os ônibus dos itens gravados, iguais em todas as semanas; a prévia diária sugere o ônibus rotacionado e depois o alerta diz que ele “não está cadastrado no rodízio desta semana” | API-009, API-010; UI-009 |
| A confirmação manual **bloqueia** com 409 o ônibus fora do rodízio, em vez de alertar | `_validar_payload(permitir_realocacao=True)` lança `DistribuicaoError` 409; o AC-15 pede alerta visual e que a troca valha só naquele dia | API-010; UI-009 |
| A demanda da prévia usa só a segunda-feira de cada semana | `RodizioService.preview` chama `_demanda(inicio_semana)` uma vez por semana; reservas dos outros dias e semanas futuras sem reserva geram demanda 0 e nunca alertam | API-004; UI-006 |
| Reserva sem rota ativa derruba a prévia com erro 500 | `_demanda` lança `DistribuicaoError`, que `rodizio_routes.py` não trata (só `RodizioError`) | API-004 |
| Data de início no passado é aceita sem aviso | `preview` e `confirmar` normalizam para a segunda-feira e não comparam com a data atual | API-003 |
| A unicidade do rodízio ativo é feita só em código | `confirmar` desativa os ativos e insere um novo, sem índice único parcial; duas confirmações simultâneas podem deixar duas ativas | API-008 |
| Vigência encerrada continua “ativa” | `obter_configuracao` devolve a última configuração ativa mesmo depois das `semanas`; a tela diz “Padrão vigente” | API-009; UI-002 |
| A mensagem do ônibus inativo não informa a placa e usa 409 enquanto a rota usa 422 | `_validar` | API-005 |
| AC-01 pede o ônibus vinculado a cada rota; o contexto só traz o padrão do rodízio | `listar_contexto` devolve rotas, ônibus e a configuração, sem o vínculo atual | API-001; UI-002 |
| A tela abre pré-preenchida e já gera a prévia | `carregar` escolhe o i-ésimo ônibus para a i-ésima rota nos dois turnos quando não há rodízio | UI-003 |
| A prévia é chamada a cada tecla da data e das semanas, sem cancelar a anterior | `handleAlterarDataInicio` e `handleAlterarSemanas` chamam `gerarPrevia` a cada alteração; a resposta antiga pode sobrescrever a nova | UI-005 |
| Datas inválidas na API voltam como texto do servidor | `getErrorMessage` junta `campo: mensagem` do 422 do FastAPI | UI-005 |
| A branch do front está atrasada em relação à `develop` | `feature/front-hu020` altera `mais.tsx`, `excedentes.tsx` e `logisticaService.ts` sobre uma base antiga | UI-001 |
| O rodízio não usa quilometragem, embora a decisão do PO e o RF-023 peçam equilibrá-la | `RodizioService.preview` só faz rotação circular entre os ônibus escolhidos; não há dado de quilometragem no cadastro do ônibus | API-002; UI-004 |

## Dependências e critérios de bloqueio

- **UI:** exige o build de `feature/front-hu020` (`b7e7df6c`); na `develop` as telas do rodízio não existem. Se a branch mudar ou for atualizada com a `develop`, registrar o novo SHA.
- **Massa:** HU-013 (reservas) e cadastros administrativos de rotas, frota e motoristas; HU-016 para conferir o efeito do rodízio na distribuição diária e HU-017 para a confirmação manual.
- A HU-020 não tem coluna de situação nem rota de exclusão: o rodízio é substituído por uma nova confirmação.
- Registrar cada parte verificada, falha ou impedimento; não aprovar caso inteiro quando houver impedimento.
