# Como executar os testes manuais de API — HU-024

Execução pela **LLM**, com revisão de **Cauan Ricardo**. [Suíte de API: 10 casos](API-HU-024.md). A [UI tem 10 casos](../ui/UI-HU-024.md) para execução manual por Cauan. Execução de 02/12/2026 sobre a implementação nova (`feat/hu-024-notificacoes-avisos`): 10/10 passaram.

## Base e fontes

Ler os [requisitos, seção 7.8](../../../../../docs/requisitos.md), o [BDD do épico 07](../../../../../bdd/features/epico-07/README.md), as [decisões do PO na #539](https://github.com/GOUOCE/GOUCE-app/issues/539) e o [guia de configuração do push](../../../../../docs/notificacoes-push.md).

## 1. Preparar a execução

1. Subir PostgreSQL e a API em stack isolada, com um processo, e conferir `alembic heads` (`91_dispositivos_push`).
2. Apontar `PUSH_EXPO_URL` para um servidor falso que registra as mensagens (o `pushmock` do ambiente), para conferir o que a API envia sem depender do Expo.
3. Rodar `povoar_quixada.py` e criar os alunos de apoio (Maria, João e um aluno com vínculo vencido).
4. Obter os tokens em `POST /auth/login` e mantê-los fora do Git.

## 2. Preparar a massa

- Registrar um aparelho (`ExponentPushToken[...]`) para cada aluno aprovado.
- Reservas de Maria e João no mesmo dia e distribuição manual confirmada (HU-016); a realocação é a confirmação seguinte, com outro ônibus para Maria.
- Pendente, reprovado e vencido: usar o seed (`aluno.pendente.hu`, `aluno.rejeitado.hu`) e um aluno com `validade_acesso` no passado.

## 3. Executar e conferir

- Comparar cada resposta com `aviso`, `notificacao`, `notificacao_envio` e `dispositivo_push` em conexão nova.
- Conferir o conteúdo enviado no registro do servidor falso (título, texto, `data`, `ttl`, `channelId`).
- Anotar o resultado obtido por variação; não aprovar caso por leitura do código.

## 4. Registrar e entregar

Preencher ambiente/commit, última execução, resultado obtido, status, resumo e totais. Usar ✅ passou, ❌ falhou, ⚠️ parcial, 🚫 bloqueado e ⏳ pendente. Defeitos vão para issues do GitHub no [modelo de API](../../../modelos/ISSUE-BUG-API.md), sem credenciais. Commits seguem o [CONTRIBUTING](../../../../../docs/CONTRIBUTING.md), com autoria de Cauan e sem coautoria.

## Pontos de atenção do build

| Ponto | Onde olhar |
| --- | --- |
| O push depende do serviço de mensageria; a publicação e a distribuição nunca podem falhar por causa dele | API-010 |
| O token do aparelho é único e muda de dono quando outra conta entra no mesmo aparelho | API-009 |
| A realocação só notifica quem já tinha lugar e mudou de ônibus ou de rota | API-004 |
| Cursor único para avisos e realocações | API-006 |
| Eventos no banco, não em memória | API-007 |
| Retenção com o aparelho offline e exibição com o app fechado são do Firebase e do APNs: só se verificam no aparelho | UI-005, UI-006 |
