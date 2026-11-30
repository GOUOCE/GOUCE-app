# Como executar os testes manuais de API — HU-022

Execução pela **LLM**, com revisão de **Cauan Ricardo**. [Suíte de API: 11 casos](API-HU-022.md). A [UI tem 10 casos](../ui/UI-HU-022.md) para execução manual por Cauan. Nenhum caso foi executado nesta entrega.

## Base e fontes

Planejamento na branch `test/planejamento-api-ui-hu-022`, com entrega para `develop`. Código analisado: `develop` `9f1af2ec` (módulo `backend/src/modulos/relatorios/`: `relatorio_transporte_routes.py`, `relatorio_transporte_service.py`, `relatorio_transporte_repository.py`, `gerador_relatorio_transporte_pdf.py` e `gerador_relatorio_transporte_planilha.py`, PR #560; migration `87_indice_relatorio_transporte`) e o front do [PR #540](https://github.com/GOUOCE/GOUCE-app/pull/540), branch `feature/front-hu022`, commit `adc681bf` (telas `relatorios/index` e `relatorios/resultado` e `relatorioService`), que **não está na `develop`**. Ler os [requisitos, seção 7.7.2](../../../../../docs/requisitos.md), o [BDD da HU-022](../../../../../bdd/features/epico-06/HU-022.feature), o [README do BDD do épico 06](../../../../../bdd/features/epico-06/README.md) e as decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537).

## 1. Preparar a execução

1. Quando a execução for solicitada, criar a branch própria de testes e registrar o commit exato do build.
2. Usar API e PostgreSQL reais em stack isolada com as migrations da `develop` (head `87_indice_relatorio_transporte`). Anotar URL, SHA, data/fuso e revisão aplicada.
3. Confirmar no OpenAPI as rotas `/relatorios/transporte-universitario` e `/relatorios/transporte-universitario/exportacao`, por HTTP.
4. Obter os tokens em `POST /auth/login` e manter fora do Git.

## 2. Preparar a massa

Cadastrar pela API administrativa as IES UFC e IFCE, os bairros e pontos, as rotas P1/P2, os ônibus V1/V2/V3 e os motoristas M1 a M4 descritos na suíte. Montar um **período fechado de 5 dias úteis** com reservas pela API da HU-013, distribuição pela HU-016 e escala pela HU-017. A API da HU-013 só aceita reservas a partir de D+1 e a presença da HU-021 só vale no dia da viagem: mover as datas das reservas e alocações para o passado e definir `presenca_status` no banco isolado, registrando cada fixture no caso. Calcular no banco os totais esperados (agendados, presentes, faltas e pendentes por dia, rota, faculdade e bairro) antes de consultar o relatório.

## 3. Executar e conferir

- Comparar cada resposta com a contagem direta no banco (`GROUP BY` por data, rota, faculdade e bairro) e registrar a consulta usada.
- Conferir que a soma de `por_faculdade`, a de `por_bairro` e a de `linhas` igualam `total_agendamentos`.
- Abrir os arquivos exportados (PDF e planilha) e comparar com a consulta; guardá-los fora do repositório.
- Conferir a mensagem de cada recusa com o texto do código; o texto dos requisitos prevalece quando divergir, e a divergência é registrada.
- Medição básica do tempo de resposta da consulta e da exportação, inclusive de um período longo, sem substituir teste de carga.

## 4. Registrar e entregar

Preencher ambiente/commit, última execução, resultado obtido por variação, status, resumo, totais e defeitos. Usar ✅ passou, ❌ falhou, ⚠️ parcial, 🚫 bloqueado e ⏳ pendente; registrar a dependência específica quando impedir uma parte.

Guardar a evidência da execução em **um JSON simples**, quando houver resultados reais. Não criar pastas de executor/evidências nem incluir credenciais, tokens ou dados pessoais. Preparar relatos reproduzidos em `api/issues/` pelo [modelo de API](../../../modelos/ISSUE-BUG-API.md), vinculando a issue quando publicada. Os esperados não devem ser ajustados para fazer um caso passar.

Commits seguem o [CONTRIBUTING](../../../../../docs/CONTRIBUTING.md), com autoria de Cauan e sem coautoria. Depois da revisão e integração do planejamento em `develop`, criar a branch própria de execução da HU; não registrar aprovação de caso por leitura do código.

## Riscos mapeados no código

Os riscos abaixo vêm da leitura do código e orientam a execução. **Não são defeitos reproduzidos**: cada um só vira defeito depois de confirmado por HTTP ou na tela, com relato e issue.

| Risco | Evidência de leitura | Cobertura |
| --- | --- | --- |
| A reserva de ida e volta conta uma só vez, pelo trecho da ida | `buscar_agregados` escolhe um único `turno_relatorio` por reserva (ida se `usa_ida`); faculdade, bairro e rota da volta ficam de fora quando a reserva tem faculdades ou bairros distintos | API-003, API-004, API-006; UI-005 |
| Dias trabalhados contam alocações futuras e dias sem viagem realizada | `buscar_motoristas` junta todas as `alocacao_diaria` do período, sem checar se a data já passou ou se houve embarque | API-007 |
| Todos os motoristas aparecem mesmo com filtro de faculdade ou bairro | o `outerjoin` filtra só as alocações; motoristas sem rota no filtro voltam como “Sem alocação no período” | API-007 |
| Não há limite de período e a geração não pagina | nenhuma checagem do intervalo em `_relatorio`; PDF e planilha montados em memória | API-009, API-010; UI-006 |
| Reserva sem alocação entra como “Sem rota alocada” e conta nos totais | `consolidar_linhas` usa `"Sem rota alocada"` quando não há rota | API-001, API-006; UI-003 |
| Planilha grava os textos crus e o PDF corta rótulos | `worksheet.append` sem escape de `=`, `+`, `-` e `@`; `_desenhar_texto` usa `linhas[:2]` e `rotulo[:-2] + "…"` | API-010 |
| O tipo `geral` e os sinônimos `localidadeId` e `bairroId` não estão nos requisitos | `TIPOS_RELATORIO` e `FiltrosRelatorioTransporteDTO` aceitam três tipos e dois nomes de parâmetro | API-002, API-004; UI-002 |
| O front ignora a mensagem do servidor ao gerar o relatório | `resultado.tsx` mostra sempre “Não foi possível gerar o relatório. Verifique os filtros e tente novamente.” | UI-009 |
| A descrição do PR #540 fala em CSV e a API exporta .xlsx | `relatorioService.ts` usa `planilha` e `.xlsx` | UI-008 |
| O menu Mais tem nomes diferentes entre `develop` (“Relatórios operacionais”) e o PR #535 (“Relatórios quantitativos”) | `mais.tsx` | UI-001 |
| O embarque herda a presença por reserva da HU-021 | `presenca_status` é coluna do agendamento; a reserva cancelada depois do check-in não entra (`status == "ATIVO"`), mas a presença de ida e volta conta uma vez | API-005 |
| O README do BDD do épico 06 está desatualizado | diz que não existe API nem tela da HU-022 | observação |

## Dependências e critérios de bloqueio

- **UI:** exige o build do PR #540; na `develop` as telas de relatório não existem. O PR está atrasado em relação à `develop`: registrar o SHA e, se possível, testar com a branch atualizada.
- **Massa:** HU-013 (reservas), HU-016 (distribuição), HU-017 (escala), HU-021 (presença) e cadastros de faculdade, bairro, rota e motorista; o período fechado exige fixture de datas e presenças no banco isolado.
- A HU-021 deve ser executada antes ou ter dados reais: sem presença registrada todos os embarques ficam zerados.
- Registrar cada parte verificada, falha ou impedimento; não aprovar caso inteiro quando houver impedimento.
