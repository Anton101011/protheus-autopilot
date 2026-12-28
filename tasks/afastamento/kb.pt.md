# Afastamentos

Lança no Protheus → Personnel Management → **Leave File** os atestados / afastamentos da aba "Lançamentos" com Status = PRONTO.

![Tela (dados de teste)](page_afastamento.png)
![Excel de resultado (dados de teste)](excel_afastamento.png)

## O que é feito em cada registro

Pesquisa a matrícula → linha verde (roxo / rosa br_pink é registro antigo de transferência, não é usado) → Maintenance → percorre todos os registros para evitar duplicado → nova linha → Absence Code → Leave Dt. (aviso de período fechado → Yes) → Days No. (confere a data fim calculada = Data Fim da planilha) → CID (vazio = não preenche; F3 → ICD → primeira linha → OK) → Confirm → Success record changed → Close.

## Idioma inglês

O script usa os nomes de colunas e botões do Protheus em inglês (Registration, Name, Maintenance, Confirm). Entre no Protheus escolhendo English; senão o cartão fica em "Entre".

## Status do resultado

| Status | Significado |
|---|---|
| ✅ Lançado | incluído e salvo |
| ➖ Já existia | o sistema já tem o mesmo código e data de início; nada incluído (evita duplicado) |
| ⚠ Sobreposto | as datas se sobrepõem a um registro existente; o sistema não aceita; verificar com o RH se é atestado duplicado |
| ❌ Falhou | não salvo; ver o detalhe |

Conferência: ✅ Lançado, ❌ Não lançado, ⚠ Divergente (dias / data fim / CID diferente da planilha), ❓ Não encontrado.

## Sobreposição: o que fazer

Mensagem Different entry for the same date or leave interval is not allowed → ⚠ Sobreposto, nada incluído. Normalmente já existe outro atestado no mesmo período: confirme com o RH se é duplicado; se precisar lançar, ajuste antes o registro existente à mão.

## CID inexistente

O CID é pesquisado com F3 → ICD (com ponto, ex.: A08.3), comparando sem o ponto; se não achar na ICD, fecha a janela e digita direto na célula. Códigos U (U10.9, U07.2) não existem na tabela ICD → falha; confirmar o código com o RH.

## Afastamento após a demissão

Mensagem Unable to register leave with date later than employee dismissal → o sistema não aceita afastamento depois da demissão; falha; confirmar com o RH.

## Janelas (pop-ups)

Período fechado (closed period) → Yes; Success record changed → Close; There are changes not saved → Exit page (nunca Save); janela desconhecida → fecha a manutenção sem salvar, marca falha e segue. Só para (cartão "Parou") se em 4 tentativas não voltar à tela principal: clique em Mostrar, feche a manutenção sem salvar e Retomar.

## Repetir e novas tentativas

Lançado / Já existia / Sobreposto nunca são refeitos. Falhas ocasionais (Confirm sem resposta, leitura diferente) têm uma nova tentativa automática no fim de cada lote; falhas que se repetem sempre (CID, mensagem do sistema, seleção de linha) não.

## Planilha resumo

Abas "Revisão manual" (motivo + ação sugerida), "Resultado resumo" por lote, colunas de resultado no fim de "Lançamentos" (verde = ok, vermelho = verificar, amarelo = divergente / sobreposto) e "Execução" com o detalhe. A planilha original não muda.
