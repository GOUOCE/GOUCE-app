# Notificações push (HU-024)

Como o aluno recebe um alerta no celular quando um aviso é publicado ou quando o ônibus ou a rota dele muda, e o que é preciso configurar para isso funcionar de verdade.

## Como funciona

1. O aluno entra no app, que pede a **permissão de notificações** (uma vez) e, com ela concedida, registra o aparelho na API (`POST /avisos/notificacoes/dispositivos`) com o token do serviço de mensageria.
2. O administrador publica um aviso (HU-023) ou confirma uma distribuição que muda o ônibus ou a rota de um aluno (HU-016). A API grava o evento em `notificacao` e, **depois de responder**, envia a mensagem ao **Expo Push Service**, que a entrega pelo Firebase Cloud Messaging (Android) ou pelo APNs (iOS).
3. O celular mostra o alerta, inclusive com o app fechado ou em segundo plano. Se estiver sem internet, o Firebase ou o APNs retém a mensagem e entrega quando a conexão volta (`ttl` de 7 dias para avisos e 1 dia para realocações).
4. Ao tocar no alerta, o app abre no **Mural de Avisos** (aviso) ou na **Consulta de Alocação** do dia (mudança de ônibus ou de rota).

Quem recebe: avisos vão para todos os alunos com cadastro aprovado e vínculo válido; a realocação vai só para o aluno afetado. Pendente, reprovado e vínculo vencido não recebem. Editar ou inativar um aviso não notifica de novo.

Cada envio fica registrado em `notificacao_envio` (evento, aluno, aparelho e resultado), e a falha do serviço de mensageria nunca desfaz a publicação nem a distribuição.

## O que o app faz quando não há push

Navegador, simulador e o **Expo Go no Android** (que não recebe push desde o SDK 53) não conseguem o token. Nesses casos o app **consulta a API** (`GET /avisos/notificacoes`, a cada 8 segundos, com o app aberto) e mostra o alerta local: no celular pela notificação do sistema, no navegador pela notificação do navegador. Com a permissão negada nada é exibido e o aluno vê o aviso ao abrir o Mural.

## O que configurar para o push real

O push real só funciona em um **build de desenvolvimento ou de produção** (não no Expo Go) e precisa de credenciais que não ficam no repositório:

| Item | O que fazer |
| --- | --- |
| `projectId` do EAS | Criar o projeto no EAS (`eas init`) e colocar o id em `app.json`, em `expo.extra.eas.projectId`. Sem ele o app não consegue o token e cai na consulta à API. |
| Android (FCM) | Criar o projeto no Firebase, baixar o `google-services.json`, apontá-lo em `expo.android.googleServicesFile` e enviar a chave FCM V1 ao EAS (`eas credentials`). |
| iOS (APNs) | Com conta Apple Developer, o EAS gera e guarda a chave de push (`eas credentials`). |
| Build | `eas build --profile development --platform android` e instalar o aplicativo no aparelho. |
| API | Opcionalmente `EXPO_ACCESS_TOKEN` (quando a segurança avançada de push do projeto está ligada); `PUSH_HABILITADO=false` desliga o envio. |

## Testar sem o serviço real

Aponte `PUSH_EXPO_URL` para um servidor que aceite `POST` com a lista de mensagens do Expo e responda `{"data": [{"status": "ok", "id": "..."}]}`; assim se confere o conteúdo enviado sem depender de internet nem de credenciais. A suíte manual de API da HU-024 faz isso (ver `tests/manual/epico-07/HU-024/api`).
