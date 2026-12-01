# Testes manuais de API — HU-020 — Rotatividade Inteligente / Rodízio Semanal

## Identificação da suíte

| Campo | Valor |
| --- | --- |
| Módulo | Alocação e Distribuição Logística (EP-005) |
| Funcionalidade | HU-020 — Rotatividade Inteligente / Rodízio Semanal |
| Camada | API |
| Tipo de teste | Funcional manual essencial, integração com a distribuição diária, regras de capacidade, integridade e autorização — baseado em risco |
| Endpoints | `GET /rodizio-frota`, `POST /rodizio-frota/preview` e `POST /rodizio-frota/confirmar`. Apoio: `GET /alocacao-diaria/distribuicao-automatica`, `POST /alocacao-diaria/distribuicao`, HU-013 (reservas) e cadastros de rotas, frota e motoristas. |
| Base do planejamento | `develop` `75269513` (módulo `backend/src/modulos/alocacao_diaria/`, `rodizio_routes.py`, `rodizio_service.py` e a influência em `alocacao_service.py` e `distribuicao.py`), migration `83_create_rodizio_frota`, head do planejamento `87_indice_relatorio_transporte` |
| Branch de planejamento | `test/planejamento-api-ui-hu-020`, com entrega para `develop` |
| Revisão do planejamento | 30/11/2026 — requisitos 7.6.5 (HU-020), BDD `HU-020.feature` e leitura do código da `develop` |
| Ambiente | HTTP real `http://127.0.0.1:8220`; commit `250ad65f8940fd9d86b36f016cc929524c48fa60`; stack `atu-qa-hu020-fix`; PostgreSQL 15, banco `hu020fix_qa`; Alembic `89_rodizio_ativo_unico`; America/Fortaleza |
| Total de casos | 11 |
| Última execução | 30/11/2026 — reteste na branch `fix/api-hu-020`, criada da develop `dbcfbfc77` |
| Testador | LLM — execução de API; Cauan Ricardo — revisão |

## Resultado geral

| Situação | Total | ✅ Passaram | ❌ Falharam | ⚠️ Parciais | 🚫 Bloqueados | ⏳ Pendentes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Retestada após correções das cinco issues | 11 | 8 | 0 | 3 | 0 | 0 |

## Pré-condições

| ID | Descrição |
| --- | --- |
| PC-01 | API e PostgreSQL reais em stack isolada, com as migrations da branch até `89_rodizio_ativo_unico` no reteste (head 87 no planejamento). Registrar URL, SHA, data/fuso e acesso de leitura às tabelas `rodizio_frota`, `rodizio_frota_item`, `alocacao_diaria`, `alocacao_aluno`, `agendamento` e `log_auditoria`. Sem `create_all` nem mock no lugar da integração HTTP. [Guia](README.md). |
| PC-02 | Tokens reais: administrador (seed `admin@gouce.app`); alunos A a F aprovados e com vínculo válido; representante R1 da UFC; aluno ainda sem permissão administrativa. Credenciais fora do Git. |
| PC-03 | Cadastros pela API administrativa: IES UFC e IFCE; **P1 Rota Centro - UFC** e **P2 Rota Campo - IFCE** (e **P3 Rota Multi - UECE/Católica**, que será inativada nos casos de rota inválida); ônibus **V1 `ABC1D23`** (3 assentos e 2 em pé), **V2 `DEF4G56`** (2 e 1), **V3 `HIJ7K89`** (4 e 0) e **V4 `KLM0N12`** inativo; motoristas **M1, M2, M3** ativos e **M4** inativo. Nos textos do BDD (`ABC1D23`, `XYZ9K87`, “Rota Campo Velho - UFC”) trocar pelos nomes e placas desta massa. |
| PC-04 | S1 = primeira segunda-feira depois da data da execução; S2 = S1 + 7 dias; S3 = S1 + 14. Anotar a data, a hora e o fuso. As reservas só existem dentro da janela de agendamento da HU-013 (30 dias): usar dias úteis válidos e registrar ids, datas, donos e trechos. As datas fixas do BDD são exemplos. |
| PC-05 | Antes de cada caso, deixar **sem rodízio ativo** (`rodizio_frota` sem linha com `ativo = true`), a menos que o caso peça um rodízio vigente, e devolver a frota ao estado base ao fim. A confirmação do rodízio **desativa** a configuração anterior; conferir sempre `rodizio_frota` e `rodizio_frota_item` em nova conexão. |
| PC-06 | As reservas ativas da massa são criadas pela API da HU-013 (`POST /transporte/agendamentos`); no reteste, a prévia usa o **pico diário de reservas ativas da semana por rota/turno**, conforme correção da #567 (o comportamento anterior considerava só a segunda). Marcar a data de cada reserva. |

## Contrato de referência

- Contexto: `GET /rodizio-frota` (administrador) devolve `ativa`, `configuracao` (`id`, `data_inicio`, `semanas`, `itens` com `rota_id`, `onibus_id` e `turno`), `rotas` ativas (`id`, `nome`, `horario_saida`, `horario_retorno`) e `onibus` ativos (`placa`, `apelido`, `assentos`, `capacidade_em_pe`).
- Prévia: `POST /rodizio-frota/preview` com `data_inicio`, `semanas` (1 a 52, padrão 4) e `itens` (`rota_id`, `onibus_id`, `turno` `ida` ou `volta`, padrão `ida`) devolve `ativa` (sempre falso), `data_inicio` (segunda-feira da semana), `semanas`, `escalas` (por semana: `semana`, `data_inicio`, `data_fim`, `itens` com `rota_id`, `rota_nome`, `onibus_id`, `turno`, `demanda_prevista`, `capacidade_assentos`, `capacidade_em_pe`, `alerta_capacidade`) e `alertas`. Não grava nada.
- Confirmação: `POST /rodizio-frota/confirmar` valida de novo, desativa o rodízio anterior e grava o novo; responde 200 com `mensagem` “Rodízio configurado e aplicado com sucesso” e a `configuracao`.
- Recusas: `RODIZIO_INVALIDO` com 422 (itens vazios, rota inexistente ou inativa, rota repetida no turno) e 409 (ônibus inexistente ou inativo; mesmo ônibus em duas rotas no mesmo turno). Erros de formato (data, semanas, turno) vêm da validação do FastAPI com 422.
- Banco: `rodizio_frota` (`data_inicio`, `semanas` de 1 a 52, `ativo`, `usuario_id`) e `rodizio_frota_item` (única por rodízio, rota e turno e por rodízio, ônibus e turno).
- Efeito na distribuição diária (HU-016): `GET /alocacao-diaria/distribuicao-automatica` sugere o ônibus do rodízio da semana e devolve `alertas` do tipo `ONIBUS_DIFERENTE_DO_RODIZIO`; a confirmação **manual** (`modo: manual`) recusa com 409 o ônibus fora do rodízio da semana.

## Resumo da execução

Todas as chamadas usam o token do administrador, salvo indicação. Executar na ordem: os CT-007 e CT-008 criam e substituem o rodízio usado pelos CT-009 e CT-010. Os códigos HTTP refletem o contrato analisado; as regras vêm dos requisitos e do BDD, e os pontos em que os requisitos são omissos estão marcados como esperado inferido para confirmação com o PO.

### Seção A — Contexto e prévia

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-API-001 | Contexto do rodízio: rotas e ônibus ativos e configuração vigente | Sem rodízio ativo: GET `/rodizio-frota` com V1, V2, V3 ativos, V4 inativo e P3 inativa; depois inativar V3 e consultar de novo. | 200 com `ativa` falso, rotas e ônibus ativos; inativos e rota inativa fora da lista. | ✅ PASSOU | BDD: rotas ativas; AC-01 pede também o ônibus vinculado a cada rota. |
| CT-HU020-API-002 | Prévia: troca de ônibus entre as rotas e rotação semanal, sem gravar | S1, 4 semanas; ida e volta: P1→V2 e P2→V1 (a troca do BDD); contagem de `rodizio_frota` antes e depois; variação com P3→V3 (3 rotas e 3 ônibus). | 200; semana 1 igual à configuração enviada; nas seguintes os ônibus alternam; sem ônibus repetido no turno; nada gravado. | ⚠️ PARCIAL | Risco de leitura: a prévia calcula o ônibus pelo índice da rota e ignora o ônibus escolhido, e a semana 1 sai trocada. |
| CT-HU020-API-003 | Prévia: período, semanas e datas | `data_inicio` numa quarta, no passado, `2026-02-30`, `23-11-2026` e ausente; `semanas` 1, 52, 0, 53, `-1`, `abc` e omitido. | Segunda-feira da semana normalizada; 1 e 52 aceitos e 0 e 53 recusados com 422, sem erro 500. | ⚠️ PARCIAL | Risco de leitura: aceita data no passado sem aviso; 52 semanas chamam a demanda uma vez por semana. |
| CT-HU020-API-004 | Prévia: alerta de capacidade pela demanda prevista | V2 (2 assentos + 1 em pé = 3) em P1 na ida com 3 e com 4 reservas na segunda S1; V1 (3+2 = 5) com 5 e 6; reserva só na terça; reservas na segunda S2 com rodízio de 2 semanas; reserva sem rota ativa. | Sem alerta no limite e com alerta acima, com a mensagem do requisito; a demanda por turno bate com o banco. | ✅ PASSOU | Risco de leitura: a demanda usa só a segunda-feira de cada semana; reservas de outros dias não contam. |

### Seção B — Validações e conflitos

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-API-005 | Ônibus e rotas inexistentes ou inativos, itens vazios e placa normalizada | Prévia e confirmação com V4 (inativo), V3 inativado depois de listado, `ZZZ9Z99`, P3 inativa, rota `999`, `itens: []` e a placa `abc-1d23`. | 409 para ônibus e 422 para rota e itens vazios, com as mensagens do código; nada gravado; a placa em minúsculas e com hífen é normalizada. | ✅ PASSOU | Risco de leitura: a mensagem do ônibus não informa a placa e usa 409 enquanto a rota usa 422. |
| CT-HU020-API-006 | Conflitos: mesmo ônibus em duas rotas e rota repetida no turno | V1 em P1 e P2 no mesmo turno; P1 duas vezes no mesmo turno; V1 em P1 na ida e na volta; V1 em P1 na ida e em P2 na volta; item sem `turno`. | 409 e 422 com as mensagens do código nos conflitos; ida e volta com o mesmo ônibus aceitos; nada gravado nas recusas. | ✅ PASSOU | BDD: mesmo ônibus em duas rotas; RN-003 é por turno do dia (decisão do PO na #465). |

### Seção C — Confirmação e persistência

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-API-007 | Confirmar o rodízio, persistir e substituir o anterior | Confirmar a troca do CT-002 em S1 com 4 semanas; depois confirmar outro rodízio (S2, 2 semanas) e consultar o contexto; `data_inicio` numa quarta. | 200 com a mensagem do requisito; uma só configuração ativa; a anterior fica inativa; `data_inicio` gravado na segunda-feira. | ✅ PASSOU | BDD: confirmar; AC-06; `usuario_id` do administrador. |
| CT-HU020-API-008 | Atomicidade e confirmações simultâneas | Com um rodízio vigente (CT-007), enviar na confirmação os payloads recusados do CT-005 e do CT-006; duas confirmações simultâneas com configurações diferentes; a mesma confirmação enviada duas vezes seguidas. | Recusas deixam a configuração vigente idêntica; no máximo uma configuração fica ativa depois das simultâneas. | ✅ PASSOU | Risco de leitura: a unicidade do rodízio ativo é feita em código, sem restrição no banco. |

### Seção D — Efeito na distribuição diária

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-API-009 | O rodízio orienta a distribuição automática dentro e fora da vigência | Rodízio de 2 semanas confirmado em S1 (P1→V2 e P2→V1, ida); reservas em P1 e P2 na quarta de S1, na quarta de S2 e na quarta de S3; semana anterior a S1; V2 inativado depois de confirmado; reservas que exigem outro ônibus. | Semana 1 sugere os ônibus da configuração e a semana 2 os rotacionados, sem alerta; antes e depois da vigência não há influência nem alerta. | ✅ PASSOU | Risco de leitura: alerta e validação comparam com o ônibus configurado, sem a rotação das semanas. |
| CT-HU020-API-010 | Rodízio e confirmação manual da distribuição (alerta ou bloqueio) | Rodízio de 2 semanas confirmado (CT-009); na quarta de S2, confirmar `modo: manual` com o ônibus que a prévia sugeriu, com o ônibus base da configuração e com um ônibus fora do rodízio (V3); na quarta de S1 com o ônibus configurado. | Aceitar o ônibus sugerido pelo próprio sistema e, para o ônibus fora do rodízio, aceitar com o alerta visual do AC-15; a troca vale só naquele dia. | ⚠️ PARCIAL | Risco de leitura: a confirmação manual recusa com 409 o ônibus fora do conjunto configurado, mesmo o rotacionado. |

### Seção E — Acesso

| ID | Cenário | Dados de entrada | Resultado esperado | Status | Observações |
| --- | --- | --- | --- | --- | --- |
| CT-HU020-API-011 | Autenticação e perfis sem acesso ao rodízio | GET contexto, POST prévia e POST confirmação sem token, com token inválido, aluno, representante e administrador (controle). | 401 sem credencial válida; 403 para aluno e representante; administrador com acesso; nada gravado. | ✅ PASSOU | BDD: API nega a configuração do rodízio; RN-006. |

## Detalhamento dos casos

### Seção A — Contexto e prévia

#### CT-HU020-API-001 — Contexto do rodízio: rotas e ônibus ativos e configuração vigente

**Técnica/tipo:** Partição por estado (com e sem rodízio; ativo e inativo); integração com os cadastros.

**Dados de entrada:** Banco sem rodízio ativo; P1, P2 ativas e P3 inativa; V1, V2, V3 ativos e V4 inativo; consulta antes e depois de inativar V3 (`PATCH /onibus/HIJ7K89/inativar`) e de reativar.

**Passos**

1. Conferir no banco que não há `rodizio_frota` ativo e anotar as rotas e os ônibus ativos.
2. Consultar `GET /rodizio-frota` com o administrador e guardar HTTP e corpo.
3. Inativar V3, consultar de novo e reativar V3 ao fim.
4. Confirmar um rodízio com o CT-007 e consultar de novo para ver a configuração vigente.

**Resultado esperado**

- HTTP 200 com `ativa` falso, `configuracao` nulo, `rotas` (P1 e P2, com `id`, `nome`, `horario_saida` e `horario_retorno`) e `onibus` (V1, V2 e V3 com `placa`, `apelido`, `assentos` e `capacidade_em_pe`), ordenados por nome e por placa.
- P3 (inativa) e V4 (inativo) não aparecem; após inativar V3, ele some da lista e volta ao reativar (AC-05 e FA-002).
- Com rodízio confirmado, `ativa` verdadeiro e `configuracao` com `id`, `data_inicio`, `semanas` e `itens` iguais aos gravados.
- AC-01 pede ver as rotas com o ônibus atualmente vinculado; a API devolve só a configuração do rodízio, sem o vínculo atual da rota. Registrar como divergência se a tela precisar desse dado.

**Resultado obtido**

- Reteste HTTP 200: contexto sem configuração, filtro/ordenação de ativos, inativação e reativação de V3 corretos; contexto com configuração persistida conferido no CT-007. GET sem alteração nas seis tabelas. Sem homologação de UI.
- Status: ✅ Passou.

---

#### CT-HU020-API-002 — Prévia: troca de ônibus entre as rotas e rotação semanal, sem gravar

**Técnica/tipo:** Tabela de decisão (ônibus × rota × semana); verificação de efeito colateral.

**Dados de entrada:** `POST /rodizio-frota/preview` com `data_inicio` S1, `semanas` 4 e itens ida e volta: P1→V2 e P2→V1. Variação: S1, 3 semanas e 6 itens (P1→V1, P2→V2 e P3→V3, ida e volta). Reservas não são necessárias para este caso.

**Passos**

1. Contar as linhas de `rodizio_frota` e `rodizio_frota_item`.
2. Enviar a prévia da troca (P1→V2 e P2→V1) e guardar HTTP e corpo.
3. Para cada semana e turno, anotar o ônibus de P1 e de P2 e comparar a semana 1 com o que foi enviado.
4. Repetir com as 3 rotas e 3 ônibus e conferir que o ciclo avança uma posição por semana.
5. Contar de novo as tabelas do rodízio.

**Resultado esperado**

- HTTP 200 com `ativa` falso, `data_inicio` na segunda-feira S1, `semanas` 4 e quatro `escalas` consecutivas com `data_inicio` e `data_fim` de segunda a domingo.
- A semana 1 mostra exatamente o que o administrador configurou: P1 em V2 e P2 em V1, na ida e na volta (BDD: o ônibus “assume a rota na próxima semana”). Esperado inferido do BDD; confirmar com o PO se a semana 1 deve ser a configuração ou o primeiro passo do rodízio.
- A cada semana seguinte cada rota passa para o próximo ônibus do conjunto, em ciclo, e nenhum ônibus aparece em duas rotas no mesmo turno e semana (RN-003).
- Cada item traz `rota_nome`, `demanda_prevista`, `capacidade_assentos` e `capacidade_em_pe` do ônibus mostrado.
- O rodízio deve equilibrar a quilometragem percorrida pelos ônibus (decisão do PO, RF-023). A prévia não traz quilometragem nem usa esse dado: registrar como divergência (a forma de medir a quilometragem ainda precisa ser definida).
- Nenhuma linha é gravada em `rodizio_frota` nem em `rodizio_frota_item`.

**Resultado obtido**

- Reteste da #566 aprovado: semana inicial preservou P1→V2/P2→V1 nos dois turnos; ciclo seguinte alternou sem duplicação. Com três ônibus, inclusive permutação arbitrária, a seleção enviada foi mantida como base e apareceu no ciclo. Prévia sem persistência. Caso agora parcial exclusivamente porque balanceamento por quilometragem continua sem dados/contrato e não faz parte das cinco issues corrigidas; não foi aprovado por leitura.
- Issues com correção retestada nesta branch: [#566](https://github.com/GOUOCE/GOUCE-app/issues/566).
- Status: ⚠️ Parcial.

---

#### CT-HU020-API-003 — Prévia: período, semanas e datas

**Técnica/tipo:** Valor-limite (semanas 1, 52, 0 e 53) e partição de datas (válida, não segunda-feira, inexistente, formato inválido, passada).

**Dados de entrada:** Itens P1→V1 e P2→V2 (ida). `data_inicio` = a quarta da semana S1, uma segunda-feira já passada, `2026-02-30`, `23-11-2026` e sem o campo. `semanas` = 1, 52, 0, 53, `-1`, `abc` e sem o campo.

**Passos**

1. Enviar a prévia com a quarta-feira de S1 e comparar `data_inicio` e a primeira semana com a segunda-feira S1.
2. Enviar `semanas` 1 e 52 e medir o tempo de resposta; enviar 0, 53, `-1`, `abc` e omitir o campo.
3. Enviar `data_inicio` com `2026-02-30`, `23-11-2026` e sem o campo.
4. Enviar uma `data_inicio` em semana já passada e registrar o resultado.

**Resultado esperado**

- Qualquer dia da semana é normalizado para a segunda-feira (`data_inicio` da resposta e da primeira escala).
- `semanas` 1 devolve uma escala e 52 devolve 52, com resposta em até 3 s (RNF-001); omitido usa 4.
- `semanas` 0, 53, `-1` e `abc` e as datas inexistente, em formato errado e ausente: 422 de validação, sem erro 500 e sem gravar.
- Data de início no passado: o BDD fala em escala das próximas semanas; o esperado inferido é recusar ou ao menos sinalizar a semana já encerrada. Se a API aceitar sem aviso, registrar a mensagem e confirmar a regra com o PO antes de abrir defeito.

**Resultado obtido**

- Semanas 1/52 aceitas com normalização para segunda; padrão 4. Semanas 0/53/-1/abc, datas inexistente/mal formatada/ausente recusadas 422 sem gravação. Tempos locais: 19,01 ms para 1 semana e 22,14 ms para 52. Data passada continua 200 sem aviso: esperado inferido aguardando PO, preservado como parcial.
- Status: ⚠️ Parcial.

---

#### CT-HU020-API-004 — Prévia: alerta de capacidade pela demanda prevista

**Técnica/tipo:** Valor-limite de capacidade (igual, +1) e partição por semana e dia da demanda.

**Dados de entrada:** P1 com reservas ativas de ida de A a F na segunda S1 (3, 4, 5 e 6 alunos, uma rodada por quantidade) e reservas de volta; V2 e V1 conforme a coluna. Variações: as mesmas reservas na terça S1, reservas na segunda S2 (semana 2 do rodízio) e uma reserva ativa da segunda S1 cuja IES ficou sem rota ativa (P1 inativada).

**Passos**

1. Preparar as reservas da rodada pela API da HU-013 e anotar a data e o turno de cada uma.
2. Enviar a prévia com P1→V2 (ida) e conferir `demanda_prevista`, a capacidade e `alerta_capacidade` de P1; repetir com V1.
3. Mudar as reservas para a terça S1 e repetir; criar as reservas da segunda S2 e conferir a escala da semana 2.
4. Conferir a lista `alertas` (semana, `rota_id`, `onibus_id` e `mensagem`).
5. Inativar P1 com uma reserva ativa na segunda S1, consultar a prévia e reativar P1.

**Resultado esperado**

- Demanda igual a assentos + em pé (3 em V2, 5 em V1): sem alerta (`alerta_capacidade` nulo). Demanda acima (4 em V2, 6 em V1): `alerta_capacidade` e uma entrada em `alertas` com a mensagem “Atenção: O veículo selecionado pode não atender à demanda prevista para esta rota”.
- `demanda_prevista` conta ida e volta separadas por rota e turno e é igual à contagem de reservas ativas no banco.
- O alerta não impede a confirmação: o administrador pode ajustar ou manter ciente do risco (FA-001).
- Reserva ativa sem rota ativa na segunda-feira: a prévia responde com recusa 422 e mensagem clara, nunca com erro 500.
- A demanda prevista de uma semana deve refletir a semana (AC-04, “historicamente”). Se reservas na terça S1 não geram alerta, ou as semanas futuras sempre mostram demanda 0, registrar a divergência.

**Resultado obtido**

- Reteste das #567/#568 aprovado. Limites de capacidade e mensagem exata preservados; seis reservas transferidas para terça geraram demanda semanal seis e alerta. A previsão usa o pico diário por rota/turno, sem somar dias: regressão PostgreSQL com 3 na segunda/4 na terça resultou em 4, com volta 3 e semana seguinte 2. Reserva sem rota ativa retornou 422/RODIZIO_INVALIDO com mensagem identificando o agendamento/turno, sem 500 ou gravação. Rota e frota restauradas; reservas de capacidade canceladas.
- Issues com correção retestada nesta branch: [#567](https://github.com/GOUOCE/GOUCE-app/issues/567), [#568](https://github.com/GOUOCE/GOUCE-app/issues/568).
- Status: ✅ Passou.

---

### Seção B — Validações e conflitos

#### CT-HU020-API-005 — Ônibus e rotas inexistentes ou inativos, itens vazios e placa normalizada

**Técnica/tipo:** Partição de entradas inválidas (inativo, inexistente, vazio) e normalização de texto.

**Dados de entrada:** Itens ida: P1→V4; P1→`ZZZ9Z99`; P3→V1; rota `999`→V1; lista vazia; P1→`abc-1d23`. Variação: listar V3, inativar V3 e enviar P1→V3 na sequência.

**Passos**

1. Enviar cada payload na prévia e depois na confirmação, guardando HTTP e corpo.
2. Inativar V3 depois de aparecer em `GET /rodizio-frota`, enviar P1→V3 e reativar V3.
3. Enviar P1→`abc-1d23` e conferir a placa devolvida.
4. Comparar `rodizio_frota` antes e depois de cada recusa.

**Resultado esperado**

- Ônibus inativo, inexistente ou inativado depois de listado: 409 com “Ônibus inexistente ou inativo.” e código `RODIZIO_INVALIDO` (AC-05 e FA-002).
- Rota inexistente ou inativa: 422 com “Rota inexistente ou inativa.”; lista vazia: 422 com “É necessário selecionar pelo menos um ônibus para o rodízio.”
- A placa `abc-1d23` é normalizada para `ABC1D23` e aceita na prévia; na confirmação grava a placa normalizada.
- Nenhuma recusa grava `rodizio_frota` nem `rodizio_frota_item`; a configuração ativa anterior continua igual.

**Resultado obtido**

- Ônibus inativo/inexistente: 409; rota inativa/inexistente e itens vazios: 422, mensagens exatas. Revalidação de V3 após inativação e normalização abc-1d23→ABC1D23 corretas na prévia/confirmação. Recusas sem alteração nas seis tabelas.
- Status: ✅ Passou.

---

#### CT-HU020-API-006 — Conflitos: mesmo ônibus em duas rotas e rota repetida no turno

**Técnica/tipo:** Tabela de decisão ônibus × rota × turno (RN-003).

**Dados de entrada:** Itens: [P1→V1, P2→V1] na ida; [P1→V1, P1→V2] na ida; [P1→V1 ida, P1→V1 volta]; [P1→V1 ida, P2→V1 volta]; [P1→V1 sem `turno`, P2→V1 na ida].

**Passos**

1. Enviar cada combinação na prévia e na confirmação e guardar HTTP e corpo.
2. Para as aceitas, conferir a escala e, na confirmação, as linhas gravadas.
3. Comparar `rodizio_frota` antes e depois das recusas.

**Resultado esperado**

- Mesmo ônibus em duas rotas no mesmo turno: 409 com “O mesmo ônibus não pode ser alocado a mais de uma rota no mesmo dia e horário.” (AC-08 e RN-003), sem gravar.
- A mesma rota duas vezes no mesmo turno: 422 com “Uma rota não pode ter mais de uma configuração no mesmo turno.”
- O mesmo ônibus na ida e na volta da mesma rota ou de rotas diferentes é aceito, pois o conflito é por turno.
- Item sem `turno` conta como `ida` (padrão do contrato) e entra no conflito com o item de P2 na ida.

**Resultado obtido**

- Mesmo ônibus em duas rotas no mesmo turno: 409; mesma rota repetida no turno: 422, com mensagens exatas. Mesmo ônibus na ida e volta da mesma rota ou de rotas distintas aceito. Turno omitido assumiu ida e detectou conflito. Recusas sem gravação.
- Status: ✅ Passou.

---

### Seção C — Confirmação e persistência

#### CT-HU020-API-007 — Confirmar o rodízio, persistir e substituir o anterior

**Técnica/tipo:** Transição de estado (sem rodízio → vigente → substituído) e integridade; persistência verificada no banco.

**Dados de entrada:** 1) POST confirmar com `data_inicio` S1, 4 semanas e a troca P1→V2 e P2→V1 (ida e volta); 2) POST confirmar com `data_inicio` na quarta de S2, 2 semanas e P1→V1 e P2→V2 (ida); depois `GET /rodizio-frota`.

**Passos**

1. Confirmar o primeiro rodízio e guardar HTTP e corpo.
2. Em nova conexão, consultar `rodizio_frota` (`data_inicio`, `semanas`, `ativo`, `usuario_id`) e `rodizio_frota_item`.
3. Consultar `GET /rodizio-frota`.
4. Confirmar o segundo rodízio e conferir quais linhas ficaram ativas.
5. Confirmar que a prévia anterior, feita sem confirmar, não deixou linha.

**Resultado esperado**

- HTTP 200 com `mensagem` “Rodízio configurado e aplicado com sucesso” e `configuracao` (`id`, `data_inicio`, `semanas`, `itens`).
- `rodizio_frota` tem uma linha ativa com `semanas` 4, a segunda-feira S1 e `usuario_id` do administrador; `rodizio_frota_item` tem um item por rota, ônibus e turno enviados.
- Depois da segunda confirmação há uma só linha ativa (a nova, com `data_inicio` na segunda-feira da semana S2) e a anterior com `ativo` falso; `GET /rodizio-frota` devolve a nova configuração.
- O esperado inferido do BDD é que o rodízio substitua o anterior; a API não avisa o administrador de que a configuração anterior foi desativada.

**Resultado obtido**

- Confirmação e substituição retornaram 200 com mensagem exata; cabeçalho, administrador, itens e segunda normalizada conferidos em nova conexão. Anterior inativo e um único ativo. Resposta da própria confirmação preservada; regressão PostgreSQL verificou rollback real de uma falha de FK, mantendo configuração/itens anteriores.
- Status: ✅ Passou.

---

#### CT-HU020-API-008 — Atomicidade e confirmações simultâneas

**Técnica/tipo:** Rollback em recusa e concorrência; integridade (RNF-012).

**Dados de entrada:** Rodízio vigente do CT-007; payloads inválidos de cada variação; duas confirmações em paralelo (duas conexões, mesmo instante); a mesma confirmação repetida.

**Passos**

1. Guardar o estado de `rodizio_frota` e `rodizio_frota_item` do rodízio vigente.
2. Enviar um por vez os payloads recusados e comparar o banco com o estado guardado.
3. Disparar duas confirmações simultâneas com itens diferentes e contar as linhas com `ativo` verdadeiro.
4. Repetir a mesma confirmação duas vezes e contar as linhas.

**Resultado esperado**

- Toda recusa deixa o rodízio vigente com as mesmas linhas, o mesmo `ativo` e os mesmos itens (rollback total).
- Depois de duas confirmações simultâneas há exatamente **uma** configuração ativa e `GET /rodizio-frota` devolve uma delas por inteiro (itens da mesma configuração), sem mistura.
- Repetir a mesma confirmação não deixa mais de uma ativa; o histórico cresce com as anteriores inativas.
- Se houver duas linhas ativas depois das simultâneas, registrar o instante, os ids e as respostas de cada chamada.

**Resultado obtido**

- Reteste #569 aprovado: dez rodadas HTTP realmente sobrepostas, vinte respostas 200 e exatamente um rodízio ativo em todas. A primeira rodada começou sem configuração ativa e as demais com configuração vigente. Recusas preservaram configuração/itens/timestamps; reenvio sequencial manteve histórico e um ativo. Mais quatro rodadas no teste PostgreSQL conferiram resposta correspondente ao próprio payload. Índice único recusou inserção direta de outro ativo. Migration 88→89 com dois ativos preservou o maior id e todos os três cabeçalhos/itens; downgrade/upgrade também passaram.
- Issues com correção retestada nesta branch: [#569](https://github.com/GOUOCE/GOUCE-app/issues/569).
- Status: ✅ Passou.

---

### Seção D — Efeito na distribuição diária

#### CT-HU020-API-009 — O rodízio orienta a distribuição automática dentro e fora da vigência

**Técnica/tipo:** Partição por semana (antes, dentro, depois da vigência) e tabela de decisão ônibus sugerido × alerta; integração com a HU-016.

**Dados de entrada:** Reservas de ida de A, B (P1) e Hugo (P2) nos três dias; `GET /alocacao-diaria/distribuicao-automatica?data=` para cada data e para uma quarta anterior a S1; V2 inativado e prévia nova; P1 com 6 alunos e rodízio de V2 (3 lugares).

**Passos**

1. Confirmar o rodízio de 2 semanas e criar as reservas.
2. Consultar a prévia da distribuição na quarta de S1, de S2, de S3 e na semana anterior a S1; anotar o ônibus de cada rota e os `alertas`.
3. Inativar V2, consultar a prévia da semana 1 e reativar V2.
4. Aumentar a demanda de P1 para 6 alunos e consultar a prévia de S1.

**Resultado esperado**

- Quarta de S1: P1 em V2 e P2 em V1, iguais à configuração (AC-07), sem alerta; quarta de S2: o ônibus de cada rota avança para o próximo do conjunto, sem alerta, pois é o que o próprio rodízio previa.
- Quarta de S3 (depois das 2 semanas) e semana anterior a S1: o rodízio não influencia a distribuição e não há alerta de rodízio.
- Com V2 inativo, a sugestão usa apenas ônibus ativos e informa o ônibus diferente do rodízio; nenhum ônibus inativo é sugerido.
- P1 com 6 alunos e V2 (3 lugares): a distribuição recorre a outro ônibus e traz o alerta `ONIBUS_DIFERENTE_DO_RODIZIO` com a mensagem do código.
- A semana de vigência passa a valer só para as `semanas` informadas; depois dela, `GET /rodizio-frota` continua com `ativa` verdadeiro. Registrar a leitura e confirmar com o PO se a configuração deve constar como encerrada.

**Resultado obtido**

- Retestes #566/#570 aprovados: distribuição diária respeitou a seleção na semana inicial e a rotação seguinte, sem falsos alertas. Antes/depois da vigência, resultado igual ao baseline. Ônibus posteriormente inativado não foi sugerido; demanda que exigiu outro veículo gerou aviso. Leituras não persistiram alterações; frota e massa adicional restauradas.
- Issues com correção retestada nesta branch: [#566](https://github.com/GOUOCE/GOUCE-app/issues/566), [#570](https://github.com/GOUOCE/GOUCE-app/issues/570).
- Status: ✅ Passou.

---

#### CT-HU020-API-010 — Rodízio e confirmação manual da distribuição (alerta ou bloqueio)

**Técnica/tipo:** Tabela de decisão ônibus escolhido × semana do rodízio; integração com a HU-016 e HU-017.

**Dados de entrada:** POST `/alocacao-diaria/distribuicao` com `modo: manual`, a data e as alocações montadas a partir da prévia (ônibus e motorista), uma variação por ônibus; depois `GET /alocacao-diaria/distribuicao-automatica` da data e do dia seguinte.

**Passos**

1. Montar o payload manual completo do dia a partir da prévia da quarta de S2 e confirmar.
2. Trocar o ônibus de P1 pelo ônibus base da configuração e confirmar; depois por V3 e confirmar.
3. Repetir na quarta de S1 com o ônibus configurado.
4. Consultar a prévia da data confirmada e a do dia seguinte e conferir `alertas` e o ônibus sugerido.

**Resultado esperado**

- Na quarta de S1 com o ônibus da configuração: 201.
- Na quarta de S2 com o ônibus que o rodízio e a prévia indicam: 201 (o sistema aceita o que ele mesmo sugeriu).
- Com um ônibus fora do rodízio (V3): 201 e o `GET` da data traz o alerta `ONIBUS_DIFERENTE_DO_RODIZIO`; o dia seguinte volta a sugerir o ônibus do rodízio (AC-15: a mudança vale só para o dia). Esperado do AC-15 (HU-016, que volta a valer com a HU-020) e do BDD da HU-016; confirmar com o PO se o certo é alertar ou bloquear.
- Se a API recusar com 409 “… o ônibus X não está cadastrado no rodízio desta semana para o turno T.”, registrar a mensagem, a semana e o ônibus de cada tentativa antes de abrir defeito.

**Resultado obtido**

- Reteste #570 aprovado: os itens sugeridos pela própria prévia da semana 2 foram aceitos no modo manual com 201 e refletidos como distribuição persistida. Ônibus base que não pertence àquela semana e V3 externo foram recusados com 409; confirmação na semana 1 aceita e dia seguinte continuou a própria rotação, sem persistência indevida. O caso permanece parcial somente pela política de permitir ônibus arbitrário fora do rodízio (AC-15 versus bloqueio), que aguarda PO e não é o defeito da #570.
- Issues com correção retestada nesta branch: [#570](https://github.com/GOUOCE/GOUCE-app/issues/570).
- Status: ⚠️ Parcial.

---

### Seção E — Acesso

#### CT-HU020-API-011 — Autenticação e perfis sem acesso ao rodízio

**Técnica/tipo:** Partição por perfil; autorização (RN-006).

**Dados de entrada:** Payload válido do CT-002 enviado com cada credencial nos três endpoints.

**Passos**

1. Enviar o GET e os dois POSTs com cada credencial.
2. Para os perfis negados, comparar `rodizio_frota` e `rodizio_frota_item` antes e depois.

**Resultado esperado**

- Sem token ou com token inválido: 401.
- Aluno e representante: 403, sem dados de rodízio na resposta.
- Administrador: 200 no contexto, na prévia e na confirmação.
- Nenhuma tabela do rodízio muda nas chamadas negadas.

**Resultado obtido**

- Contexto/prévia/confirmação: 401 sem token e com token inválido; aluno e representante exclusivo receberam 403 sem dados do contexto e sem gravação. Administrador teve controles 200. OpenAPI atualizado, head 89 e índice único parcial conferidos; ambiente terminou sem rodízio ativo.
- Status: ✅ Passou.

---

## Rastreabilidade

| Critério/regra | Casos API | Complemento |
| --- | --- | --- |
| AC-01 — rotas ativas com o ônibus vinculado | 001 | UI-002 |
| AC-02 / AC-03 — padrão de alternância e prévia antes de confirmar | 002, 003 | UI-003, UI-004, UI-005 |
| AC-04 / FA-001 — alerta de capacidade | 004 | UI-006 |
| AC-05 / FA-002 — ônibus inativo bloqueado | 001, 005 | UI-008 |
| AC-06 — confirmação, mensagem e persistência | 007, 008 | UI-007 |
| AC-07 — o rodízio orienta a alocação diária (HU-016) | 009, 010 | UI-009 |
| AC-08 / RN-003 — mesmo ônibus em duas rotas | 006 | UI-008 |
| AC-15 da HU-016 — ônibus diferente do rodízio (volta a valer com a HU-020) | 009, 010 | UI-009 |
| RN-006 / RF-023 — somente administrador | 011 | UI-010 |
| RNF-012 — consistência e atomicidade | 005, 006, 008 | UI-007, UI-010 |
| RNF-001 — resposta em até 3 s | 003 | — |

## Defeitos encontrados

| Caso | Defeito original — correção retestada | Issue |
| --- | --- | --- |
| 002, 009 | Seleção de ônibus ignorada — reteste aprovado | [#566](https://github.com/GOUOCE/GOUCE-app/issues/566) |
| 004 | Demanda de outros dias omitida — reteste aprovado | [#567](https://github.com/GOUOCE/GOUCE-app/issues/567) |
| 004 | Reserva sem rota causava 500 — reteste aprovado | [#568](https://github.com/GOUOCE/GOUCE-app/issues/568) |
| 008 | Dois rodízios ativos por concorrência — reteste aprovado | [#569](https://github.com/GOUOCE/GOUCE-app/issues/569) |
| 009, 010 | Confirmação/alerta divergiam da própria sugestão — reteste aprovado | [#570](https://github.com/GOUOCE/GOUCE-app/issues/570) |

## Observações gerais

- Referências: [requisitos, seção 7.6.5](../../../../../docs/requisitos.md), [BDD HU-020](../../../../../bdd/features/epico-05/HU-020.feature) e [README do BDD do épico 05](../../../../../bdd/features/epico-05/README.md). Mensagens de API vêm do código; as de interface vêm dos requisitos ou das telas.
- Requisitos e BDD já foram atualizados nesta entrega: a HU-020 não está mais adiada. O back está na `develop` (PR #541) e o front só existe em `feature/front-hu020` (PR #535). Quando houver divergência, o requisito prevalece e a divergência é registrada.
- Decisão do PO: o rodízio **deve considerar a quilometragem percorrida** (RF-023 e história de usuário). O código atual não usa quilometragem; o CT-HU020-API-002 registra a divergência.
- A prévia nunca grava; a confirmação desativa a configuração anterior. Cada caso deve conferir `rodizio_frota` e `rodizio_frota_item` em nova conexão.
- Execução inicial e reteste registrados abaixo; a correção das cinco issues não aprova as partes ainda pendentes de regra nem a UI.

## Registro da execução inicial

Base executada: `5615e10deaf52cd3728f741c3215a7fb020b3dd4`, obtida da develop em 30/11/2026. Imagem própria construída com as dependências declaradas nessa base; PostgreSQL isolado migrado pelo Alembic até `88_create_avisos`. O head 87 do planejamento foi superado na develop. Sem mock, `create_all` ou substituição de dependências do produto. Cadastros e reservas foram criados pela API; apenas identidades aprovadas/perfis/documentos sintéticos foram semeados diretamente no banco.

S1 = 07/12/2026, S2 = 14/12/2026, S3 = 21/12/2026. Leituras e recusas compararam snapshots em novas conexões das tabelas `rodizio_frota`, `rodizio_frota_item`, `agendamento`, `alocacao_diaria`, `alocacao_aluno` e `log_auditoria`. Desativação SQL do rodízio foi usada apenas na preparação/limpeza PC-05 do banco isolado, sem excluir histórico. Scripts e estado temporários ficaram fora do Git.

Somente falhas possuem JSON de evidência, diretamente no corpo das issues do GitHub. Não há pasta de execução/evidência nem arquivo JSON de evidência no repositório. Os 10 casos de UI permanecem pendentes.

Foram realizadas **204 chamadas HTTP reais**, incluindo preparação da massa, autenticação, controles, conferência do OpenAPI e limpeza. Desempenho local da prévia: 17,05 ms para 1 semana e 86,33 ms para 52 semanas. Três rodadas concorrentes tiveram sobreposição real; na segunda, ids 9 e 10 ficaram ativos simultaneamente. As cinco issues agrupam as causas dos cinco casos reprovados.

## Reteste das correções — 30/11/2026

| Rodada | Base de código | Passaram | Falharam | Parciais | HTTP |
| --- | --- | ---: | ---: | ---: | ---: |
| Execução inicial, preservada nas issues e no histórico Git | `5615e10d` | 5 | 5 | 1 | 204 |
| Reteste das cinco correções | `250ad65f8940fd9d86b36f016cc929524c48fa60` | 8 | 0 | 3 | 223 |

Correções das #566 a #570 retestadas e aprovadas no escopo das issues, aguardando revisão/integração do PR. Os esperados foram preservados. A passagem de 1 para 3 casos parciais reflete as limitações antes encobertas pelas falhas de 002/010: quilometragem, política de datas passadas e ônibus arbitrário fora do rodízio continuam sem aprovação integral.

Ambiente novo `atu-qa-hu020-fix`, banco recém-criado migrado pelo Alembic até `89_rodizio_ativo_unico`, HTTP real na porta 8220 e código montado da branch de correção. Cadastros e reservas pela API; identidades/documentos sintéticos semeados como antes. S1/S2/S3 = 07/12, 14/12 e 21/12/2026. Leitura/recusas compararam seis tabelas em conexões novas. Limpeza PC-05 preservou histórico e encerrou sem configuração ativa. Nenhum mock ou create_all substituiu o reteste HTTP/PostgreSQL.

Regressão automatizada: **37 testes** de cálculo, distribuição e escala + **6 integrações PostgreSQL**, todos aprovados. As integrações usam banco exclusivo `hu020_integration`, com migrations reais, e cobrem seleção arbitrária, pico diário, reserva sem rota em dia diferente da segunda, unicidade no banco, rollback por falha real de FK e concorrência com resposta do próprio payload. Banco separado `hu020_migration_check` verificou reparo de duplicatas existentes preservando cabeçalhos/itens e downgrade/upgrade da migration. Os unitários complementam a execução real, sem substituí-la.

Sem novas falhas reproduzidas no reteste, nenhum novo JSON de evidência foi publicado. Os JSONs originais permanecem somente nas issues. Scripts/estado temporários ficaram fora do Git; não há pasta de execução/evidência. UI não executada.
