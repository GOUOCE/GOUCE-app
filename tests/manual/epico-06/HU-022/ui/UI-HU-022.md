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
| Ambiente | A preencher — navegador (versão web) ou celular, URL, SHAs do front ([PR #540](https://github.com/GOUOCE/GOUCE-app/pull/540) `adc681bf`) e da API; banco limpo, fuso America/Fortaleza |
| Total de casos | 10 |
| Última execução | Não realizada |
| Testador | Cauan Ricardo — execução manual; LLM — massa e conferência de API/banco |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ⏳ Não executada | 10 | 0 | 0 | 0 | 0 | 10 |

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
| CT-HU022-UI-001 | Acesso ao relatório pelo menu Mais e perfis sem acesso | Administrador autenticado na aba Mais; representante e aluno procurando o menu; endereço direto da tela de relatórios. | Menu leva ao formulário de relatório; aluno e representante não veem o menu e a URL direta é negada. | ⏳ PENDENTE | BDD: menu de relatórios não é exibido sem perfil administrativo; RN-006; o item do menu tem nomes diferentes nas branches. |
| CT-HU022-UI-002 | Formulário: tipo, datas e listas de faculdade e bairro | Abrir o formulário; listas de faculdades e bairros; faculdade e bairro inativados; falha ao carregar as listas; tipos disponíveis. | Tipo com as opções do requisito, datas em DD/MM/YYYY, listas com “Todas as faculdades” e “Todos os bairros” e cadastros ativos. | ⏳ PENDENTE | BDD: filtros por período, faculdade e localidade; AC-01. |

### Seção B — Geração e leitura do relatório

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-UI-003 | Gerar o relatório e ler os cartões, as tabelas e o detalhamento | Período D1 a D5 sem filtros, tipo Agendamentos e embarques; conferir cartões, motoristas, quantidade por faculdade e por bairro e detalhamento por dia e rota. | Todos os números e textos iguais à API e ao banco, inclusive taxa de comparecimento e rota de maior demanda. | ⏳ PENDENTE | BDD: geração; só presença conta; taxa de comparecimento; alunos por dia, faculdade e localidade; AC-02, AC-07, AC-09. |
| CT-HU022-UI-004 | Tipos de relatório e chips dos filtros | Gerar cada tipo para o mesmo período; conferir quais seções aparecem e os chips de filtro (tipo, período, faculdade e bairro). | Cada tipo mostra só o que lhe cabe e os chips refletem o que foi pedido. | ⏳ PENDENTE | BDD: tipos de relatório; AC-01; AC-07 e AC-08. |
| CT-HU022-UI-005 | Filtros de faculdade e de bairro na tela | Faculdade UFC; faculdade IFCE; bairro Centro; bairro Campo Velho; faculdade e bairro juntos; reserva com ida na UFC e volta na IFCE. | Cada combinação mostra só os agendamentos do trecho que coincide; chips e totais corretos. | ⏳ PENDENTE | BDD: filtro de faculdade na ida e na volta; filtro de bairro (embarque e desembarque); AC-01. |

### Seção C — Validação, exportação e falhas

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-UI-006 | Validação do período: obrigatórios, formato e data final anterior | Datas vazias; `1/12/2026`; `2026-12-01`; `31/02/2026`; final anterior à inicial; mesma data; período de 10 anos; texto livre. | Mensagens claras em português nos campos, sem consulta enquanto houver erro; mesma data aceita. | ⏳ PENDENTE | BDD: data final anterior bloqueia a busca; mesmo dia; data obrigatória; AC-05 e FA-002. |
| CT-HU022-UI-007 | Filtros sem resultado e dia sem operação | Fim de semana; período futuro; faculdade sem reservas; bairro sem reservas; cada tipo de relatório. | Mensagem “Nenhum dado encontrado para os filtros informados.” e cartões zerados, sem erro. | ⏳ PENDENTE | BDD: filtros sem dados; AC-04 e FA-001. |
| CT-HU022-UI-008 | Exportar o relatório em PDF e em planilha | Exportar o relatório do CT-HU022-UI-003 em PDF e em planilha; cancelar o modal; exportar com filtros; conferir nome, abas e conteúdo. | Arquivo com os mesmos filtros e totais da tela; mensagem de conclusão; nome padronizado. | ⏳ PENDENTE | BDD: exportação; AC-03; o texto do PR #540 fala em CSV, mas o código exporta .xlsx. |
| CT-HU022-UI-009 | Falhas de comunicação, sessão expirada e duplo toque | API fora do ar ao abrir o formulário, ao gerar e ao exportar; sessão expirada; erro 422 do servidor; dois toques seguidos em Gerar e em Exportar. | Erro claro e possibilidade de repetir, sem relatório inventado e sem arquivos duplicados. | ⏳ PENDENTE | Risco de leitura: o front mostra uma mensagem genérica para qualquer erro da API. |

### Seção D — Acesso e histórico

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU022-UI-010 | Histórico: cadastros inativados continuam no relatório de períodos anteriores | Relatório do período D1 a D5 antes e depois de inativar uma faculdade, um bairro, uma rota e um motorista. | Os números e os nomes do período não mudam; o motorista inativo aparece como “(Inativo)”. | ⏳ PENDENTE | BDD: períodos anteriores continuam exibindo o cadastro inativado; RN-004. |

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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

- Não executado.
- Status: ⏳ Pendente.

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
| — | Nenhuma execução realizada. Os riscos de leitura estão no [guia de execução da API](../api/README.md). | — |

## Observações gerais

- Referências: [requisitos, seção 7.7.2](../../../../../docs/requisitos.md), [BDD HU-022](../../../../../bdd/features/epico-06/HU-022.feature) e o [guia de execução da API](../api/README.md). Mensagens de interface vêm das telas e dos requisitos.
- A execução é manual por Cauan Ricardo; a LLM prepara a massa e confere API e banco, sem dirigir o navegador ou o aplicativo.
- O PR #540 está atrasado em relação à `develop`; o menu Mais da `develop` já aponta para `/relatorios` com o título “Relatórios operacionais”. Registrar o SHA efetivamente testado e regressões vistas na aba Mais.
- Nenhum caso foi executado nesta entrega.
