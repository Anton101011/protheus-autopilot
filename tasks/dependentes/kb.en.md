# Dependants

For each employee of the Excel list (header SRA or Nome do Colaborador, Filial, optional Data Admissão), on the Protheus **Dependants** page: search the name → select → F11 imports the dependants → Maintenance → Branch → fill eSoc Dp Tp and Fam.Al. D.C. from the Kinship → Confirm.

![Page (test data)](page_dependentes.png)
![Result Excel (test data)](excel_dependentes.png)

## Search rules

The search box takes 28 characters: it searches with the first 28; the system Name (30 characters) must match the first 30 exactly. Several records with the same name: filter by Filial (Branch starts with the Filial), then by Data Admissão; still more than one → Failed · several in the same branch. Same Registration in several branches (purple = old transfer record, green = active) → **Manual check · transferred employee**, nothing imported or changed. One record but branch ≠ Excel Filial → **Manual check · branch mismatch**.

## F11 import

Dependentes Importados → success, goes on to maintenance; Já existem dependentes → maintenance only (check); Não existem dependentes → Failed · nothing to import (ask HR to check the source); other NÃO Importados → Failed.

## Maintenance rules

Kinship is read-only and decides: C - Spouse/Partner → eSoc 01; F - Child → 03; E - Stepchild → 02; P - Father/Mother → 02; O - Aggregated/Others → 02 (and IT Dep. Type = Not Dependent, Fam.Al = Not Dependent). Fam.Al only for children (F): under 14 → 2 - Up to 14; 14 or older (birthday included) → 3 - Not Dependent. Values that are already right are not touched; if everything is right, the page is closed (Close) without Confirm.

**Sensitive cases are left for a manual check and never changed by the script**: Fam.Al = No Age Limit (needs proof of disability), Disab Dep filled (dependant with a disability), empty or unknown Kinship, unreadable date of birth, fewer dependants on the page than F11 imported.

## What happens when it gets stuck

On an unknown popup, a timeout (no popup after F11, no Branch window, no maintenance page after OK, Confirm without answer) or a failed edit, the script only clicks Exit page / Cancel / Fechar / Close / OK to close the screen (never Confirm / Save, so nothing is half-saved), marks the person "to confirm" and goes on. At the end of each batch it retries them once; if it still fails the Excel shows "Pulado" (skipped). It only really stops (card "Stopped") after 8 tries in a row cannot get back to the list, or 3 searches in a row fail.

## Record locked by another user

After Confirm: The record number … of File SRA is blocked by another User … User name: xxx — someone has the employee open in another module (e.g. PONA040). The script skips and retries at the end; if still locked, ask that colleague to close it and run the row again.

## Check

"Check" = run again with the same rules (F11 says they already exist, then each dependant is checked): if everything is right the page is closed without saving ("Sem alteração", no change); anything wrong is corrected and saved. The check writes its own Excel and does not overwrite the first run.

## Reading the result Excel

10 bilingual columns at the end: result (green success / grey no change / yellow manual check / red failed / purple skipped), type, reason, note, F11 count, dependants on page, checked, changed, evidence (Registration, Branch), time. Sheets "总结 · Resumo" and "说明 · Legenda". Excel Matrícula ≠ evidence Registration usually means a transfer / old registration.

## Common failures

Not found: check the spelling or whether the employee exists. Name differs: see the system name in the reason. Branch code missing: check the Filial. Nothing to import: HR must register the dependants. Transferred / branch mismatch: decide which record and handle it by hand. Dependant CPF invalid (A020STIPIR) or required field empty (OBRIGAT, e.g. Gender): fix and save by hand.

## Speed

About 20–30 s per employee. 4 windows ≈ 3–4× faster; too many windows slow the server down; 3–5 recommended.
