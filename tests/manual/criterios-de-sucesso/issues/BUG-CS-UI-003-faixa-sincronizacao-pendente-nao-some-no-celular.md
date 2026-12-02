# Faixa "Sem conexão - sincronização pendente" não some no celular depois que a conexão volta

| Campo | Valor |
|---|---|
| **Tipo** | Bug funcional de UI (HU-021 FA-003) |
| **Severidade** | 🟡 Média |
| **Ambiente** | iPhone, Expo Go SDK 58; app = `develop` + SDK 58 (PR #583) + front do PR #554 (`feature/hu-021-registro-embarque-frequencia`); API `develop` `bcfe8e4f3` |
| **Caso relacionado** | `CS2-HU021-04` (Critério de Sucesso 2) |
| **Documentação** | [README, execução no celular](../README.md#execução-no-celular-02122026) |
| **Issue relacionada** | [#587](https://github.com/GOUOCE/GOUCE-app/issues/587) (front do PR #554) |

---

### Pré-condição
Representante `estresse60` na Lista de Embarque de hoje (3 alunos). Ab marcado Presente e Ac marcado Falta **em modo avião**; faixa laranja visível.

### Passos para reproduzir
1. Desligar o modo avião e religar o Wi-Fi, ficando na tela da lista.
2. Esperar mais de 20 s; depois trocar para "Rota de Hoje" e voltar para "Chamada".

### ✅ Resultado esperado
O app envia a fila em segundo plano e a faixa **some sozinha**, com o texto de rodapé voltando a "Atualizado agora".

### ❌ Resultado obtido
- O servidor **recebeu** os envios (2 `PATCH /alocacao-diaria/lista-embarque/frequencia` → 200) e o banco ficou com Ab `PRESENTE` e Ac `FALTA`.
- A faixa e a mensagem de sincronização pendente **continuaram na tela**, inclusive depois de trocar de aba.
- Só sumiram depois de **recarregar o app** (Reload); então as linhas e o contador ficaram corretos (Presentes 2, Faltas 1, Pendentes 0).
- Na **web** o mesmo caso passa (o navegador dispara o evento `online`).

### ⚠️ Impacto
O representante acha que a chamada não foi enviada, apesar de ter sido. Pode refazer marcações ou desconfiar do sistema. Não há perda de dados.

### Causa aparente (não confirmada)
Em `ListaEmbarqueConteudo.tsx` o estado `sincronizacaoPendente` só é recalculado a partir da fila local quando chega uma atualização da lista ou o evento de reconexão. No celular o gatilho é `AppState` voltando a `active`, e as abas do Expo Router ficam montadas (trocar de aba não recria o estado). Provável estado antigo mantido após o envio; precisa de log no aparelho para confirmar.

### Critérios de aceite
- Com a conexão de volta, a faixa some em poucos segundos sem recarregar o app, no celular.
- Reexecutar `CS2-HU021-04` no aparelho.

### 📎 Evidência
Reproduzido por Cauan em 02/12/2026 (iPhone). Servidor: log da API (2 `PATCH` 200 do IP do aparelho) e banco (`presenca_status`). Prints do celular não anexados.
