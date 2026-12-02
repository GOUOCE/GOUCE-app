# Critérios de Sucesso — estresse de capacidade, modo avião e tempo de resposta

Execução e evidência dos 3 Critérios de Sucesso do projeto. **Execução de 02/12/2026**, API e PostgreSQL reais em stack isolada, na `develop` `bcfe8e4f3` (migrations até a `89_rodizio_ativo_unico`).

| # | Critério | Resultado | Evidência |
| --- | --- | --- | --- |
| 1 | **0% de alocações acima da capacidade máxima dos ônibus (assentos + em pé)**, verificado por teste de estresse (60 alunos para ônibus de 46 lugares) | ✅ **Passou** nos 2 cenários (46+0 e 40+6): 0 de 1 ônibus acima da capacidade, 7 tentativas de estourar recusadas, nenhuma gravação parcial | [Cenário A](evidencias/estresse-capacidade-cenario-A.json) · [Cenário B](evidencias/estresse-capacidade-cenario-B.json) |
| 2 | **Modo avião** nas HU-019 (aluno consulta a alocação) e HU-021 (representante registra a chamada) | ⚠️ **Web: 7 de 7 passaram. Celular (iPhone, Expo Go): 7 de 8 passaram e 1 falhou** (CS2-HU021-04: a faixa de sincronização pendente não some sozinha). A marcação em si sincroniza certo | [Web](modo-aviao/evidencias-web/resultado-modo-aviao-web.json) · [Celular](#execução-no-celular-02122026) · [Bug 003](issues/BUG-CS-UI-003-faixa-sincronizacao-pendente-nao-some-no-celular.md) |
| 3 | **Resposta < 3 s** (RNF-001) | ⚠️ **Parcial.** ✅ Carga normal (10 simultâneas): 0 de 70 requisições acima de 3 s, maior 0,79 s. ❌ Rajada de 60 simultâneas: a API deixa de responder (mais de 60 s) | [Bug 001](issues/BUG-CS-API-001-api-trava-com-60-requisicoes-simultaneas.md) |

Além dos critérios, o estresse encontrou **2 defeitos**, relatados em [`issues/`](issues/). Nenhum deles faz o sistema ultrapassar a capacidade do ônibus.

## 1. Teste de estresse de capacidade

**Cenário:** 60 alunos fictícios reservam a **mesma viagem** (mesma rota, dia e turno) e a frota tem **um único ônibus** de 46 lugares. A capacidade que o código aplica é `qtd_assentos + capacidade_em_pe` (`alocacao_service.py:463-467`).

| Cenário | Ônibus | Alocados | Excedentes (aguardando) | Acima da capacidade |
| --- | --- | --- | --- | --- |
| **A** | 46 assentos + 0 em pé | 46 (46 sentados) | 14 | **0%** |
| **B** | 40 assentos + 6 em pé | 46 (40 sentados + 6 em pé) | 14 | **0%** |

O que foi conferido, tudo **no banco em nova conexão** e pela API:

- **Prévia e confirmação:** nunca passam de 46; sentados ≤ assentos e em pé ≤ lugares em pé; alocados + excedentes = 60 (ninguém some); nenhum aluno alocado duas vezes.
- **5 confirmações simultâneas do mesmo dia:** a ocupação final continua em 46 (a capacidade não é violada), mas parte delas responde 500, ver [Bug 002](issues/BUG-CS-API-002-confirmar-distribuicao-simultanea-devolve-500.md).
- **Tentativas de estourar o ônibus pela distribuição manual** (todas devolveram **HTTP 422** com "capacidade ... excedida" e **não alteraram nenhuma linha gravada**):

| Tentativa | Cenário A | Cenário B |
| --- | --- | --- |
| 60 alunos sentados em 1 ônibus | 422 | 422 |
| 47 alunos (1 acima do total) | 422 | 422 |
| 47 sentados (assentos estourados) | 422 | 422 (41 sentados) |
| 7 em pé (em pé estourados) | n/a | 422 |

## 2. Modo avião

> **Executado pela WEB, não no celular.** Em 02/12/2026 rodei a versão enxuta no app web (Expo, Chromium headless via Playwright), simulando o modo avião com `context.setOffline(true)`, que corta toda a rede do navegador: o app recebe falha de rede **sem resposta**, o mesmo sinal que recebe no aparelho. App testado: `develop` + SDK 58 (PR #583) + front da HU-021 (PR #554), numa branch temporária local. Script: [`web/executar_modo_aviao_web.js`](modo-aviao/web/executar_modo_aviao_web.js).

**Resultado: 7 de 7 casos passaram**, conferidos na tela e no banco.

| Caso | O que foi verificado | Resultado | Print |
| --- | --- | --- | --- |
| **CS2-HU019-01** | Online: tela inicial com "Alocação confirmada" e ônibus STR1A23; detalhes sem aviso offline | ✅ | [print](modo-aviao/evidencias-web/CS2-HU019-01.png) |
| **CS2-HU019-02** | **Modo avião:** o app tentou a rede (3 requisições sem resposta), manteve a alocação **a partir do cache** e os detalhes mostram **"Visualização Offline (Dados salvos no dispositivo)"** | ✅ | [print](modo-aviao/evidencias-web/CS2-HU019-02.png) |
| **CS2-HU019-03** | Conexão volta: o aviso offline some e os dados vêm do servidor | ✅ | [print](modo-aviao/evidencias-web/CS2-HU019-03.png) |
| **CS2-HU021-01** | Online: 3 alunos pendentes; Aa marcado Presente e **gravado no banco** | ✅ | [print](modo-aviao/evidencias-web/CS2-HU021-01.png) |
| **CS2-HU021-02** | **Modo avião:** Ab Presente e Ac Falta; app não trava, aparece **"Sem conexão - sincronização pendente"**, contador local 2/1 e, no banco, Ab e Ac **continuam PENDENTE** | ✅ | [print](modo-aviao/evidencias-web/CS2-HU021-02.png) |
| **CS2-HU021-03** | Sair da lista e voltar: banner e marcações **continuam** | ✅ | [print](modo-aviao/evidencias-web/CS2-HU021-03.png) |
| **CS2-HU021-04** | Conexão volta: o banner some **sozinho** e o banco passa a ter Ab = PRESENTE e Ac = FALTA, com quem registrou e a hora | ✅ | [print](modo-aviao/evidencias-web/CS2-HU021-04.png) |

### Execução no celular (02/12/2026)

Executado por Cauan no iPhone (Expo Go SDK 58), com modo avião e Wi-Fi desligados; eu conferi o servidor e o banco a cada caso. Mesma branch temporária e mesma massa da execução web.

| Caso | Resultado | Observação |
| --- | --- | --- |
| CS2-HU019-01 | ✅ | Alocação, ônibus STR1A23 e detalhes sem aviso offline |
| CS2-HU019-02 | ✅ | Faixa azul "Visualização Offline" nos detalhes; viagem mantida na inicial; sem travar |
| CS2-HU019-03 | ✅ | Com a rede de volta o aviso offline some |
| CS2-HU019-04 | ✅ | Aluno sem reserva e sem rede: sem dado de outra conta e sem travar |
| CS2-HU021-01 | ✅ | Aa Presente online; banco `PRESENTE` com hora e quem registrou |
| CS2-HU021-02 | ✅ | Ab Presente e Ac Falta em modo avião; faixa laranja aparece; no banco continuam `PENDENTE`; foi possível preencher e **imprimir a lista atualizada** |
| CS2-HU021-03 | ✅ | Faixa e marcações continuam depois de trocar de aba |
| CS2-HU021-04 | ❌ **parcial** | **O envio funcionou** (2 `PATCH` 200; banco Ab `PRESENTE`, Ac `FALTA`), mas a **faixa não sumiu sozinha**, nem trocando de aba. Só sumiu depois de **recarregar o app** (Reload); aí as 3 linhas e o contador (Presentes 2, Faltas 1, Pendentes 0) ficaram certos. Na web esse mesmo caso passou |

Resultado: **HU-019 4 de 4; HU-021 3 de 4** (nenhuma marcação foi perdida).

**Não executado nesta versão enxuta:** `CS2-HU019-04` (sem cache e sem rede) e **fechar e reabrir o app de vez** em modo avião (exige build nativo). O teste **no celular** continua disponível no [roteiro](modo-aviao/ROTEIRO-MODO-AVIAO.md), caso queiram também a prova no aparelho.

**Observações:**
- O front da HU-021 está no **PR #554 (ainda aberto)**; o resultado vale para esse PR, não para a `develop` de hoje.
- O app em modo dev mostra o aviso **"The action 'ROUTE_NAMES_CHANGED' ... was not handled by any navigator"** ao trocar de perfil. O próprio texto diz que é só de desenvolvimento e não aparece em produção. Cobre a barra de abas (`#error-toast`), então o script o esconde antes de clicar. Não tem relação com o modo avião.
- Na web, o app **não** é o mesmo binário do celular: a lógica de cache e fila é a mesma, mas o `AsyncStorage` vira `localStorage` e o evento de reconexão vem do navegador.

**Evidência de apoio (automatizada, não substitui o aparelho).** Na branch de teste (`develop` + SDK 58 + PR #554), os testes unitários que simulam a rede caindo passaram, **21 de 21** nos 4 arquivos de offline (`agendamentoHu019`, `agendamentoHu015`, `listaEmbarqueService`, `listaEmbarque`), por exemplo:

- **HU-019:** uma consulta que falha não sobrescreve a alocação guardada (#530); a consulta offline usa os dados sincronizados antes; sem conexão **e** sem cache o erro real é propagado, sem inventar dados; recusa 401/403/404 **não** é tratada como offline.
- **HU-021:** a marcação sem conexão é guardada localmente e sincronizada quando a rede volta; a tela mostra o banner de sincronização pendente; a fila é enviada ao receber o evento de reconexão; rejeições 403/404/422 não entram na fila e falhas 500 ou de rede permanecem nela.

Isso prova a **lógica** com a rede simulada por mock. O que ainda precisa do celular é a tela de verdade: o texto do aviso, o banner, a sincronização com o Wi-Fi real e a ausência de travamento.

## 3. Tempo de resposta (RNF-001, até 3 s)

Medido por requisição, no cliente, na mesma execução do estresse. **Carga normal** = 10 requisições simultâneas; **rajada** = 60 simultâneas.

| Endpoint | Carga normal p50 / máx | Rajada de 60 |
| --- | --- | --- |
| `GET /alocacao-diaria/minha-viagem` (aluno) | 0,24–0,32 s / 0,33 s | 0,9–1,0 s p50, máx 1,3 s ✅ |
| `GET /transporte/agendamentos/meus` (aluno) | 0,24–0,32 s / 0,32 s | ❌ 48–54 de 60 acima de 3 s; p50 = 60 s (limite do teste) |
| `GET /usuarios/alunos` (admin) | 0,26–0,27 s / 0,27 s | ❌ 10 de 10 em ~60 s (limite do teste) |
| `GET /alocacao-diaria/rotas-do-dia` (admin) | 0,24–0,32 s / 0,33 s | ❌ 10 de 10 em ~60 s (limite do teste) |
| `GET /alocacao-diaria/lista-embarque` (admin) | 0,27–0,32 s / 0,35 s | ❌ 10 de 10 acima de 3 s (p50 32–60 s) |
| `GET /alocacao-diaria/distribuicao-automatica` (prévia) | 0,26–0,29 s / 0,31 s | 0,4 s ✅ (A) · ❌ 60 s (B) |
| `POST /auth/login` (aluno) | 0,72–0,78 s / 0,79 s | ❌ p50 3,8–4,4 s, máx 6,4 s |
| `POST /transporte/agendamentos` (reserva) | n/a | ❌ 51–52 de 60 sem resposta em 20 s (limite do teste); 8–9 responderam 2xx |
| `POST /alocacao-diaria/distribuicao` (confirmar) | 0,14–0,18 s | n/a |

- **Até ~50 requisições simultâneas** a API responde em ~1 s no total (medido: 40, 41 e 50 reservas em 1,0–1,5 s). **Com 60, o tempo vai a 60 s ou mais.**
- Os números de cada requisição estão nos JSONs de evidência (`tempos_ms`, com n, p50, p95, máx e quantas passaram de 3 s).
- Em uso normal (alunos e representante abrindo telas), a resposta fica bem abaixo de 3 s. O problema aparece só quando muita gente bate junto, que é exatamente o horário de pico de reservas.

## Como reproduzir

```bash
# 1. stack isolada na develop (API na 8160, Mailpit na 8161)
cd .qa-env && docker compose up -d

# 2. estresse (zerar o banco entre os cenários: docker compose down -v && up -d)
cd ../tests/manual/criterios-de-sucesso/estresse
python3 estresse_capacidade.py --rotulo A --assentos 46 --em-pe 0
python3 estresse_capacidade.py --rotulo B --assentos 40 --em-pe 6

# 3. massa do modo avião
cd ../modo-aviao && python3 preparar_massa.py

# 4. modo avião pela web (app web na porta 3000 apontando para a API 8160)
PLAYWRIGHT_CORE=<caminho>/node_modules/playwright-core node web/executar_modo_aviao_web.js
```

O script usa só a biblioteca padrão do Python, cria alunos fictícios (`estresseNN@estresse.gouce.app`) e **não grava senha nem token** no JSON.

## Limites desta medição

- **Local e de um único processo da API** (um contêiner, 1 worker do uvicorn, PostgreSQL na mesma máquina). Não substitui teste de carga em produção; serve para provar a regra de capacidade e achar pontos de ruptura.
- A "rajada" dispara as requisições no mesmo instante, o que é mais severo que o uso real; por isso o resultado de carga normal (10 simultâneas) é reportado à parte.
- 60 alunos na mesma rota e no mesmo dia, com 1 ônibus, é o caso extremo pedido. A distribuição entre **vários ônibus** tem os próprios casos nas suítes da HU-016.
- O tempo medido é o do cliente (inclui rede local), não só o do servidor.
