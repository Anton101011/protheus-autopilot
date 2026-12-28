# Dependentes

Para cada funcionário da planilha (cabeçalho SRA ou Nome do Colaborador, Filial, opcional Data Admissão), na tela **Dependants** do Protheus: pesquisa o nome → seleciona → F11 importa os dependentes → Maintenance → filial (Branch) → preenche eSoc Dp Tp e Fam.Al. D.C. conforme o parentesco (Kinship) → Confirm.

![Tela (dados de teste)](page_dependentes.png)
![Excel de resultado (dados de teste)](excel_dependentes.png)

## Regras de busca

O campo de busca aceita 28 caracteres: busca pelos 28 primeiros; o nome do sistema (30 caracteres) precisa ser idêntico nos 30 primeiros. Vários registros com o mesmo nome: filtra pela Filial (Branch começa com a Filial) e depois pela Data Admissão; se ainda houver mais de um → Falha · vários na mesma filial. Mesma Registration em várias filiais (roxo = transferência antiga, verde = ativo) → **Verificação manual · funcionário transferido**, nada é importado nem alterado. Registro único mas filial ≠ Filial da planilha → **Verificação manual · filial divergente**.

## Importação F11

Dependentes Importados → sucesso, segue para a manutenção; Já existem dependentes → só manutenção (conferência); Não existem dependentes → Falha · sem dependentes para importar (verificar a origem com o RH); outros NÃO Importados → Falha.

## Regras de manutenção

O parentesco (Kinship) manda e não é alterado: C - Spouse/Partner → eSoc 01; F - Child → 03; E - Stepchild → 02; P - Father/Mother → 02; O - Aggregated/Others → 02 (e IT Dep. Type = Not Dependent, Fam.Al = Not Dependent). Fam.Al só para filhos (F): menos de 14 anos → 2 - Up to 14; 14 anos ou mais (inclusive no aniversário) → 3 - Not Dependent. Valores já corretos não são mexidos; se tudo estiver certo, fecha (Close) sem Confirm.

**Casos sensíveis ficam para verificação manual e o script não altera**: Fam.Al = No Age Limit (exige comprovante de deficiência), Disab Dep preenchido (dependente com deficiência), parentesco vazio ou desconhecido, data de nascimento inválida, menos dependentes na tela do que o F11 importou.

## O que acontece quando trava

Em janela desconhecida, tempo esgotado (sem janela após F11, Branch não abriu, não entrou na manutenção após OK, Confirm sem resposta) ou falha ao preencher, o script só clica em Exit page / Cancel / Fechar / Close / OK para fechar a tela (nunca Confirm / Save, então nada fica salvo pela metade), marca o funcionário como "a confirmar" e segue. No fim de cada lote tenta de novo uma vez; se ainda falhar aparece "Pulado" na planilha. Só para de verdade (cartão "Parou") se 8 tentativas seguidas não voltarem à lista ou 3 buscas seguidas derem erro.

## Registro bloqueado por outro usuário

Após Confirm aparece The record number … of File SRA is blocked by another User … User name: xxx: outra pessoa está com o cadastro aberto em outro módulo (ex.: PONA040). O script pula e tenta de novo no fim; se continuar bloqueado, peça para fechar e rode a linha de novo.

## Conferir

"Conferir" = roda de novo com as mesmas regras (o F11 avisa que já existem e cada dependente é conferido): se tudo estiver certo fecha sem salvar ("Sem alteração"); o que estiver errado é corrigido e salvo. A conferência gera planilha própria, sem sobrescrever a primeira rodada.

## Como ler a planilha

10 colunas bilíngues no fim: resultado (verde Sucesso / cinza Sem alteração / amarelo Verificação manual / vermelho Falha / roxo Pulado), tipo, motivo, nota, qtd. F11, dependentes na tela, conferidos, alterados, evidência (Registration, Branch), hora. Abas "总结 · Resumo" e "说明 · Legenda". Matrícula da planilha ≠ Registration da evidência: provavelmente transferência / matrícula antiga.

## Falhas comuns

Não encontrado: conferir a grafia do nome ou se o funcionário está cadastrado. Nome diferente: ver o nome do sistema no motivo. Filial inexistente: conferir o código. Sem dependentes: RH precisa cadastrar. Transferido / filial divergente: decidir o registro e tratar à mão. CPF do dependente inválido (A020STIPIR) ou campo obrigatório vazio (OBRIGAT, ex.: Gender): corrigir e salvar à mão.

## Velocidade

Cerca de 20–30 s por funcionário. 4 janelas ≈ 3–4× mais rápido; janelas demais deixam o servidor lento; recomendado 3–5.
