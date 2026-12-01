# Testes manuais de UI — HU-020 — Rotatividade Inteligente / Rodízio Semanal

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Alocação e Distribuição Logística (EP-005) |
| Funcionalidade | HU-020 — Rotatividade Inteligente / Rodízio Semanal |
| Camada | UI — celular ou web |
| Tipo de teste | Funcional manual essencial, integração e tratamento de falha — baseado em risco |
| Telas | Logística → Rodízio de Frota (padrão vigente e rotas ativas) → Configurar Rodízio (período, ônibus por rota e turno, prévia e confirmação). |
| Base do planejamento | Front da branch `feature/front-hu020`, commit `b7e7df6c`, sobre a `develop` `75269513` (back do rodízio já na `develop`); o cartão, as telas `rodizio` e `configurar-rodizio` e o `rodizioService` **não estão na `develop`** |
| Branch de planejamento | `test/planejamento-api-ui-hu-020`, com entrega para `develop` |
| Revisão do planejamento | 30/11/2026 — requisitos 7.6.5 (HU-020), BDD `HU-020.feature` e leitura do código |
| Ambiente | A preencher — navegador (versão web) ou celular, URL, SHAs do front (`feature/front-hu020` `b7e7df6c`) e da API; banco limpo, fuso America/Fortaleza |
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
| PC-01 | Front de `feature/front-hu020` (`b7e7df6c`) com a API da `develop` `75269513`. Sem esse build as telas do rodízio não existem e os casos ficam bloqueados. A branch está atrasada em relação à `develop`: anotar o SHA e, se possível, testar também a branch atualizada com a `develop`. Registrar URL, SHAs e navegador. |
| PC-02 | Cauan executa a UI; a LLM prepara a massa pela API (rotas, frota, motoristas, alunos e reservas) e confere API e banco depois de cada caso. Administrador, representante e aluno prontos. |
| PC-03 | Massa da [suíte de API](../api/API-HU-020.md): P1 Rota Centro - UFC, P2 Rota Campo - IFCE, P3 inativa; V1 `ABC1D23` (3+2), V2 `DEF4G56` (2+1), V3 `HIJ7K89` (4+0), V4 inativo; reservas na segunda-feira S1 para o alerta de capacidade. |
| PC-04 | Sem rodízio ativo no início (`rodizio_frota` sem linha ativa), salvo nos casos que pedem um rodízio vigente. A confirmação desativa o rodízio anterior; a LLM confere o banco depois de cada confirmação. |
| PC-05 | Para as falhas de comunicação, a LLM mantém acesso independente à API e ao banco para comprovar que nada foi gravado. |
| PC-06 | Os esperados seguem os requisitos 7.6.5, o BDD e a leitura do código; os riscos do [guia da API](../api/README.md) não são defeitos reproduzidos. Toda a suíte está pendente. |

## Resumo da execução

Executar na ordem e registrar cada variação. A LLM confere API e banco depois dos casos de confirmação. Os casos dependem do build de `feature/front-hu020`.

### Seção A — Acesso e consulta

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-UI-001 | Acesso ao Rodízio de Frota pelo painel logístico | Administrador autenticado; aba Logística; sem rodízio ativo. | Painel com o cartão Rodízio de Frota; toque abre a tela; voltar retorna ao painel. | ⏳ PENDENTE | BDD: cartão visível (HU-020 implementada). |
| CT-HU020-UI-002 | Tela Rodízio de Frota: padrão vigente e rotas ativas | Sem rodízio; com rodízio vigente de 4 semanas (CT-HU020-API-007); rota P3 inativada; ônibus V3 inativado depois de confirmado. | Mostra “Nenhum rodízio configurado” ou o padrão vigente por rota e turno e só as rotas ativas. | ⏳ PENDENTE | BDD: rotas ativas com o ônibus vinculado (AC-01); a tela lista só o padrão e as rotas. |

### Seção B — Configuração e prévia

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-UI-003 | Configurar Rodízio: período, seletores de ônibus e valores iniciais | Sem rodízio: abrir **Configurar Rodízio**; com rodízio vigente: abrir de novo; abrir o seletor de cada rota e turno; V4 inativo; remover um ônibus. | Campos de data e semanas, um seletor por rota e turno, só ônibus ativos e opção de remover. | ⏳ PENDENTE | Risco de leitura: sem rodízio a tela já vem preenchida com o i-ésimo ônibus em cada rota. |
| CT-HU020-UI-004 | Prévia da escala das próximas semanas e ausência de gravação | Troca P1→V2 e P2→V1 (ida e volta), S1 e 4 semanas; sair sem confirmar e reabrir; comparação com o CT-HU020-API-002. | Prévia com 4 semanas iguais às da API, semana 1 igual à configuração; sair sem confirmar não grava. | ⏳ PENDENTE | Risco de leitura: a prévia da API troca a semana 1; a tela só repete o que recebe. |
| CT-HU020-UI-005 | Datas e semanas inválidas e atualização da prévia | Data de início `2026-02-30`, `23/11/2026`, vazia, em semana passada; semanas `0`, `53`, vazio e `abc`; digitar `12` no campo de semanas. | Mensagem de erro em português na prévia, sem tela quebrada; 1 e 52 aceitos; a prévia não atualiza com dado inválido. | ⏳ PENDENTE | Risco de leitura: o campo de data é texto livre; cada tecla chama a prévia; erros 422 de data trazem texto do servidor. |
| CT-HU020-UI-006 | Alerta de capacidade na prévia: ajustar ou manter ciente do risco | V2 (2+1 = 3 lugares) em P1 com 4 reservas de ida na segunda S1; depois com 3; trocar para V1 (3+2); manter o alerta e confirmar. | Alerta com a mensagem do requisito acima da capacidade; sem alerta no limite; o administrador ajusta ou confirma mesmo assim. | ⏳ PENDENTE | BDD: FA-001; a demanda considera só a segunda-feira de cada semana. |

### Seção C — Confirmação e efeitos

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-UI-007 | Confirmar o rodízio: popup, mensagem, retorno e substituição | Prévia válida; tocar em **Confirmar Rodízio**, cancelar no popup e confirmar; depois configurar outro rodízio e confirmar de novo. | Popup de confirmação, mensagem de sucesso “Rodízio configurado e aplicado com sucesso”, retorno à tela; cancelar não grava; reconfirmar substitui. | ⏳ PENDENTE | BDD: confirmar; AC-06. |
| CT-HU020-UI-008 | Conflito de ônibus e ônibus inativo na configuração | V1 selecionado em P1 e P2 no mesmo turno; V1 em P1 na ida e na volta; V4 (inativo) fora da lista; V3 inativado depois de escolhido; nenhum ônibus selecionado. | Mensagem de conflito e nada gravado; ida e volta com o mesmo ônibus aceitos; inativo fora da lista e erro claro se for inativado depois. | ⏳ PENDENTE | BDD: RN-003 e FA-002; a validação do cliente usa um texto próprio. |
| CT-HU020-UI-009 | O rodízio na Distribuição Logística do dia (HU-016) | Rodízio de 2 semanas confirmado em S1; reservas na quarta de S1, de S2 e de S3; abrir a **Distribuição Logística** de cada dia; trocar o ônibus de uma rota e confirmar. | A distribuição sugere o ônibus do rodízio da semana; fora da vigência não há influência; o alerta de ônibus diferente do rodízio aparece quando cabe. | ⏳ PENDENTE | BDD: AC-07, depende da HU-016; AC-15 da HU-016 (alerta de rodízio). |

### Seção D — Falhas e acesso

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-UI-010 | Falha de comunicação e perfis sem acesso | API disponível e depois indisponível: abrir a tela, gerar a prévia e confirmar sem rede; religar e repetir; aluno, representante e sem sessão; endereço direto das telas do rodízio. | Erro explícito e botão de tentar de novo, sem prévia inventada nem sucesso falso; nada gravado; perfis sem acesso ao cartão e às telas. | ⏳ PENDENTE | BDD: RN-006; padrões de erro do front. |

## Detalhamento dos casos

### Seção A — Acesso e consulta

#### CT-HU020-UI-001 — Acesso ao Rodízio de Frota pelo painel logístico

**Técnica/tipo:** Funcional positivo e navegação; partição por cartão do painel.

**Dados de entrada:** Administrador autenticado; aba Logística; build com o cartão Rodízio de Frota.

**Passos**

1. Entrar como administrador e abrir a aba **Logística**.
2. Conferir os cartões da seção de alocação e embarque e o cartão **Rodízio de Frota**.
3. Tocar em **Rodízio de Frota**, ler o texto da tela e voltar pela seta.

**Resultado esperado**

- O painel mostra o cartão **Rodízio de Frota** (“Rodízio semanal dos ônibus entre as rotas ativas”) ao lado dos outros e ele abre a tela **Rodízio de Frota**; a seta de voltar retorna ao painel.
- O cartão visível é o esperado: a HU-020 não está mais adiada e o BDD e os requisitos foram atualizados.
- Nenhum outro cartão abre tela inexistente.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU020-UI-002 — Tela Rodízio de Frota: padrão vigente e rotas ativas

**Técnica/tipo:** Partição por estado (sem rodízio, vigente) e consistência com a API.

**Dados de entrada:** Duas passagens: sem rodízio e com o rodízio P1→V2 e P2→V1 (ida e volta) vigente desde S1; depois inativar P3 e V3 e reabrir.

**Passos**

1. Abrir a tela sem rodízio e anotar o texto do estado e da lista de itens.
2. Pedir à LLM que confirme o rodízio e reabrir a tela (ou voltar e entrar de novo).
3. Comparar “Vigente desde” e o número de semanas com a API; conferir cada item (rota, turno, apelido e placa) e a seção **Rotas ativas**.
4. Pedir à LLM que inative P3 e V3 e recarregar.

**Resultado esperado**

- Sem rodízio: “Nenhum rodízio configurado” e a mensagem “Configure o rodízio para definir o veículo de cada rota e turno.”
- Com rodízio: “Vigente desde dd/mm/aaaa • N semanas” (segunda-feira da semana inicial) e um item por rota e turno, na ordem da rota e do turno, com o ônibus mostrado por “apelido • placa”.
- A seção **Rotas ativas** lista só as rotas ativas, sem a P3.
- AC-01 e o BDD esperam ver cada rota com o ônibus atualmente vinculado; se a seção **Rotas ativas** mostra só o nome da rota, registrar a divergência.
- Depois de inativar o ônibus do padrão, a tela não pode mostrar um ônibus inativo como se estivesse regular; registrar o que aparecer.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

### Seção B — Configuração e prévia

#### CT-HU020-UI-003 — Configurar Rodízio: período, seletores de ônibus e valores iniciais

**Técnica/tipo:** Partição de estados do formulário (sem e com configuração) e de opções de ônibus (ativos, inativo, remover).

**Dados de entrada:** Administrador na tela **Rodízio de Frota**; cenário sem rodízio e depois com o rodízio do CT-HU020-API-007; V4 inativo e V3 ativo.

**Passos**

1. Tocar em **Configurar Rodízio** sem rodízio e anotar a data de início, as semanas e o ônibus de cada seletor.
2. Abrir um seletor e conferir a lista de ônibus e a opção **Remover ônibus desta rota**.
3. Escolher outro ônibus e depois remover o ônibus de uma rota e turno.
4. Voltar, confirmar um rodízio pela API e abrir **Configurar Rodízio** de novo.

**Resultado esperado**

- Sem rodízio: data de início na próxima segunda-feira e 4 semanas; um seletor **Ida** e outro **Volta** por rota ativa; a lista **Selecione o ônibus** traz só ônibus ativos (“apelido • placa”), sem V4.
- A tela não deve escolher sozinha o ônibus de cada rota. Se vier preenchida (um ônibus por índice) e já mostrar a prévia, registrar a observação: o administrador pode confirmar uma configuração que ele não escolheu.
- **Remover ônibus desta rota** limpa o seletor (“Selecionar ônibus”) e atualiza a prévia.
- Com rodízio vigente, a tela abre com a data, as semanas e os ônibus da configuração gravada.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU020-UI-004 — Prévia da escala das próximas semanas e ausência de gravação

**Técnica/tipo:** Tabela de decisão ônibus × rota × semana; verificação de efeito colateral; consistência com a API.

**Dados de entrada:** Administrador na tela **Configurar Rodízio**; P1→V2 e P2→V1 nos dois turnos; data S1; 4 semanas; reservas da massa em S1.

**Passos**

1. Selecionar V2 para P1 e V1 para P2, na ida e na volta, e esperar a prévia.
2. Ler cada semana (“Semana n • data a data”), cada item e o resumo “N alocações • M alerta(s) de capacidade”.
3. Comparar a prévia com a resposta da API do CT-HU020-API-002.
4. Sair sem confirmar, reabrir a tela e pedir à LLM que confira `rodizio_frota`.

**Resultado esperado**

- A prévia mostra 4 semanas de segunda a domingo e, em cada uma, as rotas e os ônibus de ida e volta, com “Demanda” e “Capacidade” de cada item, iguais à API.
- A semana 1 mostra o que o administrador escolheu (P1 em V2 e P2 em V1); nas semanas seguintes os ônibus alternam, sem repetir o ônibus no mesmo turno.
- Sair sem confirmar não grava nada: a configuração anterior e as tabelas do rodízio continuam iguais (BDD: prévia não persiste).
- O resumo informa o total de alocações e de alertas conforme a prévia.
- A prévia deveria mostrar o efeito do rodízio na quilometragem dos ônibus (decisão do PO); se a tela não mostra esse dado, registrar a divergência.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU020-UI-005 — Datas e semanas inválidas e atualização da prévia

**Técnica/tipo:** Valor-limite e partição de entrada (data válida, formato errado, inexistente, passada; semanas 0, 1, 52, 53, vazio e texto).

**Dados de entrada:** Campos **Data de início (AAAA-MM-DD)** e **Quantidade de semanas** na tela de configuração; itens válidos já selecionados.

**Passos**

1. Digitar cada valor de data e anotar a mensagem e o estado da prévia.
2. Digitar cada valor de semanas, inclusive `12` (um dígito de cada vez), e anotar as mensagens.
3. Pedir à LLM que mostre as chamadas à API feitas durante a digitação.
4. Com um valor inválido, tocar em **Confirmar Rodízio**.

**Resultado esperado**

- Formato diferente de AAAA-MM-DD: “Informe a data de início no formato AAAA-MM-DD.”; semanas fora de 1 a 52: “A quantidade de semanas deve estar entre 1 e 52.”; nenhuma mensagem aparece em inglês nem como erro técnico.
- `2026-02-30` (data inexistente) e data em semana já passada recebem mensagem clara em português; se a tela mostrar “data_inicio: Input should be a valid date…”, registrar a falha de mensagem.
- Semanas 1 e 52 são aceitas; `12` digitado em dois toques não deixa uma prévia desatualizada (a resposta de `1` não pode sobrescrever a de `12`).
- Com dado inválido, **Confirmar Rodízio** fica desabilitado ou a confirmação é recusada sem gravar.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU020-UI-006 — Alerta de capacidade na prévia: ajustar ou manter ciente do risco

**Técnica/tipo:** Valor-limite de capacidade (no limite e acima) e tabela de decisão alerta × decisão do administrador.

**Dados de entrada:** Reservas ativas de ida de A a D em P1 na segunda S1; V2 e V1; P1→V2 na ida e P2→V1.

**Passos**

1. Selecionar V2 para P1 na ida e ler a prévia da semana 1.
2. Conferir a mensagem do item, o resumo de alertas e a demanda e a capacidade mostradas.
3. Trocar para V1 e comparar; reduzir as reservas para 3 e repetir com V2.
4. Voltar a V2 com 4 reservas, tocar em **Confirmar Rodízio** e confirmar.

**Resultado esperado**

- Com 4 alunos e V2 (3 lugares) o item de P1 mostra “Atenção: O veículo selecionado pode não atender à demanda prevista para esta rota” e o resumo conta o alerta; com V1 ou com 3 reservas não há alerta.
- O alerta não bloqueia: o administrador pode trocar o ônibus ou manter e confirmar, ciente do risco de excedente (FA-001).
- Demanda e capacidade da tela são iguais às da API (assentos + em pé).
- Se reservas só na terça S1 não geram alerta, registrar a observação do risco de leitura da API.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

### Seção C — Confirmação e efeitos

#### CT-HU020-UI-007 — Confirmar o rodízio: popup, mensagem, retorno e substituição

**Técnica/tipo:** Transição de estado (prévia → vigente → substituído); verificação de persistência.

**Dados de entrada:** Prévia válida do CT-HU020-UI-004; segundo rodízio P1→V1 e P2→V2 (ida), S2 e 2 semanas.

**Passos**

1. Tocar em **Confirmar Rodízio** e **Cancelar** no popup e pedir à LLM que confira o banco.
2. Tocar de novo e confirmar; ler a mensagem e tocar em **Entendido**.
3. Conferir a tela **Rodízio de Frota** e pedir à LLM que confira `rodizio_frota` e os itens.
4. Configurar e confirmar o segundo rodízio e repetir as conferências.

**Resultado esperado**

- O popup “Confirmar rodízio de frota?” informa “As rotas serão aplicadas a partir de dd/mm/aaaa pelos próximos N semana(s).” com **Confirmar Rodízio** e **Cancelar**; **Cancelar** não grava.
- A confirmação mostra “Rodízio configurado e aplicado com sucesso” (AC-06) e, em **Entendido**, volta para a tela do rodízio já com o padrão vigente atualizado.
- O banco tem uma só configuração ativa com a segunda-feira inicial e os itens corretos; o segundo rodízio desativa o primeiro.
- **Confirmar Rodízio** fica desabilitado sem prévia ou enquanto a confirmação está em andamento (sem duplo toque).

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU020-UI-008 — Conflito de ônibus e ônibus inativo na configuração

**Técnica/tipo:** Tabela de decisão ônibus × rota × turno (RN-003); partição ativo × inativo.

**Dados de entrada:** Tela de configuração com P1 e P2; V1, V2 e V3 ativos; V3 inativado pela LLM entre a escolha e a confirmação.

**Passos**

1. Selecionar V1 para P1 e P2 na ida e ler a mensagem da prévia; tentar confirmar.
2. Colocar V1 em P1 na ida e na volta e ler a prévia.
3. Escolher V3 para P1, pedir à LLM que o inative e confirmar o rodízio.
4. Remover todos os ônibus e tentar gerar a prévia.

**Resultado esperado**

- Mesmo ônibus em duas rotas no mesmo turno: mensagem “O mesmo ônibus não pode ser alocado a mais de uma rota no mesmo turno.” (cliente) ou a da API, sem prévia nem gravação (AC-08).
- O mesmo ônibus na ida e na volta é aceito (conflito é por turno).
- Ônibus inativo não aparece na lista; se for inativado depois de escolhido, a confirmação mostra o erro “Ônibus inexistente ou inativo.” no popup **Erro ao confirmar rodízio** e nada é gravado (FA-002).
- Sem nenhum ônibus: “Selecione ao menos um ônibus para o rodízio.” e nada gravado.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU020-UI-009 — O rodízio na Distribuição Logística do dia (HU-016)

**Técnica/tipo:** Tabela de decisão semana da vigência × ônibus sugerido; integração com a HU-016.

**Dados de entrada:** Rodízio P1→V2 e P2→V1 em S1 com 2 semanas; reservas de A, B (P1) e Hugo (P2) nas três quartas; build com a tela de distribuição (PR #457 já na `develop`).

**Passos**

1. Abrir a **Distribuição Logística** da quarta de S1 e anotar o ônibus de P1 e de P2.
2. Repetir na quarta de S2 e na de S3.
3. Trocar o ônibus de P1 por um que não é o do rodízio e confirmar; ler o aviso e a mensagem.
4. Pedir à LLM que compare com a API do CT-HU020-API-009 e do CT-HU020-API-010.

**Resultado esperado**

- Quarta de S1: P1 em V2 e P2 em V1; quarta de S2: ônibus alternados; quarta de S3: sem influência do rodízio (AC-07).
- A tela exibe o aviso da escolha diferente do rodízio (AC-15: “Caso o ônibus mude de rota mesmo sendo associado à outra no rodízio de frotas, ele será alterado apenas para esse dia…”) e a troca vale só para o dia; se a tela não mostrar alerta algum ou a confirmação for recusada, registrar a mensagem e a semana.
- A distribuição confirmada fica igual à API e o dia seguinte volta a seguir o rodízio.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

### Seção D — Falhas e acesso

#### CT-HU020-UI-010 — Falha de comunicação e perfis sem acesso

**Técnica/tipo:** Partição por perfil e tratamento de falha de rede; verificação de efeito colateral.

**Dados de entrada:** Administrador com e sem rede (a LLM derruba e sobe a API); aluno A e representante R1 autenticados; URLs diretas `/logistica/rodizio` e `/logistica/configurar-rodizio`.

**Passos**

1. Abrir **Rodízio de Frota** com a API fora do ar e tocar em **Tentar novamente** depois de religar.
2. Na tela de configuração, derrubar a API antes de atualizar a prévia e antes de confirmar.
3. Religar e repetir; pedir à LLM que confira que nada foi gravado.
4. Entrar como aluno e como representante e procurar o cartão; abrir as URLs diretas; abrir sem sessão.

**Resultado esperado**

- Falha ao carregar: “Não foi possível carregar o rodízio de frota.” ou a mensagem de conexão, com **Tentar novamente**; falha na prévia ou na confirmação: erro claro (“Erro ao confirmar rodízio”), sem sucesso falso e sem gravação.
- Depois de religar, repetir a ação funciona e grava uma única configuração.
- Aluno e representante não veem o cartão **Rodízio de Frota** (RN-006) e as URLs diretas são negadas ou redirecionam; sem sessão, a tela de login.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

## Rastreabilidade

| Critério/regra | Casos UI | Complemento |
| --- | --- | --- |
| AC-01 — rotas ativas com o ônibus vinculado | UI-002 | API-001 |
| AC-02 / AC-03 — alternância e prévia antes de confirmar | UI-003, UI-004, UI-005 | API-002, API-003 |
| AC-04 / FA-001 — alerta de capacidade | UI-006 | API-004 |
| AC-05 / FA-002 e AC-08 / RN-003 — ônibus inativo e conflito | UI-008 | API-005, API-006 |
| AC-06 — confirmação e mensagem de sucesso | UI-007 | API-007, API-008 |
| AC-07 / AC-15 da HU-016 — o rodízio orienta a distribuição | UI-009 | API-009, API-010 |
| RN-006 — somente administrador | UI-001, UI-010 | API-011 |
| RNF-012 — consistência e falhas de comunicação | UI-007, UI-010 | API-008 |

## Defeitos encontrados

| Caso | Defeito | Issue |
| --- | --- | --- |
| — | Nenhuma execução realizada. Os riscos de leitura estão no [guia de execução da API](../api/README.md). | — |

## Observações gerais

- Referências: [requisitos, seção 7.6.5](../../../../../docs/requisitos.md), [BDD HU-020](../../../../../bdd/features/epico-05/HU-020.feature) e o [guia de execução da API](../api/README.md). Mensagens de interface vêm das telas e dos requisitos.
- A execução é manual por Cauan Ricardo; a LLM prepara a massa e confere API e banco, sem dirigir o navegador ou o aplicativo.
- A branch `feature/front-hu020` está atrasada em relação à `develop` (por exemplo, a aba Mais, `excedentes.tsx` e `logisticaService.ts` diferem); se o build for outro, registrar o SHA e conferir regressões nessas telas.
- Nenhum caso foi executado nesta entrega.
