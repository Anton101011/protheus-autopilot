# Transferências

Automatiza as transferências em lote do Protheus (Personnel Management → **Transfers**, GPEA180) a partir de uma lista Excel: divide em grupos de 20, gera o filtro e um script que marca, preenche e confirma, confere pessoa por pessoa se a transferência deu certo e grava o resultado no Excel (com resumo em chinês e português). Como na v2, **não é totalmente automático**: você filtra e inicia cada grupo, e **Transfer of Processes é sempre manual**.

![Transferências](ui_pt_transfer.png)

![Excel de resultado (dados de teste)](excel_transfer.png)

## Preparação

A lista precisa das colunas: Matricula, CPF, Nome…, Filial PARA, Centro de custo PARA. Clique em "Escolher planilha" (ou copie a tabela inteira com cabeçalho e clique em "Colar tabela do Excel (com cabeçalho)"). O programa valida matrícula (6 dígitos), CPF (11 dígitos), filial / CC preenchidos e duplicados; se houver problema, mostra a lista e pergunta se continua, e os grupos dessas pessoas ficam com ⚠. Os arquivos de cada grupo ficam em Área de trabalho\Transfer_<nome da lista>\.

## Cada grupo, passo a passo

1. Selecione o grupo → "Copiar filtro" → no Protheus, Transfers, cole na expressão de filtro e abra a tela de seleção.
2. "Copiar script completo" → F12 → Console → Ctrl+V → Enter; ou clique em "⚡ Injetar no navegador" para rodar direto no navegador da ferramenta (na primeira vez ele abre o navegador para você entrar). O script: marca → Confirm → confere a quantidade → preenche Branch / CC / Dep. / Process → se alguém der erro, Cancel, exclui e recomeça → Confirm → pop-ups → relatório → Exit.
3. **Transfer of Processes: o script PARA e espera.** Preencha Period To / Payment Nr. To e clique em Confirm; o script continua sozinho.
4. No fim: `copy(__run.json())` no console → "Colar resultado → gravar no Excel".

Para excluir alguém do grupo, preencha "Excluir matrículas" antes de copiar o script.

## Confirm ou Cancel: o que clicar em cada tela

| Tela / janela | Normal | Quando clicar no outro |
|---|---|---|
| Seleção (Transfers) | Confirm (o script clica) → Transfer Data | Quantidade errada ou marcou errado → o script para; clique em Cancel e refaça o filtro |
| Transfer Data | Tudo preenchido sem erro → Confirm | Alguém deu erro → Esc + Cancel (o sistema desmarca tudo); exclua a pessoa e marque de novo |
| Confirm transfer? (irreversível) | Yes | Lista ou dados errados → No (decisão sua; o script nunca clica No sozinho) |
| Dismissed. Continue? | Padrão: o script PARA e pergunta. Desligados não precisam ser transferidos | Transferir mesmo assim: Yes e rode `__y.resume()`. Não transferir: No e rode `__run.stop()` (depois refaça o grupo excluindo essa pessoa) |
| pending approval… Continue? | Yes (os dados pendentes de aprovação não são transferidos) | |
| NCC fornecedores… atualizar? | Sim | |
| Preparing files… Wait | Espere sumir. NÃO clique em Cancel | |
| Transfer of Processes | Preencha Period To / Payment Nr. To → Confirm (sempre manual) | |
| Diálogo de impressão | OK | |
| Printing Manager | Veja o relatório → Exit | |
| Janela desconhecida | O script para. Tire um print, decida, e se for repetir, crie uma regra | |

## Configuração: regras de pop-up e etapas

Aba "Configuração" à direita. Regras de pop-up: palavra-chave (expressão regular, sem diferenciar maiúsculas) → ação. Ações: yes (Yes/Sim), no (No/Não), continue (Continue/Continuar), ok, confirm, cancel, stop (parar e perguntar) ou o texto exato do botão. Janelas sem regra sempre param.

Etapas: cada uma pode ser "automático" ou "aguardar você". Em "aguardar", o script explica o que clicar e continua sozinho quando detecta a próxima tela (ou rode `__run.next()`). As regras podem ser exportadas / importadas (JSON) para toda a equipe. Mudou a configuração? Copie o script de novo. Quando o script parar num pop-up: resolva na tela e rode `__y.resume()`.

## Como é decidido o resultado da conferência

Na tela principal de Transfers o script busca cada matrícula (o campo de busca precisa estar em Registration / Matrícula: clique em ||| à esquerda).

| Resultado | Como é decidido |
|---|---|
| ✅ Transferido | Existe registro na Filial PARA e o centro de custo confere. Normalmente: filial nova bolinha verde, origem bolinha rosa (br_pink) |
| ➖ Desligado, não transferir | Só existe o registro na filial de origem e ele está desligado (bolinha vermelha, br_vermelho). Conta como concluído |
| ❌ Não transferido | Só existe o registro na filial de origem, ativo (br_verde) ou afastado / férias (br_amarelo). Precisa transferir |
| ⚠ Centro de custo divergente | Existe registro na filial nova, mas o CC é diferente do Excel |
| ❓ Não encontrado / a verificar | A busca não achou a matrícula, ou a legenda não é conhecida. Verificar manualmente |

## Conferência e gravação no Excel

Volte à tela principal de Transfers. "Copiar conferência" (grupos selecionados, todos, ou só as matrículas digitadas; marque "⚡ Injetar no navegador" para rodar direto) → console → Ctrl+V → Enter → `await __v.start({ limit: 3 })` para testar; depois `await __v.start()`. Quem já está ✅ / ➖ é pulado (`redo: true` confere todos de novo). No fim: `copy(__v.json())` → "Colar resultado → gravar no Excel".

## Refazer

"Gerar grupos de refazer…": escolha as categorias (padrão: os dois ❌), acrescente ou exclua matrículas e confirme. Os novos grupos (ex.: G15, G16) aparecem na lista marcados "Refazer", com filtro e script. ✅ nunca entram. "Reconferir pendentes (⚠/❓)": gera a conferência só para essas pessoas antes de decidir.

## Quando o script para

| Mensagem | O que fazer |
|---|---|
| A busca está por "…" | Clique em ||| à esquerda da busca e escolha Registration / Matrícula |
| Ninguém foi marcado | Confira o filtro e se está na tela de seleção |
| Quantidade não confere | Veja [go]: quem faltou / sobrou. Cancel e refaça |
| Filtro perdido | Refaça o filtro e rode o comando mostrado (com skip) |
| Janela desconhecida / regra stop | Resolva na tela e rode `__y.resume()` |
| Erro no preenchimento | O script exclui a pessoa e recomeça (até 5 rodadas) |

Não tire print entre copiar e colar: o print substitui a área de transferência.

## Excel gerado

Resumo (1ª aba): por grupo total, ✅, ➖, ❌, ⚠/❓, não conferidos, % concluído = (✅ + ➖) ÷ total; lista de pendentes; regras. Colunas na lista: grupo, execução (data de envio ou excluído), conferência (verde = transferido, cinza = desligado, vermelho = não transferido, amarelo = verificar), evidência (filial e legenda encontradas), data da conferência.
