# Testes manuais de UI — HU-021 — Registro de Embarque e Frequência

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Frequência e Relatórios Gerenciais (EP-006) |
| Funcionalidade | HU-021 — Registro de Embarque e Frequência |
| Camada | UI — celular ou web |
| Tipo de teste | Funcional manual essencial, integração, tratamento de falha e conectividade — baseado em risco |
| Telas | Representante: aba Chamada e Rota do Dia; administrador: Logística → Lista de embarque. Lista com busca, Presente/Falta, contadores, modo somente leitura, aviso de sincronização pendente e impressão. |
| Base do planejamento | Front do [PR #554](https://github.com/GOUOCE/GOUCE-app/pull/554), branch `feature/hu-021-registro-embarque-frequencia`, commit `4d764886`, sobre a `develop` `8fd86cdd`, com o back da `develop` `ec494a6e` (PR #553); o front do registro de presença **ainda não está na `develop`** |
| Branch de planejamento | `test/planejamento-api-ui-hu-021`, com entrega para `develop` |
| Revisão do planejamento | 30/11/2026 — requisitos 7.7.1 (HU-021), BDD `HU-021.feature` e leitura do código |
| Ambiente | A preencher — navegador (versão web) ou celular, URL, SHAs do front ([PR #554](https://github.com/GOUOCE/GOUCE-app/pull/554) `4d764886`) e da API; banco limpo, fuso America/Fortaleza |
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
| PC-01 | Front do PR #554 (`4d764886`) com a API da `develop` `ec494a6e`. Sem esse build as telas de chamada não existem e os casos ficam bloqueados. A branch foi aberta sobre a `develop` `8fd86cdd`: registrar o SHA e, se possível, testar também com a branch atualizada com a `develop`. Registrar URL, SHAs e navegador. |
| PC-02 | Cauan executa a UI; a LLM prepara a massa pela API e confere API e banco depois de cada caso. Administrador, representante R1 da UFC, representante R2 da IFCE, aluno e representante revogado prontos. |
| PC-03 | Massa da [suíte de API](../api/API-HU-021.md): P1 e P2, V1, V2 e V3, M1 a M3, alunos A, B, C, E da UFC e D, G da IFCE, distribuição confirmada para **hoje (T)**, reserva cancelada de F. |
| PC-04 | A chamada só vale em T e a API da HU-013 só aceita reservas a partir de D+1: a LLM prepara a massa para D+1 e Cauan executa no dia seguinte, ou a LLM move a data do agendamento e da alocação para T no banco isolado e registra a fixture. Datas passada (T-1) e futura (T+1) preparadas do mesmo modo. |
| PC-05 | Antes de cada caso a LLM devolve os agendamentos de T a `PENDENTE` e confere o banco depois de cada marcação; para as falhas de comunicação, mantém acesso independente à API e ao banco para comprovar o que foi ou não gravado. |
| PC-06 | Os esperados seguem os requisitos 7.7.1, o BDD e a leitura do código; os riscos do [guia da API](../api/README.md) não são defeitos reproduzidos. Toda a suíte está pendente. |

## Resumo da execução

Executar na ordem e registrar cada variação. A LLM confere API e banco depois dos casos de marcação. Os casos dependem do build do PR #554.

### Seção A — Lista e marcação

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-UI-001 | Representante abre a lista do dia: alunos da própria faculdade, opções e status inicial | R1 (UFC) entra e abre a aba Chamada; R2 (IFCE) e o administrador abrem a mesma rota; aluno G da IFCE alocado na rota; reserva cancelada de F. | Lista só com os alunos da UFC, todos Pendente, com as opções Presente e Falta e sem F nem G. | ⏳ PENDENTE | BDD: opções, status inicial neutro, escopo da faculdade; risco: a tela de Rota do Dia usa o perfil MOTORISTA. |
| CT-HU021-UI-002 | Marcar Presente e Falta, corrigir e recarregar | R1 marca A Presente e B Falta; corrige B para Presente; toca duas vezes no mesmo botão; recarrega a página e reabre a lista; o administrador também marca C. | Status e contadores mudam na hora e persistem depois de recarregar; correção aceita. | ⏳ PENDENTE | BDD: presente, falta, correção, administrador; AC-02 e AC-03. |
| CT-HU021-UI-003 | Totais, busca e aluno fora da lista | Combinações 0/0/3, 2/1/0 e 1/1/1 numa rota de 3 alunos; busca por “Bruno”, por um trecho e por um aluno sem reserva; procurar um aluno que não agendou; fim da viagem sem check-in. | Contadores corretos em cada combinação; busca filtra a lista; aluno fora da lista não aparece e não há como incluí-lo; pendente continua Pendente. | ⏳ PENDENTE | BDD: totais, busca, aluno não listado (FA-002); AC-07. |

### Seção B — Regras de data e acompanhamento

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-UI-004 | Data passada ou futura: modo somente leitura e virada do dia | Abrir a lista de T-1 e de T+1 (Distribuição Logística → Lista de embarque); depois a de T; deixar a lista de T aberta até a virada do dia e tentar marcar. | Datas fora de hoje abrem com botões desabilitados e o alerta da regra; a de hoje é editável; depois da virada a marcação é recusada com mensagem clara. | ⏳ PENDENTE | BDD: data passada e futura em modo somente leitura; RN-014; risco de fuso entre aparelho e servidor. |
| CT-HU021-UI-005 | Acompanhamento em tempo real: administrador e representante na mesma rota | Duas janelas (administrador e R1) com a mesma rota aberta; marcar numa e observar a outra em até 5 s e ao focar a janela; marcações conflitantes no mesmo aluno; recarregar. | A alteração de uma janela aparece na outra sem recarregar; contadores e “Atualizado” coerentes; conflito resolvido com o último registro. | ⏳ PENDENTE | BDD: painel do administrador reflete as marcações; AC-05; risco: texto de atualização fixo. |
| CT-HU021-UI-006 | Data sem viagens, rota sem alunos e aluno que cancelou | Sábado ou dia sem distribuição para o administrador e para R1; rota sem alunos em dia com distribuição; aluno C cancela depois da lista aberta; Rota do Dia sem viagem. | Mensagem “Não há registros de viagens ou agendamentos para a data selecionada.”; aluno cancelado some e o total cai. | ⏳ PENDENTE | BDD: data sem viagens (FA-004); RN-005. |

### Seção C — Conectividade e falhas

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-UI-007 | Sem conexão: marcar, ver Sincronização Pendente e sincronizar ao voltar | Cortar a rede (modo avião ou offline do navegador); marcar A como Presente e B como Falta; religar a rede; repetir cortando de novo no meio da sincronização. | A tela não trava, mostra as marcações e o aviso de pendência; ao voltar a rede as marcações são enviadas e o aviso some; o administrador vê os status. | ⏳ PENDENTE | BDD: FA-003; AC-05. |
| CT-HU021-UI-008 | Fila offline: marcação recusada, outro dia, troca de conta e erro do servidor | Marcar offline e: religar depois da virada do dia; fazer o aluno cancelar a reserva antes da sincronização; sair da conta e entrar de novo com a fila cheia; derrubar a API (500) durante a sincronização; fechar e reabrir o app. | Marcações não podem desaparecer sem aviso; a tela informa o que não foi gravado. | ⏳ PENDENTE | Risco de leitura: rejeições 4xx removem o item da fila sem avisar e entrar ou sair da conta limpa a fila. |

### Seção D — Impressão e acesso

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU021-UI-009 | Imprimir a lista com e sem a coluna Presença | Imprimir a lista de T sem nenhuma marcação; marcar presenças e faltas e imprimir de novo; imprimir com busca ativa; lista sem alunos. | Layout de três colunas sem marcações; com marcações, resumo de frequência e a coluna Presença com Presente, Falta e Pendente. | ⏳ PENDENTE | Escopo do PR #554 (impressão A4); HU-018 e AC de impressão. |
| CT-HU021-UI-010 | Perfis sem acesso, sessão expirada e troca de visão | Aluno, representante de outra faculdade, representante revogado e sem sessão tentando abrir as telas e o endereço direto; sessão expirada durante a chamada; conta com dois papéis (aluno e representante) trocando de visão; API fora do ar ao marcar. | Perfis sem permissão não veem nem marcam; sessão expirada pede novo login sem perder o aviso; a troca de visão só oferece papéis da conta; erro ao marcar reverte o status. | ⏳ PENDENTE | BDD: acesso restrito (RN-006); escopo do PR #554: troca de visão representante e aluno. |

## Detalhamento dos casos

### Seção A — Lista e marcação

#### CT-HU021-UI-001 — Representante abre a lista do dia: alunos da própria faculdade, opções e status inicial

**Técnica/tipo:** Funcional positivo e partição por perfil (representante, administrador); consistência com a API.

**Dados de entrada:** Massa base de T com distribuição confirmada; R1 e R2 autenticados no celular ou na web; administrador na Logística.

**Passos**

1. Entrar como R1, abrir a aba **Chamada** e anotar a rota exibida, a data, os alunos e os contadores.
2. Conferir o status de cada aluno e as opções oferecidas por linha.
3. Entrar como R2 e como administrador e comparar a lista com a da API do CT-HU021-API-001.
4. Abrir a aba **Rota do Dia** do representante e conferir o ônibus, o motorista e a faculdade responsável.

**Resultado esperado**

- A lista do dia mostra os alunos da UFC alocados na rota, com nome, trajeto e **somente** os botões “Presente” e “Falta”; todos aparecem como **Pendente**, nunca como Falta sem registro (AC-07).
- Os contadores mostram 0 presentes, 0 faltas e N pendentes, e o total de alunos alocados bate com a API.
- G (IFCE) e F (reserva cancelada) não aparecem para R1 (RN-015 e RN-005); R2 vê só os da IFCE e o administrador escolhe a rota e vê todos.
- A tela **Rota do Dia** mostra os dados da rota de hoje e a faculdade sob responsabilidade; sem viagem mostra a mensagem do CT-HU021-UI-006.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU021-UI-002 — Marcar Presente e Falta, corrigir e recarregar

**Técnica/tipo:** Transição de estado (Pendente → Presente/Falta → Presente) e verificação de persistência; efeito imediato.

**Dados de entrada:** Massa base de T; R1 e administrador com a lista aberta; rota P1; A, B e C pendentes; a LLM conferirá `presenca_status` depois de cada toque.

**Passos**

1. Tocar em **Presente** para A e conferir a linha e os contadores; pedir à LLM que confira o banco.
2. Tocar em **Falta** para B e depois em **Presente** para B.
3. Tocar duas vezes seguidas em **Presente** para A e observar se há erro.
4. Recarregar a página e reabrir a lista; como administrador, marcar C.

**Resultado esperado**

- O toque grava na hora: a linha mostra “Presente” ou “Falta” e os contadores de presentes, faltas e pendentes mudam sem recarregar; o banco confirma `presenca_status`, a data e a hora.
- A correção de Falta para Presente no mesmo dia é aceita e as faltas voltam a 0.
- Tocar de novo no mesmo status não gera erro nem registro duplicado.
- Depois de recarregar, os status e contadores continuam; o administrador também registra e vê o resultado (AC-06).

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU021-UI-003 — Totais, busca e aluno fora da lista

**Técnica/tipo:** Tabela de decisão presentes × faltas × pendentes; partição da busca (acerto, sem resultado, aluno inexistente).

**Dados de entrada:** Rota com 3 alunos na UFC; Eduardo (aluno sem reserva para T); estados preparados pela LLM pela API; busca na barra “Buscar aluno”.

**Passos**

1. Para cada combinação, pedir à LLM que prepare os status e abrir a lista; ler os três contadores.
2. Digitar “Bruno” na busca e depois um trecho do nome que não existe.
3. Buscar o nome de Eduardo e procurar qualquer opção de adicionar passageiro.
4. Deixar um aluno sem check-in e reabrir a lista no fim do dia (ou na lista da data seguinte).

**Resultado esperado**

- Os contadores de presentes, faltas e pendentes somam o total de alunos da lista e correspondem ao estado preparado em cada combinação.
- A busca mostra só os alunos que combinam com o texto; sem resultado aparece a mensagem de busca vazia, sem erro.
- Aluno que não agendou, foi reprovado ou está em outro ônibus não aparece e a tela não tem nenhuma ação para adicionar passageiros (FA-002).
- O aluno que não passou pelo check-in continua **Pendente** e não vira Falta (decisão do PO na #537).

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

### Seção B — Regras de data e acompanhamento

#### CT-HU021-UI-004 — Data passada ou futura: modo somente leitura e virada do dia

**Técnica/tipo:** Valor-limite de data (ontem, hoje, amanhã) e transição de estado (lista aberta antes da meia-noite).

**Dados de entrada:** Alocações em T-1, T e T+1 (fixture documentada); administrador e R1; aparelho no fuso America/Fortaleza; a lista de T aberta antes das 23:59.

**Passos**

1. Abrir a lista de T-1 e anotar o aviso, os botões e os dados.
2. Repetir com T+1 e com T.
3. Deixar a lista de T aberta, esperar passar a meia-noite local e tentar marcar um aluno.
4. Pedir à LLM que confira que nada foi gravado nas datas fora de hoje.

**Resultado esperado**

- Passada e futura: a lista aparece em modo somente leitura com os botões “Presente” e “Falta” desabilitados e o aviso de que a chamada só pode ser realizada no dia exato da viagem (AC-08, FA-001), sem código interno de regra na tela.
- Hoje: botões habilitados e marcação normal.
- Depois da virada do dia, a marcação é recusada com a mensagem da regra e o status volta ao anterior na tela; nada é gravado.
- Se o aparelho e o servidor estiverem em fusos diferentes e a tela mostrar uma data diferente da aceita pela API, registrar a data do aparelho, a do servidor e o resultado.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU021-UI-005 — Acompanhamento em tempo real: administrador e representante na mesma rota

**Técnica/tipo:** Integração entre perfis e tempo de resposta; conflito de marcações.

**Dados de entrada:** Administrador (janela 1) e R1 (janela 2) na lista da P1 de T; a LLM acompanha o banco.

**Passos**

1. Em R1, marcar A como Presente e cronometrar até aparecer na janela do administrador.
2. Marcar B como Falta no administrador e olhar a janela de R1.
3. Marcar C como Presente em uma janela e Falta na outra quase ao mesmo tempo.
4. Trocar de aba e voltar, e depois recarregar; olhar a hora de sincronização.

**Resultado esperado**

- A marcação aparece na outra janela em até cerca de 5 s (polling) ou ao voltar o foco, com os contadores atualizados, sem recarregar a página (AC-05).
- Nas marcações conflitantes ambas as janelas terminam com o mesmo valor, o do último registro, e o banco concorda.
- O indicador de atualização mostra a hora da última consulta; se o texto não muda quando o dado está velho (por exemplo, rede ruim), registrar a observação.
- Uma marcação que o polling ainda não trouxe não pode apagar a marcação local que está em andamento.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU021-UI-006 — Data sem viagens, rota sem alunos e aluno que cancelou

**Técnica/tipo:** Partição por data e por estado da reserva; mensagens exatas.

**Dados de entrada:** Um sábado e um dia útil sem distribuição; a P2 sem alunos em um dia com distribuição; C cancelando pela API da HU-014 com a lista aberta.

**Passos**

1. Selecionar o dia sem viagens no administrador e abrir a aba **Chamada** de R1 nesse dia; ler as mensagens.
2. Abrir a rota sem alunos em um dia com distribuição.
3. Com a lista de T aberta, pedir à LLM que cancele a reserva de C; esperar o polling e recarregar.
4. Abrir a aba **Rota do Dia** em um dia sem viagem.

**Resultado esperado**

- Sem viagens: “Não há registros de viagens ou agendamentos para a data selecionada.” para o administrador e para o representante (AC-04 e FA-004); a **Rota do Dia** mostra a mesma mensagem com o complemento de fim de semana, feriado ou sem escala.
- Rota sem alunos em dia com distribuição: “Essa rota não possui nenhum aluno alocado para este dia.”
- O aluno que cancelou deixa de aparecer e o total e os contadores caem (RN-005), sem que a presença dele fique somada.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

### Seção C — Conectividade e falhas

#### CT-HU021-UI-007 — Sem conexão: marcar, ver Sincronização Pendente e sincronizar ao voltar

**Técnica/tipo:** Transição de estado online → offline → online; verificação de persistência.

**Dados de entrada:** R1 com a lista aberta; a LLM mantém acesso à API e ao banco; administrador com a lista da rota aberta em outro navegador.

**Passos**

1. Desligar a rede, marcar A como Presente e B como Falta e anotar o aviso, os contadores e o indicador de sincronização.
2. Pedir à LLM que confirme que o banco ainda não tem as marcações.
3. Religar a rede e esperar a sincronização; conferir o aviso e o banco.
4. Olhar a lista do administrador.

**Resultado esperado**

- Sem conexão a tela não trava, mostra o aviso “Sem conexão - sincronização pendente” e as marcações escolhidas (FA-003) e o indicador “Sincronização pendente • salvo localmente”.
- O banco não tem as marcações enquanto estiver offline.
- Ao voltar a conexão as marcações são enviadas em segundo plano, o aviso some e o banco passa a ter os status; o administrador os vê na lista.
- Cortar a rede de novo durante a sincronização mantém na fila só o que não foi enviado, sem duplicar nem perder.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU021-UI-008 — Fila offline: marcação recusada, outro dia, troca de conta e erro do servidor

**Técnica/tipo:** Partição de falhas (4xx, 5xx, rede) e de eventos de sessão; verificação de perda silenciosa.

**Dados de entrada:** R1 com marcações pendentes (CT-HU021-UI-007); o aluno A cancela pela LLM a reserva; relógio perto da meia-noite; API derrubada pela LLM; sair da conta e entrar de novo.

**Passos**

1. Marcar A e B offline; antes de religar, pedir à LLM que cancele a reserva de A; religar e observar a tela e a fila.
2. Marcar offline, deixar passar a meia-noite local e religar.
3. Com marcações pendentes, sair da conta e entrar de novo; conferir a lista e o aviso.
4. Derrubar a API durante a sincronização e depois subir; fechar e reabrir o aplicativo e conferir a fila.

**Resultado esperado**

- Marcações recusadas pela API (aluno cancelado, data diferente de hoje, representante revogado) não podem sumir da fila sem aviso ao representante: a tela informa que não foram registradas e quais alunos ficaram pendentes (esperado inferido; confirmar com o PO se aceitar o descarte).
- Sair da conta ou entrar de novo com marcações não sincronizadas não pode apagá-las sem alerta; se a fila for limpa, registrar a perda, o horário e o estado do banco.
- Erro 5xx ou queda da API mantém as marcações na fila e sincroniza quando o servidor volta; fechar e reabrir o app preserva a fila.
- Em todos os casos a LLM confirma no banco o que foi gravado e compara com o que a tela mostrou.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

### Seção D — Impressão e acesso

#### CT-HU021-UI-009 — Imprimir a lista com e sem a coluna Presença

**Técnica/tipo:** Partição por estado da lista (sem marcação, com marcação) e verificação de conteúdo impresso.

**Dados de entrada:** Lista de T com 4 alunos; A Presente, B Falta, C e E Pendentes; navegador com impressão ou visualização de PDF.

**Passos**

1. Tocar em **Imprimir lista** sem marcações e conferir o conteúdo.
2. Marcar os alunos, tocar em **Imprimir lista** de novo e conferir o resumo e a coluna.
3. Digitar uma busca e imprimir; abrir a lista de uma rota sem alunos e procurar o botão.

**Resultado esperado**

- Sem marcações: a impressão mantém as três colunas e nenhum resumo de frequência.
- Com marcações: resumo de frequência registrada (presentes, faltas, pendentes) e uma coluna **Presença** com “Presente”, “Falta” e “Pendente” por aluno, iguais à tela.
- A busca não esconde alunos na impressão (a lista impressa é a da rota); rota sem alunos mantém o botão desabilitado ou avisa que não há lista.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

#### CT-HU021-UI-010 — Perfis sem acesso, sessão expirada e troca de visão

**Técnica/tipo:** Partição por perfil e por estado da sessão; verificação de efeito colateral.

**Dados de entrada:** Contas de aluno, R1, R2 e uma conta de aluno promovida a representante; R1 revogado; token expirado pela LLM; API derrubada com a lista aberta.

**Passos**

1. Entrar como aluno e como representante revogado e procurar a chamada; abrir os endereços diretos.
2. Com a lista de R1 aberta, expirar o token e tentar marcar.
3. Na conta com dois papéis usar a troca **Representante ↔ Aluno** nos dois sentidos.
4. Derrubar a API e tocar em **Presente**; subir a API e repetir.

**Resultado esperado**

- Aluno e representante revogado não veem a chamada e o endereço direto é negado ou redireciona; um representante da IFCE não consegue marcar alunos da UFC (RN-015).
- Com a sessão expirada, a marcação não é gravada, a tela pede novo login e não mostra sucesso falso.
- A troca de visão só leva a papéis que a conta possui e as telas de cada visão carregam; o toast da troca não cobre os botões.
- Com a API fora do ar, o erro é explícito (“Não foi possível registrar a frequência.” ou aviso de conexão) e o status da linha volta ao anterior.

**Resultado obtido**

- Não executado.
- Status: ⏳ Pendente.

---

## Rastreabilidade

| Critério/regra | Casos UI | Complemento |
| --- | --- | --- |
| AC-01 / AC-02 — lista do dia com Presente e Falta, só da faculdade do representante | UI-001, UI-002 | API-001, API-002, API-003 |
| AC-03 — totais de presentes e faltas | UI-003 | API-001, API-002, API-010 |
| AC-04 / FA-004 — data sem viagens | UI-006 | API-010 |
| AC-05 — acompanhamento em tempo real | UI-005 | API-009, API-008 |
| AC-06 / RN-006 — somente representante responsável e administrador | UI-002, UI-010 | API-002, API-011 |
| AC-07 / decisão do PO #537 — Pendente nunca vira Falta sozinho | UI-001, UI-003 | API-001, API-007 |
| AC-08 / RN-014 / FA-001 — somente no dia da viagem | UI-004 | API-004 |
| FA-002 — aluno não listado | UI-003 | API-005 |
| FA-003 — perda de conexão (fila e sincronização) | UI-007, UI-008 | — |
| RN-005 — reserva cancelada | UI-006 | API-001, API-007 |
| RN-015 — representante só da própria faculdade | UI-001, UI-010 | API-001, API-005, API-006, API-011 |
| RNF-012 — persistência e rastreabilidade | UI-002, UI-008 | API-002, API-003, API-008 |

## Defeitos encontrados

| Caso | Defeito | Issue |
| --- | --- | --- |
| — | Nenhuma execução realizada. Os riscos de leitura estão no [guia de execução da API](../api/README.md). | — |

## Observações gerais

- Referências: [requisitos, seção 7.7.1](../../../../../docs/requisitos.md), [BDD HU-021](../../../../../bdd/features/epico-06/HU-021.feature) e o [guia de execução da API](../api/README.md). Mensagens de interface vêm das telas e dos requisitos.
- A execução é manual por Cauan Ricardo; a LLM prepara a massa e confere API e banco, sem dirigir o navegador ou o aplicativo.
- O PR #554 também altera telas de perfil, Rota do Dia, visão de aluno e Distribuição Logística; os casos cobrem só o que afeta a chamada. Registrar regressões vistas nessas telas como observação.
- Nenhum caso foi executado nesta entrega.
