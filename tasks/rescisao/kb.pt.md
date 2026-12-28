# Rescisões em lote

Na tela **Supplemental Termination in Batches** do Protheus, marca os funcionários da planilha (coluna A Filial, B Matricula, C Nome, cabeçalho na 1ª linha). **Só marca: nunca desmarca e nunca clica em Calculate**. Depois de marcar, você confere e decide se clica em Calculate.

![Tela (dados de teste)](page_rescisao.png)
![Excel de resultado (dados de teste)](excel_rescisao.png)

## Preparação

1. Entre no Protheus (English), abra Supplemental Termination in Batches e filtre os funcionários.
2. A tabela precisa estar em ordem crescente de Registration (é o padrão).
3. Na ferramenta escolha a planilha → modo "Simulação (só localiza)" primeiro; se o resultado estiver certo, rode "Marcar (sem Calculate)".

Sempre 1 janela: a tabela inteira é percorrida por uma janela só, do começo ao fim.

## Como encontra cada pessoa

O script vai até a menor matrícula da lista e desce tela por tela (PageDown), procurando na tela atual as pessoas da lista:

- Filial diferente (Branch não começa com a Filial da planilha) → ❌ Pulado - filial diferente, não marca.
- Nome diferente (nenhum nome é prefixo do outro) → ❌ Pulado - nome diferente, não marca.
- Já marcado → ✅ Já marcado.
- Desmarcado → clica para selecionar a linha, duplo clique para marcar e confere → ✅ Marcado; se não conferir → ❌ Falha.
- No intervalo entre páginas, ausente na faixa da tela ou não visto até o fim → ❌ Não encontrado.

## Status do resultado

| Status | Significado |
|---|---|
| ✅ Marcado | marcado agora |
| ✅ Já marcado | já estava marcado, não mexeu |
| ➖ Simulação - encontrado | encontrado na simulação, sem clicar |
| ❌ Pulado - filial diferente | filial diferente da planilha, não marcou |
| ❌ Pulado - nome diferente | nome diferente da planilha, não marcou |
| ❌ Não encontrado | a matrícula não está na tabela |
| ❌ Falha | não marcou; ver o detalhe |

## Parada automática

Para sozinho (cartão "Parou") após 3 falhas seguidas ou se a tabela não estiver em ordem crescente de Registration. Ao rodar de novo, Marcado e Já marcado são pulados; os outros (simulação, falha, não encontrado) são processados de novo.

## Planilha resumo

3 colunas no fim da planilha: 结果 · Resultado, 说明 · Detalhe, 时间 · Hora (verde = marcado / cinza = simulação / vermelho = verificar) e a aba "总结 · Resumo". A planilha original não muda.

## Depois de marcar

A ferramenta não clica em Calculate. Confira na tela a quantidade e a lista marcadas; só então clique em Calculate você mesmo. Na dúvida, não clique: resolva antes as linhas vermelhas.
