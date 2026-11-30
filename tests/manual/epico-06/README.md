# Testes manuais — Épico 06 — Frequência e Relatórios Gerenciais

Suítes essenciais da **HU-021 — Registro de Embarque e Frequência** e da **HU-022 — Geração de Relatórios Quantitativos**: **42 casos, sendo 22 de API e 20 de UI**. Execuções de API em 30/11/2026: **HU-021: 7 passaram, 0 falharam e 4 ficaram parciais**; **HU-022 no reteste: 7 passaram, nenhuma falha e 4 ficaram parciais**. Total consolidado: **14 passaram, nenhuma falha, 8 ficaram parciais e 20 casos de UI permanecem pendentes**. A execução da HU-021 foi incorporada à develop pelo [PR #572](https://github.com/GOUOCE/GOUCE-app/pull/572); seus resultados e os da HU-022 estão preservados abaixo, com as limitações descritas nas respectivas suítes.

## Índice das suítes

| HU | Funcionalidade | API | UI |
| --- | --- | --- | --- |
| HU-021 | Registro de Embarque e Frequência | [11 casos: 7 passaram, 4 parciais](HU-021/api/API-HU-021.md) | [10 casos pendentes](HU-021/ui/UI-HU-021.md) |
| HU-022 | Geração de Relatórios Quantitativos | [11 casos: 7 passaram, 4 parciais](HU-022/api/API-HU-022.md) | [10 casos pendentes](HU-022/ui/UI-HU-022.md) |
| **Total** | **2 HUs** | **22** | **20** |

Cada HU tem um [guia de execução da API](HU-021/api/README.md) (`api/README.md`) com a base analisada, a preparação da massa, as conferências e os **riscos mapeados no código**.

## Escopo e organização

- **API:** execução pela LLM, com revisão de Cauan Ricardo; chamadas HTTP contra API e banco reais em ambiente isolado.
- **UI:** execução manual por Cauan Ricardo no celular ou na web; a LLM prepara a massa e confere API e banco depois de cada caso. A LLM não conduz a UI.
- Estrutura: `epico-06/HU-021/` e `HU-022/`, cada uma com `api/` e `ui/`. Somente falhas confirmadas têm JSON diretamente nas issues do GitHub, sem pasta ou arquivo de evidência no repositório. A HU-021 não teve falha de backend confirmada; a HU-022 teve três defeitos vinculados ao caso 010, corrigidos e retestados nesta branch, aguardando integração.
- IDs: `CT-HU021-API-001` a `011`, `CT-HU021-UI-001` a `010`, `CT-HU022-API-001` a `011` e `CT-HU022-UI-001` a `010`. Cada caso contém dados, passos, esperado e espaço para o resultado obtido.
- Cada HU tem a sua branch de planejamento (`test/planejamento-api-ui-hu-021` e `-022`), com entrega para `develop`. Depois da revisão e da integração, criar a branch própria de execução; não registrar aprovação de caso por leitura do código.

## Técnicas e cobertura essencial

| Técnica | Cobertura | HU |
| --- | --- | --- |
| Valor-limite | Data de chamada (ontem, hoje, amanhã); período do relatório (final anterior, igual, muito longo); tempo de resposta de até 3 s | HU-021, HU-022 |
| Tabela de decisão | Presentes × faltas × pendentes; trecho × faculdade × rota; perfil × recurso | HU-021 |
| Partição de equivalência | Perfis; status válido e inválido; reserva ativa, cancelada e sem alocação | HU-021 |
| Transição de estado | Pendente → Presente/Falta → corrigido; online → offline → sincronizado | HU-021 |
| Integridade e rastreabilidade (RNF-012) | Persistência a cada marcação, concorrência e auditoria da correção | HU-021 |
| Autorização e privacidade (RN-006, RN-015) | Administrador, representante da própria e de outra faculdade, aluno, sem token | HU-021, HU-022 |
| Verificação cruzada | Totais do relatório e dos arquivos exportados contra contagem direta no banco; histórico inativado (RN-004) | HU-022 |

Matriz essencial: a chamada só vale no dia da viagem (RN-014); o status inicial é Pendente e nunca vira Falta sozinho; o representante só vê e marca alunos da própria faculdade; o administrador acompanha as marcações sem recarregar; sem conexão as marcações ficam guardadas e são enviadas depois, sem perda silenciosa.

## Fontes e versões analisadas

1. [Requisitos, seção 7.7.1](../../../docs/requisitos.md), já com as decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537).
2. [BDD do épico 06](../../../bdd/features/epico-06/README.md); o README ainda diz que a HU-022 não tem API, tela nem menu, o que está desatualizado.
3. Backend: `develop` **`ec494a6e`** (PR #553: `lista_embarque_service.py`, `alocacao_routes.py`, `alocacao_dto.py`, migration `86_registrar_presenca_hu021`).
4. Front: [PR #540](https://github.com/GOUOCE/GOUCE-app/pull/540) (HU-022, `feature/front-hu022`, `adc681bf`) e [PR #554](https://github.com/GOUOCE/GOUCE-app/pull/554), branch `feature/hu-021-registro-embarque-frequencia`, commit `4d764886`, ainda aberto e fora da `develop`.
5. [Padrão de contribuição](../../../docs/CONTRIBUTING.md) e [suítes do épico 05](../epico-05/README.md).

Leitura realizada em **30/11/2026**. O PR #554 está aberto e pode mudar: registrar o SHA efetivamente testado na execução.

## Riscos mapeados no código (resumo)

Os riscos do planejamento estão detalhados no guia `api/README.md` da HU. Na HU-021, presença compartilhada e ausência de histórico foram observadas por HTTP/banco, mas a classificação como defeito depende de regra do PO. A HU-022 confirmou três falhas de exportação, vinculadas abaixo. Os resultados efetivos constam das suítes e dos registros de execução; os demais riscos não representam aprovação ou defeito por leitura:

| Risco | HU | Casos |
| --- | --- | --- |
| A presença é um valor por reserva (não por trecho, rota ou faculdade) | HU-021 | API-006; UI-001 |
| A data de “hoje” é a do servidor e o app usa a do aparelho | HU-021 | API-004; UI-004 |
| Sem histórico nem auditoria da correção; o último registro sobrescreve autor e instante | HU-021 | API-002, API-008 |
| Reserva cancelada depois do check-in preserva a presença | HU-021 | API-007; UI-006 |
| A fila offline descarta marcações recusadas sem avisar e é limpa ao entrar ou sair da conta | HU-021 | UI-008 |
| O indicador de atualização é um texto fixo | HU-021 | API-009; UI-005 |
| A reserva de ida e volta conta uma só vez no relatório (pelo trecho da ida) | HU-022 | API-003, API-004, API-006; UI-005 |
| Dias trabalhados contam alocações futuras; todos os motoristas aparecem mesmo com filtro | HU-022 | API-007 |
| Sem limite de período; planilha grava `=` como fórmula e o PDF corta rótulos | HU-022 | API-009, API-010 |
| O front mostra mensagem genérica para qualquer erro e o PR #540 fala em CSV, mas exporta .xlsx | HU-022 | UI-008, UI-009 |

## Dependências e critérios de bloqueio

- **UI:** a HU-021 exige o build do PR #554 e a HU-022 o do PR #540; sem eles as telas de chamada e de relatórios não existem.
- **Massa:** HU-013, HU-014, HU-016, HU-017, HU-030 e cadastros de frota, rotas e motoristas; a chamada exige dados para a data de hoje e o relatório um período fechado com presenças (fixtures documentadas). Executar a HU-021 antes da HU-022.
- Registrar cada parte verificada, falha ou impedimento; não aprovar o caso inteiro quando houver impedimento.

## Execução de API HU-021 — 30/11/2026

Branch `test/execucao-api-hu-021`, criada da develop atualizada `5615e10deaf52cd3728f741c3215a7fb020b3dd4`. API real na porta 8121, PostgreSQL 15.17 isolado migrado até `88_create_avisos`, MinIO próprio e America/Fortaleza. Foram **189 chamadas HTTP reais** e **11 casos abordados: 7 passaram, 0 falharam e 4 ficaram parciais**. Resultados por variação na [suíte](HU-021/api/API-HU-021.md), preparação/limpeza e limitações no [guia](HU-021/api/README.md).

Partes parciais: observação da virada da meia-noite (004), definição de presença por trecho ou reserva (006), exigência de histórico/auditoria do check-in (008) e contrato do seletor de rotas em datas vazias (010). Todas estão identificadas; nenhum desses casos foi aprovado integralmente. Cadastro/promoção/revogação, persistência imediata, validações, escopo por IES, cancelamento, concorrência e consulta atualizada passaram nas verificações executadas.

Nenhuma issue foi aberta nem JSON de evidência publicado, pois não houve falha confirmada de backend. Sem pasta/arquivo de evidência no repositório; scripts e segredos ficaram fora do Git. Não se executaram UI, fila offline ou relatório HU-022. Presença de T foi restabelecida em PENDENTE ao fim, R1 foi promovido novamente e a massa isolada ficou preparada para revisão. Os esperados do planejamento foram preservados.

## Execução de API HU-022 — 30/11/2026

Branch `test/execucao-api-hu-022`, criada da develop atualizada `5615e10deaf52cd3728f741c3215a7fb020b3dd4`; API real na porta 8122, PostgreSQL 15.17 isolado migrado até `88_create_avisos`, MinIO próprio, America/Fortaleza. **302 chamadas HTTP reais**, incluindo preparação, controles e exportações. **11 casos abordados: 6 passaram, 1 falhou e 4 ficaram parciais**. Os 10 casos de UI não foram executados. Resultados na [suíte](HU-022/api/API-HU-022.md) e métodos/limitações no [guia](HU-022/api/README.md).

O caso 010 reúne três defeitos: [#573](https://github.com/GOUOCE/GOUCE-app/issues/573) (nome legado vira fórmula no XLSX), [#574](https://github.com/GOUOCE/GOUCE-app/issues/574) (PDF de motoristas sem operação omite a mensagem) e [#575](https://github.com/GOUOCE/GOUCE-app/issues/575) (card do PDF corta silenciosamente nome longo). Classificados como API/Back/HU-022 e atribuídos a `jovirds`, autor do backend no PR #560. Apenas os JSONs dessas falhas foram publicados nos corpos das issues; sem pasta/arquivo de evidência no Git.

Período principal fechado de 23 a 27/11: 19 agendamentos, 6 embarques, 4 faltas e 9 pendentes, conferidos por SQL independente. Foram inspecionados 15 PDF e 15 XLSX; a massa adicional de 42 dias úteis em intervalo de 60 dias paginou em duas páginas sem perder linhas. Cadastros históricos e números foram preservados após inativação e restaurados ao fim.

Parciais: atribuição da reserva mista nos agrupamentos por faculdade/bairro (003/006), escala futura como dia trabalhado (007) e lista de motoristas com zero dias em relatório sem dados (009, divergência entre esperados do roteiro). Essas regras não foram tratadas como aprovação integral ou defeito presumido. A HU-021 e sua entrega no PR #572 não foram reexecutadas nem reescritas nesta branch.

## Reteste de API HU-022 — 30/11/2026

Branch `fix/api-hu-022`, base develop `254e6acec`, correção `a7b16f5305661a8860a4383139c7be48cb000a4b`. API isolada na porta 8222, banco PostgreSQL novo migrado até `89_rodizio_ativo_unico`. **299 chamadas HTTP reais: 7 casos passaram, 0 falharam e 4 parciais**. Repetidas 30 exportações (15 PDF/15 XLSX), conferidas com a consulta e SQL; paginação com 42 linhas em duas páginas. As issues #573/#574/#575 deixaram de reproduzir; aguardam revisão/integração do PR. **18 testes automatizados passaram**.

Mantidas as parciais 003/006/007/009, os esperados e o histórico inicial acima. HU-021 preservada; 20 casos de UI seguem pendentes. Sem novas falhas confirmadas nem evidências de sucesso publicadas. Detalhes e limites na suíte e no guia da HU-022.
