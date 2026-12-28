# 批量调动

按 Excel 名单批量做 Protheus 转岗（Personnel Management → **Transfers**，GPEA180）：自动 20 人一组，生成过滤器和一键脚本（勾选、填写、确认），逐个工号核查有没有转成功，结果写回 Excel（带中葡双语汇总）。和原来的 v2 一样**不是全自动**：每组由你过滤、启动，**Transfer of Processes 固定人工**。

![批量调动](ui_zh_transfer.png)

![结果 Excel（测试数据）](excel_transfer.png)

## 准备

名单 Excel 要有这些列：Matricula、CPF、Nome…、Filial PARA、Centro de custo PARA。点「选择 Excel」（或在 Excel 里连表头复制整张表，点「粘贴 Excel 表格（连表头复制）」）。程序校验工号 6 位、CPF 11 位、网点 / 成本中心不为空、没有重复；有问题会列出来问你要不要继续，这些人所在的组标 ⚠。每组的文件放在 桌面\Transfer_<名单名>\。

## 每一组怎么做

1. 选中一组 →「复制过滤器」→ Protheus Transfers 里粘贴到过滤表达式，进入勾选页。
2. 「复制一键脚本」→ 浏览器 F12 → Console → Ctrl+V → 回车；或者点「⚡ 注入到浏览器」直接在工具打开的浏览器里运行（第一次点会先打开浏览器让你登录）。脚本自动：勾选 → Confirm → 核对人数 → 填 Branch / CC / Dep. / Process → 有人报错就 Cancel、排除他、重来 → Confirm → 处理弹窗 → 报告 → Exit。
3. **Transfer of Processes：脚本会停下等你。** 手动填 Period To / Payment Nr. To，点 Confirm，脚本自动继续。
4. 做完：控制台 `copy(__run.json())` → 程序里点「粘贴结果 → 写回 Excel」。

要排除某些人：复制一键脚本前，先在「排除工号」里填好。

## Confirm 还是 Cancel：每个页面点什么

| 页面 / 弹窗 | 正常情况 | 什么情况点另一个 |
|---|---|---|
| 勾选页 Transfers | Confirm（脚本点）→ 进入 Transfer Data | 人数不对或勾错 → 脚本停下；你点 Cancel，重新过滤 |
| Transfer Data | 全部填好、没报错 → Confirm | 有人报错 → Esc + Cancel（系统会清空勾选），排除这个人后重新勾 |
| Confirm transfer?（不可撤销） | Yes | 名单或数据不对 → No（你自己判断，脚本不会主动点 No） |
| Dismissed. Continue? | 默认：脚本停下问你。离职的人不用转 | 要转：点 Yes，再运行 `__y.resume()`。不转：点 No，运行 `__run.stop()`，之后排除这个人重做这一组 |
| pending approval… Continue? | Yes（待审批的 HR 数据不会一起转） | |
| NCC fornecedores… atualizar? | Sim | |
| Preparing files… Wait | 等它自己消失，别点 Cancel | |
| Transfer of Processes | 填 Period To / Payment Nr. To → Confirm（固定人工） | |
| 打印对话框 | OK | |
| Printing Manager | 看一眼报告 → Exit | |
| 没见过的弹窗 | 脚本停下。截图、判断；以后还会出现的话，加一条规则 | |

## 配置：弹窗规则和流程步骤

右边「配置」页。弹窗规则：关键字（正则，不区分大小写）→ 动作。动作：yes（Yes/Sim）、no（No/Não）、continue（Continue/Continuar）、ok、confirm、cancel、stop（停下问我），或者按钮上的原文。没匹配上规则的弹窗一律停下。

流程步骤：每一步可选「自动」或「停下等我」。选停下等我时，脚本告诉你该点什么，检测到下一页面后自动继续（或运行 `__run.next()`）。规则可以导出 / 导入（JSON），全组用同一套。改了配置要重新复制脚本。脚本因为弹窗停下时：在页面上处理好，控制台运行 `__y.resume()`。

## 核查结论怎么判定

在 Transfers 主页面按工号逐个搜索（搜索框必须按 Registration / Matrícula 搜：点搜索框左边的 ||| 选择）。

| 结论 | 判定方法 |
|---|---|
| ✅ 已转岗 | 有 Filial PARA 的记录，成本中心一致。通常新网点是绿点，原网点变粉点（br_pink） |
| ➖ 已离职，不用转 | 只有原网点记录，状态是离职（红点，br_vermelho）。算已完成 |
| ❌ 未转岗 | 只有原网点记录，在职（br_verde）或离岗 / 休假（br_amarelo）。还要转 |
| ⚠ 成本中心不符 | 有新网点记录，但成本中心和 Excel 不一样 |
| ❓ 没搜到 / 待判断 | 搜不到这个工号，或图例不认识。人工看 |

## 核查和写回 Excel

回到 Transfers 主页面。「复制核查脚本」（选中的组、全部、或只查填写的工号；勾上「⚡ 注入到浏览器」就直接运行）→ 控制台粘贴回车 → 先 `await __v.start({ limit: 3 })` 试，再 `await __v.start()`。已经 ✅ / ➖ 的会跳过（`redo: true` 全部重查）。查完 `copy(__v.json())` →「粘贴结果 → 写回 Excel」。

## 补做

「生成补做组…」：勾选类别（默认两种 ❌），可以另外加入或排除工号，确定。新组（例如 G15、G16）出现在列表里，标「补做」，有过滤器和一键脚本。✅ 的人永远不进。「重查待确认（⚠/❓）」：先只把这些人再核查一遍，再决定。

## 脚本停下时怎么办

| 提示 | 怎么处理 |
|---|---|
| 搜索框现在按「…」搜 | 点搜索框左边 ||| 改成 Registration |
| 一个都没勾上 | 检查过滤器、是否在勾选页 |
| 人数对不上 | 看 [go] 里丢了谁、多了谁，Cancel 后重做 |
| 过滤可能没了 | 重新过滤，运行提示里的命令（带 skip） |
| 没见过的弹窗 / 规则是停下 | 在页面上处理，运行 `__y.resume()` |
| 填写报错 | 脚本自动排除这个人重来（最多 5 轮） |

复制之后、粘贴之前不要截图：截图会覆盖剪贴板。

## 生成的 Excel

汇总（第一页）：每组人数、✅、➖、❌、⚠/❓、未查，完成率 = (✅ + ➖) ÷ 人数；没转成功名单；规则说明。名单页加列：组号、执行结果（脚本提交时间或排除）、核查结果（绿 = 已转，灰 = 离职不用转，红 = 未转，黄 = 待确认）、核查依据（搜到的网点和图例）、核查时间。
