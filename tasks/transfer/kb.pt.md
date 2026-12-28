# Transferências

Automatiza as transferências em lote do Protheus (Personnel Management → **Transfers**, GPEA180) a partir de uma lista Excel, modo "Por grupo": grupos de 20. **Em cada grupo você só faz o filtro**; ao abrir a tela de seleção, a ferramenta injeta o script, marca, preenche, envia, trata os pop-ups pelas regras, volta à tela principal para conferir matrícula por matrícula, grava o resultado no Excel (resumo em chinês e português) e entrega o filtro do próximo grupo. **Transfer of Processes é sempre manual**. Dá para abrir 1–3 janelas, cada uma com um grupo.

![Transferências](ui_pt_transfer.png)

![Excel de resultado (dados de teste)](excel_transfer.png)

## Preparação

A lista precisa das colunas: Matricula, CPF, Nome…, Filial PARA, Centro de custo PARA. Clique em "Escolher planilha" (ou copie a tabela inteira com cabeçalho e clique em "Colar tabela do Excel (com cabeçalho)"). O programa valida matrícula (6 dígitos), CPF (11 dígitos), filial / CC preenchidos e duplicados; se houver problema, mostra a lista e pergunta se continua, e os grupos dessas pessoas ficam com ⚠. Os arquivos de cada grupo ficam em Área de trabalho\Transfer_<nome da lista>\.

## Cada grupo, passo a passo

1. Escolha a lista e o número de janelas (1–3) e clique em "Iniciar". Cada janela pega um grupo; o filtro já está copiado e o cartão mostra "Aguardando seu filtro".
2. No Protheus Transfers dessa janela, cole o filtro e abra a tela de seleção. Só quando reconhece a tela e as pessoas batem a ferramenta injeta o script: marca → Confirm → confere a quantidade → preenche Branch / CC / Dep. / Process → se alguém der erro, Cancel, exclui e recomeça → Confirm → pop-ups → relatório → Exit. Perdeu a área de transferência? "Copiar filtro de novo".
3. **Transfer of Processes: o cartão mostra "Preencha Transfer of Processes".** Preencha Period To / Payment Nr. To e clique em Confirm; a ferramenta continua.
4. Depois do envio o cartão mostra "Volte à tela principal p/ conferir": volte à tela principal de Transfers (busca por Registration); a ferramenta fica "Conferindo", grava no Excel e passa o próximo grupo para essa janela.
5. Não quer este grupo: "Pular grupo". Fechou o navegador sem querer: o grupo volta para a fila; clique em "Abrir navegador" e entre de novo. "Pausar" para a qualquer hora, "Retomar" continua.

Para excluir alguém, preencha "Excluir matrículas" antes de iniciar. Quem já está conferido como ✅ não é enviado de novo. Modo manual: no "⋯" da tabela há "Copiar filtro", "Copiar script" e "Colar resultado do console".

## Confirm ou Cancel: o que clicar em cada tela

| Tela / janela | Normal | Quando clicar no outro |
|---|---|---|
| Seleção (Transfers) | Confirm (o script clica) → Transfer Data | Quantidade errada ou marcou errado → o script para; clique em Cancel e refaça o filtro |
| Transfer Data | Tudo preenchido sem erro → Confirm | Alguém deu erro → Esc + Cancel (o sistema desmarca tudo); exclua a pessoa e marque de novo |
| Confirm transfer? (irreversível) | Yes | Lista ou dados errados → No (decisão sua; o script nunca clica No sozinho) |
| Dismissed. Continue? | Padrão: o script PARA e pergunta. Desligados não precisam ser transferidos | Transferir mesmo assim: Yes e "Resolvido, continuar". Não transferir: No e "Pular grupo" (depois refaça o grupo excluindo essa pessoa) |
| pending approval… Continue? | Yes (os dados pendentes de aprovação não são transferidos) | |
| NCC fornecedores… atualizar? | Sim | |
| Preparing files… Wait | Espere sumir. NÃO clique em Cancel | |
| Transfer of Processes | Preencha Period To / Payment Nr. To → Confirm (sempre manual) | |
| Diálogo de impressão | OK | |
| Printing Manager | Veja o relatório → Exit | |
| Janela desconhecida | O script para. Tire um print, decida, e se for repetir, crie uma regra | |

## Configuração: regras de pop-up e etapas

"Configurações → Transferências". Regras de pop-up: palavra-chave (expressão regular, sem diferenciar maiúsculas) → ação. Ações: yes (Yes/Sim), no (No/Não), continue (Continue/Continuar), ok, confirm, cancel, stop (parar e perguntar) ou o texto exato do botão. Janelas sem regra sempre param e o cartão mostra "Janela parada": resolva na tela e clique em "Resolvido, continuar".

Etapas: cada uma pode ser "automático" ou "aguardar você". Em "aguardar", o cartão explica o que clicar e continua quando detecta a próxima tela (ou clique em "Resolvido, continuar"). As regras podem ser exportadas / importadas (JSON pela área de transferência) para toda a equipe. A configuração alterada vale a partir do próximo grupo.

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

Cada grupo é conferido e gravado sozinho depois do envio, sem copiar script. Para conferir de novo: clique nos grupos da tabela (Ctrl para vários) → "Conferir selecionados", ou "Conferir todos", "Reconferir pendentes", "Só estas matrículas". Quem já está ✅ / ➖ é pulado. "Gerar planilha resumo" a qualquer hora; se o Excel estiver aberto, a ferramenta avisa e tenta de novo depois. Resultado rodado à mão no console: `copy(__v.json())` → "Colar resultado do console".

## Refazer

"Gerar grupos de refazer…": escolha as categorias (padrão: os dois ❌), acrescente ou exclua matrículas e confirme. Os novos grupos (ex.: G15, G16) aparecem na lista marcados "Refazer", com filtro e script. ✅ nunca entram. "Reconferir pendentes (⚠/❓)": gera a conferência só para essas pessoas antes de decidir.

## Quando o script para

| Mensagem | O que fazer |
|---|---|
| A busca está por "…" | Clique em ||| à esquerda da busca e escolha Registration / Matrícula |
| Ninguém foi marcado | Confira o filtro e se está na tela de seleção |
| Quantidade não confere | Veja [go]: quem faltou / sobrou. Cancel e refaça |
| Filtro perdido | Refaça o filtro e clique em "Resolvido, continuar" |
| Janela desconhecida / regra stop | Resolva na tela e clique em "Resolvido, continuar" |
| Erro no preenchimento | O script exclui a pessoa e recomeça (até 5 rodadas) |

Não tire print entre copiar e colar: o print substitui a área de transferência.

## Excel gerado

Resumo (1ª aba): por grupo total, ✅, ➖, ❌, ⚠/❓, não conferidos, % concluído = (✅ + ➖) ÷ total; lista de pendentes; regras. Colunas na lista: grupo, execução (data de envio ou excluído), conferência (verde = transferido, cinza = desligado, vermelho = não transferido, amarelo = verificar), evidência (filial e legenda encontradas), data da conferência.
