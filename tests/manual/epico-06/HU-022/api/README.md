# Como executar os testes manuais de API — HU-022

Execução pela **LLM**, com revisão de **Cauan Ricardo**. No reteste de **30/11/2026**, os [11 casos de API](API-HU-022.md) foram repetidos: **7 passaram, nenhuma falha e 4 ficaram parciais**. A execução inicial registrou 6 aprovados, 1 falha e 4 parciais. Os [10 casos de UI](../ui/UI-HU-022.md) foram executados manualmente por Cauan Ricardo em 01–02/12/2026 (2 aprovados, 4 falharam, 3 parciais e 1 parcial/bloqueado; issues #593–#597).

## Base e fontes

Planejamento na branch `test/planejamento-api-ui-hu-022`, com entrega para `develop`. Código analisado: `develop` `9f1af2ec` (módulo `backend/src/modulos/relatorios/`: `relatorio_transporte_routes.py`, `relatorio_transporte_service.py`, `relatorio_transporte_repository.py`, `gerador_relatorio_transporte_pdf.py` e `gerador_relatorio_transporte_planilha.py`, PR #560; migration `87_indice_relatorio_transporte`) e o front do [PR #540](https://github.com/GOUOCE/GOUCE-app/pull/540), branch `feature/front-hu022`, commit `adc681bf` (telas `relatorios/index` e `relatorios/resultado` e `relatorioService`), que **não está na `develop`**. Ler os [requisitos, seção 7.7.2](../../../../../docs/requisitos.md), o [BDD da HU-022](../../../../../bdd/features/epico-06/HU-022.feature), o [README do BDD do épico 06](../../../../../bdd/features/epico-06/README.md) e as decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537).

## 1. Preparar a execução

1. Quando a execução for solicitada, criar a branch própria de testes e registrar o commit exato do build.
2. Usar API e PostgreSQL reais em stack isolada com as migrations da `develop`. O planejamento usou head `87_indice_relatorio_transporte`; a execução em `5615e10d` aplicou `88_create_avisos`. Anotar URL, SHA, data/fuso e revisão aplicada.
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

Registrar **somente evidências de falhas confirmadas**, em JSON simples diretamente no corpo da issue do GitHub, seguindo o [modelo de API](../../../modelos/ISSUE-BUG-API.md). Por solicitação de Cauan, não criar `api/issues/`, pastas de execução/evidência ou arquivos JSON de evidência no repositório. Os arquivos exportados para inspeção ficam temporariamente fora do Git. Não incluir credenciais, tokens ou dados pessoais. Preservar os esperados quando a implementação divergir; não abrir defeito apenas por uma regra inferida ainda pendente.

Commits seguem o [CONTRIBUTING](../../../../../docs/CONTRIBUTING.md), com autoria de Cauan e sem coautoria. Depois da revisão e integração do planejamento em `develop`, criar a branch própria de execução da HU; não registrar aprovação de caso por leitura do código.

## Riscos mapeados no código do planejamento

Os riscos abaixo foram levantados no planejamento. As falhas confirmadas por HTTP e inspeção dos arquivos estão relacionadas no registro ao fim deste guia; os demais itens permanecem hipóteses ou pendências de regra, sem aprovação por leitura.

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

## Execução real inicial — 30/11/2026

Branch `test/execucao-api-hu-022`, criada da develop atualizada `5615e10deaf52cd3728f741c3215a7fb020b3dd4`. Stack `atu-qa-hu022`, HTTP real na porta 8122, PostgreSQL 15.17 e MinIO próprios, banco `hu022_qa`, Alembic `88_create_avisos`, America/Fortaleza. Imagem da mesma revisão com as dependências declaradas. Sem mock, `create_all`, mudança de produto ou relógio. Checkout principal e outras stacks preservados.

Foram **302 chamadas HTTP reais**, incluindo preparação, controles, consultas e exportações. Cadastros, promoção do representante, reservas, cancelamento, distribuição e escala usaram os endpoints reais. Usuários aprovados/documentos sintéticos foram semeados. PC-04/05: reservas e alocações criadas para 07 a 11/12 foram movidas para 23 a 27/11 e receberam presenças históricas no banco isolado. Matriz principal: **19 reservas ativas, 6 presentes, 4 faltas e 9 pendentes**. Uma reserva cancelada com presença foi excluída; uma reserva legada de H/D2 com IES/ponto nulos apareceu nas categorias ausentes.

As consultas independentes não chamaram os serviços do produto. A contagem bruta por dia usou:

```sql
SELECT data, COUNT(*) AS agendados,
       COUNT(*) FILTER (WHERE presenca_status = 'PRESENTE') AS presentes,
       COUNT(*) FILTER (WHERE presenca_status = 'FALTA') AS faltas,
       COUNT(*) FILTER (WHERE presenca_status = 'PENDENTE') AS pendentes
FROM agendamento
WHERE status = 'ATIVO' AND data BETWEEN :inicio AND :fim
GROUP BY data ORDER BY data;
```

Para filtrar, o oráculo expandiu os trechos reais e aplicou faculdade e bairro ao **mesmo trecho**:

```sql
SELECT a.id, a.data, a.presenca_status, t.turno,
       t.ies_id, p.bairro_id, ad.rota_id
FROM agendamento a
CROSS JOIN LATERAL (
  VALUES ('ida', a.usa_ida, a.ies_destino_id, a.ponto_embarque_id),
         ('volta', a.usa_volta, a.ies_origem_id, a.ponto_desembarque_id)
) AS t(turno, usa, ies_id, ponto_id)
LEFT JOIN ponto_de_parada p ON p.ponto_id = t.ponto_id
LEFT JOIN alocacao_aluno aa
  ON aa.agendamento_id = a.id AND aa.turno = t.turno AND aa.status = 'ALOCADO'
LEFT JOIN alocacao_diaria ad
  ON ad.id = aa.alocacao_diaria_id AND ad.data = a.data
WHERE a.status = 'ATIVO' AND a.data BETWEEN :inicio AND :fim AND t.usa = TRUE
  AND (:faculdade IS NULL OR t.ies_id = :faculdade)
  AND (:bairro IS NULL OR p.bairro_id = :bairro)
ORDER BY a.id, t.turno;
```

Após selecionar os trechos correspondentes, o oráculo deduplicou por agendamento, priorizando ida quando ambos correspondiam, e agrupou status/data/rota. A necessidade de atribuir uma reserva mista aos dois grupos permanece pendente, sem alterar o esperado do roteiro. Dias de motorista vieram de `COUNT(DISTINCT alocacao_diaria.data)` e rotas efetivamente escaladas no período, com os vínculos de faculdade/bairro; ida e volta do mesmo dia contaram uma vez. Leituras/recusas compararam 11 tabelas em conexões novas.

Foram inspecionados **15 PDF e 15 XLSX**: três tipos, sem filtro, UFC, IFCE/Campo, sem operação, nomes longos e dado legado com `=`. XLSX foi lido com openpyxl, conferindo abas, filtros, totais, linhas, categorias, motoristas e tipos das células. PDF foi lido com Poppler, comparando datas/números de todas as linhas, textos e rodapés; houve também inspeção das páginas renderizadas. Isso verifica o arquivo retornado pela API, sem homologar a UI do aplicativo.

Massa adicional de paginação: **42 dias úteis** em intervalo de **60 dias** (22/08 a 20/10/2026), criada com reservas/distribuições pela API e movida ao passado por fixture. PDF de **duas páginas**, com as 42 linhas preservadas. Maior duração das exportações: **110,54 ms**; período de dez anos: **27,98 ms / 3.525 bytes**, antes da massa adicional. Medições funcionais locais, sem representar teste de carga.

| Falha confirmada | Caso | Issue |
| --- | --- | --- |
| Nome legado de faculdade vira fórmula em oito células do XLSX | 010 | [#573](https://github.com/GOUOCE/GOUCE-app/issues/573) |
| PDF de motoristas sem operação omite mensagem presente na consulta/XLSX | 010 | [#574](https://github.com/GOUOCE/GOUCE-app/issues/574) |
| Card do PDF corta nome longo sem aviso; detalhamento mantém o nome completo | 010 | [#575](https://github.com/GOUOCE/GOUCE-app/issues/575) |

Issues classificadas como API/Back/HU-022/Não bloqueante e atribuídas a `jovirds`, autor do backend no PR #560. Apenas o JSON das falhas foi publicado no corpo das issues, com metadados e SHA-256 dos arquivos inspecionados; sem binários/evidências no Git. O texto `=SOMA(1+1)` foi fixture legada prevista; o cadastro regular recusou esse valor como nome de rota. Nenhuma fórmula foi executada/recalculada e não se alega entrada aceita pelo cadastro atual.

Parciais explícitas: atribuição única versus múltipla de reserva mista por faculdade/bairro (003/006); contar escala futura como dia trabalhado (007); motoristas zerados mantidos em relatório sem dados (009, conflito entre esperados dos CT-007/009). Mensagem e números sem dados foram atendidos; a lista não foi classificada como defeito presumido. Os quatro casos não receberam aprovação integral.

Histórico preservado após inativar P2, IFCE, Campo Velho e M2. Bairro com dependência retornou 409; a fixture PC-008 permitiu cobrir o estado inativo. IFCE foi reativada por fixture SQL. Todos os cadastros, nomes, siglas e campus foram restaurados e conferidos ao fim; o período principal voltou a 19/6/4/9 por HTTP/SQL. A escala futura de controle e as massas históricas permanecem apenas no banco isolado. Scripts, segredos e arquivos temporários ficaram fora do Git. Os 10 casos de UI foram executados em 01–02/12/2026 ([UI-HU-022.md](../ui/UI-HU-022.md)); a HU-021 tem entrega própria no PR #572.

## Reteste das correções — 30/11/2026

Código `a7b16f5305661a8860a4383139c7be48cb000a4b`, branch `fix/api-hu-022`, base develop `254e6acec`. Ambiente novo na porta 8222: stack `atu-qa-hu022-fix`, banco `hu022fix_qa`, PostgreSQL 15.17, MinIO próprio e migrations até `89_rodizio_ativo_unico`. Imagem de dependências reaproveitada com fonte desta branch montada em somente leitura. A preparação, os oráculos SQL e as fixtures documentadas acima foram repetidos no banco novo.

**299 chamadas HTTP reais; 7 casos passaram, 0 falharam e 4 ficaram parciais.** Os 15 PDF e 15 XLSX foram inspecionados novamente. A fixture legada com `=SOMA(1+1)` permaneceu texto em todas as células e os totais permaneceram numéricos (#573). PDF de motoristas sem operação exibiu a mensagem exata, preservando os quatro motoristas zerados (#574). O card preservou o nome completo de 133 caracteres com quebra de linha e altura adaptável (#575). A inspeção das páginas renderizadas confirmou ausência de corte/sobreposição; massa de 42 dias úteis paginou em duas páginas sem perder linhas. Maior exportação: **89,97 ms**; consulta de dez anos: **21,43 ms / 3.525 bytes**. Medições locais funcionais.

Os **18 testes automatizados dos relatórios passaram**, incluindo quatro regressões novas. Os resultados esperados foram preservados; permanecem parciais 003/006/007/009 pelos mesmos motivos de regra. Cadastros/nome/sigla/campus restaurados, matriz principal **19/6/4/9** reconferida por HTTP/SQL e demais stacks/checkout principal preservados. Issues corrigidas nesta branch, aguardando revisão e integração. Sem UI executada e sem binários, scripts temporários, segredos ou evidências de sucesso no Git.
