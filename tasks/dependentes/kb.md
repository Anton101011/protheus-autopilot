# Protheus 家属导入 · Importação de dependentes — 知识库 / base de conhecimento

## 这个工具做什么 · O que faz
按 Excel 名单（表头 SRA 或 Nome do Colaborador、Filial，可选 Data Admissão）逐人处理 TOTVS Protheus → Dependants：搜姓名 → 选中员工 → F11 导入家属 → Maintenance → Branch 选网点 → 按 Kinship 填 eSoc Dp Tp、Fam.Al. D.C. → Confirm 保存。结果写回 Excel 副本（中葡双语）。
PT: para cada funcionário da planilha: pesquisa o nome → seleciona → F11 importa dependentes → Maintenance → filial → preenche eSoc Dp Tp e Fam.Al. D.C. conforme o parentesco → Confirm. O resultado vai para uma cópia da planilha (zh/pt).

## 三步用法 · 3 passos
1. 选 Excel。2. 选「录入」或「复核」、窗口数（1–6），点「打开浏览器」：每个窗口用 English 登录 Protheus 并打开 Dependants 页面，卡片变「已就绪」后点「开始」。3. 汇总 Excel 每 3 分钟自动保存，完成时再写最终版：<原名>_resultado.xlsx（复核为 <原名>_复核_resultado.xlsx），原文件不动。
PT: 1 escolha a planilha · 2 escolha Lançar ou Revisar e o nº de janelas, Abrir navegador; entre em inglês e abra Dependants em cada janela; com o cartão em Pronto, clique Iniciar · 3 a planilha resumo é salva a cada 3 min e no fim (o original não muda).

## 找人规则 · Regras de busca
搜索框最多 28 字符：用姓名前 28 个字符搜；系统 Name 字段 30 字符，前 30 个字符必须完全一致才算找到。同名多条：先按 Filial（Branch 以 Filial 开头），同网点仍多条再按入职日期 Data Admissão；还分不出 → 失败·同网点多条数据。同一 Registration 出现在多个网点（紫=调岗旧记录，绿=在职）→ 待人工确认·调岗员工，不导入不维护。唯一记录但网点 ≠ Excel Filial → 待人工确认·网点不一致（Maintenance 只能选员工自己的网点）。
PT: busca pelos 28 primeiros caracteres; o nome do sistema (30 caracteres) precisa ser idêntico. Vários registros: filtra pela filial e depois pela data de admissão. Mesma matrícula em várias filiais (roxo = transferência antiga, verde = ativo) → verificação manual, nada é alterado. Filial diferente da planilha → verificação manual.

## F11 导入 · Importação F11
Dependentes Importados → 成功，进维护；Já existem dependentes（已导入过）→ 仍进维护复核（重复保存 = 更新）；Não existem dependentes → 失败·无可导入家属（Excel 写了有家属，但导入源里没有，请 RH 核对）；其他 NÃO Importados → 失败。
PT: Importados → manutenção; Já existem → só manutenção (conferência); Não existem dependentes → falha, sem dependentes na origem (verificar com o RH).

## 维护规则 · Regras de manutenção
Kinship 只读、以它为准：C - Spouse/Partner → eSoc 01；F - Child → 03；E - Stepchild → 02；P - Father/Mother → 02；O - Aggregated/Others → 02（且 IT Dep. Type = Not Dependent、Fam.Al = Not Dependent）。Fam.Al 只对 F：未满 14 岁 → 2 - Up to 14；满 14 岁（含生日当天）→ 3 - Not Dependent。值已经对的不改；全对就直接 Close，不点 Confirm。
敏感情况一律待人工确认、脚本不改：Fam.Al = No Age Limit（需残障证明）、Disab Dep 有值（残障家属）、Kinship 为空或无法识别、DOB 无法识别、页面家属数少于 F11 导入数。
PT: o parentesco (Kinship) manda e não é alterado. C→01, F→03, E→02, P→02, O→02. Fam.Al só para filhos: <14 anos → Up to 14; ≥14 → Not Dependent. Casos sensíveis (No Age Limit, deficiência, parentesco vazio, data inválida) ficam para verificação manual.

## 卡住会怎样 · O que acontece quando trava
不再整批停下：遇到不认识的弹窗、超时（F11 后没弹窗、Branch 窗口没出现、点 OK 后没进维护页、Confirm 没反应）、填写失败、记录被其他用户占用（record … blocked by another User）时，脚本只点 Exit page / Cancel / Fechar / Close / OK 把现场关掉（从不点 Confirm / Save，所以不会存半截数据），把这个人记为「待确认」并跳过，接着做下一个。整份做完后自动把跳过的人重试一次；还不行才在 Excel 里显示「跳过 · Pulado」，请人工查看或再跑一次。只有连续 8 次都关不回主列表、或连续 3 次搜索出错（页面不对）才会真正停下，卡片显示「中途停了」。
PT: não para mais o lote: em aviso desconhecido, tempo esgotado, falha ao preencher ou registro bloqueado por outro usuário, fecha a tela sem salvar (nunca clica Confirm/Save), marca o funcionário e segue. No fim tenta de novo uma vez; se ainda falhar aparece "Pulado" na planilha.

## 记录被其他用户占用 · Registro bloqueado por outro usuário
Confirm 后提示 “The record number … of File SRA is blocked by another User … User name: xxx” 表示别人正在别的模块（如 PONA040 考勤）打开这个员工。脚本点 Cancel 跳过，最后重试；还被占用就请那位同事关掉后再跑这一行。
PT: outra pessoa está com o cadastro aberto (ex.: PONA040). O script cancela e tenta de novo no fim; se continuar bloqueado, peça para fechar e rode a linha de novo.

## 多窗口、后台 · Várias janelas, segundo plano
工具自己开浏览器（每个窗口独立资料夹），自动模拟「页面有焦点」并关闭后台节流：窗口可以最小化（隐藏）或被挡住照样跑，不用再勾 Emulate a focused page。4 个窗口约快 3–4 倍；同时开太多会让服务器变慢、超时变多（会被跳过再重试），建议 3–5 个。电脑不能睡眠、锁屏断网。每人约 20–30 秒。
PT: a ferramenta abre o navegador sozinha, com foco simulado; pode minimizar. 4 janelas ≈ 3–4× mais rápido; recomendado 3–5. O PC não pode suspender. ~20–30 s por funcionário.

## 断线、关浏览器、关工具 · Desconexão
进度每人都存（浏览器里一份、工具里一份）。页面刷新 / 超时回登录页：重新登录并打开 Dependants，工具自动重新注入脚本，从断点继续。浏览器被关：卡片「已暂停」，点「打开浏览器」再点「续跑」。关掉工具 = 全部暂停（当前这个人做完再停）并写一次汇总 Excel。3 分钟没进展：卡片「卡住了」，点「显示」看看。
PT: o progresso é salvo por funcionário. Recarregou: entre de novo e abra Dependants, continua sozinho. Navegador fechado: Abrir navegador → Retomar. Fechar a ferramenta pausa tudo.

## 复核 · Revisão
「复核」= 用同样的规则再跑一遍（F11 会提示已存在，然后逐个家属核对）：全部正确就 Close 不保存，结果显示「无需处理 · 已维护·核对无误」、修改数 0；有填错的会改正并保存。复核结果单独存、单独出 Excel，不覆盖第一轮。
PT: Revisar = roda de novo com as mesmas regras; se tudo estiver certo fecha sem salvar ("Sem alteração", 0 alterações).

## 结果 Excel 怎么看 · Como ler a planilha
最右 10 列中葡双语：结果（绿成功 / 灰无需处理 / 黄待人工确认 / 红失败 / 紫跳过）、类型、原因说明、处理说明、F11 导入数、页面家属数、脚本核对数、脚本修改数、系统依据（Registration、Branch）、处理时间。另有「总结 · Resumo」（按结果/类型统计 + 需要处理的行和建议动作）、「说明 · Legenda」（每列含义和规则）。小技巧：Excel 第 1 列 Matrícula 和「系统依据」里的 Registration 不一致，多半是调岗/找到了旧工号。
PT: 10 colunas bilíngues no fim; abas "Resumo" (contagens e linhas para verificar com ação sugerida) e "Legenda". Se a Matrícula da planilha ≠ Registration da evidência, provavelmente é transferência/matrícula antiga.

## 常见失败怎么处理 · Falhas comuns
未找到员工：核对姓名拼写或员工是否已录入系统。姓名不完全一致：系统姓名和 Excel 不同（看原因里的系统姓名）。网点编码不存在：核对 Filial。无可导入家属：导入源没有家属，请 RH 补录。调岗员工 / 网点不一致：人工确认用哪条记录后手动处理。家属 CPF 不符合规则（A020STIPIR）或必填项为空（OBRIGAT，如 Gender）：补齐后人工保存。
PT: não encontrado → conferir o nome; filial inexistente → conferir o código; sem dependentes → RH; transferido / filial divergente → decidir o registro e tratar à mão; CPF inválido ou campo obrigatório vazio → corrigir e salvar à mão.

## 必须用英文界面 · Interface em inglês
脚本按英文界面的列名和按钮工作（Registration、Name、Maintenance、Confirm、Close）。登录 Protheus 选 English，否则卡片一直「等登录」。
PT: entre no Protheus em inglês (English), senão o cartão fica em "aguardando login".
