# Roteiro — Critério de Sucesso 2: modo avião (HU-019 e HU-021)

**Execução:** manual, por Cauan, no celular. A LLM prepara a massa e confere API e banco depois de cada caso; não conduz a UI. **Status:** execução **no celular** ⏳ opcional. A versão enxuta já foi executada **pela web** em 02/12/2026 (7 de 7 passaram): ver [`evidencias-web/`](evidencias-web/) e o [README](../README.md#2-modo-avião).

## Ambiente

| Item | Valor |
| --- | --- |
| App | Expo Go **SDK 58**. Branch de teste `tmp/ui-modo-aviao` = `develop` + SDK 58 (PR #583) + front da HU-021 (PR #554, `feature/hu-021-registro-embarque-frequencia`). Só local, não vai para o remoto. |
| Metro | `exp://<IP do computador>:8164` (QR em `~/qr-modo-aviao.png`). O app descobre a API pelo IP do Metro, porta **8160**. |
| Dia da viagem | **hoje** (a chamada só vale no dia exato, RN-014). Rodar `modo-aviao/preparar_massa.py` de novo se a data mudou. |
| Aluno (HU-019) | `estresse01@estresse.gouce.app` / `Estresse@123`, alocado hoje na Rota Estresse, ônibus STR1A23 |
| Representante (HU-021) | `estresse60@estresse.gouce.app` / `Estresse@123`, representante da instituição STR |
| Alunos da lista de hoje | `Aluno Estresse Aa`, `Ab` e `Ac` (todos começam **Pendente**) |
| Sem rede | ligar o **modo avião** e **desligar o Wi-Fi** (no iPhone o modo avião pode religar o Wi-Fi; confira o ícone). |

> O IP do computador muda quando a rede muda (já mudou uma vez nesta sessão). Se o QR parar de conectar, peça um novo.

Resultado de cada caso: ✅ passou · ❌ falhou · ⚠️ parcial · 🚫 bloqueado · ⏳ pendente.

## HU-019 — Aluno consulta a alocação sem internet

Base: HU-019 FA-002 / critério 4 e RNF-015. O app guarda a última alocação consultada (`AsyncStorage`) e mostra "Visualização Offline (Dados salvos no dispositivo)".

| ID | Passos | Resultado esperado | Resultado obtido | Status |
| --- | --- | --- | --- | --- |
| **CS2-HU019-01** Sincronizar online | 1. Entrar como `estresse01` **com internet**. 2. Na tela inicial, ver a viagem de hoje. 3. Abrir "Detalhes" da viagem. | Status **Alocado**, ônibus STR1A23, motorista, ponto e IES. **Sem** aviso offline. | | ⏳ |
| **CS2-HU019-02** Consulta em modo avião | 1. Com o CS2-HU019-01 feito e o app aberto, ligar o **modo avião** (e Wi-Fi desligado). 2. **Sem fechar o app**, trocar de aba e voltar à tela inicial (recarrega os dados) e abrir "Detalhes" de novo. | App **não trava**; mostra a viagem e a alocação **a partir do cache**; tela de detalhes com o aviso **"Visualização Offline (Dados salvos no dispositivo)"**. Mesmos dados do caso 01. | | ⏳ |
| **CS2-HU019-03** Volta da conexão | 1. Seguindo do caso 02, **desligar o modo avião**. 2. Voltar à tela inicial e reabrir "Detalhes". | O aviso offline **some** e os dados voltam a vir do servidor. | | ⏳ |
| **CS2-HU019-04** Sem cache e sem rede | 1. Entrar como `estresse10` (**sem** reserva hoje) **com internet**, depois sair da conta e entrar de novo como `estresse10`. 2. Ligar o modo avião. 3. Trocar de aba e voltar à tela inicial. | Sem crash e **sem dados de outra conta** (o cache é apagado no logout/login). Mensagem coerente (sem rede ou sem viagem). | | ⏳ |

## HU-021 — Representante registra a chamada sem internet

Base: HU-021 FA-003. Marcações offline vão para uma fila local (`@GOUOCE:frequencia_pendente_hu021`), a tela mostra **"Sem conexão - sincronização pendente"** e o envio é automático quando a conexão volta.

| ID | Passos | Resultado esperado | Resultado obtido | Status |
| --- | --- | --- | --- | --- |
| **CS2-HU021-01** Chamada online | 1. Entrar como `estresse60` **com internet**. 2. Abrir a lista de embarque de hoje (Rota Estresse). 3. Marcar **Aa = Presente**. | Lista com 3 alunos, todos **Pendente**; Aa vira **Presente** e é salvo na hora. **Sem** banner offline. (Eu confiro no banco: `presenca_status = PRESENTE`.) | | ⏳ |
| **CS2-HU021-02** Chamada em modo avião | 1. Ligar o **modo avião**. 2. Marcar **Ab = Presente** e **Ac = Falta**. | App **não trava**; Ab e Ac mostram o status marcado; aparece o banner **"Sem conexão - sincronização pendente"**. (No banco, Ab e Ac continuam **PENDENTE**.) | | ⏳ |
| **CS2-HU021-03** Fila sobrevive à navegação | 1. Ainda em modo avião, sair da lista (voltar ao menu) e **entrar de novo** na lista de hoje. | As marcações de Ab e Ac e o banner **continuam lá** (fila guardada no aparelho). | | ⏳ |
| **CS2-HU021-04** Sincroniza ao voltar | 1. **Desligar o modo avião**. 2. Esperar alguns segundos na lista (sem tocar em nada). | O banner **some** sozinho e o envio acontece em segundo plano. (No banco: Ab = **PRESENTE**, Ac = **FALTA**, com quem registrou e a hora.) | | ⏳ |

## O que eu confiro depois de cada caso

```bash
docker exec atu-criterios-db-1 psql -U postgres gouce -c "select id as agendamento, aluno_id, presenca_status, presenca_registrada_em from agendamento where data=current_date and status='ATIVO' order by id"
```

Os nomes ficam criptografados no banco, então uso o id do agendamento: **Aa = 61, Ab = 62, Ac = 63**.

Me diga **o ID do caso e o que apareceu na tela** (texto do banner e se travou); se puder, um print sem dados pessoais, para anexar em `evidencias/`.

## Observações para quem executar

- **Não vale** testar com Wi-Fi ligado e só "sem dados": o app precisa ficar de fato sem rota até a API.
- **Limitação do Expo Go:** ele carrega o código do Metro pela rede. Por isso, **não feche o app** com o modo avião ligado: sem rede ele não consegue abrir de novo, e isso **não é defeito do cache**. Os casos acima foram escritos para ficar com o app aberto.
- **Caso opcional (só com build de desenvolvimento, não com Expo Go):** repetir CS2-HU019-02 e CS2-HU021-03 **fechando e reabrindo o app de vez** em modo avião. É o teste mais forte (prova que o cache e a fila sobrevivem ao fechamento). Se não houver build, registrar **🚫 não executado: exige build nativo**.
