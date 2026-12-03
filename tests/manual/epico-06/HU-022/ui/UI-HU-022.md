# Testes manuais de UI — HU-022 — Geração de Relatórios Quantitativos

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Frequência e Relatórios Gerenciais (EP-006) |
| Funcionalidade | HU-022 — Geração de Relatórios Quantitativos |
| Camada | UI — celular ou web |
| Tipo de teste | Funcional manual essencial, integração, validação de formulário e exportação — baseado em risco |
| Telas | Mais → Relatórios (formulário de filtros) → Resultados (cartões, motoristas, quantidade por faculdade e por bairro, detalhamento por dia e rota) → Exportar (PDF ou planilha). |
| Base do planejamento | Front do [PR #540](https://github.com/GOUOCE/GOUCE-app/pull/540), branch `feature/front-hu022`, commit `adc681bf`, sobre a `develop` `0796572c`, com a API da `develop` `9f1af2ec` (PR #560); as telas de relatório **não estão na `develop`** |
| Branch de planejamento | `test/planejamento-api-ui-hu-022`, com entrega para `develop` |
| Revisão do planejamento | 30/11/2026 — requisitos 7.7.2 (HU-022), BDD `HU-022.feature` e leitura do código |
| Ambiente | Expo web `http://localhost:8402` (Brave); front [PR #540](https://github.com/GOUOCE/GOUCE-app/pull/540), branch `feature/front-hu022`, HEAD `73816ee9` (já atualizado com a `develop` `bcfe8e4f`); API `develop` `bcfe8e4f`, `http://localhost:8220`; stack isolada `atu-qa-hu022-ui`, PostgreSQL, fuso America/Fortaleza. Desvio do PC-01: o planejamento citava o front `adc681bf` sobre a `develop` `0796572c`; como o PR #540 já estava atualizado com a `develop` `bcfe8e4f`, foi testado o HEAD `73816ee9` e bastou um único build (sem build B). |
| Total de casos | 10 |
| Última execução | 01–02/12/2026 |
| Testador | Cauan Ricardo — execução manual; LLM (Claude Code) — massa e conferência de API e banco na preparação |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ✅ Executada | 10 | 2 | 4 | 3 | 1 | 0 |

## Pré-condições

| ID | Descrição |
| --- | --- |
| PC-01 | Front do PR #540 (`adc681bf`) com a API da `develop` `9f1af2ec`. Sem esse build as telas de relatório não existem e os casos ficam bloqueados. A branch foi aberta sobre a `develop` `0796572c`: registrar o SHA e testar também com a branch atualizada. Registrar URL, SHAs e navegador. |
| PC-02 | Cauan executa a UI; a LLM prepara a massa pela API e confere API e banco depois de cada caso. Administrador, representante e aluno prontos. |
| PC-03 | Massa da [suíte de API](../api/API-HU-022.md): período fechado de 5 dias úteis (D1 a D5) com reservas de ida, de volta e de ida e volta, faculdades UFC e IFCE, bairros Centro, Campo Velho e Planalto, presenças e faltas, reserva cancelada, reserva sem alocação e escala de motoristas. |
| PC-04 | O período fechado precisa de datas passadas e presenças: a LLM prepara a massa com a fixture documentada no banco isolado (datas e `presenca_status`) e registra os ajustes; a LLM também calcula no banco os totais esperados de cada caso. |
| PC-05 | Para as falhas de comunicação, a LLM mantém acesso independente à API e ao banco; para a exportação, Cauan salva os arquivos fora do repositório e informa o nome e o formato. |
| PC-06 | Os esperados seguem os requisitos 7.7.2, o BDD e a leitura do código; os riscos do [guia da API](../api/README.md) não são defeitos reproduzidos. Toda a suíte está pendente. |

## Resumo da execução

Executar na ordem e registrar cada variação. A LLM confere API e banco depois dos casos que geram e exportam relatórios. Os casos dependem do build do PR #540.

### Seção A — Acesso e filtros

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-UI-001 | Acesso ao relatório pelo menu Mais e perfis sem acesso | Administrador autenticado na aba Mais; representante e aluno procurando o menu; endereço direto da tela de relatórios. | Menu leva ao formulário de relatório; aluno e representante não veem o menu e a URL direta é negada. | ✅ PASSOU | BDD: menu de relatórios não é exibido sem perfil administrativo; RN-006. Tela intitulada "Relatórios" (item do menu "Relatórios quantitativos"); suíte citava "Relatório Quantitativo" — divergência de nome, sem issue. |
| CT-HU022-UI-002 | Formulário: tipo, datas e listas de faculdade e bairro | Abrir o formulário; listas de faculdades e bairros; faculdade e bairro inativados; falha ao carregar as listas; tipos disponíveis. | Tipo com as opções do requisito, datas em DD/MM/YYYY, listas com “Todas as faculdades” e “Todos os bairros” e cadastros ativos. | ❌ FALHOU | BDD: filtros por período, faculdade e localidade; AC-01. Sem campo de bairro e falha silenciosa na carga das listas (sem API). Issues #593, #594. |

### Seção B — Geração e leitura do relatório

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-UI-003 | Gerar o relatório e ler os cartões, as tabelas e o detalhamento | Período D1 a D5 sem filtros, tipo Agendamentos e embarques; conferir cartões, motoristas, quantidade por faculdade e por bairro e detalhamento por dia e rota. | Todos os números e textos iguais à API e ao banco, inclusive taxa de comparecimento e rota de maior demanda. | ❌ FALHOU | BDD: geração; só presença conta; taxa de comparecimento; alunos por dia, faculdade e localidade; AC-02, AC-07, AC-09. Cartões corretos, mas pendentes, por faculdade/bairro e detalhamento não são exibidos em nenhum tipo. Issue #595. |
| CT-HU022-UI-004 | Tipos de relatório e chips dos filtros | Gerar cada tipo para o mesmo período; conferir quais seções aparecem e os chips de filtro (tipo, período, faculdade e bairro). | Cada tipo mostra só o que lhe cabe e os chips refletem o que foi pedido. | ❌ FALHOU | BDD: tipos de relatório; AC-01; AC-07 e AC-08. Tipo Motoristas mostra totais zerados e omite a escala; chip de bairro ausente. Issues #595, #596. |
| CT-HU022-UI-005 | Filtros de faculdade e de bairro na tela | Faculdade UFC; faculdade IFCE; bairro Centro; bairro Campo Velho; faculdade e bairro juntos; reserva com ida na UFC e volta na IFCE. | Cada combinação mostra só os agendamentos do trecho que coincide; chips e totais corretos. | 🚫 parcial | BDD: filtro de faculdade na ida e na volta; filtro de bairro (embarque e desembarque); AC-01. Faculdade ✅; bairro e combinação não executáveis (sem campo). Issue #593. |

### Seção C — Validação, exportação e falhas

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-UI-006 | Validação do período: obrigatórios, formato e data final anterior | Datas vazias; `1/12/2026`; `2026-12-01`; `31/02/2026`; final anterior à inicial; mesma data; período de 10 anos; texto livre. | Mensagens claras em português nos campos, sem consulta enquanto houver erro; mesma data aceita. | ❌ FALHOU | BDD: data final anterior bloqueia a busca; mesmo dia; data obrigatória; AC-05 e FA-002. Data inexistente (31/02) é "rolada" sem aviso; formato AAAA-MM-DD aceito. Issue #597. |
| CT-HU022-UI-007 | Filtros sem resultado e dia sem operação | Fim de semana; período futuro; faculdade sem reservas; bairro sem reservas; cada tipo de relatório. | Mensagem “Nenhum dado encontrado para os filtros informados.” e cartões zerados, sem erro. | ⚠️ PARCIAL | BDD: filtros sem dados; AC-04 e FA-001. Mensagem exata (AC-04) nos três tipos; cartões/tabelas somem por completo em vez de zerados; Exportar fica oculto. Sem issue — pendência para o PO. |
| CT-HU022-UI-008 | Exportar o relatório em PDF e em planilha | Exportar o relatório do CT-HU022-UI-003 em PDF e em planilha; cancelar o modal; exportar com filtros; conferir nome, abas e conteúdo. | Arquivo com os mesmos filtros e totais da tela; mensagem de conclusão; nome padronizado. | ⚠️ PARCIAL | BDD: exportação; AC-03; o texto do PR #540 fala em CSV, mas o código exporta .xlsx. Exportação fiel à API; modal rotula "Planilha (.csv)" e entrega .xlsx. Issue #595. |
| CT-HU022-UI-009 | Falhas de comunicação, sessão expirada e duplo toque | API fora do ar ao abrir o formulário, ao gerar e ao exportar; sessão expirada; erro 422 do servidor; dois toques seguidos em Gerar e em Exportar. | Erro claro e possibilidade de repetir, sem relatório inventado e sem arquivos duplicados. | ⚠️ PARCIAL | Risco de leitura: o front mostra uma mensagem genérica para qualquer erro da API (inclusive 422). Sessão expirada não leva ao login (achado transversal, também na HU-020). Issue #594. |

### Seção D — Acesso e histórico

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-UI-010 | Histórico: cadastros inativados continuam no relatório de períodos anteriores | Relatório do período D1 a D5 antes e depois de inativar uma faculdade, um bairro, uma rota e um motorista. | Os números e os nomes do período não mudam; o motorista inativo aparece como “(Inativo)”. | ✅ PASSOU | BDD: períodos anteriores continuam exibindo o cadastro inativado; RN-004. Totais, tabelas e detalhamento preservados; motorista inativo marcado corretamente. Faculdade bloqueada por dependência (409) até inativar a rota — sem fixture necessária. |

## Detalhamento dos casos

### Seção A — Acesso e filtros

#### CT-HU022-UI-001 — Acesso ao relatório pelo menu Mais e perfis sem acesso

**Técnica/tipo:** Funcional positivo, navegação e partição por perfil (administrador, representante, aluno).

**Dados de entrada:** Administrador, representante R1 e aluno aprovado; aba Mais; endereço `/relatorios`.

**Passos**

1. Entrar como administrador, abrir a aba **Mais** e anotar o título e o subtítulo do item de relatórios.
2. Tocar no item e conferir o formulário e a seta de voltar.
3. Entrar como representante e como aluno e procurar o item; tentar abrir o endereço direto do relatório.

**Resultado esperado**

- O administrador vê o item de relatórios na aba Mais e ele abre a tela **Relatório Quantitativo**; o nome do item deve falar de relatórios (“Relatórios quantitativos” no PR #540; “Relatórios operacionais” na `develop`); registrar o texto exibido.
- Aluno e representante não veem o menu de relatórios e o endereço direto é negado ou redireciona (RN-006); nenhum dado é exibido.
- A seta de voltar retorna à aba Mais sem perder a sessão.

**Resultado obtido**

- Administrador, aba Mais: seção "Acompanhamento" com "Relatórios quantitativos" / "Métricas de lotação, frota e motoristas" → abre `/relatorios`, com o título "Relatórios" (a suíte citava "Relatório Quantitativo"; divergência de nome, sem issue).
- Seta de voltar no formulário retorna à aba Mais sem perder a sessão.
- Representante R1: a aba Mais não mostra o item; endereço direto `/relatorios` cai em "Acesso Negado" / "Você não tem permissão para acessar esta área." / "Erro 403 - Forbidden", sem nenhum dado.
- Aluno: mesmo resultado do representante — item ausente na aba Mais e "Acesso Negado" na URL direta.
- Status: ✅ Passou (com observação de nome da tela).

---

#### CT-HU022-UI-002 — Formulário: tipo, datas e listas de faculdade e bairro

**Técnica/tipo:** Partição de campos (obrigatórios, listas carregadas da API) e de estados (carregando, falha).

**Dados de entrada:** Formulário recém-aberto; IES UFC, IFCE e uma inativa; bairros Centro, Campo Velho e Planalto e um inativo; a LLM derruba a API para a falha.

**Passos**

1. Abrir o formulário e conferir os campos, a ordem e os valores padrão.
2. Abrir a lista de tipos, de faculdades e de bairros e anotar as opções.
3. Pedir à LLM que inative uma faculdade e um bairro e reabrir; depois derrubar a API e reabrir o formulário.

**Resultado esperado**

- O formulário tem Tipo de Relatório (Agendamentos e embarques e Motoristas), Data Inicial e Data Final (DD/MM/YYYY), Faculdade (IES) e Localidade/Bairro; as listas têm “Todas as faculdades” e “Todos os bairros” e as opções cadastradas.
- Registrar se a lista de tipos inclui “Geral”, que os requisitos não definem (AC-01 cita dois tipos).
- As faculdades e bairros inativos não devem poder ser filtrados como se estivessem ativos; se aparecerem, registrar (o histórico da RN-004 é mostrado no relatório, não na lista de escolha).
- Com a API fora do ar a tela mostra “Não foi possível carregar faculdades e bairros. Tente novamente.”, sem travar.

**Resultado obtido**

- Formulário: Tipo (Geral, Agendamentos e embarques, Motoristas — "Geral" fora do AC-01), Início/Fim em texto livre DD/MM/YYYY (pré-preenchidos com 01/09/2026–20/10/2026), Faculdade ("Todas as faculdades" + cadastradas em ordem alfabética). **Não há campo de Localidade/Bairro** em nenhum lugar da tela.
- Faculdade inativada (UNIFOR): some da lista ao recarregar o formulário ✅.
- API fora do ar: a lista de faculdades cai para só "Todas as faculdades", **sem nenhuma mensagem de erro** (a suíte espera "Não foi possível carregar faculdades e bairros. Tente novamente."); o botão "Gerar relatório" continua habilitado.
- Causa: `relatorioService.obterOpcoesFiltros()` usa `Promise.allSettled` e vira lista vazia sem nunca lançar; `index.tsx` não tem estado de erro para a carga das listas. O filtro de bairro já existe em `relatorioService.ts` (`bairroId`→`localidadeId`, aceito pela API), mas `index.tsx`/`resultado.tsx` nunca o usam.
- Status: ❌ Falhou — falta o filtro de localidade/bairro do AC-01 e falha silenciosa na carga das listas. Issues #593, #594.

---

### Seção B — Geração e leitura do relatório

#### CT-HU022-UI-003 — Gerar o relatório e ler os cartões, as tabelas e o detalhamento

**Técnica/tipo:** Verificação cruzada da tela com a API e o banco; partição por seção.

**Dados de entrada:** Massa do período fechado (PC-03) com presentes, faltas, pendentes, reserva cancelada e reserva sem alocação.

**Passos**

1. Preencher o período e tocar em **Gerar Relatório**.
2. Ler os cartões Agendamentos, Embarques, Faltas registradas, Pendentes, taxa de comparecimento e Rota com maior demanda.
3. Ler Dias trabalhados por motorista, Quantidade por faculdade, Quantidade por bairro e o Detalhamento por dia e rota.
4. Pedir à LLM que compare cada valor com a API e com a contagem do banco.

**Resultado esperado**

- Os cartões mostram os totais do período iguais à API; a taxa de comparecimento aparece no formato brasileiro (por exemplo, 66,7%) e é embarques ÷ agendados × 100; a reserva cancelada não é contada.
- As tabelas por faculdade e por bairro somam o total de agendamentos; o detalhamento lista cada dia e rota com agendados, embarques, faltas e pendentes e as localidades e faculdades.
- Dias trabalhados por motorista mostra uma linha por motorista, com ida e volta no mesmo dia contando um dia.
- A reserva sem alocação aparece como “Sem rota alocada” (registrar o texto e a posição).

**Resultado obtido**

- Agendamentos e embarques, 23/11–27/11/2026, Todas as faculdades: "Resultado geral" — Agendamentos 17; Embarques 12 (70,6%); Faltas registradas 3 (17,6%); Rota com maior demanda "Rota Centro - UFC" — valores iguais à API/banco ✅.
- **Não aparecem na tela**, embora a API os devolva: cartão de Pendentes (2), "Quantidade por faculdade", "Quantidade por bairro" e o "Detalhamento por dia e rota" (inclusive a linha "Sem rota alocada" da reserva sem alocação, 25/11). A tela termina no botão "Exportar".
- Tipo Geral, mesmo período: mesmos 4 valores + "Dias trabalhados por motorista" ("Motorista Alfa Hu Vinte e Dois — 5 dias • Rota Campo Velho - IFCE"; Beta e Delta — 0 dias • Sem alocação; Gama — 5 dias • Rota Centro - UFC) — igual à API; mesmas seções ausentes.
- Causa: `resultado.tsx` só lê `total_agendamentos`, `total_embarques`, `taxa_comparecimento`, `total_faltas`, `taxa_faltas`, `rota_maior_demanda` e `motoristas`; nunca lê `total_pendentes`, `por_faculdade`, `por_bairro` nem `linhas`, embora declarados no DTO e devolvidos pela API.
- Status: ❌ Falhou — valores exibidos corretos, mas pendentes, totais por faculdade/bairro e detalhamento por dia e rota não aparecem em nenhum tipo. Issue #595.

---

#### CT-HU022-UI-004 — Tipos de relatório e chips dos filtros

**Técnica/tipo:** Partição por tipo (Agendamentos e embarques, Motoristas, Geral); consistência dos filtros exibidos.

**Dados de entrada:** Período D1 a D5; escala de motoristas e reservas; sem filtros e depois com faculdade e bairro.

**Passos**

1. Gerar **Agendamentos e embarques** e anotar as seções exibidas.
2. Voltar e gerar **Motoristas**; depois, se existir, **Geral**.
3. Em cada resultado ler os chips (tipo, período, faculdade, bairro) e comparar com o escolhido.

**Resultado esperado**

- Agendamentos e embarques: cartões, quantidade por faculdade e bairro e detalhamento por dia e rota, sem lista de motoristas; Motoristas: dias trabalhados, rotas e dias da semana de cada motorista, sem os totais de agendamentos.
- Os chips mostram o tipo, o período (DD/MM/YYYY) e “Todas as faculdades” e “Todos os bairros” quando não há filtro.
- A tela e a API (CT-HU022-API-002) mostram o mesmo conteúdo para cada tipo.

**Resultado obtido**

- Agendamentos e embarques: só os cartões, sem motoristas ✅; sem faculdade/bairro/detalhamento ❌ (mesmo defeito do UI-003).
- Geral: cartões + "Dias trabalhados por motorista".
- Motoristas (23/11–27/11/2026): "Resultado geral" com Agendamentos 0; Embarques 0 (0,0%); Faltas registradas 0 (0,0%); Rota com maior demanda "Sem rota" — leitura enganosa, pois o período teve 17 agendamentos (a API zera os agregados nesse tipo, mas a suíte pede que a tela não mostre os totais, nem zerados). "Dias trabalhados por motorista" mostra só nome, dias e rota (ex.: "Motorista Alfa Hu Vinte e Dois — 5 dias • Rota Campo Velho - IFCE"); a escala com os dias da semana que a API devolve ("Seg, Ter, Qua, Qui e Sex (...)") **não é exibida**.
- Chips de tipo, período (DD/MM/YYYY) e faculdade corretos; chip de bairro ausente em todos os tipos. Filtro por faculdade (UFC): Agendamentos 11; Embarques 8 (72,7%); Faltas 2 (18,2%); Rota Centro - UFC — igual à API.
- Status: ❌ Falhou — tipo Motoristas exibe totais de agendamento (mesmo zerados) e omite a escala; Agendamentos e embarques sem faculdade/bairro/detalhamento; chip de bairro ausente. Issues #595, #596.

---

#### CT-HU022-UI-005 — Filtros de faculdade e de bairro na tela

**Técnica/tipo:** Tabela de decisão faculdade × bairro × trecho; consistência com a API.

**Dados de entrada:** Reservas A a F do CT-HU022-API-003 e API-004; período D1 a D5.

**Passos**

1. Gerar com cada filtro e anotar os totais e o detalhamento.
2. Pedir à LLM que compare com a API do CT-HU022-API-003 e API-004.
3. Gerar com faculdade e bairro juntos e conferir os chips.

**Resultado esperado**

- Filtrar por faculdade conta o destino na ida e a origem na volta; filtrar por bairro conta o ponto de embarque na ida e o de desembarque na volta; a combinação aplica os dois (AC-01).
- A reserva com ida na UFC e volta na IFCE aparece no filtro de cada faculdade; se só aparecer em uma, registrar a observação do risco de leitura da API.
- Os chips refletem a faculdade e o bairro escolhidos e os totais batem com a API.

**Resultado obtido**

- Faculdade UFC: Agendamentos 11; Embarques 8 (72,7%); Faltas 2 (18,2%); Rota Centro - UFC. Faculdade IFCE: Agendamentos 7; Embarques 5 (71,4%); Faltas 1 (14,3%); Rota Campo Velho - IFCE. Ambos iguais à API.
- A reserva com ida na UFC e volta na IFCE (agendamento id 4) aparece no filtro de cada faculdade, como esperado — mas por isso a soma filtrada (UFC 11 + IFCE 7 = 18) é maior que o total sem filtro (17): a mesma reserva é contada pela ida no filtro UFC e pela volta no filtro IFCE (risco de leitura já registrado na API, CT-HU022-API-003).
- **Bairro e faculdade+bairro: 🚫 bloqueados** — sem campo de bairro na tela (UI-002) e `resultado.tsx` não lê `bairroId`/`localidadeId` da URL; não há caminho para testar esses filtros pela interface.
- Status: 🚫 Parcial — faculdade ✅; bairro e combinação faculdade+bairro não executáveis pela tela. Issue #593 (causa raiz).

---

### Seção C — Validação, exportação e falhas

#### CT-HU022-UI-006 — Validação do período: obrigatórios, formato e data final anterior

**Técnica/tipo:** Valor-limite de datas e partição de entrada (vazio, formato errado, inexistente, ordem invertida, igual, longo).

**Dados de entrada:** Formulário aberto; digitação nos dois campos de data; aparelho com teclado numérico e web.

**Passos**

1. Tocar em **Gerar Relatório** com os campos vazios e anotar as mensagens.
2. Digitar cada valor de data em formato inválido e anotar as mensagens.
3. Informar data final anterior à inicial e depois a mesma data nos dois campos.
4. Informar um período de 10 anos e gerar.

**Resultado esperado**

- Vazio: “Data inicial obrigatória.” e “Data final obrigatória.”; formato errado: “Use o formato DD/MM/YYYY.”; final anterior: “Data final não pode ser anterior à data inicial.”, com os campos marcados e sem consulta à API (AC-05).
- `31/02/2026` e datas inexistentes não podem passar como válidas; se passarem, a resposta deve ser uma mensagem clara e não o erro genérico “Não foi possível gerar o relatório…”.
- Mesma data nos dois campos gera o relatório de um dia (BDD).
- Período de 10 anos gera sem travar a tela; se demorar, registrar o tempo.

**Resultado obtido**

- Datas vazias + Gerar: campos em vermelho, "Data inicial obrigatória." e "Data final obrigatória."; sem consulta à API ✅.
- `23/11/26`: "Use o formato DD/MM/YYYY.", sem consulta à API ✅.
- `27/11/2026` a `23/11/2026`: "Data final não pode ser anterior à data inicial.", sem consulta à API ✅.
- `2026-11-23` (formato AAAA-MM-DD): aceito **sem** a mensagem de formato, convertido silenciosamente para 23/11/2026 e o relatório é gerado — contraria o esperado (só DD/MM/YYYY deveria ser aceito).
- `31/02/2026`: aceito **sem erro**; o relatório é gerado para "03/03/2026 a 27/11/2026" (chip), com `dataInicio=2026-03-03` na API — a data inexistente é "rolada" para 03/03/2026 sem aviso nenhum ao administrador.
- Mesma data (23/11/2026 nos dois campos): gera o relatório de um único dia, valores conferem com a API (Agendamentos 6; Embarques 4 — 66,7%; Faltas 1 — 16,7%; Rota Centro - UFC) ✅; observação: o texto mostra "1 dias".
- Período de 10 anos (01/01/2020–31/12/2029): gera sem travar a tela, mesmos totais do período real (17/12/3, Rota Centro - UFC); tempo de resposta não registrado.
- Causa: `converterParaDate` (`index.tsx`) monta `new Date(ano, mes - 1, dia)`, que "rola" dias que não existem no mês (ex.: 31/02 → 03/03), e `converterParaIso` relê esse `Date` já ajustado sem comparar com o dia/mês digitados; o mesmo conversor aceita tanto `DD/MM/YYYY` quanto `AAAA-MM-DD`.
- Status: ❌ Falhou — data inexistente aceita e trocada silenciosamente; formato AAAA-MM-DD aceito. Demais validações (vazio, formato curto, ordem invertida, mesma data, 10 anos) corretas. Issue #597.

---

#### CT-HU022-UI-007 — Filtros sem resultado e dia sem operação

**Técnica/tipo:** Partição por tipo e por filtro sem dados; verificação de mensagem e cartões.

**Dados de entrada:** Sábado e domingo; mês futuro; faculdade IFCE em período em que ela não teve reservas; tipo de cada relatório.

**Passos**

1. Gerar o relatório de cada situação sem dados.
2. Ler a mensagem, os cartões e as tabelas.
3. Tentar exportar o relatório vazio.

**Resultado esperado**

- A tela mostra “Nenhum dado encontrado para os filtros informados.” (AC-04) e os cartões e as tabelas aparecem zerados ou vazios, sem erro técnico, nos três tipos.
- Tentar exportar o relatório vazio tem o comportamento definido (mensagem ou arquivo com a mensagem de nenhum dado); registrar o que acontece.
- A taxa de comparecimento aparece como 0,0% e não como erro ou NaN.

**Resultado obtido**

- Agendamentos e embarques, 28–29/11/2026 (sáb/dom); Geral, 01–31/01/2027 (mês futuro); Motoristas, 01–15/11/2026, IFCE: nos três casos a tela mostra só "Nenhum dado encontrado para os filtros informados." (AC-04), sem erro técnico nem NaN — confirmado vazio no banco e na API (totais 0, taxas 0,0%, `rota_maior_demanda: "Sem rota"`).
- Diferente do esperado da suíte ("cartões e tabelas aparecem zerados ou vazios"): a tela **esconde completamente** os cartões, a lista de motoristas (mesmo com 0 dias) e **o botão Exportar** — não há como exportar um relatório vazio por esta tela.
- Status: ⚠️ Parcial — AC-04 atendido (mensagem exata, sem erro técnico/NaN) nos três tipos; diverge da expectativa de cartões/tabelas visíveis e da exportação do vazio (ocultada). Sem issue — pendência de decisão do PO.

---

#### CT-HU022-UI-008 — Exportar o relatório em PDF e em planilha

**Técnica/tipo:** Partição por formato e por plataforma (web e celular); verificação de conteúdo do arquivo.

**Dados de entrada:** Resultado do CT-HU022-UI-003 aberto; navegador e celular; pasta de downloads; a LLM guarda a resposta da API do CT-HU022-API-010 para comparar.

**Passos**

1. Tocar em **Exportar**, escolher **PDF** e confirmar; abrir o arquivo.
2. Repetir com **Planilha (.xlsx)** e abrir no editor de planilhas.
3. Tocar em **Cancelar** no modal e depois exportar um relatório filtrado.
4. Comparar totais, filtros, linhas e motoristas dos arquivos com a tela.

**Resultado esperado**

- O modal **Exportar Relatório** oferece PDF e Planilha (.xlsx); após confirmar aparece “Exportação concluída”; o arquivo se chama `relatorio-transporte-universitario_<início>_<fim>.pdf|xlsx` e baixa na web ou abre o compartilhamento no celular.
- O PDF e a planilha têm os mesmos filtros, totais e linhas da tela (AC-03); a planilha tem as abas do tipo escolhido.
- Cancelar fecha o modal sem gerar arquivo; o relatório filtrado exporta com os mesmos filtros.
- A descrição do PR #540 diz “Planilha .csv”; registrar a divergência de documentação, pois o formato entregue é .xlsx.

**Resultado obtido**

- Modal "Exportar Relatório": opções "PDF" e **"Planilha (.csv)"** — mas o arquivo baixado é `.xlsx` (Microsoft Excel real), confirmando a divergência já vista na descrição do PR #540.
- PDF (`relatorio-transporte-universitario_2026-11-23_2026-11-27.pdf`): popup "Exportação concluída" / "Arquivo ... gerado com sucesso."; conteúdo com cabeçalho, filtros, os 4 cartões, **mais** "Pendentes sem registro: 2", o detalhamento por dia/rota/localidade (11 linhas, incl. "Sem rota alocada") e as tabelas por faculdade e por bairro, e a escala dos motoristas — tudo igual à API.
- Planilha (`.xlsx`): abas Resumo, Agendamentos, Por faculdade, Por bairro, Motoristas — mesmos dados do PDF/API.
- Cancelar no modal: fecha sem baixar nada ✅. Exportação filtrada (Motoristas, UFC): arquivo com sufixo `_1` (nome não inclui tipo/faculdade, por isso repete e o navegador renomeia); filtro aplicado corretamente (Alfa zerado, Gama com os dias).
- Celular: não executado (só web).
- Status: ⚠️ Parcial — PDF e planilha fiéis à API (AC-03); nome, popup, cancelar e abas por tipo corretos. Diverge: modal rotula "Planilha (.csv)" e entrega `.xlsx`. Issue #595.

---

#### CT-HU022-UI-009 — Falhas de comunicação, sessão expirada e duplo toque

**Técnica/tipo:** Partição de falhas (rede, 5xx, sessão) e verificação de efeito colateral.

**Dados de entrada:** Administrador com a tela de resultados aberta; a LLM derruba e sobe a API e expira o token; período e filtros válidos.

**Passos**

1. Derrubar a API e tocar em **Gerar Relatório**; subir e repetir.
2. Com o resultado aberto, derrubar a API e tentar exportar.
3. Expirar o token e gerar de novo; tocar duas vezes seguidas em **Gerar Relatório** e em **Exportar**.

**Resultado esperado**

- Sem API: “Não foi possível gerar o relatório. Verifique os filtros e tente novamente.” ou aviso de conexão, e “Não foi possível exportar o relatório. Tente novamente.” na exportação, sem relatório inventado.
- Sessão expirada pede novo login e não mostra sucesso falso.
- Toques repetidos não geram dois arquivos nem duas consultas simultâneas desencontradas.
- Quando a API devolve 422 com mensagem (por exemplo, data final anterior), registrar se a tela mostra a mensagem do servidor ou a genérica.

**Resultado obtido**

- API fora do ar ao gerar: tela de Resultados com os chips e "Não foi possível gerar o relatório. Verifique os filtros e tente novamente.", sem relatório inventado, sem botão de repetir.
- API fora do ar ao exportar (resultado já carregado): popup "Erro na exportação" / "Não foi possível exportar o relatório. Tente novamente."; os dados já exibidos permanecem na tela, sem arquivo inventado.
- 422 pela URL direta (datas invertidas, contornando a validação do formulário): a tela mostra a mesma mensagem **genérica**, não a mensagem do servidor.
- Sessão expirada (tokens alterados no localStorage): a tela mostra a mesma mensagem genérica; **não pede novo login** e o app continua navegando normalmente (aba Mais abre sem exigir autenticação de novo) — sem mostrar sucesso falso, mas também sem levar ao login.
- Duplo toque em "Gerar relatório" e em "Exportar": uma única consulta/arquivo cada vez (confirmado nos logs do backend); a renovação automática do token (401 → `POST /auth/refresh` → retry) funcionou de forma transparente numa das tentativas.
- Status: ⚠️ Parcial — falhas de comunicação e duplo toque tratados corretamente (sem dados/arquivos inventados ou duplicados); diverge: sessão expirada não leva ao login (achado transversal, também na HU-020) e a mensagem de erro é sempre genérica, inclusive para o 422 do servidor. Issue #594.

---

### Seção D — Acesso e histórico

#### CT-HU022-UI-010 — Histórico: cadastros inativados continuam no relatório de períodos anteriores

**Técnica/tipo:** Transição de estado (ativo → inativo) e consistência antes e depois (RN-004).

**Dados de entrada:** Relatório de referência; a LLM inativa uma entidade por vez pela API administrativa e reativa ao fim; faculdade e bairro inativos usados como filtro.

**Passos**

1. Gerar e guardar (print) o relatório do período antes das inativações.
2. Pedir à LLM que inative a faculdade, o bairro, a rota e o motorista, um por vez, e gerar o relatório a cada passo.
3. Comparar os números, os nomes e as tabelas com o relatório de referência.

**Resultado esperado**

- Os totais, as tabelas por faculdade e por bairro e o detalhamento do período continuam iguais depois das inativações (RN-004).
- O motorista inativo aparece como “Nome (Inativo)” com os dias do período preservados.
- Se uma inativação for bloqueada por dependência, a LLM registra a mensagem e usa a fixture do banco isolado.

**Resultado obtido**

- Referência (Geral, 23–27/11/2026): 17/12 (70,6%)/3 (17,6%); IFCE 6/4/1/1, UFC 11/8/2/1; Campo Velho 6/4/1/1, Centro 8/5/2/1, Planalto 3/3/0/0; Alfa 5 dias, Gama 5 dias.
- Faculdade IFCE (1ª tentativa): bloqueada por dependência — 409 "Esta faculdade não pode ser inativada pois pertence a uma rota ativa. Remova-a da rota antes de continuar.". Rota "Rota Campo Velho - IFCE": inativada (200). Faculdade IFCE (2ª tentativa, com a rota já inativa): inativada (200). Bairro Campo Velho: inativado (200). Motorista Alfa: inativado (200).
- Após as quatro inativações, a tela (e a API/banco) mantiveram exatamente os mesmos números da referência; o único texto que mudou foi o nome do motorista: **"Motorista Alfa Hu Vinte e Dois (Inativo)"**, com os 5 dias e a rota preservados. Confirmado também célula a célula na planilha exportada (única diferença: esse rótulo).
- Nenhuma fixture de banco foi necessária em nenhum passo (a ordem rota→faculdade resolveu a única dependência).
- Ao final, os quatro cadastros foram reativados e conferidos (ativo: true).
- Filtro pela faculdade inativa não executado (a reativação veio antes); sem recarregar, o IFCE inativo ainda aparecia na lista; pelo UI-002, uma faculdade inativa some da lista ao recarregar o formulário — inferência, a confirmar.
- Status: ✅ Passou — totais, tabelas e detalhamento preservados; motorista inativo marcado corretamente; bloqueio de dependência registrado.

---

## Rastreabilidade

| Critério/regra | Casos UI | Complemento |
| --- | --- | --- |
| AC-01 — tipo, período, faculdade e localidade | UI-002, UI-004, UI-005 | API-001, API-002, API-003, API-004 |
| AC-02 / AC-09 — totais, embarques e taxa de comparecimento | UI-003 | API-001, API-005, API-006 |
| AC-03 — exportação em PDF e planilha | UI-008 | API-010 |
| AC-04 / FA-001 — filtro sem resultados | UI-007 | API-009 |
| AC-05 / FA-002 — data final anterior à inicial | UI-006 | API-009 |
| AC-06 / RN-006 — somente administrador | UI-001 | API-011 |
| AC-07 e AC-08 — dias trabalhados e rotas dos motoristas | UI-003, UI-004 | API-007 |
| RN-004 — histórico preservado | UI-010 | API-008 |
| Falhas de comunicação e feedback de erro | UI-009 | — |

## Defeitos encontrados

| Caso | Defeito | Issue |
| --- | --- | --- |
| UI-002, UI-004, UI-005 | Formulário de relatórios não tem campo de localidade/bairro; filtro por bairro e por faculdade+bairro ficam bloqueados na tela (AC-01) | [#593](https://github.com/GOUOCE/GOUCE-app/issues/593) |
| UI-002, UI-009 | Falha ao carregar faculdades/bairros é silenciosa; mensagens de erro na geração são sempre genéricas (inclusive 422 do servidor); sessão expirada não leva ao login | [#594](https://github.com/GOUOCE/GOUCE-app/issues/594) |
| UI-003, UI-004, UI-008 | Tela de Resultados não exibe pendentes, quantidade por faculdade/bairro nem detalhamento por dia e rota (embora API e arquivos exportados os tragam); modal de exportação rotula a planilha como "(.csv)" quando o arquivo é `.xlsx` | [#595](https://github.com/GOUOCE/GOUCE-app/issues/595) |
| UI-004 | Tipo Motoristas mostra os totais de agendamento zerados (leitura enganosa) e omite a escala (dias da semana) de cada motorista | [#596](https://github.com/GOUOCE/GOUCE-app/issues/596) |
| UI-006 | Período aceita data inexistente (ex.: 31/02/2026, convertida silenciosamente para 03/03/2026) e o formato AAAA-MM-DD, sem a mensagem de formato | [#597](https://github.com/GOUOCE/GOUCE-app/issues/597) |

## Fechamento da execução

- **Issues abertas (Front/HU-022):** [#593](https://github.com/GOUOCE/GOUCE-app/issues/593) (filtro de bairro ausente), [#594](https://github.com/GOUOCE/GOUCE-app/issues/594) (erros sem aviso claro/mensagem genérica/sessão sem redirecionamento), [#595](https://github.com/GOUOCE/GOUCE-app/issues/595) (Resultados sem pendentes/por faculdade/por bairro/detalhamento + rótulo do modal de exportação), [#596](https://github.com/GOUOCE/GOUCE-app/issues/596) (tipo Motoristas com totais zerados e sem escala), [#597](https://github.com/GOUOCE/GOUCE-app/issues/597) (data inexistente/formato AAAA-MM-DD aceitos).
- **Achados transversais sem issue nesta suíte:** sessão expirada não leva à tela de login — o app segue navegando sem tokens válidos (`frontend/src/api/api.ts`, interceptor de refresh só limpa o `localStorage`); o mesmo comportamento foi observado na HU-020. Toasts vermelhos de desenvolvimento ("The action 'GO_BACK' was not ha…" e "The action 'ROUTE_NAMES_CHA…") aparecem ao sair de telas abertas por URL direta ou após login/navegação — mesma família de avisos do React Navigation já vista na HU-020.
- **Pendências para o PO (fora das issues):** (a) se o estado "sem dados" (UI-007) deve mostrar cartões/tabelas zerados em vez de ocultar tudo, e se deve ser possível exportar um relatório vazio; (b) se uma faculdade/bairro inativo pode ou não ser escolhido como filtro para um período anterior à inativação (hoje a lista os remove ao recarregar — observação do UI-002/UI-010); (c) nome da tela/documento ("Relatórios" vs. "Relatório Quantitativo") e divergência da descrição do PR #540 ("Planilha .csv" vs. `.xlsx` entregue, também coberta pela issue #595).
- **Observações menores (sem issue):** tipo "Geral" oferecido além dos tipos do AC-01; datas padrão 01/09/2026–20/10/2026 fixas no código; "1 dias" sem concordância; nome do arquivo exportado não inclui tipo nem faculdade; API usa `PATCH .../ativar` (faculdades, bairros) e `PATCH .../reativar` (rotas, motoristas); soma filtrada UFC 11 + IFCE 7 = 18 contra 17 sem filtro (reserva mista conta nas duas faculdades — risco da API-003).
- **Não executado:** filtro por bairro (sem campo na tela — ver #593); exportação no celular (só web); filtro por faculdade inativa como filtro de período antigo (inferido do comportamento do UI-002/UI-010, não testado diretamente); tempo de resposta do período de 10 anos (UI-006, gerou sem travar, mas o tempo não foi registrado).
- **Massa:** semana D1–D5 = 23–27/11/2026, com reservas criadas por HTTP numa semana futura, distribuição automática rodada por HTTP e depois movidas para o passado por fixture no banco isolado (mesmo método da execução de API); cobre ida, volta, ida e volta, UFC e IFCE, bairros Centro, Campo Velho e Planalto, presença, falta, pendente, uma cancelada e uma sem alocação; scripts e credenciais fora do Git.
- **Achado da preparação (não é defeito da HU-022):** a distribuição automática de rotas (HU-016/HU-017) escolhe a rota só pela faculdade, ignorando o bairro; com duas rotas ativas para a UFC, a demanda do bairro Planalto foi alocada na rota "Centro - UFC", e o motorista ativo correspondente nunca foi escalado no período testado. Isso afeta a leitura dos filtros por bairro (quando disponíveis) e dos "Dias trabalhados por motorista", mas é causado pela distribuição da HU-016/HU-017, não pela geração de relatórios da HU-022.

## Observações gerais

- Referências: [requisitos, seção 7.7.2](../../../../../docs/requisitos.md), [BDD HU-022](../../../../../bdd/features/epico-06/HU-022.feature) e o [guia de execução da API](../api/README.md). Mensagens de interface vêm das telas e dos requisitos.
- A execução foi manual, por Cauan Ricardo, em 01–02/12/2026; a LLM preparou a massa e conferiu API e banco depois de cada caso, sem dirigir o navegador ou o aplicativo.
- O PR #540 (`feature/front-hu022`) já estava atualizado com a `develop` (`bcfe8e4f`) no momento da execução — não houve regressão por atraso; ver desvio do PC-01 registrado no campo Ambiente, acima.
