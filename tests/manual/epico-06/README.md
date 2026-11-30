# Testes manuais — Épico 06 — Frequência e Relatórios Gerenciais

Suíte essencial da **HU-021 — Registro de Embarque e Frequência**: **21 casos, sendo 11 de API e 10 de UI**. A suíte da **HU-022 — Geração de Relatórios Quantitativos** é entregue na sua própria branch de planejamento e será acrescentada a este índice. **Nenhum caso foi executado**: todos estão pendentes.

## Índice das suítes

| HU | Funcionalidade | API | UI |
| --- | --- | --- | --- |
| HU-021 | Registro de Embarque e Frequência | [11 casos pendentes](HU-021/api/API-HU-021.md) | [10 casos pendentes](HU-021/ui/UI-HU-021.md) |
| **Total** | **1 HU** | **11** | **10** |

Cada HU tem um [guia de execução da API](HU-021/api/README.md) (`api/README.md`) com a base analisada, a preparação da massa, as conferências e os **riscos mapeados no código**.

## Escopo e organização

- **API:** execução pela LLM, com revisão de Cauan Ricardo; chamadas HTTP contra API e banco reais em ambiente isolado.
- **UI:** execução manual por Cauan Ricardo no celular ou na web; a LLM prepara a massa e confere API e banco depois de cada caso. A LLM não conduz a UI.
- Estrutura: `epico-06/HU-021/` com `api/` e `ui/`; defeitos reproduzidos serão registrados em `api/issues/` ou `ui/issues/` na execução.
- IDs: `CT-HU021-API-001` a `011` e `CT-HU021-UI-001` a `010`. Cada caso contém dados, passos, esperado e espaço para o resultado obtido.
- A HU-021 tem a sua branch de planejamento (`test/planejamento-api-ui-hu-021`), com entrega para `develop`. Depois da revisão e da integração, criar a branch própria de execução; não registrar aprovação de caso por leitura do código.

## Técnicas e cobertura essencial

| Técnica | Cobertura | HU |
| --- | --- | --- |
| Valor-limite | Data de chamada (ontem, hoje, amanhã); tempo de resposta de até 3 s | HU-021 |
| Tabela de decisão | Presentes × faltas × pendentes; trecho × faculdade × rota; perfil × recurso | HU-021 |
| Partição de equivalência | Perfis; status válido e inválido; reserva ativa, cancelada e sem alocação | HU-021 |
| Transição de estado | Pendente → Presente/Falta → corrigido; online → offline → sincronizado | HU-021 |
| Integridade e rastreabilidade (RNF-012) | Persistência a cada marcação, concorrência e auditoria da correção | HU-021 |
| Autorização e privacidade (RN-006, RN-015) | Administrador, representante da própria e de outra faculdade, aluno, sem token | HU-021 |

Matriz essencial: a chamada só vale no dia da viagem (RN-014); o status inicial é Pendente e nunca vira Falta sozinho; o representante só vê e marca alunos da própria faculdade; o administrador acompanha as marcações sem recarregar; sem conexão as marcações ficam guardadas e são enviadas depois, sem perda silenciosa.

## Fontes e versões analisadas

1. [Requisitos, seção 7.7.1](../../../docs/requisitos.md), já com as decisões do PO na [issue #537](https://github.com/GOUOCE/GOUCE-app/issues/537).
2. [BDD do épico 06](../../../bdd/features/epico-06/README.md); o README ainda diz que o back da presença não existe, o que está desatualizado.
3. Backend: `develop` **`ec494a6e`** (PR #553: `lista_embarque_service.py`, `alocacao_routes.py`, `alocacao_dto.py`, migration `86_registrar_presenca_hu021`).
4. Front: [PR #554](https://github.com/GOUOCE/GOUCE-app/pull/554), branch `feature/hu-021-registro-embarque-frequencia`, commit `4d764886`, ainda aberto e fora da `develop`.
5. [Padrão de contribuição](../../../docs/CONTRIBUTING.md) e [suítes do épico 05](../epico-05/README.md).

Leitura realizada em **30/11/2026**. O PR #554 está aberto e pode mudar: registrar o SHA efetivamente testado na execução.

## Riscos mapeados no código (resumo)

Os riscos estão detalhados no guia `api/README.md` da HU. Nenhum foi reproduzido:

| Risco | HU | Casos |
| --- | --- | --- |
| A presença é um valor por reserva (não por trecho, rota ou faculdade) | HU-021 | API-006; UI-001 |
| A data de “hoje” é a do servidor e o app usa a do aparelho | HU-021 | API-004; UI-004 |
| Sem histórico nem auditoria da correção; o último registro sobrescreve autor e instante | HU-021 | API-002, API-008 |
| Reserva cancelada depois do check-in preserva a presença | HU-021 | API-007; UI-006 |
| A fila offline descarta marcações recusadas sem avisar e é limpa ao entrar ou sair da conta | HU-021 | UI-008 |
| O indicador de atualização é um texto fixo | HU-021 | API-009; UI-005 |

## Dependências e critérios de bloqueio

- **UI:** exige o build do PR #554; sem ele a chamada de presença não existe na tela.
- **Massa:** HU-013, HU-014, HU-016, HU-030 e cadastros de frota, rotas e motoristas; a chamada exige dados para a data de hoje (fixture documentada).
- Registrar cada parte verificada, falha ou impedimento; não aprovar o caso inteiro quando houver impedimento.
