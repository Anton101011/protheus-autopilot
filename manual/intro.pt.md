# Protheus Autopilot · Manual

Uma ferramenta para 4 tarefas: **Afastamentos**, **Dependentes**, **Rescisões em lote** e **Transferências**. Escolha uma planilha: a ferramenta reconhece o fluxo pelo cabeçalho, abre o navegador sozinha, injeta o script, divide o trabalho entre janelas, pula o que travar e no fim grava uma planilha resumo. A planilha original nunca é alterada.

![Tela principal](ui_pt_running.png)

## Instalação e primeira vez

1. Copie a pasta `ProtheusAutopilot` para a Área de trabalho e abra **Protheus 自动驾驶** (ou `ProtheusAutopilot.exe`).
2. O Windows pode mostrar "O Windows protegeu o computador" (o programa não tem assinatura digital): clique em "Mais informações" → "Executar assim mesmo".
3. É preciso ter Chrome ou Edge. A ferramenta usa um perfil próprio, sem mexer no seu navegador do dia a dia.
4. No canto inferior esquerdo troque entre 中 / Pt / En; as janelas que estão rodando não são afetadas. O menu à esquerda troca de tarefa, e várias tarefas podem rodar ao mesmo tempo; o pontinho no menu é o estado (azul = rodando, laranja = esperando você, vermelho = travado, verde = concluído).

![Tela ao terminar](ui_pt_done.png)

## Como o fluxo é reconhecido

| Fluxo | Cabeçalho da planilha | Tela do Protheus |
|---|---|---|
| Afastamentos | aba "Lançamentos": Lote, Matrícula, Colaborador, Código Ausência, Data Afastamento, Dias, Data Fim, CID, Status | Leave File |
| Dependentes | SRA (ou Nome do Colaborador), Filial, opcional Data Admissão | Dependants |
| Rescisões em lote | coluna A Filial, B Matricula, C Nome | Supplemental Termination in Batches |
| Transferências | Matricula, CPF, Nome, Filial PARA, Centro de custo PARA | Transfers |

Se não reconhecer, aparece a lista de cabeçalhos esperados de cada fluxo.

## Passo a passo (Afastamentos / Dependentes / Rescisões)

1. **Escolher planilha**. No topo aparecem o fluxo, a quantidade e as linhas; em "Intervalo" dá para fazer só parte (Da linha / até / Máx. / Só as linhas).
2. Escolha a **Ação** (modo) e o número de **Janelas** e clique em **Abrir navegador**. Na primeira vez entre em cada janela: **escolha o idioma English no login** e abra a tela do fluxo. Se o navegador abrir uma página em branco, digite o endereço do Protheus da empresa; a ferramenta guarda o endereço.
3. Com o cartão em **Pronto**, clique em **▶ Iniciar**. Ou clique direto em "▶ Iniciar": as janelas ainda fechadas abrem e começam assim que ficam prontas.
4. A planilha resumo é salva a cada 3 minutos e no fim: `<nome>_resultado.xlsx` (conferência: `<nome>_复核_resultado.xlsx`). Também dá para clicar em **Gerar planilha resumo** a qualquer momento.

### Modos

| Fluxo | Modo | O que faz |
|---|---|---|
| Dependentes | Lançar (importar + manter) | F11 importa os dependentes e depois faz a manutenção |
| Dependentes | Conferir (só leitura) | roda de novo com as mesmas regras; se tudo estiver certo, não salva |
| Afastamentos | Lançar | inclui os afastamentos |
| Afastamentos | Conferir (só leitura) | só compara o sistema com a planilha |
| Rescisões em lote | Marcar (sem Calculate) | só marca; nunca desmarca, nunca clica em Calculate |
| Rescisões em lote | Simulação (só localiza) | só localiza e confere filial e nome, sem clicar |

### As janelas dividem o trabalho

De 2 a 6 janelas (Rescisões usa sempre 1, porque a tabela inteira é percorrida por uma janela só). Todas as linhas vão para uma fila única; cada janela pega 5 pessoas por vez (as linhas do mesmo funcionário ficam juntas) e quem termina primeiro pega o próximo lote. Se uma janela for fechada, o que ela não terminou volta para a fila.

### Status do cartão

| Status | Significado | O que fazer |
|---|---|---|
| Não iniciado | navegador ainda não aberto | Abrir ou ▶ Iniciar |
| Abrindo… | abrindo o navegador | aguarde |
| Entre | navegador aberto, fora da tela certa | entre em inglês e abra a tela |
| Pronto | tela certa, script injetado | Iniciar |
| Rodando | processando | pode Ocultar (minimizar) que continua |
| Pausado | você pausou ou o navegador foi fechado | Retomar; se fechado, Abrir navegador antes |
| Travado | 3 minutos sem progresso | Mostrar a janela e resolver; continua sozinho |
| Parou | o script parou sozinho | ver o registro de eventos e Retomar |
| Concluído | a fila acabou | ver a planilha resumo |
| Resultado colado | resultado do modo manual | Gerar planilha resumo |

Botões do cartão: **Iniciar**, **Pausar**, **Retomar**, **Abrir**, **Ocultar** / **Mostrar**. Menu ⋯: Copiar script (alternativa manual), Colar resultado, Registro de eventos.

### Queda, recarga, fechar a ferramenta

- O progresso é salvo por linha (no navegador e na ferramenta a cada 5 s). Recarregou ou voltou ao login: entre de novo e abra a tela; a ferramenta injeta de novo e continua de onde parou, sem refazer.
- Fechar a ferramenta = pausar tudo: cada janela termina a linha atual e para, os navegadores ficam abertos e a planilha resumo é gravada. Ao abrir de novo, ela reconecta aos navegadores abertos.
- Planilha aberta no Excel: durante a execução só avisa e tenta de novo; no fim pede para fechar o Excel e Repetir.
- O PC não pode suspender. Minimizar ou cobrir a janela não tem problema (o foco é simulado).

## Regras de segurança (todos os fluxos)

- **Dados sensíveis nunca são alterados automaticamente; ficam como verificação manual**: deficiência / No Age Limit, parentesco vazio ou desconhecido, funcionário transferido, filial divergente.
- Ao se recuperar de um travamento só clica em Exit page / Cancel / Fechar / Close / OK, **nunca em Confirm, Save ou Calculate**.
- Janela desconhecida: não clica; fecha a tela ou para e deixa para você.
- Usa o navegador em que você mesmo entrou; usuário e senha não passam pela ferramenta. O endereço do Protheus não fica no repositório.

## Transferências (por grupo, você só faz o filtro)

As transferências não usam a fila; vão por grupo: em cada grupo **você só faz o filtro**; injetar, marcar, preencher, enviar, regras de pop-up, conferência e gravação no Excel são automáticos, e depois vem o filtro do próximo grupo. Dá para abrir 1–3 janelas com grupos diferentes. **Transfer of Processes é sempre manual**: quando o cartão mostrar "Preencha Transfer of Processes", preencha e clique em Confirm. Fechar o navegador sem querer ou pausar não perde nada: o grupo volta para a fila, e quem já foi enviado e conferido ✅ não é enviado de novo. Veja o capítulo "Transferências".

![Transferências: aguardando seu filtro](ui_pt_transfer.png)

## Assistente de IA

Clique no **ícone de robô** no canto inferior direito; em "Configurações → Serviço de IA" escolha o provedor (Anthropic Claude, OpenAI, DeepSeek, Qwen, Kimi, Zhipu, Gemini ou um endereço compatível com OpenAI), a chave e o modelo. A chave é criptografada pelo Windows e fica só neste PC.

- A IA **lê a tela atual**: a tarefa aberta, o progresso, o estado de cada janela, os números do painel. Ao perguntar sobre "linha 288", uma matrícula ou um nome, os dados e o resultado dessa linha vão junto.
- **Mascarado antes do envio**: nomes, CPF, CID e matrículas de 6 dígitos viram códigos como P#1, CPF#1, CID#1, R#1; a resposta volta e os nomes reais são recolocados neste PC.
- **Os números são calculados pelo programa**; a IA só explica, e cada frase cita a fonte: [K#] = um trecho deste manual, [D#] = dados da tela / do painel. Clique em "Fontes" para ver o original.
- Perguntas sem relação com a ferramenta são recusadas sem chamar a IA.
- A IA não recomenda alterar dados sensíveis nem pular a verificação manual. No painel, a resposta pode ir para o painel com "Inserir no painel" e ser salva com o snapshot.

![Assistente de IA](ui_pt_ai.png)

## Painel, histórico, exportação e snapshots

Toda vez que a planilha é gravada, o resultado de cada linha vai para o histórico local (`%APPDATA%\ProtheusAutopilot\history.db`, nada é enviado).

- **Painel**: escolha o período (hoje / 7 dias / 30 dias / tudo) e a tarefa; veja total processado, taxa de sucesso, revisão manual, falhas, tempo médio por registro e 4 gráficos: volume por dia, composição, top 10 motivos, por tarefa. Cada gráfico pode ser salvo em PNG; "Excel (dados)" exporta as execuções; "PDF" usa imprimir → salvar como PDF. No assistente, peça "Resumo do período" e a IA escreve com os números do período escolhido.
- **Snapshot**: guarda o painel atual (números + filtros + conclusão da IA); depois abra em "Histórico → Snapshots", os números não mudam.
- **Histórico**: execuções por período / tarefa; clique numa linha para ver o resultado de cada pessoa e exportar; "Buscar matrícula / nome" mostra uma pessoa em todas as execuções; "Respostas da IA" guarda perguntas e respostas.

![Painel](ui_pt_dashboard.png)

## Prompts

Na página "Prompts" cada módulo (geral, as quatro tarefas, painel / histórico) pode ter um prompt complementar, somado às regras básicas (só manual e dados da tela, citar fontes, nunca sugerir alterar dados sensíveis; essas não mudam). Teste com "Testar" e, se gostar, "Salvar nova versão"; versões antigas voltam com "Usar", e "Padrão" volta à versão original.

## Alternativa: colar no console

Se a política da empresa não deixar a ferramenta controlar o navegador: cartão ⋯ → Copiar script → F12 → Console → colar e Enter; no fim rode `copy(__a.json())` no console, volte ao cartão ⋯ → Colar resultado e gere a planilha resumo.
