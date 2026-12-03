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
| Ambiente | Build A: `feature/front-hu020` `b7e7df6c`, Expo web `http://localhost:8302`; Build B (mesclado localmente com a develop `bcfe8e4f`, merge `11f26d2e`, sem commit/push): `http://localhost:8303`, usado em parte do CT-003 (aberto por engano, resultado idêntico ao build A), no CT-009 (visualização das datas e tentativa de troca) e nos perfis do CT-010; UI-001 executado só no build A. API: develop `bcfe8e4f` (já com os PRs #577 e #562), `http://localhost:8120`. Stack isolada `atu-qa-hu020-ui`: PostgreSQL porta 5434 (banco `hu020ui_qa`), MinIO 9010/9011. Migration Alembic head `89_rodizio_ativo_unico`. Navegador Brave 1.86.148 (Chromium 144.0.7559.133, 64 bits). Fuso America/Fortaleza. Branch de execução `test/execucao-ui-hu-020` (criada da develop `bcfe8e4f`, sem commits) |
| Total de casos | 10 |
| Última execução | 30/11/2026 (CT-001 a CT-006 e passagens A e C do CT-007) e 01/12/2026 (passagem B do CT-007 e CT-008 a CT-010) |
| Testador | Cauan Ricardo — execução manual; LLM — massa e conferência de API/banco |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Execução de 30/11 e 01/12/2026 | 10 | 3 | 3 | 4 | 0 | 0 |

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
| CT-HU020-UI-001 | Acesso ao Rodízio de Frota pelo painel logístico | Administrador autenticado; aba Logística; sem rodízio ativo. | Painel com o cartão Rodízio de Frota; toque abre a tela; voltar retorna ao painel. | ✅ PASSOU | Executado em 30/11/2026 (build A, 8302). Painel mostra os 3 cartões de Logística, inclusive Rodízio de Frota, com o texto esperado; toque abre `/logistica/rodizio` e a seta volta ao painel; reentrar mostra estado limpo. Build B (8303) não repetido — telas de rodízio idênticas entre os builds. |
| CT-HU020-UI-002 | Tela Rodízio de Frota: padrão vigente e rotas ativas | Sem rodízio; com rodízio vigente de 4 semanas (CT-HU020-API-007); rota P3 inativada; ônibus V3 inativado depois de confirmado. | Mostra “Nenhum rodízio configurado” ou o padrão vigente por rota e turno e só as rotas ativas. | ⚠️ PARCIAL | Executado em 30/11/2026. Estado vazio e padrão vigente (itens apelido • placa, vigência) iguais à API e ao banco; P3 inativada sai de Rotas ativas. AC-01: Rotas ativas não mostra o ônibus vinculado (back não expõe o dado) — pendência de regra, sem issue. Ônibus do padrão inativado depois aparece só pela placa, sem aviso — lacuna de especificação, sem issue. |

### Seção B — Configuração e prévia

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-UI-003 | Configurar Rodízio: período, seletores de ônibus e valores iniciais | Sem rodízio: abrir **Configurar Rodízio**; com rodízio vigente: abrir de novo; abrir o seletor de cada rota e turno; V4 inativo; remover um ônibus. | Campos de data e semanas, um seletor por rota e turno, só ônibus ativos e opção de remover. | ⚠️ PARCIAL | Executado em 30/11/2026. Data/semanas, seletores por rota ativa, lista só com ativos + Remover, conflito bloqueado e configuração gravada recarregada corretamente. Observação: sem rodízio a tela abre pré-preenchida com prévia e Confirmar já habilitados (nenhum AC/BDD proíbe) — pendência de regra. Seta de voltar sem fallback (GO_BACK) é defeito transversal, tratado no UI-010. |
| CT-HU020-UI-004 | Prévia da escala das próximas semanas e ausência de gravação | Troca P1→V2 e P2→V1 (ida e volta), S1 e 4 semanas; sair sem confirmar e reabrir; comparação com o CT-HU020-API-002. | Prévia com 4 semanas iguais às da API, semana 1 igual à configuração; sair sem confirmar não grava. | ⚠️ PARCIAL | Executado em 30/11/2026. Prévia de 4 semanas idêntica à API em três configurações testadas; semana 1 respeita a escolha do administrador; sair sem confirmar não grava. Nenhum dado de quilometragem na tela, apesar do texto prometer equilíbrio de quilometragem — pendência de regra (RF-023). Observação de UX: prévia refeita a cada tecla, sem debounce (tela pisca). |
| CT-HU020-UI-005 | Datas e semanas inválidas e atualização da prévia | Data de início `2026-02-30`, `23/11/2026`, vazia, em semana passada; semanas `0`, `53`, vazio e `abc`; digitar `12` no campo de semanas. | Mensagem de erro em português na prévia, sem tela quebrada; 1 e 52 aceitos; a prévia não atualiza com dado inválido. | ❌ FALHOU | Executado em 30/11/2026. `2026-02-30` passa na validação do cliente (só regex) e a tela mostra o 422 cru do servidor, em inglês, com o nome técnico do campo — falha prevista pela suíte. Demais variações (formato, 0/53, 1/52, dígito a dígito) corretas. Issue [#579](https://github.com/GOUOCE/GOUCE-app/issues/579). |
| CT-HU020-UI-006 | Alerta de capacidade na prévia: ajustar ou manter ciente do risco | V2 (2+1 = 3 lugares) em P1 com 4 reservas de ida na segunda S1; depois com 3; trocar para V1 (3+2); manter o alerta e confirmar. | Alerta com a mensagem do requisito acima da capacidade; sem alerta no limite; o administrador ajusta ou confirma mesmo assim. | ✅ PASSOU | Executado em 30/11/2026. Alerta exibido com o texto exato do FA-001 quando a demanda excede a capacidade, ausente no limite; alerta não bloqueia a confirmação; popup e mensagem de sucesso conforme o AC-06. Observação de UX: o popup de confirmação não repete o alerta de capacidade pendente. |

### Seção C — Confirmação e efeitos

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-UI-007 | Confirmar o rodízio: popup, mensagem, retorno e substituição | Prévia válida; tocar em **Confirmar Rodízio**, cancelar no popup e confirmar; depois configurar outro rodízio e confirmar de novo. | Popup de confirmação, mensagem de sucesso “Rodízio configurado e aplicado com sucesso”, retorno à tela; cancelar não grava; reconfirmar substitui. | ❌ FALHOU | Executado em 30/11 e 01/12/2026. Cancelar não grava; confirmar mostra o popup e a mensagem de sucesso esperados; reconfirmar substitui corretamente o rodízio anterior. Duplo toque no botão Confirmar Rodízio do popup gera duas chamadas de confirmação (107 ms de intervalo) e uma configuração duplicada no histórico — falha prevista pela suíte. Issue [#580](https://github.com/GOUOCE/GOUCE-app/issues/580). |
| CT-HU020-UI-008 | Conflito de ônibus e ônibus inativo na configuração | V1 selecionado em P1 e P2 no mesmo turno; V1 em P1 na ida e na volta; V4 (inativo) fora da lista; V3 inativado depois de escolhido; nenhum ônibus selecionado. | Mensagem de conflito e nada gravado; ida e volta com o mesmo ônibus aceitos; inativo fora da lista e erro claro se for inativado depois. | ✅ PASSOU | Executado em 01/12/2026. Conflito no mesmo turno bloqueado no cliente; mesmo ônibus na ida/volta aceito; V4 (inativo) fora da lista; V3 inativado após a escolha é recusado com o popup e a mensagem do FA-002, sem gravação; sem nenhum ônibus selecionado, mensagem e bloqueio corretos. Observações: lista/prévia não recarregam após o erro; mensagem não informa a placa. |
| CT-HU020-UI-009 | O rodízio na Distribuição Logística do dia (HU-016) | Rodízio de 2 semanas confirmado em S1; reservas na quarta de S1, de S2 e de S3; abrir a **Distribuição Logística** de cada dia; trocar o ônibus de uma rota e confirmar. | A distribuição sugere o ônibus do rodízio da semana; fora da vigência não há influência; o alerta de ônibus diferente do rodízio aparece quando cabe. | ❌ FALHOU | Executado em 01/12/2026. A distribuição segue a rotação do rodízio (AC-07) nas 3 semanas, igual nos dois builds. O cenário literal do AC-15 (HU-016) — vincular manualmente um ônibus diferente do rodízio da semana — é recusado com 409 em vez de aceito com alerta, inclusive invertendo só os dois ônibus do próprio rodízio vigente; nada é persistido. A tela também não permite montar essa inversão entre rotas. Issue [#581](https://github.com/GOUOCE/GOUCE-app/issues/581). |

### Seção D — Falhas e acesso

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-UI-010 | Falha de comunicação e perfis sem acesso | API disponível e depois indisponível: abrir a tela, gerar a prévia e confirmar sem rede; religar e repetir; aluno, representante e sem sessão; endereço direto das telas do rodízio. | Erro explícito e botão de tentar de novo, sem prévia inventada nem sucesso falso; nada gravado; perfis sem acesso ao cartão e às telas. | ⚠️ PARCIAL | Executado em 01/12/2026. API fora do ar: erro explícito em português, sem prévia inventada nem sucesso falso, nada gravado; recuperação e reenvio corretos (RNF-012). Aluno/representante sem acesso ao cartão/telas (RN-006), confirmado no build mesclado (B); no build A, uma ocorrência isolada e não reproduzida de mensagem de sessão enganosa (guarda idêntica nos dois builds). Defeitos transversais do front, fora da HU-020: seta/Entendido sem fallback (GO_BACK); sessão expirada após >8h sem uso mostra só "Não autenticado" sem redirecionar ao login (determinístico, interceptor de `api.ts`). |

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

- Painel de Logística mostra os cartões Distribuição Logística, Lista de embarque e Rodízio de Frota, com o texto do cartão igual ao esperado ("Rodízio semanal dos ônibus entre as rotas ativas"); barra inferior com Painel, Cadastros, Logística, Mais.
- Toque em Rodízio de Frota abre `/logistica/rodizio`; a seta de voltar retorna ao painel; reentrar mostra o mesmo estado limpo ("Nenhum rodízio configurado").
- Nenhum cartão abriu tela quebrada ou inexistente.
- Build B (8303, mesclado com a develop) não repetido: as telas de rodízio não foram alteradas pela develop nesse trecho.
- Status: ✅ Passou (build A; build B não repetido).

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

- Sem rodízio: texto do estado vazio igual ao esperado ("Nenhum rodízio configurado", "Configure o rodízio para definir o veículo de cada rota e turno.").
- Com rodízio vigente: cabeçalho "Vigente desde dd/mm/aaaa • N semanas" e um item por rota/turno, na ordem rota→turno, ônibus como "apelido • placa" — igual à API e ao banco.
- P3 inativada sai corretamente da seção "Rotas ativas".
- ⚠️ AC-01: "Rotas ativas" mostra só o nome da rota, sem o ônibus vinculado — divergência confirmada; o back não expõe esse vínculo no contexto atual (`listar_contexto`). Sem AC/FA/BDD escrito cobrindo o esperado da suíte; registrado como pendência de regra para o PO, sem issue.
- ⚠️ Ônibus do padrão inativado depois de confirmado aparece na tela só pela placa (sem apelido, sem alerta/sinalização) — `rodizio.tsx`: `descricaoOnibus(placa)` busca em `contexto.onibus` (só ativos) e cai para a placa quando não encontra. Lacuna de especificação (nenhum AC/FA/BDD cobre inativação posterior); registrado como pendência de regra, sem issue.
- Status: ⚠️ Parcial — estado vazio/vigente e rotas ativas corretos; AC-01 e ônibus inativado são pendências de regra para o PO.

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

- Sem rodízio: data de início na próxima segunda-feira (07/12/2026) e 4 semanas; um seletor Ida e um Volta por rota ativa (P3 inativa fora).
- Lista "Selecione o ônibus" traz só V1–V3 (ativos) + "Remover ônibus desta rota"; V4 (inativo) ausente — confere com AC-05/FA-002/BDD.
- Conflito no mesmo turno (mesmo ônibus em duas rotas): mensagem "O mesmo ônibus não pode ser alocado a mais de uma rota no mesmo turno.", prévia removida e Confirmar Rodízio desabilitado.
- "Remover ônibus desta rota" limpa o seletor ("Selecionar ônibus") e atualiza a prévia (16 → 12 alocações).
- Com rodízio vigente, a tela carrega a configuração gravada (testado com configuração distinguível: 14/12/2026, 2 semanas, V3/V1) — não repete o pré-preenchimento automático.
- ⚠️ Observação: sem rodízio, a tela abre JÁ PREENCHIDA (i-ésimo ônibus ativo por rota, ordem alfabética) e já com a prévia gerada e "Confirmar Rodízio" habilitado — o administrador pode confirmar uma configuração que não escolheu. Nenhum AC/BDD proíbe valor pré-selecionado ("a tela não deve escolher sozinha" existe só na suíte); registrado como pendência de regra para o PO, sem issue.
- ⚠️ Pendência de regra: ao remover o único ônibus de uma rota/turno, a rota fica sem veículo naquele turno e "Confirmar Rodízio" continua habilitado (nenhum AC/FA/BDD exige bloqueio).
- 📝 Defeito transversal de front (não específico da HU-020; também em `alocar.tsx`, `distribuicao.tsx`, `embarque.tsx` e `excedentes.tsx`): a seta de voltar usa `router.back()` sem `canGoBack()`/fallback; quando a tela é a primeira entrada da aba (URL direta ou nova aba), a seta fica presa, mostrando em desenvolvimento o aviso em inglês "The action 'GO_BACK' was not handled by any navigator..."; em produção, não faz nada, sem feedback. Classificado junto do UI-010; registrado como transversal, issue opcional fora da HU-020.
- Status: ⚠️ Parcial — campos, seletores e carregamento da configuração gravada corretos; pré-preenchimento automático e rota sem ônibus são pendências de regra; seta de voltar é defeito transversal (ver UI-010).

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

- Prévia de 4 semanas (segunda a domingo) e cada item (rota, ônibus, demanda, capacidade) idênticos à resposta de `POST /rodizio-frota/preview` nas três configurações testadas.
- Semana 1 reflete a escolha do administrador (não é sempre trocada); semanas seguintes alternam sem repetir o ônibus no mesmo turno.
- Demanda considera o pico diário de qualquer dia da semana com reserva (não só segunda-feira) — correção #567 confirmada na tela.
- Sair sem confirmar e reabrir não grava nada: `rodizio_frota`/`rodizio_frota_item` inalterados.
- Resumo "N alocações • M alerta(s) de capacidade" confere com a prévia em todas as variações.
- ⚠️ Nenhuma informação de quilometragem em nenhum ponto da tela, apesar do texto de introdução prometer "equilibrar a quilometragem percorrida e o desgaste mecânico da frota" — divergência com a decisão do PO/RF-023; o back também não tem esse dado. Registrado como pendência de regra para o PO, sem issue.
- ⚠️ Observação de UX: a prévia é refeita a cada tecla ao alterar data/semanas, sem debounce/cancelamento — a tela "pisca"; risco de resposta fora de ordem em rede lenta, documentado mas não observado neste teste.
- Status: ⚠️ Parcial — prévia e persistência corretas; ausência de dado de quilometragem é pendência de regra (RF-023).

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

- `2026-02-30` (data civil inexistente): `validarPayload` (`configurar-rodizio.tsx`) só testa o formato `/^\d{4}-\d{2}-\d{2}$/`, não se o dia existe, e deixa a chamada seguir para a API; a API responde 422 com o erro bruto do Pydantic, e `getErrorMessage` (`frontend/src/utils/errorUtils.ts`) exibe `data_inicio: Input should be a valid date or datetime, day value is outside expected range` — texto técnico, em inglês, com o nome técnico do campo. Confirmar Rodízio fica corretamente desabilitado.
- `23/11/2026` (formato errado): "Informe a data de início no formato AAAA-MM-DD." — correto.
- ⚠️ Data em semana já passada (`2026-11-23`): aceita sem nenhuma mensagem; prévia gerada normalmente — esperado "mensagem clara" da suíte não atendido; sem AC/FA/BDD cobrindo data no passado, registrado como pendência de regra, sem issue.
- Semanas `0` e `53`: "A quantidade de semanas deve estar entre 1 e 52." — correto; `1` e `52` aceitos normalmente.
- `12` digitado dígito a dígito: termina com 12 semanas; duas chamadas 200 na ordem (uma para "1", outra para "12"), sem resposta fora de ordem observada nesta execução — risco de corrida (sem debounce/`AbortController`) documentado, não reproduzido.
- Status: ❌ Falhou — a própria suíte classifica a mensagem técnica em inglês de `2026-02-30` como falha. Issue [#579](https://github.com/GOUOCE/GOUCE-app/issues/579).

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

- Com 4 reservas de ida e V2 (3 lugares): o item mostra "Demanda: 4 • Capacidade: 3" com o texto exato "Atenção: O veículo selecionado pode não atender à demanda prevista para esta rota" (FA-001); o resumo conta 1 alerta.
- Trocado para V1 (5 lugares) ou reduzido para 3 reservas (no limite da capacidade de V2): sem alerta — o gatilho é estritamente acima da capacidade, não no limite.
- O alerta não bloqueia a confirmação: "Confirmar Rodízio" permanece habilitado com o alerta pendente.
- Confirmar com o alerta pendente: popup "Confirmar rodízio de frota?" com o texto exato esperado; depois, "Rodízio confirmado" / "Rodízio configurado e aplicado com sucesso" (AC-06); ao voltar, o padrão vigente aparece atualizado.
- Demanda e capacidade mostradas na tela conferem com a API (assentos + em pé).
- ⚠️ Observação de UX (não é falha): o popup de confirmação não repete/lembra o alerta de capacidade pendente — o administrador confirma "ciente do risco" só pela linha vermelha da prévia; o FA-001 não exige que o popup repita o alerta.
- Status: ✅ Passou, com observação de UX (popup não lembra o alerta).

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

- Cancelar no popup: nada é gravado (banco inalterado).
- Confirmar: popup "Confirmar rodízio de frota?" com data e número de semanas, e mensagem de sucesso "Rodízio configurado e aplicado com sucesso" (AC-06); dados persistem corretamente, com uma única configuração ativa.
- ⚠️ Em "Entendido", quando a tela foi aberta sem histórico de navegação (URL direta), o retorno não funciona — mesmo defeito transversal do `GO_BACK` do UI-003/UI-010, não específico do UI-007.
- Reconfigurar e confirmar um segundo rodízio substitui corretamente o primeiro: novo id ativo com os itens certos, anterior inativado.
- ❌ Duplo toque no botão "Confirmar Rodízio" do popup gera duas chamadas `POST /rodizio-frota/confirmar` (ambas 200, 107 ms de intervalo) e duas linhas novas em `rodizio_frota` (ids 6 e 7); só uma fica ativa porque o back desativa a anterior a cada confirmação, não porque o front bloqueou o duplo toque. A suíte exige que "Confirmar Rodízio" fique desabilitado enquanto a confirmação está em andamento — não implementado (`AppPopup.tsx` sem `disabled`/`loading`/debounce; `handleConfirmar` sem guarda de reentrância). Efeito colateral: histórico com uma configuração duplicada e sem uso (id 6).
- Status: ❌ Falhou — duplo toque não bloqueado, conforme previsto pela suíte. Issue [#580](https://github.com/GOUOCE/GOUCE-app/issues/580).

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

- Mesmo ônibus em duas rotas no mesmo turno: recusado no cliente com a mensagem "O mesmo ônibus não pode ser alocado a mais de uma rota no mesmo turno.", sem prévia nem gravação (AC-08).
- O mesmo ônibus na ida e na volta da mesma rota é aceito — o conflito é só por turno.
- Ônibus inativo (V4) não aparece na lista desde a abertura.
- Ônibus inativado depois de escolhido (V3, com a tela já aberta): a confirmação é recusada com o popup "Erro ao confirmar rodízio" / "Ônibus inexistente ou inativo." (409, reproduzido por HTTP), e nada é gravado — igual ao esperado da FA-002.
- Sem nenhum ônibus selecionado: "Selecione ao menos um ônibus para o rodízio." e nada gravado.
- ⚠️ Observação (fora do esperado escrito): depois do erro de ônibus inativo, o seletor e a prévia continuam mostrando o V3 inativo até a tela ser reaberta pelo cartão — `carregar()` só roda na montagem e no "Tentar novamente"; o catch de `handleConfirmar` não recarrega a lista.
- 📝 A mensagem de erro não informa qual ônibus/placa está inativo.
- Status: ✅ Passou, com observações (lista/prévia desatualizadas após o erro; mensagem sem a placa).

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

- A distribuição diária segue a rotação do rodízio (AC-07): quarta de S1 com P1→V2/P2→V1, S2 com os ônibus alternados, S3 (fora da vigência) sem influência do rodízio — igual à API nas três semanas e ao dia seguinte dentro da mesma semana.
- Comportamento idêntico entre o build A (`feature/front-hu020`) e o build B (mesclado com a develop).
- ❌ O cenário literal do AC-15 (HU-016) — vincular manualmente um ônibus diferente do previsto pelo rodízio da semana — é **recusado** em vez de **aceito com alerta**: pela tela, trocar a Rota Centro para V3 (fora do rodízio) gera o popup "Erro na alocação" / "Rota Centro - UFC: o ônibus HIJ7K89 não está cadastrado no rodízio desta semana para o turno ida.", sem nenhum alerta prévio; pela API, até a inversão dos dois ônibus que já pertencem ao próprio rodízio vigente (V1↔V2 entre as rotas) é recusada com `409 DISTRIBUICAO_INVALIDA`. Nada é persistido em nenhum dos dois casos (`alocacao_diaria` vazia); o dia seguinte continua sugerindo o ônibus do rodízio. O alerta `ONIBUS_DIFERENTE_DO_RODIZIO` existe no código, mas só é usado no `preview()`, nunca no `persist()` em modo manual.
- ⚠️ Pela tela, a inversão entre rotas é também impossível independentemente do bloqueio do back: `alocar.tsx` edita uma rota por vez; `obterOpcoesOnibus` exclui ônibus já em uso por outra rota no snapshot do dia e `montarAlocacoes` reenvia a outra rota com o valor original — não há como montar a troca V1↔V2 mesmo que o back passasse a aceitar.
- Status: ❌ Falhou — AC-15/HU-016 não é atendido; nenhuma troca manual fora do rodízio da semana é aceita, nem pela tela. Issue [#581](https://github.com/GOUOCE/GOUCE-app/issues/581) (back, com ajuste de front).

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

- Com a API fora do ar: popup "Erro ao confirmar rodízio" / "Erro de conexão com o servidor. Verifique sua internet ou tente novamente em instantes." ao confirmar; a mesma mensagem substitui a prévia ao trocar as semanas; F5 em Rodízio de Frota mostra o ícone de erro com "Tentar novamente" — sem prévia inventada nem sucesso falso, nada gravado durante a queda.
- "Tentar novamente" recupera corretamente após religar a API; repetir a confirmação grava uma única configuração nova (RNF-012; conferido no banco).
- Aluno e representante não veem o cartão Rodízio de Frota nem a aba Logística (RN-006).
- No build mesclado com a develop (B): URLs diretas das telas do rodízio redirecionam aluno e representante para `/acesso-negado` (403 — "Você não tem permissão para acessar esta área."), mantendo a sessão ao voltar; sem sessão, redireciona para `/login`; a API nega perfis não administradores.
- ⚠️ No build A, observado uma única vez: o aluno logado minutos antes, ao abrir `/logistica/configurar-rodizio` por URL direta, viu "Sessão inválida ou expirada" (mensagem enganosa — o problema é de permissão, não de sessão), e em seguida `/logistica/rodizio` o levou para `/login`. O código da guarda é idêntico entre os builds; não reproduzido de forma determinística nesta rodada — investigação à parte, sem issue nesta entrega.
- ⚠️ Sessão expirada depois de mais de 8h sem uso (observado em 01/12/2026, durante o CT-HU020-UI-007, passagem B): o refresh falha (401/403) e a tela mostra só "Não autenticado", sem redirecionar ao login — comportamento determinístico, explicado pelo interceptor de `frontend/src/api/api.ts` (limpa os tokens no refresh falho, mas não navega para `/login`). Defeito transversal, não específico da HU-020.
- ⚠️ Defeito transversal adicional: a seta de voltar e o "Entendido" de popups usam `router.back()` sem fallback quando a tela é a primeira entrada da aba (mesmo achado do UI-003/UI-007). Registrado como transversal, issue opcional fora da HU-020.
- Status: ⚠️ Parcial — falha de comunicação, recuperação e acesso por perfil corretos; inconsistência isolada de sessão no build A e defeitos transversais de front registrados sem issue nesta entrega.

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
| CT-HU020-UI-005 | Data civil inexistente (`2026-02-30`) passa na validação do cliente (só regex); a tela mostra o 422 cru do servidor, em inglês, com o nome técnico do campo. | [#579](https://github.com/GOUOCE/GOUCE-app/issues/579) |
| CT-HU020-UI-007 | Duplo toque no botão "Confirmar Rodízio" do popup gera duas chamadas de confirmação; o histórico fica com uma configuração duplicada. | [#580](https://github.com/GOUOCE/GOUCE-app/issues/580) |
| CT-HU020-UI-009 (retoma CT-HU020-API-010) | Vínculo manual de ônibus diferente do rodízio da semana é recusado com 409 em vez de aceito com alerta (AC-15 da HU-016), inclusive invertendo só os dois ônibus do próprio rodízio vigente; a tela também não permite montar essa inversão entre rotas. | [#581](https://github.com/GOUOCE/GOUCE-app/issues/581) |

## Observações gerais

- Referências: [requisitos, seção 7.6.5](../../../../../docs/requisitos.md), [BDD HU-020](../../../../../bdd/features/epico-05/HU-020.feature) e o [guia de execução da API](../api/README.md). Mensagens de interface vêm das telas e dos requisitos.
- A execução foi manual por Cauan Ricardo; a LLM preparou a massa e conferiu API e banco, sem dirigir o navegador ou o aplicativo.
- A branch `feature/front-hu020` está atrasada em relação à `develop` (3 commits tocam telas de logística: `excedentes.tsx`, `distribuicao.tsx`, `alocar.tsx`, `logisticaService.ts`, `editar-perfil.tsx`, `userService.ts`; `mais.tsx` não foi tocado). Por isso o Build B (merge local `11f26d2e`, sem commit/push) foi montado para regressão das telas de logística; o merge foi limpo, sem conflitos. Na execução, o Build B foi usado em parte do CT-HU020-UI-003 (aberto por engano, resultado idêntico ao build A), no CT-HU020-UI-009 (visualização das datas e tentativa de troca) e nos perfis do CT-HU020-UI-010; o CT-HU020-UI-001 foi executado só no build A.
- Execução em 30/11/2026 (CT-001 a CT-006 e passagens A e C do CT-007) e 01/12/2026 (passagem B do CT-007 e CT-008 a CT-010): **3 ✅, 3 ❌, 4 ⚠️**, 0 🚫, 0 ⏳. Defeitos com issue na tabela acima.
- Ajustes de massa e limpeza: P3 reativada temporariamente no UI-002 e devolvida a inativa; faculdade do aluno C alterada para IFCE no banco para o UI-009 e revertida para UFC; reservas criadas (ids 1–17) todas canceladas ao final; `rodizio_frota` com 10 configurações de histórico (ids 1–10), nenhuma ativa ao final; limpeza do PC-04 concluída.
- Pendências de regra registradas para o PO (sem issue, por não haver AC/FA/BDD escrito cobrindo o esperado inferido pela suíte): o que a seção "Rotas ativas" deve mostrar como ônibus vinculado e de onde vem o dado (AC-01, UI-002); o que fazer ao inativar um ônibus do padrão de rodízio vigente (UI-002); o pré-preenchimento automático da configuração e da prévia quando não há rodízio (UI-003); uma rota ativa pode ficar sem ônibus num turno e, ainda assim, ser confirmada (UI-003); data de início no passado é aceita sem aviso (UI-005); a tela não mostra nenhum dado de quilometragem, apesar do texto prometer equilíbrio de quilometragem (UI-004, RF-023); o popup de confirmação não repete o alerta de capacidade pendente (UI-006, UX); demanda chamada de "histórica" no texto do FA-001, mas calculada como pico das reservas conhecidas (UI-006).
- Defeitos transversais do front, comuns a outras telas de Logística e não específicos da HU-020 (registrados aqui; issue opcional, fora desta entrega): (a) a seta de voltar e o "Entendido" de popups usam `router.back()` sem `canGoBack()`/fallback — ficam presos quando a tela é a primeira entrada da aba (URL direta ou nova aba), em `alocar.tsx`, `distribuicao.tsx`, `embarque.tsx`, `excedentes.tsx`, `rodizio.tsx` e `configurar-rodizio.tsx` (UI-003, UI-007, UI-010); (b) sessão expirada depois de mais de 8h sem uso (observado em 01/12/2026, durante o CT-HU020-UI-007, passagem B): o refresh falha e a tela mostra só "Não autenticado", sem redirecionar ao login — comportamento determinístico, explicado pelo interceptor de `frontend/src/api/api.ts` (limpa os tokens no refresh falho, mas não navega para `/login`); (c) no build A, uma inconsistência isolada e não reproduzida (ver UI-010): o aluno viu "Sessão inválida ou expirada" ao abrir `/logistica/configurar-rodizio` por URL direta e, em seguida, `/logistica/rodizio` o levou para `/login`.
