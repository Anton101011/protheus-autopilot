# 验收报告 · Protheus 自动驾驶 v2（网页界面）

日期 2026-12-28。截图和测试都用**假数据**（姓名 `TESTE` / `DEMO` / `PESSOA`，工号 9xxxxx / 1001xx），里面没有真实员工、CPF 或 Protheus 网址。
重新生成：
- `python -m tests.shots`：截图
- `python -m tests.shots --check`：检查截图齐全
- `python -m pytest -q`：回归测试
- `python tools/loc.py --v2`：代码量

## 结论

| 项目 | 结果 |
|---|---|
| 回归测试 | ✅ 208 passed（pytest，含 node / jsdom 脚本测试、无界面 Chrome 网页界面测试） |
| AI 黄金测试集 | ✅ 35 题全部通过（检索命中正确章节；无关问题不调用 AI） |
| 截图验收 | ✅ 33 张界面截图（3 语言 × 11 个画面）+ 3 张假页面 + 4 张 Excel + 自检，全部看过（`--check`：missing / too small: none） |
| 防泄露 | ✅ `python tools/guard.py --all` → guard: clean |
| 代码量 §8 | ❌ 没达到目标：重写部分 2,463 行，是 v1 的 121%（目标 ≤ 50% = 1,019）。**2026-12-28 你决定：不砍功能，代码量保持现状。** 见下面「代码量」 |
| 真实系统试跑 | ⏳ 要你登录后做 |

## v2 新增的测试

| 规格要求 | 测试 | 结果 |
|---|---|---|
| 一个任务一个 Job：范围、开窗口、续跑、自动写回、会话、多任务互不干扰 | `test_jobs.py`（8 个） | ✅ |
| 调动 B 模式：等你过滤 → 只有在勾选页且人对得上才注入 → 跑 → Transfer of Processes 等人 → 弹窗停下 → 继续 → 核查 → 写回 → 下一组 | `test_transfer_job.py`（12 个，假页面） | ✅ |
| 调动：浏览器被关 → 这组退回队列；已 ✅ 的人不再提交；跳过 / 暂停 | `test_transfer_job.py` | ✅ |
| 调动：没载名单时设置框也拿得到规则（否则保存会清空规则） | `test_empty_state_still_carries_rules` | ✅ |
| 历史库：运行 / 每行结果 / 汇总 / 快照 / AI 回答 / 提示词版本 | `test_history.py` | ✅ |
| 脱敏：姓名、CPF、CID、6 位工号 → 代号，回答换回 | `test_history::test_mask_roundtrip_hides_everything`、`test_api::test_ask_masks_and_gates` | ✅ |
| AI：标出处 [K#]/[D#]；无关问题不调用 AI | `test_ai_golden.py`（35 题）、`test_api::test_ask_masks_and_gates` | ✅ |
| 接口：错误一律是代码（界面翻译）、规则经剪贴板导入导出 | `test_api.py`（8 个） | ✅ |
| 网页外壳：侧边栏、任务卡片、调动等你过滤、AI 抽屉读当前页面、三语、不用 emoji 当图标、设置保存 | `test_web_ui.py`（10 个，参数化后 12 项） | ✅ |
| 看板 4 张图、筛选重新取数、导出参数、快照 → 历史 → 打开、历史下钻 / 搜索、提示词版本切换 | `test_web_views.py`（8 个） | ✅ |
| 时间段按本地日期（巴西晚上 9 点后 UTC 已是明天） | `test_period_uses_local_date` | ✅ |

v1 的业务测试全部保留并通过：写回逐格一致、页面脚本、jsdom、队列、runner、手册、防泄露。

## 截图

### 网页界面 · 3 种语言 × 11 个画面

| 画面 | 中文 | Português | English |
|---|---|---|---|
| 刚打开 | ![](img/ui_zh_empty.png) | ![](img/ui_pt_empty.png) | ![](img/ui_en_empty.png) |
| 4 个窗口在跑 | ![](img/ui_zh_running.png) | ![](img/ui_pt_running.png) | ![](img/ui_en_running.png) |
| 有窗口卡住 / 等登录 | ![](img/ui_zh_stalled.png) | ![](img/ui_pt_stalled.png) | ![](img/ui_en_stalled.png) |
| 全部完成 | ![](img/ui_zh_done.png) | ![](img/ui_pt_done.png) | ![](img/ui_en_done.png) |
| 调动：等你过滤 | ![](img/ui_zh_transfer.png) | ![](img/ui_pt_transfer.png) | ![](img/ui_en_transfer.png) |
| 调动：等你填 Transfer of Processes | ![](img/ui_zh_transfer_top.png) | ![](img/ui_pt_transfer_top.png) | ![](img/ui_en_transfer_top.png) |
| 看板 | ![](img/ui_zh_dashboard.png) | ![](img/ui_pt_dashboard.png) | ![](img/ui_en_dashboard.png) |
| 历史记录 | ![](img/ui_zh_history.png) | ![](img/ui_pt_history.png) | ![](img/ui_en_history.png) |
| 提示词 | ![](img/ui_zh_prompts.png) | ![](img/ui_pt_prompts.png) | ![](img/ui_en_prompts.png) |
| AI 助手 | ![](img/ui_zh_ai.png) | ![](img/ui_pt_ai.png) | ![](img/ui_en_ai.png) |
| 设置 → 批量调动 | ![](img/ui_zh_settings.png) | ![](img/ui_pt_settings.png) | ![](img/ui_en_settings.png) |

界面截图用的是无界面 Chrome，加载和 exe 里同一套 `ui/` 文件，后端接口换成假接口 `tests/ui_fake.js`。所以 AI 的回答是假 AI 给的，只用来看排版。

### 假页面、输出 Excel、自检

| 请假：遇到未知代码弹窗 → 只点 Close → 跳过 | 家属：维护完 eSoc / Fam.Al | 离职：跨页勾选，分支不符的不勾 |
|---|---|---|
| ![](img/page_afastamento.png) | ![](img/page_dependentes.png) | ![](img/page_rescisao.png) |

![](img/excel_afastamento.png)
![](img/excel_dependentes.png)
![](img/excel_rescisao.png)
![](img/excel_transfer.png)
![](img/selftest.png)

真实 exe 窗口（打包后的 `ProtheusAutopilot.exe`，临时数据目录，用 PrintWindow 只截这个窗口）：

![](img/exe_window.png)

## 截图验收和自测中发现并修好的问题

| 问题 | 修法 | 回归测试 |
|---|---|---|
| 调动没载名单时，设置框里的弹窗规则是空的，点保存会**把规则清空** | 空状态也带上配置 | `test_empty_state_still_carries_rules` |
| 上次停在看板 / 历史 / 提示词，重开时界面起不来（`views.js` 还没加载就开始画） | 等页面加载完再启动 | `test_data_views_boot_when_remembered[×3]` |
| 看板「今天」用的是 UTC 日期，巴西晚上 9 点以后会变成明天 | 按本地日期 | `test_period_uses_local_date` |
| 看板只取一次数，跑完一批回来数字不变 | 每次进看板重新取 | `test_dashboard_refetches_when_revisited` |
| 设置框切页会丢掉另一页没保存的修改 | 三页同时在，只切显示，保存一次写全部 | `test_settings_dialog_saves` |
| 手册里写了「今天」后，「今天天气怎么样」被当成相关问题 | 「今天 / 昨天 / 明天 / 现在 / 一下」不算相关依据 | `test_ai_golden`（天气题） |
| **打包后的 exe 偶尔起不来（窗口是空白）**：pywebview 找接口时会递归进 Api 的所有公开属性（包括 window 里的原生对象），偶尔卡住，网页一直等不到接口；5 次里只成功 1～2 次 | Api 只把网页要用的 15 个方法交给 pywebview（`__dir__`），也就不再把历史库等内部对象暴露给网页 | `test_api::test_pywebview_sees_only_methods`；修好后真实 exe 连开 5 次 5 次正常 |
| exe 里左上角图标是裂的（`../icon.png` 在 ui/ 外面） | 图标放进 ui/ | `test_index_assets_inside_ui` |
| 如果 pywebviewready 先发、界面后注册监听，界面不会启动 | 启动时先看接口在不在 | `test_boots_when_pywebview_ready_already_fired` |
| 环形图标签被裁、堆叠柱每一段都是圆角、表头数字列没右对齐、表格里 ⚠ 图标没定大小 | 调半径 / 只有最上一段圆角 / 数字列表头右对齐 / 图标 14px | 截图 |

## 代码量（§8）：没达标；决定：保持现状（不砍功能）

`python tools/loc.py --v2`，口径按设计 §8：统计 .py / .js / .html / .css，不含 `ui/vendor/`。每行 ≤ 160 字符，没有为了凑行数把代码挤在一行里。超长行已经折开，折行前后 33 个画面的页面 HTML 一字不差。

| 组 | 行数 | 说明 |
|---|---|---|
| v1 被替换的界面和调度部分（基线） | 2,038 | app.pyw、ui/transfer_page.py、texts.py、runner、queue、cdp、xl、tasks/__init__、build_exe、make_icon、manual/make |
| **v2 同样功能的部分** | **2,463（121%）** | 目标 ≤ 1,019（50%） |
| 　其中保留没动的 runner / queue / cdp / xl | 404 | |
| 　jobs.py（一个任务一个 Job：续跑、自动写回、会话） | 321 | |
| 　transfer_job.py（调动 B 模式：等过滤 → 自动跑 → 核查 → 写回） | 398 | v1 没有这个能力，是这次新加的自动化 |
| 　api.py（界面接口，不含新功能方法） | 262 | |
| 　ui/index.html + app.css + app.js + i18n.js | 33 + 135 + 419 + 217 | |
| 　app.py、tasks/__init__、build_exe、make_icon、manual/make | 274 | |
| 新功能（单独统计） | 511 | history.py 134、mask.py 57、views.js 225、api.py 里的看板 / 历史 / 导出 / 快照 / AI / 提示词方法 95 |

另外，v1 口径（整个仓库对比 4 个旧工具，`python tools/loc.py`）：6,764 行，是 7,171 的 94%。v1 交付时是 81%，增加的部分就是上面的新功能。

为什么差这么多：
- 50% 的目标是在设计阶段定的。那时调动 B 模式（transfer_job.py，398 行）还没写，它相当于把原来人工做的「复制脚本 → 粘贴 → 复制结果 → 粘贴」变成自动的。
- 新界面多了三语文字表（i18n.js，217 行），v1 的 texts.py 已经算在基线里。还多了很多状态和动作：多任务同时跑、每个窗口的状态和按钮、调动每组的状态。
- 能删的冗余已经删了，只剩 `runner.close_browser` 一个函数只有测试在用（约 10 行）。

如果一定要到 50%，可以做的：
1. 把 jobs.py 和 transfer_job.py 的公共部分合并（会话存取、窗口连接、写回），估计 −120 行；
2. 把 api.py 的动作分发改成表驱动，估计 −60 行；
3. 界面文字表只留中文和葡语，英语按需再加，−70 行。

三项加起来大约 2,210 行，仍然在 100% 以上。要真正减半，只能砍功能：比如调动退回 v1 的手动粘贴模式，或者去掉多任务同时跑。所以这一项我标成没达标，等你决定。

## 真实系统试跑（待做，要你登录）

- 家属：12 月名单，用「复核」模式跑 2～3 人
- 请假：「复核」模式
- 离职：先试运行，再勾 2 人，然后关掉页面，不点 Calculate
- 调动（B 模式）：开 1 个窗口，粘贴过滤器，看工具认出勾选页、自动勾选，到 Transfer Data 之前点 Cancel
- 看板 / 历史：试跑写回之后，看板里能看到这几条

试跑的证据留在本机 `Downloads\autopilot_piloto\`，不上传。
