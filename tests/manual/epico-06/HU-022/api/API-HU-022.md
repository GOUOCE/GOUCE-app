# Testes manuais de API — HU-022 — Geração de Relatórios Quantitativos

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Frequência e Relatórios Gerenciais (EP-006) |
| Funcionalidade | HU-022 — Geração de Relatórios Quantitativos |
| Camada | API |
| Tipo de teste | Funcional manual essencial, integração com agendamentos, presenças e escala, regras de filtro, exportação, histórico e autorização — baseado em risco |
| Endpoints | `GET /relatorios/transporte-universitario` e `GET /relatorios/transporte-universitario/exportacao` (parâmetros `tipo`, `dataInicio`, `dataFim`, `faculdadeId`, `localidadeId`/`bairroId` e `formato`). Apoio: HU-013/014 (reservas), HU-016/017 (distribuição e escala), HU-021 (presença), cadastros de faculdade, bairro, rota e motorista. |
| Base do planejamento | `develop` `9f1af2ec` (módulo `backend/src/modulos/relatorios/`, PR #560, migration `87_indice_relatorio_transporte`); front do [PR #540](https://github.com/GOUOCE/GOUCE-app/pull/540), branch `feature/front-hu022`, commit `adc681bf`, ainda aberto |
| Branch de planejamento | `test/planejamento-api-ui-hu-022`, com entrega para `develop` |
| Revisão do planejamento | 30/11/2026 — requisitos 7.7.2 (HU-022), BDD `HU-022.feature` e leitura do código da `develop` |
| Ambiente | HTTP real `http://127.0.0.1:8222`; correção `a7b16f5305661a8860a4383139c7be48cb000a4b`; stack `atu-qa-hu022-fix`; PostgreSQL 15.17, banco `hu022fix_qa`, Alembic `89_rodizio_ativo_unico`; America/Fortaleza |
| Total de casos | 11 |
| Última execução | 30/11/2026 — reteste na branch `fix/api-hu-022`, criada da develop `254e6acec` |
| Testador | LLM — execução de API; Cauan Ricardo — revisão |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Retestada com resultados por variação | 11 | 7 | 0 | 4 | 0 | 0 |

## Pré-condições

| ID | Descrição |
| --- | --- |
| PC-01 | API e PostgreSQL reais em stack isolada, com as migrations da `develop` até a head `87_indice_relatorio_transporte`. Registrar URL, SHA, data/fuso e acesso de leitura às tabelas `agendamento`, `alocacao_diaria`, `alocacao_aluno`, `motorista`, `faculdade`, `bairro` e `rota_principal`. Sem `create_all` nem mock no lugar da integração HTTP. [Guia](README.md). |
| PC-02 | Tokens reais: administrador (seed `admin@gouce.app`); representante R1 da UFC; aluno aprovado; sem token. Credenciais fora do Git. |
| PC-03 | Cadastros pela API administrativa: IES UFC e IFCE; bairros Centro, Campo Velho e Planalto com pontos de parada; **P1 Rota Centro - UFC** e **P2 Rota Campo - IFCE**; ônibus V1 `ABC1D23` (3+2), V2 `DEF4G56` (2+1) e V3 `HIJ7K89` (4+0); motoristas M1, M2, M3 ativos e M4 sem alocação. |
| PC-04 | Massa de **período fechado de 5 dias úteis** (D1 a D5) já passados, com reservas ativas pela API da HU-013, distribuição confirmada (HU-016) e escala de motoristas (HU-017). Como a API da HU-013 só aceita reservas a partir de D+1, criar as reservas para os próximos dias e executar depois, ou mover a data das reservas e alocações para o passado no banco isolado (fixture documentada). Incluir reserva de ida, de volta e de ida e volta, com faculdades e bairros distintos, reserva cancelada e reserva sem alocação. |
| PC-05 | Presenças registradas pela API da HU-021 (só vale no dia da viagem): registrar `PRESENTE` e `FALTA` no dia de execução ou, no banco isolado, definir `presenca_status` das reservas do período e anotar a fixture. Deixar reservas `PENDENTE`. |
| PC-06 | Tabela de referência: para cada caso, calcular direto no banco os totais esperados (agendados, presentes, faltas e pendentes por dia, rota, faculdade e bairro) e comparar com a resposta. Registrar a consulta usada. |

## Contrato de referência

- Consulta: `GET /relatorios/transporte-universitario?tipo=&dataInicio=&dataFim=&faculdadeId=&localidadeId=` (administrador) devolve `filtros`, `mensagem`, `emitido_por`, `emitido_em`, `total_agendamentos`, `total_embarques`, `total_faltas`, `total_pendentes`, `taxa_comparecimento`, `taxa_faltas`, `rota_maior_demanda`, `linhas` (por dia e rota: `agendados`, `embarques`, `faltas`, `pendentes`, `taxa_presenca`, `localidades`, `faculdades_destino`), `motoristas` (`nome`, `dias_trabalhados`, `rotas_alocadas`, `escala`), `por_faculdade` e `por_bairro`.
- Tipos: `geral` (padrão), `agendamentos_embarques` (rótulo “Agendamentos e embarques”) e `motoristas` (“Motoristas”); `localidadeId` e `bairroId` são sinônimos.
- Exportação: `GET /relatorios/transporte-universitario/exportacao` com os mesmos filtros e `formato` `pdf` (`application/pdf`) ou `planilha` (`.xlsx`); nome `relatorio-transporte-universitario_<início>_<fim>.<ext>`.
- Regras: embarque é a reserva com `presenca_status` `PRESENTE`; taxa de comparecimento = embarques ÷ agendados × 100; faculdade vale para o destino na ida e a origem na volta; localidade é o bairro do ponto de embarque (ida) ou de desembarque (volta); ida e volta no mesmo dia contam 1 dia trabalhado do motorista.
- Recusas: 422 com `{message, fields}` quando a data final é anterior à inicial; 422 de validação para datas, tipo ou formato inválidos; 422 quando `localidadeId` e `bairroId` diferem; 401 sem token e 403 para quem não é administrador. Sem dados: 200 com `mensagem` “Nenhum dado encontrado para os filtros informados.”.

## Resumo da execução

Todas as chamadas usam o token do administrador, salvo indicação. Os totais esperados vêm de consultas diretas ao banco (PC-06). Os códigos HTTP refletem o contrato analisado; as regras vêm dos requisitos (seção 7.7.2), do BDD e das decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537). Os pontos em que os requisitos são omissos estão marcados como esperado inferido para confirmação com o PO.

### Seção A — Geração e tipos de relatório

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-API-001 | Gerar o relatório do período: totais, linhas por dia e rota e consistência com o banco | Período D1 a D5 sem filtros, tipo `geral`; reservas ativas e uma cancelada; presentes, faltas e pendentes definidos; comparar `total_*` e `linhas` com o banco. | 200 com totais e linhas iguais à contagem do banco; cancelada fora; `emitido_por` e `emitido_em` corretos. | ✅ PASSOU | BDD: geração, totais consistentes (API); AC-02. |
| CT-HU022-API-002 | Tipos de relatório e conteúdo de cada um | `tipo` `geral`, `agendamentos_embarques`, `Agendamentos e embarques`, `motoristas`, `Motoristas`, ausente e `xyz`. | Cada tipo devolve só o conteúdo previsto; rótulos aceitos; `xyz` recusado. | ✅ PASSOU | BDD: tipos de relatório; AC-01; risco: `geral` não consta nos requisitos. |

### Seção B — Filtros e indicadores

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-API-003 | Filtro de faculdade: destino na ida e origem na volta | Reservas: A (ida UFC), B (volta IFCE), C (ida UFC e volta IFCE), D (ida e volta UFC); filtros UFC e IFCE; faculdade inexistente. | Cada filtro conta o trecho cuja faculdade coincide; sem filtro a reserva com faculdades distintas não perde o trecho da volta. | ⚠️ PARCIAL | BDD: faculdade na ida e na volta; AC-01; risco: cada reserva conta uma só vez, pelo trecho da ida. |
| CT-HU022-API-004 | Filtro de bairro (localidade): ponto de embarque na ida e de desembarque na volta | Reservas com embarque no Centro e desembarque no Campo Velho; filtros Centro, Campo Velho, `localidadeId` e `bairroId`; os dois com valores diferentes; combinado com faculdade; bairro inexistente. | Cada filtro conta o ponto do trecho certo; os sinônimos equivalem; valores diferentes recusados. | ✅ PASSOU | BDD: bairro de embarque e desembarque; AC-01. |
| CT-HU022-API-005 | Só Presente conta como embarque e taxa de comparecimento | Dias com 0/0/3, 2/1/0, 1/1/1 e 1/0/2 e um dia sem reservas; ida e volta marcadas; reserva só pendente. | Embarque só para `PRESENTE`; taxa = embarques ÷ agendados × 100 com uma casa; sem divisão por zero. | ✅ PASSOU | BDD: só presença conta; taxa de comparecimento; AC-09; decisão do PO (#537). |
| CT-HU022-API-006 | Quantidade de alunos por dia, faculdade e localidade | Período com alunos de UFC e IFCE em Centro, Campo Velho e Planalto; reserva ida e volta com faculdades e bairros distintos; reserva cancelada; reserva sem alocação. | A soma de `por_faculdade`, a de `por_bairro` e a de `linhas` é igual a `total_agendamentos`; nomes e contagens batem com o banco. | ⚠️ PARCIAL | BDD: alunos por dia, faculdade e localidade; AC-02. |

### Seção C — Motoristas, histórico e validação

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-API-007 | Motoristas: dias trabalhados, rotas e dia com ida e volta | M1 com ida e volta no mesmo dia e em 3 dias; M2 em duas rotas; M3 inativado depois; M4 sem alocação; período com dias futuros alocados; filtro de faculdade e de bairro. | Dias trabalhados contam datas distintas; ida e volta no mesmo dia = 1; rotas e escala corretas; motorista sem alocação listado. | ⚠️ PARCIAL | BDD: dias trabalhados, ida e volta no mesmo dia; AC-07 e AC-08; risco: conta alocações futuras. |
| CT-HU022-API-008 | Histórico: inativar faculdade, bairro, rota e motorista não apaga períodos anteriores | Relatório do período D1 a D5 consultado antes e depois de inativar a IFCE, o bairro Campo Velho, a P2 e o motorista M2. | Os números e os nomes do período continuam iguais depois das inativações. | ✅ PASSOU | BDD: períodos anteriores continuam exibindo o cadastro inativado (RN-004). |
| CT-HU022-API-009 | Validação do período e dos parâmetros; sem dados | Final anterior à inicial; mesma data; datas ausentes; `2026-02-30`; `01/12/2026`; faculdade e bairro `0` e `-1`; período de 10 anos; período futuro; dia sem operação; sem dados em cada tipo. | 422 com campos indicados; mesma data aceita; sem erro 500; sem dados com a mensagem do requisito; período longo responde em tempo razoável. | ⚠️ PARCIAL | BDD: data final anterior; mesmo dia; sem dados; AC-04 e AC-05. |

### Seção D — Exportação e acesso

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-API-010 | Exportar em PDF e em planilha com os mesmos filtros e totais | Exportar o período D1 a D5 nos dois formatos e nos três tipos, com e sem filtro, sem dados, com muitos dias e com nomes especiais (acentos, `=SOMA(1+1)`, nomes longos); formato inválido. | Arquivos válidos com `Content-Type` e nome certos, mesmos totais e filtros da consulta e mensagem de nenhum dado quando for o caso. | ✅ PASSOU | BDD: exportação; AC-03; risco: nomes que começam com `=` na planilha e rótulos truncados no PDF. |
| CT-HU022-API-011 | Autenticação e perfis sem acesso ao relatório e à exportação | GET do relatório e da exportação sem token, com token inválido, aluno, representante e administrador (controle). | 401 sem credencial válida; 403 para aluno e representante nos dois endpoints; administrador com acesso; nada alterado. | ✅ PASSOU | BDD: API nega a geração e a exportação; sem token; RN-006. |

## Detalhamento dos casos

### Seção A — Geração e tipos de relatório

#### CT-HU022-API-001 — Gerar o relatório do período: totais, linhas por dia e rota e consistência com o banco

**Técnica/tipo:** Integração de contrato; verificação cruzada com contagem direta no banco (RNF-012).

**Dados de entrada:** `GET /relatorios/transporte-universitario?tipo=geral&dataInicio=<D1>&dataFim=<D5>`; reservas das cinco datas, P1 e P2; uma reserva cancelada e uma ativa sem alocação.

**Passos**

1. Calcular no banco, por dia e rota, os agendamentos ativos, as presenças `PRESENTE`, `FALTA` e `PENDENTE`.
2. Consultar o relatório e guardar HTTP e corpo.
3. Comparar `total_agendamentos`, `total_embarques`, `total_faltas`, `total_pendentes` e cada item de `linhas` com o banco.
4. Conferir `emitido_por` (administrador), `emitido_em` (data local) e `rota_maior_demanda`.

**Resultado esperado**

- HTTP 200; `total_agendamentos` é a quantidade de reservas ativas do período (a cancelada não entra) e `total_agendamentos` = `total_embarques` + `total_faltas` + `total_pendentes`.
- Cada linha traz a data, a rota, as localidades e faculdades e os agendados, embarques, faltas e pendentes iguais à contagem do banco, em ordem de data e de rota.
- A reserva ativa sem alocação aparece na linha “Sem rota alocada” e entra nos totais; registrar se isso é esperado para o administrador.
- `emitido_por` é o nome do administrador e `emitido_em` é a data de hoje em America/Fortaleza; `rota_maior_demanda` é a rota com mais agendados (empate pelo nome).

**Resultado obtido**

- HTTP 200 no período fechado de 23 a 27/11/2026: 19 agendamentos ativos, 6 embarques, 4 faltas e 9 pendentes, iguais à contagem independente no PostgreSQL. Reserva cancelada com presença fora do total; reserva sem alocação incluída em “Sem rota alocada”. Linhas por dia/rota, ordenação, identidade dos totais, emissor, data America/Fortaleza e rota de maior demanda conferidos. Consultas não alteraram as 11 tabelas observadas.
- Status: ✅ Passou.

---

#### CT-HU022-API-002 — Tipos de relatório e conteúdo de cada um

**Técnica/tipo:** Partição por tipo (geral, agendamentos e embarques, motoristas, inválido); rótulos.

**Dados de entrada:** Período D1 a D5 com escala de motoristas e reservas; uma consulta por tipo e por rótulo.

**Passos**

1. Consultar cada tipo e guardar HTTP e corpo.
2. Conferir quais blocos vêm preenchidos (`linhas`, `por_faculdade`, `por_bairro`, `motoristas`) em cada um.
3. Enviar `tipo` inválido e sem o parâmetro.

**Resultado esperado**

- `agendamentos_embarques`: `linhas`, `por_faculdade` e `por_bairro` preenchidos e `motoristas` vazio; `motoristas`: `motoristas` preenchido e sem linhas de agendamento; os rótulos “Agendamentos e embarques” e “Motoristas” equivalem aos códigos.
- Sem `tipo`: assume `geral`, que traz os dois grupos. Os requisitos só definem dois tipos (AC-01); registrar `geral` como extensão a confirmar com o PO.
- `tipo` inválido: 422 de validação, sem erro 500.

**Resultado obtido**

- Códigos geral/agendamentos_embarques/motoristas, rótulos “Agendamentos e embarques”/“Motoristas” e ausência de tipo retornaram 200. Rótulos equivaleram aos códigos; omissão equivaleram a geral. Os blocos de agendamentos e motoristas apareceram apenas nos tipos correspondentes; xyz retornou 422. geral foi registrado como extensão do contrato, sem desconsiderar os dois tipos exigidos.
- Status: ✅ Passou.

---

### Seção B — Filtros e indicadores

#### CT-HU022-API-003 — Filtro de faculdade: destino na ida e origem na volta

**Técnica/tipo:** Tabela de decisão faculdade do filtro × trecho da reserva (ida e volta, faculdades iguais e distintas).

**Dados de entrada:** `faculdadeId` da UFC e da IFCE, `faculdadeId=99999` e sem filtro; reservas A a D no mesmo dia; conferir `por_faculdade` e `linhas`.

**Passos**

1. Consultar sem filtro e com cada faculdade.
2. Calcular no banco os agendados por faculdade usando destino na ida e origem na volta e comparar.
3. Consultar `faculdadeId` inexistente e guardar HTTP, corpo e `filtros.faculdade_nome`.

**Resultado esperado**

- Filtro UFC conta A (ida), C (ida) e D; filtro IFCE conta B (volta) e C (volta); cada filtro bate com o banco.
- Sem filtro, a reserva C (ida na UFC e volta na IFCE) aparece também no total da IFCE em `por_faculdade`; se aparece só na UFC, registrar a perda do trecho da volta (esperado inferido do AC-01, o relatório mostra a quantidade de alunos por faculdade).
- Faculdade inexistente: 200 com a mensagem “Nenhum dado encontrado para os filtros informados.” e totais zero, sem erro 500; `filtros.faculdade_nome` mostra o rótulo usado.

**Resultado obtido**

- Filtros UFC/IFCE e faculdade inexistente conferidos por SQL com destino na ida/origem na volta, deduplicando a reserva após selecionar o trecho correspondente. Faculdade 99999: 200 vazio, mensagem exata e rótulo “Faculdade 99999”. Em D1, IFCE teve 1 reserva no agrupamento geral e 2 com filtro IFCE: a reserva C da ida UFC/volta IFCE entra no filtro, mas o agrupamento sem filtro atribui somente à ida. A exigência de contar nos dois grupos é inferida e conflita com soma única do CT-006; aguardando PO, sem defeito presumido.
- Status: ⚠️ Parcial.

---

#### CT-HU022-API-004 — Filtro de bairro (localidade): ponto de embarque na ida e de desembarque na volta

**Técnica/tipo:** Tabela de decisão bairro do filtro × ponto da reserva; combinação de filtros e sinônimos.

**Dados de entrada:** Reserva E (ida: ponto do Centro; volta: ponto do Campo Velho) e F (ida e volta no Centro); `localidadeId` e `bairroId`; `localidadeId=1&bairroId=2`; `faculdadeId` + `localidadeId`.

**Passos**

1. Consultar sem filtro, com o bairro Centro e com o Campo Velho.
2. Repetir com `bairroId` no lugar de `localidadeId` e com os dois valores diferentes.
3. Combinar com `faculdadeId`; calcular no banco e comparar.

**Resultado esperado**

- O filtro Centro conta E e F pela ida e F pela volta; o filtro Campo Velho conta E pela volta; os resultados batem com o banco (AC-01).
- `localidadeId` e `bairroId` com o mesmo valor dão o mesmo resultado; com valores diferentes: 422 “Informe apenas um valor para localidadeId/bairroId.”.
- Faculdade e bairro juntos aplicam os dois critérios ao mesmo trecho; um bairro inexistente devolve 200 vazio com a mensagem de nenhum dado.

**Resultado obtido**

- Centro, Campo Velho, Planalto e bairro inexistente conferidos contra SQL pelos pontos de embarque/desembarque reais. bairroId/localidadeId equivaleram isoladamente e juntos com o mesmo valor; valores divergentes retornaram 422 com a mensagem exata. Seis combinações faculdade/bairro usaram ambos os critérios no mesmo trecho e bateram com o banco, sem cruzar a faculdade da ida com o bairro da volta.
- Status: ✅ Passou.

---

#### CT-HU022-API-005 — Só Presente conta como embarque e taxa de comparecimento

**Técnica/tipo:** Tabela de decisão presentes × faltas × pendentes; valor-limite (zero agendados e arredondamento).

**Dados de entrada:** Reservas de um mesmo dia com os estados citados; `presenca_status` alterado no banco isolado conforme PC-05; consulta de cada dia e do período.

**Passos**

1. Definir os estados das reservas e consultar o período.
2. Conferir `embarques`, `faltas`, `pendentes` e `taxa_presenca` de cada linha e `taxa_comparecimento` e `taxa_faltas` do total.
3. Consultar um dia sem reservas e calcular `taxa_comparecimento` à mão com arredondamento (por exemplo, 1/3 = 33,3).

**Resultado esperado**

- Só `PRESENTE` conta como embarque; `FALTA` entra em faltas e `PENDENTE` em pendentes; a reserva sem check-in não conta como presença (AC-07 da HU-021).
- `taxa_comparecimento` = embarques ÷ agendados × 100 com uma casa decimal (2/3 = 66,7); `taxa_faltas` idem com as faltas.
- Com zero agendados as taxas são 0,0 e não há erro; a reserva de ida e volta com presença conta como **um** agendamento e **um** embarque.
- Se a reserva de ida e volta conta uma vez mesmo que o aluno só tenha embarcado em um dos trechos (a presença é por reserva na HU-021), registrar a observação.

**Resultado obtido**

- Cinco dias conferidos: (agendados/presentes/faltas/pendentes) 7/2/2/3, 3/0/0/3, 3/2/1/0, 3/1/1/1 e 3/1/0/2. Só PRESENTE contou como embarque; taxas totais e por linha bateram com SQL, incluindo 66,7%, 33,3% e zero sem divisão por zero. Reserva de ida e volta com presença contou uma vez, conforme esperado explícito; essa verificação não homologa presença independente dos trechos.
- Status: ✅ Passou.

---

#### CT-HU022-API-006 — Quantidade de alunos por dia, faculdade e localidade

**Técnica/tipo:** Integridade entre agrupamentos (soma por faculdade = soma por bairro = total).

**Dados de entrada:** Consulta sem filtros do período fechado; reservas variadas (PC-04); comparação com `GROUP BY` no banco por data, faculdade e bairro.

**Passos**

1. Consultar o relatório sem filtros.
2. Somar `agendamentos` de `por_faculdade` e de `por_bairro` e `agendados` das `linhas` e comparar com `total_agendamentos`.
3. Comparar cada faculdade e cada bairro com a contagem do banco.

**Resultado esperado**

- As três somas são iguais a `total_agendamentos`; cada faculdade (por sigla) e cada bairro tem a contagem do banco, ordenados por nome.
- Reserva sem alocação ou sem faculdade/bairro entra como “Sem rota alocada”, “Sem faculdade” ou “Sem bairro” em vez de sumir.
- Reserva cancelada não aparece. Se a reserva de ida e volta entra só por um trecho (ida), registrar a contagem esperada pelo AC-02 e a obtida.

**Resultado obtido**

- As somas de linhas, por_faculdade e por_bairro foram 19, iguais ao total de reservas. Categorias e ordenação conferidas contra SQL com uma atribuição por reserva. Fixture legada de H/D2 com IES/ponto nulos apareceu em “Sem faculdade”, “Sem bairro” e “Sem rota alocada”; cancelada não entrou. A categoria da volta da reserva mista não aparece no agrupamento geral; definir com o PO a atribuição múltipla antes de classificar defeito. Caso parcial, sem aprovação integral dessa regra.
- Status: ⚠️ Parcial.

---

### Seção C — Motoristas, histórico e validação

#### CT-HU022-API-007 — Motoristas: dias trabalhados, rotas e dia com ida e volta

**Técnica/tipo:** Partição por motorista (com e sem alocação; ativo e inativo) e valor-limite de dias; filtros.

**Dados de entrada:** Escala em D1 a D5 (M1: D1 ida e volta, D2 ida, D4 volta; M2: D1 em P2 e D3 em P1; M3 em D2 e depois inativo; M4 sem escala); alocação futura (D+2) fora do período e dentro dele.

**Passos**

1. Consultar `tipo=motoristas` do período e guardar HTTP e corpo.
2. Calcular no banco os dias distintos e as rotas de cada motorista e comparar `dias_trabalhados`, `rotas_alocadas` e `escala`.
3. Repetir com o filtro de faculdade e o de bairro; incluir um período que alcança datas futuras com escala.

**Resultado esperado**

- M1 tem 3 dias trabalhados (ida e volta do mesmo dia contam 1) e M2 tem 2, com as rotas e os dias da semana corretos em `escala` (AC-07 e AC-08).
- M4 aparece com 0 dia e “Sem alocação no período”; o motorista inativo aparece com “(Inativo)” e preserva os dias do período (RN-004).
- Com filtro de faculdade ou bairro só as rotas correspondentes entram; os motoristas sem escala nessas rotas aparecem com 0 dia. Registrar se a lista inteira de motoristas aparece mesmo sem relação com o filtro.
- Dia com alocação futura (viagem ainda não realizada): o relatório não deve contar como “dia trabalhado”; se contar, registrar a data, o período e o esperado inferido (confirmar com o PO).

**Resultado obtido**

- Dias distintos, rotas e escala conferidos por SQL. M1: 3 dias; ida/volta em D1 contaram 1. M2: 2 dias em duas rotas; M4: zero e “Sem alocação no período”. M3 inativado pela API manteve seus 2 dias com sufixo “(Inativo)”, depois reativado. Filtros por faculdade/bairro preservaram somente as rotas correspondentes, mantendo motoristas sem escala com zero. Ao incluir 02/12/2026 no período, M1 passou para 4 dias por contar uma escala futura: o esperado de excluir futuro é inferido e aguarda PO.
- Período que inclui 2026-12-02: M1 passou de 3 para 4 dias, pois conta escala futura. Excluir dias futuros é esperado inferido e aguarda PO. Todos os motoristas continuam listados com zero quando fora do filtro.
- Status: ⚠️ Parcial.

---

#### CT-HU022-API-008 — Histórico: inativar faculdade, bairro, rota e motorista não apaga períodos anteriores

**Técnica/tipo:** Transição de estado (ativo → inativo) e consistência antes e depois (RN-004).

**Dados de entrada:** Consulta de referência do período; inativar IFCE (`PATCH /faculdades/{id}/inativar`), bairro, rota P2 (`PATCH /rotas-principais/{id}/inativar`) e motorista M2; consultar de novo; reativar.

**Passos**

1. Guardar a resposta do período antes de qualquer inativação.
2. Inativar uma entidade por vez (as dependências podem exigir inativar na ordem rota, faculdade e bairro) e consultar o relatório a cada passo.
3. Comparar a resposta com a de referência; filtrar pela faculdade e pelo bairro inativos.
4. Reativar tudo ao fim.

**Resultado esperado**

- `total_*`, `linhas`, `por_faculdade`, `por_bairro` e `motoristas` do período continuam iguais; a faculdade, o bairro, a rota e o motorista inativos seguem com o nome (o motorista como “(Inativo)”).
- Filtrar pela faculdade ou pelo bairro inativo continua devolvendo os dados do período (RN-004).
- Se uma inativação for bloqueada por dependência (rota com escala, faculdade com rota), registrar a mensagem e usar fixture no banco isolado para cobrir o caso.

**Resultado obtido**

- Consulta antes/depois da inativação de P2, IFCE, Campo Velho e M2, uma entidade por vez: totais, linhas, categorias e motoristas preservados, apenas com o sufixo esperado do motorista inativo. Filtros pela faculdade/bairro inativos continuaram devolvendo o histórico. Dependências e eventuais fixtures estão nas observações; ao fim, cadastros reativados e resposta de referência restabelecida.
- Inativação bairros recusada 409; fixture PC008 aplicada para consultar histórico.
- IFCE reativada por fixture SQL no banco isolado; estado restaurado conferido. O endpoint de ativação desse cadastro é /ativar.
- Status: ✅ Passou.

---

#### CT-HU022-API-009 — Validação do período e dos parâmetros; sem dados

**Técnica/tipo:** Valor-limite de datas (final anterior, igual, futura, muito longa) e partição de parâmetros inválidos.

**Dados de entrada:** `dataInicio`/`dataFim` nas combinações citadas; `faculdadeId=0` e `-1`; `dataInicio=2016-01-01&dataFim=2026-12-31`; período futuro; sábado e domingo; mensagem em cada tipo.

**Passos**

1. Enviar cada combinação e guardar HTTP e corpo; medir o tempo do período longo.
2. Consultar um sábado e um período futuro em cada tipo.
3. Conferir que nenhuma variação grava dados ou gera erro 500.

**Resultado esperado**

- Final anterior à inicial: 422 com `message` “A data final deve ser igual ou posterior à data inicial.” e `fields` `dataInicio` e `dataFim` (AC-05); mesma data: 200 (BDD: período de um dia).
- Datas ausentes, inexistentes ou em formato errado e ids menores ou iguais a zero: 422 de validação, sem erro 500.
- Sem operação ou período futuro: 200 com `mensagem` “Nenhum dado encontrado para os filtros informados.”, totais zero e listas vazias, em cada tipo (AC-04 e FA-001).
- Período muito longo (10 anos) responde sem erro e em tempo razoável; se não houver limite de período e a resposta ficar lenta ou grande, registrar o tempo e o tamanho (esperado inferido).

**Resultado obtido**

- Período invertido retornou 422 com mensagem exata e fields dataInicio/dataFim; mesmo dia aceito. Datas ausentes/inexistentes/mal formatadas e ids 0/-1/abc em faculdadeId/localidadeId/bairroId retornaram 422 sem gravação ou 500. Período de dez anos medido abaixo. Sábado sem operação e período futuro sem escala retornaram a mensagem exata de nenhum dado e totais zero nos três tipos. geral/motoristas mantiveram quatro motoristas com zero dias, coerente com CT-007 e divergente da expectativa de listas totalmente vazias do CT-009: alinhamento do oráculo pendente, sem bug presumido só por essa lista.
- Período de 10 anos no reteste: 21.43 ms, 3525 bytes; limite máximo de período não definido.
- Sem dados, geral/motoristas mantêm quatro motoristas com zero dias, coerente com CT007, enquanto CT009 pede listas vazias. Divergência do oráculo sem violação AC04 demonstrada: mensagem e números corretos. Não abrir defeito apenas por essa lista.
- Status: ⚠️ Parcial.

---

### Seção D — Exportação e acesso

#### CT-HU022-API-010 — Exportar em PDF e em planilha com os mesmos filtros e totais

**Técnica/tipo:** Partição por formato; verificação cruzada do arquivo com a tela; conteúdo especial.

**Dados de entrada:** `GET /relatorios/transporte-universitario/exportacao?formato=pdf|planilha&...`; faculdade cujo nome começa com `=`; rota com 80 caracteres; período de 60 dias; `formato=csv`.

**Passos**

1. Exportar PDF e planilha com os mesmos parâmetros da consulta e salvar os arquivos fora do repositório.
2. Abrir o PDF e a planilha e comparar totais, filtros, linhas, motoristas e mensagem com a resposta da consulta.
3. Repetir sem dados, com muitos dias e com os nomes especiais; enviar `formato=csv`.
4. Medir o tempo de cada exportação.

**Resultado esperado**

- HTTP 200 com `Content-Type` `application/pdf` ou `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` e `Content-Disposition` com `relatorio-transporte-universitario_<início>_<fim>.pdf|xlsx`.
- O conteúdo tem os mesmos filtros, totais e linhas da consulta (AC-03); a planilha tem as abas Resumo, Agendamentos, Por faculdade, Por bairro e Motoristas conforme o tipo; sem dados o arquivo traz a mensagem de nenhum dado.
- Um nome começando com `=` não pode virar fórmula na planilha; texto longo não pode ser cortado sem aviso no PDF e muitos dias paginam sem perder linhas.
- `formato` inválido (`csv`): 422 de validação; as exportações levam até 3 s para o período de teste (RNF-001).

**Resultado obtido**

- Reteste em 30/11/2026 no commit `a7b16f5305661a8860a4383139c7be48cb000a4b`: os três defeitos de exportação deixaram de ocorrer. HTTP, MIME, nomes de arquivo, filtros, totais, linhas e recusas foram novamente conferidos.
- Variação de fórmula usa fixture legada de faculdade prevista no CT010; não representa entrada aceita pelo CRUD atual.
- 30 exportações válidas: 15 PDF e 15 XLSX, incluindo três tipos, filtros, ausência de dados, nomes longos/acentos e fixture legada com =. XLSX conferido com openpyxl, PDF com Poppler (texto, datas/números de todas as linhas e paginação).
- Planilha: nome de faculdade =SOMA(1+1), semeado como dado legado e restaurado, permaneceu texto literal em todas as células, sem fórmulas. Nenhuma fórmula foi executada.
- PDF do tipo motoristas sem operação preservou a mensagem de nenhum dado devolvida pela consulta, mantendo os motoristas com zero dias. Demais cabeçalhos, nomes de arquivo, abas, números e linhas foram conferidos; arquivos apenas temporários fora do Git.
- Maior duração das exportações: 89.97 ms. Massa adicional: 42 dias úteis em intervalo de 60 dias (22/08 a 20/10/2026), criada por API e movida ao histórico por fixture PC-04/05.
- Card de maior demanda preservou o nome completo de 133 caracteres com quebra de linha e altura adaptável. Filtro de campus mantém reticências explícitas já existentes.
- Renderização do PDF inspecionada: nome completo no card, sem sobreposição; continuação da tabela e rodapés preservados. PDF da massa de 42 dias úteis: duas páginas, sem perda de linhas.
- Issues corrigidas nesta branch: [#573](https://github.com/GOUOCE/GOUCE-app/issues/573), [#574](https://github.com/GOUOCE/GOUCE-app/issues/574) e [#575](https://github.com/GOUOCE/GOUCE-app/issues/575). A execução inicial falhou; o JSON original permanece nas issues. Integração depende da revisão do PR.
- Status: ✅ Passou.

---

#### CT-HU022-API-011 — Autenticação e perfis sem acesso ao relatório e à exportação

**Técnica/tipo:** Partição por perfil; autorização (RN-006).

**Dados de entrada:** Mesma consulta e mesma exportação enviadas com cada credencial.

**Passos**

1. Enviar a consulta e a exportação com cada credencial e guardar HTTP e corpo.
2. Conferir que nenhum dado do relatório vem nas respostas negadas.

**Resultado esperado**

- Sem token ou com token inválido: 401. Aluno e representante: 403 “Acesso negado”, sem dados do relatório, na consulta e na exportação.
- Administrador: 200 na consulta e na exportação.
- Nenhuma chamada altera dados (o relatório é somente leitura).

**Resultado obtido**

- Consulta e exportações PDF/XLSX: sem token e token inválido retornaram 401; aluno aprovado e representante promovido retornaram 403, sem dados do relatório ou arquivo. Administrador teve consulta 200; controles de exportação estão no CT-010. Nenhuma consulta/exportação alterou as 11 tabelas observadas.
- Status: ✅ Passou.

---

## Rastreabilidade

| Critério/regra | Casos API | Complemento |
| --- | --- | --- |
| AC-01 — tipo, período, faculdade e localidade | 001, 002, 003, 004 | UI-002, UI-004, UI-005 |
| AC-02 — cruzamento de agendamentos com a frequência e totais | 001, 005, 006 | UI-003 |
| AC-03 — exportação em PDF e planilha | 010 | UI-008 |
| AC-04 / FA-001 — filtro sem resultados | 009 | UI-007 |
| AC-05 / FA-002 — data final anterior à inicial | 009 | UI-006 |
| AC-06 / RN-006 — somente administrador | 011 | UI-001, UI-010 |
| AC-07 e AC-08 — dias trabalhados e rotas de cada motorista | 007 | UI-003, UI-004 |
| AC-09 — agendamentos, embarques e taxa de comparecimento | 001, 005 | UI-003 |
| RN-004 — histórico preservado | 008 | UI-010 |
| Presença da HU-021 como fonte do embarque | 005 | — |
| RNF-001 — resposta em até 3 s | 003, 009, 010 | — |
| RNF-012 — consistência dos totais | 001, 006 | UI-003 |

## Defeitos encontrados na execução inicial

Os três foram corrigidos e retestados nesta branch; aguardam revisão e integração. O histórico e as evidências originais permanecem nas issues.

| Caso | Defeito | Issue |
| --- | --- | --- |
| 010 | Nome legado de faculdade é serializado como fórmula no XLSX | [#573](https://github.com/GOUOCE/GOUCE-app/issues/573) |
| 010 | PDF de motoristas sem operação omite a mensagem de nenhum dado | [#574](https://github.com/GOUOCE/GOUCE-app/issues/574) |
| 010 | Card do PDF corta silenciosamente o nome longo da rota de maior demanda | [#575](https://github.com/GOUOCE/GOUCE-app/issues/575) |

## Observações gerais

- Referências: [requisitos, seção 7.7.2](../../../../../docs/requisitos.md), [BDD HU-022](../../../../../bdd/features/epico-06/HU-022.feature) e [README do BDD do épico 06](../../../../../bdd/features/epico-06/README.md). Mensagens de API vêm do código; as de interface vêm dos requisitos ou das telas.
- O README do BDD do épico 06 ainda diz que não há API da HU-022; a API está na `develop` (PR #560) e o front no PR #540. Quando houver divergência, o requisito prevalece e a divergência é registrada.
- O embarque depende da presença da HU-021, registrada só no dia da viagem; para períodos fechados a LLM usa fixture documentada no banco isolado.
- Execução por HTTP e banco reais em 30/11/2026; resultados por variação acima. Esperados inferidos pendentes não foram convertidos em aprovação ou defeito presumido.

## Registro da execução inicial

Base executada: develop `5615e10deaf52cd3728f741c3215a7fb020b3dd4`, branch própria `test/execucao-api-hu-022`. Imagem da mesma revisão com dependências declaradas, API e PostgreSQL reais em stack exclusiva na porta 8122, MinIO e segredos próprios; migrations Alembic até `88_create_avisos`. O head 87 do planejamento foi superado pela develop. Sem `create_all`, mocks ou alterações de produto/relógio. Checkout principal e outras stacks preservados.

Cadastros, promoção do representante, reservas, cancelamento, distribuição e escala foram preparados pela API. Usuários aprovados/documentos sintéticos foram semeados. PC-04/05: reservas e alocações criadas para 07 a 11/12 foram movidas para o período fechado 23 a 27/11/2026; presenças históricas foram definidas no banco isolado. H/D2 teve IES/ponto nulos por fixture legada explícita para verificar categorias ausentes. A reserva cancelada foi mantida com presença apenas na fixture histórica para provar sua exclusão. Há também uma escala futura de M1 em 02/12, usada somente na variação correspondente.

O oráculo SQL lê os dois trechos reais de cada reserva, aplica os filtros ao mesmo trecho e só depois deduplica por agendamento; conta os estados diretamente e compara totais/linhas/categorias. Não chama serviços do produto para calcular esperados. Reservas com dois trechos da mesma faculdade contam uma vez; a atribuição em múltiplas categorias de uma reserva mista permanece pendente do PO. Leituras/recusas compararam snapshots de 11 tabelas em conexões novas.

Somente falhas confirmadas possuem JSON diretamente no corpo de issues do GitHub. Nenhuma pasta de execução/evidência nem arquivo JSON de evidência foi adicionado ao repositório. Scripts, segredos e arquivos exportados inspecionados ficaram temporariamente fora do Git. Os 10 casos de UI não foram executados.

Chamadas HTTP reais, incluindo preparação, controles e exportações: **302**.

As três issues foram classificadas como bug/API/Back/HU-022/Não bloqueante e atribuídas a `jovirds`, autor do backend no PR #560. O corte do card foi conferido no PDF renderizado; o nome completo permaneceu no detalhamento, sem perda das linhas. A fórmula veio de fixture legada prevista, sem alegar aceitação pelo cadastro regular e sem executar/recalcular a expressão. Ao fim, cadastros/nomes/campus/siglas foram restaurados e a matriz 19/6/4/9 reconferida por HTTP e SQL.

## Reteste das correções — 30/11/2026

Branch `fix/api-hu-022`, criada da develop atualizada `254e6acecdb7f2176812f9e9dd74ae69e56281c8`; código testado `a7b16f5305661a8860a4383139c7be48cb000a4b`. Stack exclusiva `atu-qa-hu022-fix`, API na porta 8222, PostgreSQL 15.17 e MinIO próprios. Banco novo `hu022fix_qa`, criado pelas migrations até `89_rodizio_ativo_unico`. Imagem de dependências existente com o código desta branch montado em somente leitura.

Foram **299 chamadas HTTP reais** para preparar a massa e repetir os 11 casos: **7 passaram, nenhuma falha e 4 parciais**. Matriz principal restaurada e reconferida por HTTP/SQL: **19/6/4/9**. Os métodos e fixtures da execução inicial foram repetidos em banco novo; sem mock ou `create_all` nesta execução HTTP.

Inspeção de **15 PDF e 15 XLSX**, incluindo as três reproduções, nomes longos, ausência de dados e 42 dias úteis em intervalo de 60 dias. Zero células de fórmula; números mantidos como números. Mensagem vazia presente mesmo com motoristas zerados. Card com rota completa de 133 caracteres e altura adaptável. PDF paginado com duas páginas e 42 linhas. Maior exportação: **89,97 ms**. Arquivos retornados pela API conferidos com openpyxl/Poppler e páginas renderizadas; UI permanece pendente.

Complemento automatizado: **18 testes passaram**, incluindo quatro novas regressões de texto literal, mensagem com motoristas cadastrados, nome longo e palavra longa sem ultrapassar a largura. Testes unitários existentes são complementares à execução HTTP, não substituem o banco PostgreSQL migrado. As parciais 003/006/007/009 continuam aguardando alinhamento de regra, sem alterar os esperados. Nenhuma nova falha confirmada; sem nova evidência de sucesso publicada nem pastas/arquivos de evidência no Git.
