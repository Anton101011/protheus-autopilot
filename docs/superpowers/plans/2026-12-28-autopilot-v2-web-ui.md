# Autopilot v2 网页界面 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 把 Tk 界面换成 pywebview 网页界面（风格 A），加多任务、调动 B 模式自动驾驶、历史 / 看板 / 导出 / 快照、带脱敏和出处的 AI 助手、提示词模块。

**Architecture:**
- Python 侧：
  - `engine/jobs.py`：一个任务一个 Job，从 `app.pyw` 搬出非界面逻辑；
  - `engine/transfer_job.py`：调动 B 模式；
  - `engine/api.py`：给界面用的 JS 接口；
  - `engine/history.py`：SQLite 历史库；
  - `engine/mask.py`：脱敏。
- 界面：`ui/` 下的纯 HTML / CSS / JS，每秒拉一次 `api.state()`。测试时用假 api，在无界面 Chrome 里跑。

**Tech Stack:** Python 3.12, pywebview 6 (WebView2), openpyxl, sqlite3, websocket-client, ECharts 5（离线）, pytest, 无界面 Chrome（engine/cdp.py）。

**Spec:** `docs/superpowers/specs/2026-12-28-autopilot-v2-web-ui-design.md`（同时继承 v1 spec 的约束）。

## Global Constraints
- v1 的安全约束全部有效：
  - 不点 Calculate、Transfer of Processes 的 Confirm、自救时的 Confirm / Save；
  - 敏感异常一律待人工确认；不认识的弹窗一律停下；
  - 不提交真实数据和网址；
  - 不出现 Windows 用户名路径，guard.py 检查。
- 业务 JS 只加只读状态接口；写回 Excel 逐格一致（golden 测试）。
- 写文件用 `newline='\n'`；每行 ≤ 160 字符。
- 重写部分 ≤ 1,019 行（v1 同功能 2,038 行），用 `tools/loc.py --v2` 统计。
- 发给 AI 的文本必须先经过 `mask.mask()`。
- 三语界面文字放 `ui/i18n.js`，zh / pt / en 必须齐全（测试检查）。

## Review Focus
1. 两个任务同时跑：各自的端口、配置目录、会话、自动写回互不串。
2. 调动：过滤做错（勾选表里没有这组的人）→ 一直等你，绝不注入运行。
3. 调动：脚本跑到一半浏览器关了 → 这组退回队列，`merge_result` 不重复计数。
4. 历史库被另一个实例锁住，或 Excel 被占用 → 稍后重试，不崩溃。
5. AI：问句含真实 CPF 或姓名 → 发出的文本里没有原值。

---

### Task 1: 调动脚本加只读状态接口
**Files:** Modify `tasks/transfer/run.js`, `tasks/transfer/verify_template.js`; Test `tests/transfer/js/*`（沿用 jsdom 测试的写法）。
- `__run.state()` → `{running, stage, group, halted: !!__y?.halted, top: !!dlgT(/^Transfer of Processes$/i)}`
- `__v.state()` → `{running, done, n}`
- [ ] 先写 jsdom 测试：运行前 running=false，运行中 stage 有值，结束 stage='done'；看到失败
- [ ] 实现 → 通过；`pytest tests/test_transfer_js.py -q` 全绿
- [ ] Commit

### Task 2: engine/jobs.py（从 app.pyw 搬出非界面逻辑）
**Interfaces（Produces）：**
- `Job(task, appdir, port_base, browsers, url, lang)`；
- `.load(xlsx)`、`.set(**opts)`（mode / win / from / to / limit / rows / browser）、`.start(arm=True)`、`.act(k, action)`（action：open / go / pause / resume / hide / show）；
- `.pause_all()`、`.write(final=False) -> (path, counts)`、`.tick()`（每秒调用：刷新计数、自动写回、存会话）；
- `.state() -> dict`、`.close()`、`.copy_part(k) -> str`、`.paste_part(k, text)`、`.log(k)`；
- 辅助函数 `units`、`merged`、`out_path`、`mmss` 从 `app.pyw` 原样搬过来。

步骤：
- [ ] `tests/test_jobs.py`：把 test_ui 里与界面无关的断言移过来（认流程、并行锁、未知文件、自动写回、会话续跑），另加：
  - 两个 Job（请假 9500、家属 9510）各自的会话文件和配置目录不同；
  - `state()` 的字段齐全。
- [ ] 实现 → 通过；Commit

### Task 3: engine/transfer_job.py（B 模式）
**Interfaces：**
- `TransferJob(appdir, port_base, browsers, url, lang)`：`.load(xlsx | pasted_text, start_row)`、`.set(win, skip, browser)`、`.start()`、`.act(k, action)`；
- action：open / go / pause / resume / continue / skip / refilter；
- `.verify(groups | regs | 'pending')`、`.redo(kinds, add, remove)`、`.write()`、`.state()`、`.tick()`、`.cfg`（规则 / 步骤，`settings.load / save`）；
- `.copy_script(g)`、`.paste_result(text)`。

内部：每个窗口一个线程 `GroupWorker(tab_factory, …)`。状态：connecting / login / need_filter / running / top / halted / verifying / done / paused / stalled。

- [ ] `tests/test_transfer_job.py`：用 FakeTab（`eval(js)` 按脚本返回预设状态序列）覆盖 spec §9 的 7 个场景，再加 Review Focus 第 2、3 条；看到失败
- [ ] 实现 → 通过；Commit

### Task 4: engine/history.py + engine/mask.py
**Interfaces：**
- `History(path)`：
  - `.save_run(task, xlsx, mode, started, ended, rows: [(row, key, code, tier, detail)]) -> run_id`（同一个 run_key 覆盖更新）；
  - `.runs(task=None, since=None, until=None, q=None)`、`.results(run_id | q)`；
  - `.summary(since, until, task=None) -> {kpi, daily, tiers, reasons, by_task}`；
  - `.snap_save / snaps / snap_get / snap_del`、`.answer_save / answers`；
  - `.prompts(module) / prompt_save(module, name, text) / prompt_versions / prompt_activate`。
- `mask.Masker()`：`.mask(text | obj) -> same type`、`.unmask(text)`；
  - 规则：CPF（11 位，含格式）、6 位工号、CID（A00～Z99，可带 .x）、已知姓名（从当前数据里的 name 字段取，全大写或首字母大写都匹配）。

步骤：
- [ ] 测试：
  - 往返；按时间段汇总；覆盖更新不重复；锁库重试；
  - 提示词版本；
  - mask 后不含原值，unmask 还原一致；
  - 看到失败
- [ ] 实现 → 通过；Commit

### Task 5: AI：整本手册 + 切句 + 拦截 + 出处 + 提示词 + 时间段汇总
**Modify** `engine/ai.py`：
- `chunks()` 增加按句子切；
- `context(task_id, q, view, data, facts) -> (ctx_text, sources)`：手册整份放入，出处按片编号 [K#] / [D#]；
- `gate(q, idx, view) -> bool`：问题和手册、数据都对不上时返回 False，不调用 AI；
- `system_prompt(lang, module_prompt)`。

**Create** `engine/prompts.json`（6 个模块的默认提示词）、`tests/ai_golden.json`（≥ 30 题，三语）、`tests/test_ai_golden.py`。

- [ ] golden 测试先跑，看到失败 → 实现 → 100% 通过；原 `test_ai.py` 保持全绿；Commit

### Task 6: engine/api.py + app.py，删 Tk
**Interfaces：**
- `Api`：
  - `state()`；
  - `act(task, action, args)`；
  - `pick(task)`：文件对话框，用 pywebview 的 `create_file_dialog`；
  - `paste_table()`、`settings_get / settings_set`；
  - `dashboard(filters)`、`history(filters)`、`export(kind, payload)`（xlsx / png / pdf）；
  - `snapshot(...)`、`ask(view, question, module)`；
  - `prompts(...)`、`open_manual()`、`clipboard(text)`。

`app.py`：
- pywebview 窗口，大小 1360×880、最小 1120×720，标题来自 i18n，加载 `ui/index.html`；
- 每秒 tick，在后台线程里跑；
- 关窗时调用 on_close（全部暂停、写回、存会话）；
- `--selftest` 原样保留。

删除 `app.pyw`、`ui/transfer_page.py`、`engine/texts.py`、`tests/test_ui.py`；requirements 去掉 ttkbootstrap，加 pywebview。

- [ ] `tests/test_api.py`：
  - state 包含 4 个任务；
  - act 分发到对应 Job；
  - ask 发出前经过 mask（用假的服务商记录收到的文本）；
  - export xlsx 能写出文件；
  - selftest 通过；
- [ ] 实现 → 通过；Commit

### Task 7: 界面外壳 ui/index.html + app.css + app.js + i18n.js
- 风格 A。`node`、`build` 都不需要。
- 模块：
  - `api()` 包装：有 `window.pywebview` 就用它，否则用假 api；
  - `render(state)`：侧边栏、任务页、窗口卡片、调动页、底栏、Toast；
  - 设置对话框：通用 / AI / 批量调动规则和步骤；
  - AI 抽屉。
- 每个视图通过 `view.ctx` 登记自己在显示什么。
- [ ] `tests/test_web_ui.py`：在无界面 Chrome 里加载 `ui/index.html?fake=1`，按 spec §9 的清单断言；看到失败 → 实现 → 通过；Commit

### Task 8: 看板 / 历史 / 提示词 views.js + ECharts + 导出 / 快照
- [ ] 测试：
  - 看板 4 张图都渲染出 canvas；
  - 筛选改变后重新请求；
  - 导出调用参数正确；
  - 快照保存后，在历史页能看到；
  - 提示词版本切换；
  - 看到失败 → 实现 → 通过；Commit

### Task 9: 打包、手册、截图、报告、代码量
- `build_exe.py`：收集 pywebview 和 ui/；
- `manual`：更新三语 intro 和 transfer kb，加入新功能说明和新截图；
- `tests/shots.py`：重写成网页截图（假 api）+ Excel + selftest；
- `tools/loc.py --v2`；`docs/acceptance/REPORT.md` 更新。
- [ ] 全部测试 + `guard --all` + `shots --check` + 打包 public exe 并 selftest + 真实打开窗口截图；Commit；推送分支

### Task 10: 最终审查 → 合并到 master → 推送 → 同步用户
