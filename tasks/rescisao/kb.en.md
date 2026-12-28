# Termination in Batches

On the Protheus **Supplemental Termination in Batches** page, ticks the employees of the Excel list (column A Filial, B Matricula, C Nome, header in row 1). **It only ticks: it never unticks and never clicks Calculate**. After ticking, you check and decide whether to click Calculate.

![Page (test data)](page_rescisao.png)
![Result Excel (test data)](excel_rescisao.png)

## Preparation

1. Log in to Protheus (English), open Supplemental Termination in Batches and filter the employees.
2. The table must be sorted by Registration ascending (the default).
3. In the tool choose the Excel → mode "Dry run (find only)" first; if the result looks right, run "Tick (no Calculate)".

Always 1 window: the whole table is paged by one window from top to bottom.

## How each person is found

The script goes to the smallest registration of the list and pages down screen by screen (PageDown), looking for the listed people on the current screen:

- Branch differs (Branch does not start with the Excel Filial) → ❌ skipped - branch differs, not ticked.
- Name differs (neither name is a prefix of the other) → ❌ skipped - name differs, not ticked.
- Already ticked → ✅ already ticked.
- Not ticked → click to select the row, double-click to tick, read back → ✅ ticked; wrong read-back → ❌ failed.
- In the gap between pages, missing within the screen range, or not seen by the end → ❌ not found.

## Result status

| Status | Meaning |
|---|---|
| ✅ Marcado (ticked) | ticked now |
| ✅ Já marcado (already ticked) | was ticked already, left alone |
| ➖ Simulação - encontrado (dry run - found) | found in the dry run, nothing clicked |
| ❌ Pulado - filial diferente (skipped - branch) | branch differs from the Excel, not ticked |
| ❌ Pulado - nome diferente (skipped - name) | name differs from the Excel, not ticked |
| ❌ Não encontrado (not found) | the registration is not in the table |
| ❌ Falha (failed) | not ticked; read the detail |

## Automatic stop

It stops by itself (card "Stopped") after 3 failures in a row or if the table is not sorted by Registration. On a rerun, ticked and already-ticked people are skipped; the rest (dry run, failed, not found) are processed again.

## Summary Excel

3 columns at the end of the sheet: 结果 · Resultado, 说明 · Detalhe, 时间 · Hora (green = ticked / grey = dry run / red = check) and the "总结 · Resumo" sheet. The original Excel does not change.

## After ticking

The tool never clicks Calculate. Check the ticked count and list on the page; only then click Calculate yourself. When in doubt, do not click: sort out the red rows first.
