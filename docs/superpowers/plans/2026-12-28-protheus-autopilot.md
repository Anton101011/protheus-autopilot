# Protheus Autopilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One Windows exe ("Protheus 自动驾驶 / Protheus Autopilot") that runs the four existing Protheus batch flows (afastamento, dependentes, rescisao, transfer) with one shared engine, ≤ 5,000 lines, trilingual UI and manual, regression + screenshot acceptance, published as public repo `Anton101011/protheus-autopilot`.

**Architecture:** Shared engine (`engine/`: cdp, runner, queue, ai, xl, texts) + shared page library (`web/common.js`) + one plugin per flow (`tasks/<id>/`: `task.py`, `page.js`, `kb.*.md`). Three flows run on the autopilot Worker; transfer keeps its v2 scripts and logic verbatim and is hosted in its own UI page with "copy script" / "inject into browser".

**Tech Stack:** Python 3.12, ttkbootstrap 2.2.8, openpyxl, websocket-client, anthropic SDK, PyInstaller; browser JS (no build step); tests: pytest + headless Chrome via DevTools protocol, node --test + jsdom (transfer only).

**Spec:** `docs/superpowers/specs/2026-12-28-protheus-autopilot-design.md`

**Old sources (read-only, copy from):**
- `C:\Users\dongxu.ma\protheus-afastamento`, called A below;
- `C:\Users\dongxu.ma\protheus-dependentes`, called D;
- `C:\Users\dongxu.ma\protheus-transfer`, called T;
- `C:\Users\dongxu.ma\protheus-rescisao`, called R.

## Global Constraints
- Business rules of every flow unchanged. Transfer: v2 behaviour, steps, defaults, rules and scripts unchanged; only duplicated helpers may be swapped for `common.js` helpers of the same name, and only with T's jsdom tests passing before and after.
- Never click Confirm / Save / Calculate in recovery. Sensitive anomalies → 待人工确认, never modified.
- Repo must never contain:
  - real data: xlsx outside `tests/golden` and `tests/data`, generated js;
  - `default_url.txt`, or the Protheus cloud domain;
  - CPF-like 11-digit strings outside tests.

  `tools/guard.py` enforces this as the pre-commit hook and as a test.
- Line budget: `python tools/loc.py` (all `.py/.pyw/.js` outside `tests/`, `docs/`, `manual/out/`) ≤ 5,000. No line > 120 chars.
- UI languages: zh / pt / en; default follows the Windows UI language (`zh*`→zh, `pt*`→pt, else en).
- APPDIR `%APPDATA%\ProtheusAutopilot` (env `PA_APPDIR` overrides); profiles `APPDIR\profiles\<task>_w<k>`; CDP port base 9500 + k.
- Results go to a copy `<stem>_resultado.xlsx` (check mode: `<stem>_复核_resultado.xlsx`), never the source file.
- Log in in English; `ready()` false otherwise.
- Commit after each task with trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus
1. **A window disconnects mid-chunk.** Its unfinished rows go back to the queue head; no row is processed twice. Pinned in Task 6 `test_release_returns_unfinished`.
2. **Excel with an unknown or ambiguous header.** The UI shows "unrecognised file" with the expected headers; nothing starts. Pinned in Task 3 `test_detect_none`.
3. **The source xlsx is open in Excel during writeback.** The writeback raises `PermissionError`; the UI keeps the results and retries on the next autosave. Pinned in Task 3 `test_writeback_locked`.
4. **Afastamento: one employee with several rows.** The rows always land in the same chunk. Pinned in Task 6 `test_units_keep_employee`.
5. **Language switch while running.** Cards re-render; workers are not restarted. Pinned in Task 8 `test_switch_lang_keeps_workers`.

---

### Task 1: Repo skeleton, engine copy, guard, loc

**Files:**
- Create: `engine/__init__.py`, `engine/cdp.py` (A/cdp.py verbatim), `engine/runner.py` (A/runner.py verbatim for now)
- Create: `tools/guard.py`, `tools/loc.py`, `.githooks/pre-commit`, `requirements.txt`, `pytest.ini`
- Test: `tests/test_cdp.py`, `tests/test_runner.py` (A's, imports changed to `engine.`), `tests/test_guard.py`, `tests/fixture.html` (A's)

**Interfaces:**
- Produces:
  - `guard.scan(paths: list[str]) -> list[str]`: returns violations as `"path: reason"`.
  - `loc.count(root='.') -> (total: int, per_file: dict[str, int], long_lines: list[str])`.

- [ ] Step 1: Write `tests/test_guard.py`. `scan` flags each of these:
  - `x.xlsx`
  - `default_url.txt`
  - a file containing the Protheus cloud host (built from parts in the test)
  - a file containing an 11-digit number outside `tests/`

  It does not flag `tests/golden/a.xlsx`. Also: `test_repo_clean` runs `scan(git ls-files)` and expects `[]`.
- [ ] Step 2: Run `python -m pytest tests -q`. Expected: guard tests FAIL (module missing); cdp and runner pass.
- [ ] Step 3: Implement `tools/guard.py`. Its CLI mode scans `git diff --cached --name-only` and exits 1 on violations. Implement `tools/loc.py`, which prints the total and the long lines. `.githooks/pre-commit` runs `python tools/guard.py`. Run `git config core.hooksPath .githooks`.
- [ ] Step 4: `python -m pytest tests -q` → all pass. `python tools/loc.py` prints a total.
- [ ] Step 5: Commit `chore: skeleton, engine, guard, loc`.

### Task 2: `web/common.js`: shared page library

**Files:**
- Create: `web/common.js`
- Test: `tests/test_common_js.py`, `tests/pages/common.html`, `tests/jsh.py` (helper: start headless Chrome via `engine.cdp.Tab.launch(..., headless=True)`, load a page, inject JS, `ev(js)`, `shot(path)` via `Page.captureScreenshot`)

**Interfaces:**
- Produces, global object `PA` inside the generated IIFE. The names are taken from D/dep_template.js and A/afast_template.js; where they differ, use D's semantics:
  - `PA.sleep(ms)`, `PA.txt(el)`, `PA.norm(s)`, `PA.deepAll(root?)`, `PA.visible(el)`, `PA.leafDialogs()`, `PA.buttonIn(root, re)`, `PA.inner(btn)`, `PA.clickEl(el)`, `PA.dbl(el)`, `PA.key(el, key)`, `PA.waitFor(fn, ms, step=200)`, `PA.idle()` (no `wa-dialog[blocked]` on the active leaf).
  - `PA.T(zh, pt, en)`: uses `/*__LANG__*/'zh'`.
  - `PA.store(name, ns) -> {results: Map, persist(), clear()}`: localStorage key `name + ns`.
  - `PA.recover({isHome: () => bool, keep: (dlg) => bool}) -> Promise<bool>`: D's algorithm, with SAFE order `[/^exit page$/i, /^(cancel|cancelar)$/i, /^fechar$/i, /^close$/i, /^ok$/i]`, max 8 tries.
  - `PA.api({ctl, start, targets, results, ready, json, summary, extra}) -> window.__a`. It builds `progress()` returning `{running, cur, n, done, fin: number[], counts, retry: number[]}` and `stop()`.

- [ ] Step 1: Tests:
  - `test_recover_clicks_safe_only`: on a page with a dialog [Confirm, Cancel], only Cancel is clicked.
  - `test_recover_priority`: with two stacked dialogs [Close] and [Exit page, Save], Exit page first, then Close; Save never.
  - `test_recover_home_noop`: on the home page nothing is clicked.
  - `test_store_ns`: two namespaces are isolated.
  - `test_progress_shape`: has keys `running, cur, n, done, fin, counts, retry`.
  - `test_T`: the three languages.
- [ ] Step 2: Run; expect FAIL.
- [ ] Step 3: Implement `common.js` by lifting the functions from D/dep_template.js (lines that define them) and A's equivalents; one definition each.
- [ ] Step 4: Run; PASS.
- [ ] Step 5: Commit `feat: shared page library`.

### Task 3: Plugin contract, detection, Excel helpers

**Files:**
- Create: `tasks/__init__.py`, `engine/xl.py`
- Test: `tests/test_tasks.py`

**Interfaces:**
- Produces: every `tasks/<id>/task.py` module exposes:
  ```
  ID: str; NAME: dict[lang,str]; PAGE: str; MODES: list[str]  # first is default
  PARALLEL: bool                      # transfer/rescisao False
  NEED: list[str]                     # header names shown when not recognised
  match(header: list[str]) -> bool
  read(xlsx: Path) -> list[dict]      # each target has 'row': int and 'key': str (employee)
  script(targets, mode, lang, ns) -> str   # common.js + page.js, placeholders replaced
  cmd(mode, rows: list[int]) -> str
  writeback(xlsx: Path, res: dict[int, dict], mode: str, lang: str, out: Path) -> dict[str,int]  # counts
  ```
- `tasks.ALL` (ordered: afastamento, dependentes, rescisao, transfer).
- `tasks.detect(xlsx) -> module | None`: reads the first 3 rows of every sheet and returns the single matching task.
- `tasks.bundle(task_dir, lang, ns, **ph) -> str`: concatenates `web/common.js` and `page.js` and replaces placeholders `/*__TARGETS__*/[]`, `'/*__NS__*/'`, `/*__LANG__*/'zh'`, plus any extra placeholders given in `ph`.
- `xl.header_map(ws, names: dict[str, tuple[str,...]], max_rows=3) -> (header_row, {key: col})`.
- `xl.result_cols(ws, header_row, headers: list[str]) -> first_col` (reuses existing result columns or appends).
- `xl.paint(cell, hex)`.
- `xl.sheet(wb, name, head, rows, widths)`.
- `xl.save_copy(src, out, fn)`: copies, calls `fn(wb)`, saves; raises `PermissionError` unchanged.

- [ ] Step 1: Tests:
  - `test_detect_each`: four fake xlsx built in tmp with each flow's header; each maps to its task.
  - `test_detect_none`: header `['foo']` → None.
  - `test_writeback_locked`: `save_copy` onto an open file raises `PermissionError`. Simulate by opening `out` with exclusive `msvcrt.locking`.
- [ ] Step 2: FAIL.
- [ ] Step 3: Implement. Add placeholder modules so `detect` works; each one's `match` is copied from its old reader:
  - A `read_xlsx`: sheet `Lançamentos` with A.COLS;
  - D `build.COLUMNS`;
  - T `NEED`;
  - R: header with Filial / Matricula / Nome.
- [ ] Step 4: PASS.
- [ ] Step 5: Commit.

### Task 4: Dependentes plugin (with golden)

**Files:**
- Create: `tasks/dependentes/task.py`, `tasks/dependentes/page.js` (D/dep_template.js minus helpers now in common.js; `window.__a = PA.api(...)`), `tasks/dependentes/kb.zh.md|kb.pt.md|kb.en.md` (from D/kb/kb.md; add English)
- Create: `tests/golden/make_golden.py` (runs only when old repos exist; writes `tests/golden/<id>_in.xlsx`, `<id>_res.json`, `<id>_out.xlsx` from fake data through the OLD code), `tests/xlcmp.py` (`same(a, b) -> list[str]`: diffs of value + fill rgb per cell, all sheets)
- Test: `tests/test_dependentes.py`, `tests/pages/dependentes.html` (D/tests/fixture.html)

**Interfaces:**
- Consumes: Task 2 `PA.*`, Task 3 contract, `xl.*`.
- `writeback` is D/writeback.py `apply` + `write_legend` + `write_summary` ported onto `xl` helpers. The behaviour and every string are kept, including `RESULT['中断'] = ('跳过 · Pulado', 'E4DFEC')`.

- [ ] Step 1: Run `python tests/golden/make_golden.py dependentes`. Fake input: 6 people, all result kinds (成功 新导入, 成功 已更新, 无需处理, 待人工确认 调岗, 失败, 待确认/跳过). Commit the golden files.
- [ ] Step 2: Tests:
  - `test_golden`: `xlcmp.same(new writeback output, golden_out) == []`.
  - `test_read`: target count and the `row` / `key` fields.
  - `test_cmd`: the `start({rows:[..], importar:true, tecla:'F11', manutencao:true})` string for run mode; check mode as in D.
  - D's fixture tests ported:
    - `test_resume`
    - `test_ns_isolated`
    - `test_recover_branch_cancel`: expects clicks `['Cancel']`.
    - `test_recover_maint`: expects `['Close','Exit page']`.
    - `test_list_noop`
  - `test_sensitive_untouched`: a row with No Age Limit ends 待人工确认 and has no maintenance writes.
- [ ] Step 3: FAIL.
- [ ] Step 4: Implement.
- [ ] Step 5: PASS.
- [ ] Step 6: Commit.

### Task 5: Afastamento plugin (with golden)

**Files:**
- Create: `tasks/afastamento/task.py` (A/afast_core read/build/parse/summarize/writeback, minus split/seed/cmd that the engine owns), `tasks/afastamento/page.js` (A/afast_template.js on `PA`), `kb.zh|pt|en.md` (from A/kb/kb.md)
- Test: `tests/test_afastamento.py`, `tests/pages/afastamento.html` (A/tests/fixture.html). Port A's `test_core.py` and the `.mjs` tests: `test_js`, `test_ns`, `test_overlap`, `test_progress`. Rewrite them as Python tests via `jsh`, keeping every assertion.

- [ ] Step 1: Golden: `make_golden.py afastamento`. Fake input has 8 rows: ok, exists, overlap, fail, a check-mode diff, a check-mode missing, and one employee with 2 rows.
- [ ] Step 2: Tests: `test_golden` (run and check outputs), the ported tests, `test_cmd_rows`.
- [ ] Step 3: FAIL.
- [ ] Step 4: Implement.
- [ ] Step 5: PASS.
- [ ] Step 6: Commit.

### Task 6: Shared queue + Worker integration

**Files:**
- Create: `engine/queue.py`
- Modify: `engine/runner.py`
  - New optional `queue` and `cmd_for(rows) -> str` arguments.
  - When the page is idle and armed: `rows = queue.take(k)`, evaluate `cmd_for(rows)`. When the chunk ends: `queue.finish(k, set(progress['fin']))`, then take the next chunk.
  - `take` returns None → state `done`.
  - On browser closed or disconnect: `queue.release(k, fin)`.
  - Without a queue, the old behaviour is unchanged.
- Test: `tests/test_queue.py`, `tests/test_runner.py` (add one queue test on the fixture page with 2 headless workers)

**Interfaces:**
- `Queue(units: list[list[int]], size: int = 5)`: a unit is all rows of one employee (from `target['key']`); chunks are built from whole units.
- `take(k) -> list[int] | None`.
- `finish(k, fin: set[int])`: rows of k's chunk that are not in `fin` are pushed to the head once (`requeued` set). Rows not finished the second time are dropped as left-over.
- `release(k, fin)`: same as finish, but without the once-limit.
- `left() -> int`.
- `state() -> dict` and `Queue.load(d)`: JSON round-trip for `session.json`.
- Thread-safe (`threading.Lock`).

- [ ] Step 1: Tests:
  - `test_no_dup_no_loss`: 3 threads take/finish 20 rows → union == all, no overlap.
  - `test_units_keep_employee`.
  - `test_release_returns_unfinished`.
  - `test_state_roundtrip`.
  - `test_runner_queue_two_windows`: fixture page, 2 workers, 10 rows → each row processed once.
- [ ] Step 2: FAIL.
- [ ] Step 3: Implement.
- [ ] Step 4: PASS.
- [ ] Step 5: Commit.

### Task 7: Rescisão plugin

**Files:**
- Create: `tasks/rescisao/task.py`, `tasks/rescisao/page.js` (R/run_template.js logic on `PA`; `start({rows, dry})`, `ready()` = tick grid with Registration header present), `kb.*.md` (from R's three manuals)
- Test: `tests/test_rescisao.py`, `tests/pages/rescisao.html` (virtualised `wa-tgrid` with Registration / Name / Branch columns, `div.image-cell` lbno/lbok background, PageDown on `.horizontal-scroll` scrolls; select-then-double-click toggles)

**Interfaces:**
- `writeback` (new; R had CSV only) adds `结果 · Resultado`, `说明 · Detalhe`, `时间 · Hora` columns. Statuses keep R's values with pt translation and fills:
  - ✅ C6EFCE: ticked or already ticked;
  - ❌ FFC7CE: not found or branch/name mismatch;
  - ➖ D9D9D9: dry-run would tick.

  It also adds a `总结 · Resumo` sheet.
- `MODES = ['tick', 'dry']`. `PARALLEL = False`. Never clicks Calculate; never unticks.

- [ ] Step 1: Tests:
  - `test_tick_found_across_pages`;
  - `test_mismatch_not_ticked`;
  - `test_already_ticked_kept`;
  - `test_dry_no_clicks`;
  - `test_never_untick` (a ticked row that is not in the list stays ticked);
  - `test_no_calculate_click`;
  - `test_writeback_all_rows`: every result row is present in the Excel, with the right colour.
- [ ] Step 2: FAIL.
- [ ] Step 3: Implement.
- [ ] Step 4: PASS.
- [ ] Step 5: Commit.

### Task 8: Transfer plugin (v2 verbatim)

**Files:**
- Create: `tasks/transfer/` with T's `transfer_core.py` (as `core.py`), `settings.py` (FILE → `APPDIR/transfer_settings.json`), and the JS files `common.js` (as `t_common.js`), `tick_template.js`, `go.js`, `fill_template.js`, `autoyes.js`, `submit.js`, `run.js`, `verify_template.js`. Also `task.py` (contract: `match`, `read` = `core.load_xlsx`, `PARALLEL=False`; `script`/`cmd` unused) and `kb.*.md` (from T/manual.py text).
- Test: copy T/tests (`test_core.py`, `test_settings.py`, `conftest.py`, `fixtures.py`, `js/*.mjs`, `js/package.json`); fix only import paths.

**Interfaces:**
- Consumes nothing new. The only allowed JS change: in `t_common.js`, replace helpers whose names and bodies match `web/common.js` (`sleep`, `txt`, `deepAll`, `vis`), and only if `node --test` passes before and after the swap. If any test fails, revert that swap.
- `manual.py` and `export_docx` are dropped (spec §7/§10).

- [ ] Step 1: Copy the files; run `python -m pytest tests/transfer -q` and `cd tests/transfer/js && npm i && node --test` → PASS (baseline).
- [ ] Step 2: Do the helper swaps one at a time and re-run the tests after each.
- [ ] Step 3: Commit `feat: transfer plugin (v2 verbatim)`.

### Task 9: Unified UI + AI + texts

**Files:**
- Create: `app.pyw`, `engine/texts.py`, `engine/ai.py` (A/ai.py; `KB` = all `tasks/*/kb.<lang>.md`; `row_context(q, res, data)` with D's semantics; system prompt says never to advise changing sensitive cases), `ui/transfer_page.py` (T/app.pyw left pane + cfg tab, re-skinned; adds an "注入到浏览器 · Injetar · Inject" button per script that evaluates it in the task's own CDP tab, port 9500+0)
- Test: `tests/test_ui.py` (Tk harness with `PA_APPDIR` = tmp), `tests/test_ai.py` (A's, adapted)

**Interfaces:**
- `app.pyw` layout follows A/app.pyw v8.1:
  - navy header with the task name, language menu (zh/pt/en) and ⚙ / ? / 💬;
  - left: file picker → detected task, mode, windows (1–6, locked to 1 when `PARALLEL=False`), range (from / to / limit / rows), browser;
  - centre: worker cards (2 columns when there are 3 or more windows);
  - bottom: summary bar with "汇总 Excel" and autosave every 180 s.
- For the transfer task the centre shows `ui/transfer_page.TransferPage(parent, app)` instead of cards.
- `--selftest <dir>`: detects 4 fake files, builds every script, runs writeback for each, checks browsers + KB, and writes `selftest.txt` with `OK ...`.
- Tests:
  - `test_switch_lang_keeps_workers`;
  - `test_detect_updates_header`;
  - `test_parallel_locked`;
  - `test_selftest_ok`;
  - `test_texts_complete`: every TX key has zh, pt and en.

- [ ] Step 1: Tests → FAIL.
- [ ] Step 2: Implement.
- [ ] Step 3: PASS. Then check by hand: launch the app, make sure nothing overflows at 1280×800.
- [ ] Step 4: Commit.

### Task 10: Trilingual manual

**Files:**
- Create: `manual/make.py` (A/manual/make.py style: one self-contained HTML per language from `manual/intro.<lang>.md` + `tasks/*/kb.<lang>.md` + `docs/acceptance/img/*.png` embedded as base64), `manual/intro.zh|pt|en.md`
- Test: `tests/test_manual.py`: three files are generated; every status label in `texts.TX` appears; no Protheus host and no 11-digit numbers.

- [ ] Step 1: Test → FAIL.
- [ ] Step 2: Implement.
- [ ] Step 3: PASS.
- [ ] Step 4: Commit.

### Task 11: Screenshot acceptance + report

**Files:**
- Create: `tools/shots.py`. It produces UI shots (`PIL.ImageGrab` of the Tk window) for each language × these states:
  1. empty
  2. detected
  3. 4 running cards (fake workers fed by the fixture pages)
  4. skipped / stalled
  5. transfer page
  6. done
  7. AI panel
  8. settings

  It also takes fixture-page shots via `jsh.shot` (1–2 per flow), output-Excel shots (first 15 rows of each result sheet drawn to PNG with PIL, values + fills), and the exe selftest shot.
- Create: `docs/acceptance/REPORT.md`, `docs/acceptance/img/`
- Test: `tools/shots.py --check` fails if any expected png is missing or smaller than 10 KB.

- [ ] Step 1: Run `python tools/shots.py`. Look at every image (Read) and fix the UI until none is clipped, overlapping or untranslated.
- [ ] Step 2: Write REPORT.md:
  - a table with one row per acceptance item: spec ref, test name / screenshot, result;
  - the pytest and node output;
  - the `loc.py` total vs 5,000;
  - the guard result.
- [ ] Step 3: `python -m pytest -q` + `node --test` + `python tools/loc.py` + `python tools/guard.py --all` → all green, total ≤ 5,000.
- [ ] Step 4: Commit.

### Task 12: Build, install, publish

**Files:**
- Create: `build_exe.py` (D's, with name `ProtheusAutopilot`; add-data `web/`, `tasks/`, `manual/out/`, icons, `default_url.txt` if present), `make_icon.py` (D's, new glyph), `README.md` (trilingual short)
- Modify: none in old repos except README banner lines (T and A: "Merged into protheus-autopilot → link")

- [ ] Step 1: `python manual/make.py && python build_exe.py` → `dist\ProtheusAutopilot.exe`; `dist\ProtheusAutopilot.exe --selftest %TEMP%\pa_st` → `selftest.txt` starts with `OK`. If you get "Permission denied", wait 20 s (antivirus) and retry.
- [ ] Step 2: Copy to `Desktop\ProtheusAutopilot\` with `manual_{zh,pt,en}.html`; create the shortcut `Desktop\Protheus 自动驾驶.lnk`.
- [ ] Step 3: `python tools/guard.py --all` → clean. Then `gh repo create Anton101011/protheus-autopilot --public --source . --push`.
- [ ] Step 4: `gh release create v1.0.0 dist/ProtheusAutopilot.exe manual/out/*.html` with trilingual notes.
- [ ] Step 5: Add the banner commit to A and T, then push.

### Task 13: Real-system pilot (needs the user logged in)

- [ ] For each flow, run the safest mode on 2–3 people, with the user present:
  - dependentes: check mode on the December file;
  - afastamento: check mode;
  - rescisao: dry run, then tick 2 people and close the page without Calculate;
  - transfer: tick step only, then Cancel.
- [ ] Keep the screenshots locally in `Downloads\autopilot_piloto\` (never committed). Add a one-line result per flow to REPORT.md.
