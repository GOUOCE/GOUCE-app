# Testes manuais de UI — HU-024 — Recebimento de Notificações Push

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Comunicação e Mural de Avisos (EP-007) |
| Funcionalidade | HU-024 — Recebimento de Notificações Push |
| Camada | UI — celular ou web |
| Tipo de teste | Funcional manual essencial, integração, estados do aparelho e tratamento de falha — baseado em risco |
| Telas | Mural de Avisos e notificações do aplicativo do aluno (web e celular); tela de Consulta de Alocação aberta pelo toque; publicação de avisos pelo administrador. |
| Base | Implementação nova da HU-024 sobre a `develop` `e30e58834` (que já inclui a HU-023), branch `feat/hu-024-notificacoes-avisos`; substitui o [PR #383](https://github.com/GOUOCE/GOUCE-app/pull/383), que ficou defasado. Guia: [notificações push](../../../../../docs/notificacoes-push.md). |
| Branch de planejamento | `test/planejamento-api-ui-hu-024`, com entrega para `develop` |
| Revisão do planejamento | 25/11/2026; revisado em 02/12/2026 para o build novo (requisitos 7.8 com as decisões do PO da [#539](https://github.com/GOUOCE/GOUCE-app/issues/539), BDD do épico 07) |
| Ambiente | A preencher na execução — celular (Expo Go) ou navegador, URL, SHA do build, fuso America/Fortaleza. Preparado: API `http://10.10.219.76:8180`, web e Expo `http://10.10.219.76:8081`. No Expo Go e no navegador não há push nativo: o app usa a consulta à API e o alerta local. |
| Total de casos | 10 |
| Última execução | 02/12/2026, tarde (America/Fortaleza) — celular Android no Expo Go; build `feat/hu-024-notificacoes-avisos` |
| Testador | Cauan Ricardo — execução manual; LLM — massa e conferência de API/banco |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Executada | 10 | 7 | 0 | 2 | 1 | 0 |

## Pré-condições

| ID | Descrição |
| --- | --- |
| PC-01 | Build com a HU-023 e a HU-024 (migration `91_dispositivos_push`). A **versão web** e o **Expo Go** usam o alerta local alimentado pela consulta à API (com o app aberto); o push real (app fechado, aparelho offline) só pode ser verificado no **celular** com build de desenvolvimento, `projectId` do EAS e credenciais do Firebase ([guia](../../../../../docs/notificacoes-push.md)). Registrar URL, SHA, navegador ou aparelho e versão do sistema. |
| PC-02 | Cauan executa a UI; a LLM prepara a massa (administrador, alunos aprovado, pendente, reprovado e com vínculo vencido, avisos e alocações) e confere API/banco depois de cada caso. |
| PC-03 | Usar a massa da [suíte de API](../api/API-HU-024.md) e da [HU-023](../../HU-023/api/API-HU-023.md); para a alteração de alocação, reservas e distribuição de D+1 (HU-016 e HU-019). |
| PC-04 | Para o CT-005 e o CT-006 é preciso poder colocar o aplicativo em segundo plano, fechá-lo e desligar a rede; guardar capturas da tela de bloqueio ou da central de notificações. |
| PC-05 | Os esperados seguem requisitos 7.8, BDD e decisões do PO. Casos que dependem de push nativo (005 e 006 completos) só se concluem em aparelho com build de desenvolvimento; no Expo Go ou na web registrar o que foi possível e o impedimento. A suíte de [API](../api/API-HU-024.md) é executada depois da UI. |

## Resumo da execução

Executar na ordem e registrar cada variação, informando se foi na web, no Expo Go ou em build nativo. A LLM publica os avisos, move o ônibus do aluno, prepara os estados dos alunos e confere API e banco.

### Seção A — Notificação com o aplicativo aberto

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU024-UI-001 | Solicitação de permissão de notificações | Aluno aprovado entrando no app pela primeira vez no navegador ou aparelho, sem permissão concedida. | O app pede a permissão de notificações ao entrar e guarda a resposta. | ✅ PASSOU | BDD: solicitação de permissão. O pedido é feito uma vez, ao entrar na área do aluno; com a permissão já definida o app não pergunta de novo. Não aparece para pendente, reprovado e vínculo vencido. |
| CT-HU024-UI-002 | Aviso publicado chega ao aluno com o aplicativo aberto | Aluno aprovado logado no Mural; o administrador publica “Manutenção na Rota Centro” em outra sessão. | A notificação aparece em poucos segundos (com push, na hora; sem push, em até cerca de 8 segundos), com o nome do app e o título do aviso, e o mural se atualiza sozinho. | ✅ PASSOU | BDD: aviso publicado; app aberto. A primeira consulta só marca os avisos antigos como vistos, sem alertar sobre o passado. |
| CT-HU024-UI-003 | Tocar na notificação abre o Mural de Avisos | Notificação de aviso recebida pelo aluno (CT-002), com o aplicativo em outra tela. | O toque abre o Mural de Avisos com o aviso visível. | ✅ PASSOU | AC-03. O toque abre a aba Avisos (`/(aluno)/(tabs)/avisos`), a mesma do item da barra, sem empilhar uma segunda cópia. |
| CT-HU024-UI-004 | Alteração de alocação: notificação e abertura da Consulta de Alocação | Aluno A alocado em D+1; a LLM confirma uma nova distribuição manual que muda o ônibus de A; A com o aplicativo aberto. | A recebe “Você foi realocado” com o ônibus novo e, ao tocar, abre a Consulta de Alocação com os dados atualizados. | ✅ PASSOU | AC-01, AC-03 e AC-06; decisão 4 do PO (⭐). O toque abre a Consulta de Alocação do dia (`agendamento-detalhes`), e não o Mural. A primeira distribuição não notifica; só quem já tinha lugar e mudou de ônibus ou de rota. |

### Seção B — Situações do aparelho

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU024-UI-005 | Aplicativo fechado ou em segundo plano | Aluno aprovado com permissão concedida; app em segundo plano e depois fechado; aviso publicado pelo administrador. | A notificação aparece na tela mesmo com o app fechado ou em segundo plano. | 🚫 BLOQUEADO | AC-02. Exige celular com build de desenvolvimento e credenciais do Firebase. No Expo Go e na web não há push nativo: com o app ou a aba fechados nada chega, e isso deve ser registrado como impedimento do ambiente, não como falha do produto. |
| CT-HU024-UI-006 | Aparelho offline: entrega depois da volta da conexão | Aluno aprovado; rede desligada; dois avisos publicados; rede religada. | As notificações retidas são entregues quando a conexão volta, sem perder nem repetir. | ✅ PASSOU | FA-001 e RNF-014. Com push, quem retém é o Firebase ou o APNs (`ttl`). Sem push (Expo Go e web), ao religar a rede o app busca o que perdeu (até 50 eventos, só das últimas 24 horas), sem repetir. |
| CT-HU024-UI-007 | Permissão de notificações desativada | Aluno aprovado com a permissão de notificações negada no navegador ou no sistema; aviso publicado. | Nenhuma notificação é exibida; o aluno vê o aviso ao abrir o Mural. | ✅ PASSOU | FA-002. Com a permissão negada o app não pede de novo, não registra aparelho, não consulta nem mostra alerta; o aviso aparece ao abrir o Mural. |

### Seção C — Destinatários e repetições

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU024-UI-008 | Quem recebe a notificação: aprovado, pendente, reprovado e vínculo vencido | Quatro alunos (aprovado com vínculo válido, pendente, reprovado e com vínculo vencido) e o representante; aviso publicado. | Só o aluno aprovado com vínculo válido recebe a notificação. | ⚠️ PARCIAL | Decisão 6 do PO (⭐). Pendente, reprovado e vínculo vencido não ativam as notificações e a API recusa (403) o registro e a consulta; o servidor também não envia push a eles. |
| CT-HU024-UI-009 | Rajada de avisos, duplicidade e troca de conta | Sete avisos publicados em menos de 5 segundos; aluno A com o app aberto; aviso editado/inativado depois (se existir); logout de A e login de B no mesmo aparelho. | Todos os avisos aparecem no mural e notificam uma vez; trocar de conta não repete nem esconde notificações. | ✅ PASSOU | O app pede até 50 eventos por consulta e guarda o cursor por aluno; com push cada aviso gera uma mensagem. Decisão 7: edição e inativação não notificam. No logout o aparelho é removido da conta. |
| CT-HU024-UI-010 | Consulta contínua: sessão expirada e várias abas ou aparelhos | Aluno A com o app aberto cuja sessão expira (token vencido ou invalidado); o mesmo aluno em duas abas do navegador e, se possível, em dois aparelhos; aviso publicado. | Sessão expirada é renovada ou leva ao login, sem as notificações pararem em silêncio; cada aviso notifica uma vez por aparelho. | ⚠️ PARCIAL | A consulta usa o mesmo mecanismo de renovação de sessão do resto do app; erros passageiros são tentados de novo na volta seguinte. Na web a duplicidade entre abas é contida pela `tag` da notificação do navegador. |

## Detalhamento dos casos

### Seção A — Notificação com o aplicativo aberto

#### CT-HU024-UI-001 — Solicitação de permissão de notificações

**Técnica/tipo:** Funcional positivo; estado da permissão.

**Dados de entrada:** Aluno aprovado entrando no app pela primeira vez no navegador ou aparelho, sem permissão concedida.

**Passos**

1. Limpar a permissão de notificações do site ou do app.
2. Entrar como aluno aprovado.
3. Observar o pedido de permissão e responder “Permitir”.
4. Sair, entrar de novo e conferir que não pergunta outra vez.

**Resultado esperado**

- O pedido de permissão aparece depois do login do aluno.
- Com “Permitir”, o estado fica concedido e a próxima entrada não pergunta de novo.
- O texto do pedido identifica o aplicativo.

**Resultado obtido**

- Passou no Expo Go (Android): o app pediu a permissão uma vez e não perguntou de novo na entrada seguinte.
- Status: ✅ PASSOU.

---

#### CT-HU024-UI-002 — Aviso publicado chega ao aluno com o aplicativo aberto

**Técnica/tipo:** Integração administrador × aluno; tempo de entrega.

**Dados de entrada:** Aluno aprovado logado no Mural; o administrador publica “Manutenção na Rota Centro” em outra sessão.

**Passos**

1. Entrar como aluno, abrir o Mural e aguardar a primeira sincronização.
2. Publicar o aviso pelo administrador e marcar o horário.
3. Contar quanto tempo leva para a notificação aparecer e ler o texto.
4. Conferir o mural sem recarregar.

**Resultado esperado**

- Notificação com “GOUOCE • título” e a mensagem do aviso em até cerca de 8 segundos (sem push) ou na hora (com push).
- O aviso aparece no mural sem recarregar a tela.
- Avisos publicados antes de entrar não geram notificação.

**Resultado obtido**

- Alerta em cerca de 5 segundos, com título e texto; o aviso ficou no topo do Mural. Com o aluno na Início, a consulta também alertou.
- Status: ✅ PASSOU.

---

#### CT-HU024-UI-003 — Tocar na notificação abre o Mural de Avisos

**Técnica/tipo:** Navegação a partir do evento.

**Dados de entrada:** Notificação de aviso recebida pelo aluno (CT-002), com o aplicativo em outra tela.

**Passos**

1. Com o aluno em outra tela (Agenda), receber a notificação.
2. Tocar na notificação.
3. Conferir a tela aberta, a barra de abas e o aviso.

**Resultado esperado**

- Abre o Mural de Avisos com o aviso novo no topo.
- A barra de abas continua correta e o botão de voltar funciona.
- A tela aberta é a mesma do item Avisos da barra.

**Resultado obtido**

- O toque abriu a aba Avisos com o aviso no topo; barra de abas e voltar normais.
- Status: ✅ PASSOU.

---

#### CT-HU024-UI-004 — Alteração de alocação: notificação e abertura da Consulta de Alocação

**Técnica/tipo:** Integração HU-016 × HU-019 × HU-024.

**Dados de entrada:** Aluno A alocado em D+1; a LLM confirma uma nova distribuição manual que muda o ônibus de A; A com o aplicativo aberto.

**Passos**

1. Abrir o app como A e anotar o ônibus em Início e Agenda.
2. Pedir à LLM a nova distribuição e aguardar até um minuto.
3. Observar a notificação e tocar nela.
4. Comparar a tela aberta com `minha-viagem`.

**Resultado esperado**

- Notificação “Você foi realocado” com o novo ônibus.
- O toque abre a Consulta de Alocação, e não o Mural de Avisos.
- Os dados exibidos são os mais recentes; o aluno B não recebe nada.

**Resultado obtido**

- Lucas movido do ônibus QXD2E46 para o QXD5A82 em 03/12: alerta de realocação só para ele; o toque abriu a tela de detalhes da viagem do dia. Maria e João não receberam.
- Status: ✅ PASSOU.

---

### Seção B — Situações do aparelho

#### CT-HU024-UI-005 — Aplicativo fechado ou em segundo plano

**Técnica/tipo:** Estado do aplicativo; lacuna conhecida.

**Dados de entrada:** Aluno aprovado com permissão concedida; app em segundo plano e depois fechado; aviso publicado pelo administrador.

**Passos**

1. Colocar o app em segundo plano (ou trocar de aba do navegador) e publicar um aviso.
2. Fechar o app (ou a aba) e publicar outro aviso.
3. Olhar a tela de bloqueio ou a central de notificações.
4. Abrir o app e conferir o mural.

**Resultado esperado**

- Em segundo plano e com o app fechado, a notificação é exibida pelo sistema do aparelho.
- Ao abrir o app, o mural mostra os avisos.
- Se nada chegar com o app fechado, registrar o resultado e a lacuna do push nativo.

**Resultado obtido**

- Impedimento do ambiente: no Expo Go não há push com o app em segundo plano ou fechado, e nada chegou. O envio ao serviço de mensageria foi comprovado na API (API-001); a exibição com o app fechado exige build de desenvolvimento com Firebase.
- Status: 🚫 BLOQUEADO.

---

#### CT-HU024-UI-006 — Aparelho offline: entrega depois da volta da conexão

**Técnica/tipo:** Transição online/offline; retenção da mensagem (FA-001).

**Dados de entrada:** Aluno aprovado; rede desligada; dois avisos publicados; rede religada.

**Passos**

1. Desligar a rede do aparelho.
2. Publicar dois avisos pelo administrador.
3. Religar a rede e aguardar.
4. Contar as notificações recebidas e conferir o mural.

**Resultado esperado**

- Depois de religar, as duas notificações chegam, uma vez cada.
- O mural mostra os dois avisos.
- Se alguma se perder, registrar quais.

**Resultado obtido**

- Com a rede desligada e dois avisos publicados, ao religar chegaram os dois, uma vez cada, e o Mural mostrou os dois. Ressalva: a retenção pelo Firebase não foi exercitada (Expo Go); a recuperação foi pela consulta com o app aberto.
- Status: ✅ PASSOU.

---

#### CT-HU024-UI-007 — Permissão de notificações desativada

**Técnica/tipo:** Partição por estado da permissão (FA-002).

**Dados de entrada:** Aluno aprovado com a permissão de notificações negada no navegador ou no sistema; aviso publicado.

**Passos**

1. Negar a permissão do site ou do app nas configurações.
2. Entrar como aluno e publicar um aviso pelo administrador.
3. Observar se aparece notificação, pedido de permissão ou erro.
4. Abrir o Mural de Avisos.

**Resultado esperado**

- Nenhuma notificação do sistema é exibida e não há pedido repetido nem erro visível.
- O aviso aparece no mural quando o aluno abre a tela.
- O aplicativo continua funcionando normalmente.

**Resultado obtido**

- Com a permissão desativada não houve alerta, pedido nem erro; o aviso apareceu no Mural.
- Status: ✅ PASSOU.

---

### Seção C — Destinatários e repetições

#### CT-HU024-UI-008 — Quem recebe a notificação: aprovado, pendente, reprovado e vínculo vencido

**Técnica/tipo:** Tabela de decisão situação do cadastro × recebimento.

**Dados de entrada:** Quatro alunos (aprovado com vínculo válido, pendente, reprovado e com vínculo vencido) e o representante; aviso publicado.

**Passos**

1. Preparar os estados por fixture no banco isolado.
2. Entrar com cada aluno em sessões separadas.
3. Publicar o aviso e observar cada sessão por cerca de 15 segundos.
4. Conferir pela API o que cada token recebe.

**Resultado esperado**

- Só o aluno aprovado com vínculo válido recebe a notificação.
- Pendente, reprovado e vínculo vencido não recebem (e, se o app deles redirecionar para outra tela, a notificação não aparece).
- O representante e o administrador não recebem notificação de aluno.

**Resultado obtido**

- Conferido pela API e pelo banco (não pela tela): só Lucas, Maria e João (aprovados, vínculo válido) receberam o push e consultam as notificações; pendente, reprovado e vínculo vencido recebem 403 e não geram envio. Falta abrir a tela com os três perfis no app.
- Status: ⚠️ PARCIAL.

---

#### CT-HU024-UI-009 — Rajada de avisos, duplicidade e troca de conta

**Técnica/tipo:** Valor-limite de volume; idempotência; isolamento de estado.

**Dados de entrada:** Sete avisos publicados em menos de 5 segundos; aluno A com o app aberto; aviso editado/inativado depois (se existir); logout de A e login de B no mesmo aparelho.

**Passos**

1. Com A no Mural, pedir à LLM sete publicações seguidas.
2. Contar as notificações e os avisos do mural.
3. Editar e inativar um aviso, se as ações existirem, e conferir que não há nova notificação.
4. Sair e entrar como B, publicar um aviso e conferir as notificações.

**Resultado esperado**

- O mural mostra os sete avisos; as notificações chegam sem repetição (se faltar alguma, registrar qual).
- Edição e inativação não geram nova notificação.
- B recebe só os avisos publicados depois do seu login, sem reaproveitar o estado de A.

**Resultado obtido**

- Sete avisos seguidos chegaram sem repetir nem faltar; editar e inativar não geraram alerta (24 notificações antes e depois); após trocar para a Maria, só o aviso publicado depois do login dela alertou.
- Status: ✅ PASSOU.

---

#### CT-HU024-UI-010 — Consulta contínua: sessão expirada e várias abas ou aparelhos

**Técnica/tipo:** Resiliência de sessão; idempotência com mais de um cliente.

**Dados de entrada:** Aluno A com o app aberto cuja sessão expira (token vencido ou invalidado); o mesmo aluno em duas abas do navegador e, se possível, em dois aparelhos; aviso publicado.

**Passos**

1. Com A logado, invalidar ou aguardar o vencimento do token e publicar um aviso.
2. Observar se o app renova a sessão, redireciona ao login ou fica mudo; depois de renovar, publicar outro aviso.
3. Abrir A em duas abas e publicar um aviso; contar as notificações exibidas.
4. Se houver um segundo aparelho, repetir com ele.

**Resultado esperado**

- Com a sessão vencida, o app renova a sessão ou pede o login; as notificações não ficam paradas sem aviso ao aluno.
- Depois de renovar, os avisos voltam a notificar, sem repetir os antigos.
- Com duas abas, cada aviso gera uma única notificação visível (sem duplicidade); com dois aparelhos, uma por aparelho.

**Resultado obtido**

- Sessão expirada conferida pela API e pelo código: token inválido 401, renovação 200 e consulta com o token novo 200, com o mesmo mecanismo de renovação do restante do app. Duas abas ou dois aparelhos não foram testados na tela; a contenção de duplicidade na web é pela `tag` da notificação do navegador.
- Status: ⚠️ PARCIAL.

---

## Rastreabilidade

| Critério/regra | Casos UI | Complemento |
| --- | --- | --- |
| AC-01 — disparo por aviso e por alteração de alocação | UI-002, UI-004 | API-001, API-004 |
| AC-02 — app fechado ou em segundo plano | UI-005 | API-009 |
| AC-03 — tela correspondente ao tocar | UI-003, UI-004 | — |
| AC-04 / FA-001 — aparelho offline | UI-006 | API-009 |
| AC-05 / FA-002 — permissão desativada e solicitação | UI-001, UI-007 | — |
| Destinatários e repetições (decisões 6 e 7) | UI-008, UI-009 | API-002, API-003 |
| AC-06 / RN-009 — dados atualizados | UI-004 | API-005 |
| RNF-014 — sessão expirada e várias abas | UI-010 | API-008 |

## Defeitos encontrados

| Caso | Defeito ou dependência | Issue |
| --- | --- | --- |
| — | Nenhum defeito de produto encontrado. Os casos 005 (impedimento do ambiente), 008 e 010 (parciais) ficam para uma rodada com build de desenvolvimento e com a tela dos três perfis e das duas abas. | — |

## Observações gerais

- Os casos de celular (005, 006, parte do 003 e do 007) exigem aparelho físico; na web, registrar que o resultado vale só para a notificação do navegador.
- As lacunas da decisão do PO na #539 (push nativo, gatilho de realocação, abertura na tela correta e filtro de destinatários) foram implementadas neste build; o que depende de aparelho físico com credenciais do Firebase está no [guia](../../../../../docs/notificacoes-push.md).
- Referências: [requisitos, seção 7.8](../../../../../docs/requisitos.md), [BDD do épico 07](../../../../../bdd/features/epico-07/README.md) e as [decisões do PO na #539](https://github.com/GOUOCE/GOUCE-app/issues/539).
- Nenhum caso foi executado nesta entrega; a leitura do código não aprova caso.
