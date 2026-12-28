"""家属导入的写回规则（来自 protheus-dependentes/writeback.py，规则和文字原样保留）。"""
from datetime import datetime

from openpyxl.styles import Alignment, Font, PatternFill

HEADERS = ["结果 · Resultado", "类型 · Tipo", "原因说明 · Motivo", "处理说明 · Ajustes",
           "F11 导入数 · Importados F11", "页面家属数 · Dependentes na tela", "脚本核对数 · Conferidos",
           "脚本修改数 · Alterados", "系统依据 · Evidência", "处理时间 · Data/hora"]
OLD_HEADERS = ["结果", "失败原因", "处理说明"]  # 最早的 3 列格式，换成新格式时清掉
LEGEND_SHEET = "说明 · Legenda"
SUMMARY_SHEET = "总结 · Resumo"
ACTION = {  # 类型 → 建议的人工动作（中文 / Português）
    "调岗员工": "确认家属应挂在哪个网点后人工处理 / Confirmar em qual filial ficam os dependentes e tratar manualmente",
    "Fam.Al=No Age Limit": "向员工索取残障证明，核实后人工维护 Fam.Al. / Solicitar comprovação de deficiência e ajustar Fam.Al. manualmente",
    "残障家属": "核实残障证明后人工维护 Fam.Al. / Conferir comprovação de deficiência e ajustar Fam.Al.",
    "Kinship 为空": "在系统补录家属的 Kinship 后重跑 / Preencher o parentesco no sistema e reprocessar",
    "Kinship 无法识别": "核对家属的 Kinship 后重跑 / Conferir o parentesco e reprocessar",
    "DOB 无法识别": "核对家属生日后重跑 / Conferir a data de nascimento e reprocessar",
    "姓名为空": "补录家属姓名后重跑 / Preencher o nome do dependente e reprocessar",
    "家属数不一致": "人工核对维护页面的家属 / Conferir manualmente os dependentes na tela",
    "维护页面无家属": "核对员工是否有家属 / Conferir se o funcionário tem dependentes",
    "网点不一致": "核对 Excel 的 Filial 与系统网点 / Conferir a filial da planilha com a do sistema",
    "CPF 不符合规则": "核对家属 CPF 后人工维护并保存 / Conferir o CPF do dependente e salvar manualmente",
    "保存被系统拒绝": "按系统 Help 提示人工处理 / Tratar manualmente conforme o Help do sistema",
    "必填项未填": "按 Help 提示补填家属必填项（如 Gender）后保存 / Preencher o campo obrigatório do dependente (ex.: Gender) e salvar",
    "未找到员工": "核对姓名或员工是否已入职录入 / Conferir o nome ou o cadastro do funcionário",
    "姓名不完全一致": "核对姓名拼写 / Conferir a grafia do nome",
    "同网点多条数据": "确认应使用哪条记录 / Confirmar qual registro usar",
    "多条匹配且网点都不一致": "核对 Excel 的 Filial / Conferir a filial da planilha",
    "网点编码不存在": "核对 Excel 的 Filial 编码 / Conferir o código da filial",
    "无可导入家属": "核对导入源数据里是否有该员工的家属 / Conferir se há dependentes na origem da importação",
    "重复录入": "家属已存在，按需人工核对 / Dependentes já existiam; conferir se necessário",
    "未导入（见详情）": "按弹窗原文处理 / Tratar conforme o aviso do sistema",
}

RESULT = {  # 结果 → (双语文字, 填充色)
    "成功": ("成功 · Sucesso", "C6EFCE"),
    "无需处理": ("无需处理 · Sem alteração", "E7E6E6"),
    "待人工确认": ("待人工确认 · Verificação manual", "FFEB9C"),
    "失败": ("失败 · Falha", "FFC7CE"),
    "中断": ("跳过 · Pulado", "E4DFEC"),
}
TIPO_PT = {
    "新导入": "Importado",
    "已更新": "Atualizado",
    "已维护·核对无误": "Já mantido, conferido",
    "新导入（未维护）": "Importado (sem manutenção)",
    "仅找人·已找到": "Só localizado",
    "调岗员工": "Transferido",
    "Kinship 为空": "Parentesco vazio",
    "Kinship 无法识别": "Parentesco não reconhecido",
    "残障家属": "Dependente com deficiência",
    "Fam.Al=No Age Limit": "Fam.Al sem limite de idade (exige comprovação)",
    "DOB 无法识别": "Data de nascimento inválida",
    "姓名为空": "Nome do dependente vazio",
    "家属数不一致": "Quantidade de dependentes divergente",
    "维护页面无家属": "Nenhum dependente na tela",
    "网点不一致": "Filial diferente da do funcionário",
    "未找到员工": "Funcionário não encontrado",
    "姓名不完全一致": "Nome divergente",
    "同网点多条数据": "Vários registros na mesma filial",
    "多条匹配且网点都不一致": "Vários registros, filial divergente",
    "网点编码不存在": "Filial inexistente",
    "无可导入家属": "Sem dependentes para importar",
    "重复录入": "Já importado",
    "未导入（见详情）": "Não importado",
    "搜索出错": "Erro na busca",
    "CPF 不符合规则": "CPF do dependente inválido",
    "必填项未填": "Campo obrigatório vazio",
    "保存被系统拒绝": "Gravação recusada pelo sistema",
}
PEND_TYPES = [  # 待人工确认：原因里的关键字 → 类型（一行可以有多个）
    ("调岗员工", "调岗员工"), ("Kinship 为空", "Kinship 为空"), ("关系无法识别「」", "Kinship 为空"),
    ("Kinship 无法识别", "Kinship 无法识别"), ("关系无法识别", "Kinship 无法识别"),
    ("残障家属", "残障家属"), ("DOB 无法识别", "DOB 无法识别"), ("姓名为空", "姓名为空"),
    ("家属数不一致", "家属数不一致"), ("维护页面没有家属", "维护页面无家属"), ("网点不一致", "网点不一致"), ("No Age Limit", "Fam.Al=No Age Limit"),
    ("CPF 不符合规则", "CPF 不符合规则"), ("Help OBRIGAT", "必填项未填"), ("保存被系统拒绝", "保存被系统拒绝"),
]
NOTA_PT = [  # 处理说明里的固定句子 → 补葡语
    ("F11 提示家属已存在（重复录入），本次只更新维护", "F11 提示家属已存在，本次只更新维护 / Dependentes já existiam, só manutenção"),
    ("值已正确，无需修改", "值已正确，无需修改 / Valores já corretos"),
    ("系统提示表单未修改，无需保存", "系统提示表单未修改 / Formulário sem alteração"),
    (" 岁）", " 岁 / anos）"),
    ("空→", "空/vazio→"),
]
FAIL_REASONS = ("网点编码不存在", "维护前找不到该行", "维护前无法选中该行", "导入前找不到该行", "无法选中该行",
                "无可导入家属", "未导入（见详情）", "重复录入")


def fix_old_status(reason):
    """旧版脚本（2026-11-18）的记录 bug：导入/维护阶段的结果被找人阶段的“成功”覆盖，但原因保留着 → 按原因还原。
    同时去掉维护表格末尾空白行造成的「关系无法识别「」」（姓名为空的那一条）。"""
    parts = [x.strip() for x in reason.split("；") if x.strip() and x.strip() != "关系无法识别「」"]
    reason = "；".join(parts)
    if not reason:
        return "成功", ""
    if any(k in reason for k, _ in PEND_TYPES):
        return "待人工确认", reason
    if reason in FAIL_REASONS:
        return "失败", reason
    return "待确认", reason  # 填写失败、未知弹窗等 → 中断


def num(r, key):
    v = (r.get(key) or "").strip()
    return int(v) if v.isdigit() else None


def classify(r):
    """CSV 一行 → (结果, 类型)。依据：阶段 Etapa、状态 Resultado、原因 Motivo、处理说明 Nota、修改数 Alterados。"""
    status, stage, reason, nota = r["Resultado"], r.get("Etapa", ""), r.get("Motivo", ""), r.get("Nota", "")
    if stage in ("导入", "维护") and status == "成功" and reason:
        status, reason = fix_old_status(reason)
        r["Resultado"], r["Motivo"] = status, reason
    existed = "重复录入" in nota  # F11 提示家属已存在
    if status == "成功":
        if stage == "维护":
            mod = num(r, "Alterados")
            changed = mod > 0 if mod is not None else "→" in nota
            if not existed:
                return "成功", "新导入"
            return ("成功", "已更新") if changed else ("无需处理", "已维护·核对无误")
        if stage == "导入":
            return "成功", "新导入（未维护）"
        return "成功", "仅找人·已找到"
    if status == "待人工确认":
        tipos = []
        text = reason.replace("关系无法识别「」", "Kinship 为空")  # 旧格式：括号里为空 = Kinship 为空
        for key, tipo in PEND_TYPES:
            if key in text and tipo not in tipos:
                tipos.append(tipo)
        if "必填项未填" in tipos:
            tipos.remove("保存被系统拒绝")
        return "待人工确认", "；".join(tipos) or reason
    if status == "失败":
        return "失败", reason
    return "中断", reason or "脚本停止"  # 待确认 = 脚本主动停止


def bilingual_tipo(t):
    return "；".join(f"{x} · {TIPO_PT[x]}" if x in TIPO_PT else x for x in t.split("；"))


def evidence(r):
    parts = []
    if r.get("Registration"):
        parts.append(f"Registration {r['Registration']}")
    if r.get("Branch"):
        parts.append(f"Branch {r['Branch']}")
    if r.get("Etapa") == "维护":
        parts.append("F11: 已存在 / já existiam" if "重复录入" in r.get("Nota", "") else "F11: 已导入 / importados")
    if r.get("Filial OK") == "否":
        parts.append("系统网点与 Excel 不同 / filial diferente da planilha")
    return " | ".join(parts)


MOTIVO_PT = [  # 原因说明 → 葡语（按顺序替换短语）
    ("家属 CPF 不符合规则", "CPF do dependente inválido"), ("保存被系统拒绝", "Gravação recusada pelo sistema"),
    ("，未保存", ", não salvo"), ("，未修改", ", não alterado"),
    ("：Kinship 为空", ": parentesco (Kinship) vazio"), ("：Kinship 无法识别", ": parentesco (Kinship) não reconhecido"),
    ("Fam.Al=No Age Limit（需残障证明，", "Fam.Al=No Age Limit (exige comprovação de deficiência, "), (" 岁）", " anos)"),
    ("无可导入家属", "Sem dependentes para importar"),
    ("调岗员工（同一 Registration 多网点）", "Funcionário transferido (mesma matrícula em várias filiais)"),
    ("网点不一致：Excel", "Filial divergente: planilha"), ("，系统要求 ", ", sistema exige "), ("，系统 ", ", sistema "),
    ("未找到员工", "Funcionário não encontrado"), ("姓名不完全一致", "Nome divergente"),
    ("同网点多条数据", "Vários registros na mesma filial"), ("多条匹配且网点都不一致", "Vários registros, filial divergente"),
    ("网点编码不存在", "Código de filial inexistente"),
    ("：残障家属（Disab Dep=", ": dependente com deficiência (Disab Dep="), ("），Fam.Al 保留", "), Fam.Al mantido "),
    ("家属数不一致：F11 导入 ", "Quantidade divergente: F11 importou "), (" 人，页面只有 ", ", tela mostra "),
    ("维护页面没有家属（等待 10 秒后仍为 0 行）", "Nenhum dependente na tela de manutenção"),
    ("：DOB 无法识别", ": data de nascimento inválida"), ("：姓名为空", ": nome vazio"),
    ("Confirm 后没有弹窗", "Sem mensagem após Confirm"), ("Confirm 后的提示不认识", "Mensagem desconhecida após Confirm"),
    ("空", "vazio"), ("；", "; "), ("（", " ("), ("）", ")"), ("「", "\""), ("」", "\""), ("，", ", "), ("：", ": "),
]


def motivo_bilingual(zh):
    pt = zh
    for a, b in MOTIVO_PT:
        pt = pt.replace(a, b)
    pt = pt.replace(" 人", "")
    return zh if pt == zh else f"{zh} / {pt}"


def nota_pt(s):
    for a, b in NOTA_PT:
        s = s.replace(a, b)
    return s


def write_legend(wb):
    if LEGEND_SHEET in wb.sheetnames:
        del wb[LEGEND_SHEET]
    ws = wb.create_sheet(LEGEND_SHEET)
    bold = Font(bold=True)
    rows = [
        ("一、回写字段 · Campos", "", ""),
        ("字段 · Campo", "含义（中文）", "Significado (Português)"),
        (HEADERS[0], "总体结果，5 种之一，用于快速筛选；颜色：绿=成功，灰=无需处理，黄=待人工确认，红=失败，紫=跳过",
         "Resultado geral (5 valores) para filtrar; cores: verde, cinza, amarelo, vermelho, roxo"),
        (HEADERS[1], "结果下的具体类型，见第二部分", "Tipo detalhado, ver parte 2"),
        (HEADERS[2], "失败 / 待人工确认 / 跳过 的具体原因，含系统原文", "Motivo da falha / verificação / pulo, com o texto do sistema"),
        (HEADERS[3], "脚本实际修改的值，格式「家属 字段 旧值→新值」；值都正确时写「值已正确，无需修改」",
         "Valores alterados pelo script (“dependente campo antigo→novo”); “Valores já corretos” se nada mudou"),
        (HEADERS[4], "本次按 F11 新导入的家属数（来自 F11 弹窗的家属名单）；家属已存在时为 0",
         "Dependentes importados agora pelo F11 (lista do aviso); 0 se já existiam"),
        (HEADERS[5], "维护页面上实际有几个家属（不含末尾空白新增行）",
         "Dependentes na tela de manutenção (sem a linha vazia final)"),
        (HEADERS[6], "脚本逐个完成判定的家属数（包括改了的和本来就对的）",
         "Dependentes que o script conferiu por completo (alterados ou já corretos)"),
        (HEADERS[7], "其中实际被修改的家属数", "Dentre eles, quantos foram alterados"),
        (HEADERS[8], "系统里使用的记录：Registration、Branch、F11 是新导入还是已存在、网点是否与 Excel 一致",
         "Registro usado no sistema: matrícula, filial, F11 novo ou já existente, filial igual à planilha"),
        (HEADERS[9], "处理时间", "Data e hora do processamento"),
        ("", "", ""),
        ("防漏核对 · Conferência", "页面家属数 = 脚本核对数 + 待人工确认的家属数；页面家属数 < F11 导入数 时不修改、不保存，标为「家属数不一致」",
         "Tela = conferidos + pendentes; se tela < importados F11, nada é alterado e fica “quantidade divergente”"),
        ("", "", ""),
        ("二、结果与类型 · Resultados e tipos", "", ""),
        ("结果 / 类型", "含义与判定依据", "Significado"),
        ("成功 / 新导入", "F11 弹出「Dependentes Importados」，维护完成并保存（或值已正确）", "Importado pelo F11 e manutenção concluída"),
        ("成功 / 已更新", "F11 提示家属已存在，维护时修正了值并保存", "Já existiam; valores corrigidos e salvos"),
        ("无需处理 / 已维护·核对无误", "F11 提示家属已存在，维护页面所有值已正确，未保存", "Já existiam e estavam corretos; nada salvo"),
        ("待人工确认 / 调岗员工", "同一 Registration 出现在多个网点（紫色=调岗，绿色=在职），不导入不维护",
         "Mesma matrícula em várias filiais (roxo=transferido, verde=ativo); não processado"),
        ("待人工确认 / Kinship 为空", "员工和家属存在，但家属的 Kinship 为空，该家属未填写，其他家属照常保存",
         "Dependente sem parentesco; não preenchido, os demais foram salvos"),
        ("待人工确认 / Kinship 无法识别", "Kinship 不是 C/F/E/P/O 之一", "Parentesco fora de C/F/E/P/O"),
        ("待人工确认 / 残障家属", "子女的 Disab Dep 有值，Fam.Al. 保留原值不改", "Filho(a) com Disab Dep; Fam.Al. mantido"),
        ("待人工确认 / Fam.Al=No Age Limit", "子女的 Fam.Al. 为 No Age Limit（残障，需员工提供证明），脚本不改，人工核查",
         "Fam.Al. “No Age Limit” (deficiência, exige comprovação); o script não altera"),
        ("待人工确认 / DOB 无法识别", "子女生日格式无法计算年龄", "Data de nascimento inválida"),
        ("待人工确认 / 家属数不一致", "页面家属数少于 F11 导入数，未修改未保存", "Tela com menos dependentes que o importado; nada salvo"),
        ("待人工确认 / 必填项未填", "维护后点 Confirm，系统弹 Help OBRIGAT（家属必填项如 Gender 为空），未保存",
         "Ao confirmar, o sistema exibiu Help OBRIGAT (campo obrigatório do dependente vazio, ex.: Gender); nada salvo"),
        ("待人工确认 / CPF 不符合规则", "维护后点 Confirm，系统弹 Help A020STIPIR（家属 CPF 不符合规则），未保存",
         "Ao confirmar, o sistema exibiu Help A020STIPIR (CPF do dependente inválido); nada salvo"),
        ("待人工确认 / 网点不一致", "系统里员工所在网点与 Excel 的 Filial 不同（Maintenance 只允许选员工自己的网点），不导入不维护",
         "Filial do funcionário no sistema diferente da planilha; não processado"),
        ("待人工确认 / 维护页面无家属", "维护页面等待 10 秒后仍没有家属，未修改未保存", "Nenhum dependente na tela após 10 s; nada salvo"),
        ("失败 / 未找到员工", "按姓名前 28 字符搜索，重试 3 次仍无结果", "Busca pelos 28 primeiros caracteres sem resultado (3 tentativas)"),
        ("失败 / 姓名不完全一致", "只有前缀相同（如多了 JUNIOR），未精确匹配前 30 字符", "Só o prefixo bate; nome não confere nos 30 caracteres"),
        ("失败 / 同网点多条数据", "同名同网点多条，入职日期也无法区分", "Vários registros na mesma filial, data de admissão não desempata"),
        ("失败 / 多条匹配且网点都不一致", "同名多条，没有一条在 Excel 的网点", "Vários registros, nenhum na filial da planilha"),
        ("失败 / 网点编码不存在", "Maintenance 的 Branch 窗口搜不到 Excel 的 Filial", "Filial da planilha não existe na janela Branch"),
        ("失败 / 无可导入家属", "F11 提示「Não existem dependentes para este funcionário」", "F11: não há dependentes para importar"),
        ("失败 / 未导入", "F11 提示「NÃO Importados」及其他原因", "F11: não importado por outro motivo"),
        ("跳过 / …", "脚本遇到不认识的弹窗、超时或填写失败：已关闭现场（未保存）并跳过，自动重试一次后仍未完成，需要人工查看或重跑", "Aviso desconhecido, tempo esgotado ou falha: tela fechada sem salvar e registro pulado; após 1 nova tentativa automática ainda pendente — verificar ou reprocessar"),
        ("", "", ""),
        ("三、维护规则 · Regras", "", ""),
        ("eSoc Dp Tp", "按 Kinship：C→01，F→03，E→02，P→02，O→02；Kinship 只读不改", "Pelo parentesco: C→01, F→03, E→02, P→02, O→02"),
        ("Fam.Al. D.C.", "仅 F（Child）：未满 14 岁→2 - Up to 14；满 14 岁（含生日当天）→3 - Not Dependent；当前为 No Age Limit 或 Disab Dep 有值则不改、待人工确认",
         "Só F: <14 → 2 - Up to 14; ≥14 → 3 - Not Dependent; No Age Limit ou Disab Dep: não altera, verificação manual"),
        ("网点 · Filial", "以 Excel 的 Filial 为准", "Vale a Filial da planilha"),
    ]
    for i, row in enumerate(rows, start=1):
        for j, v in enumerate(row, start=1):
            c = ws.cell(row=i, column=j, value=v or None)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if row[1] == "" and row[0] or row[0] in ("字段 · Campo", "结果 / 类型"):
                c.font = bold
    for key, (text, color) in RESULT.items():
        for i, row in enumerate(rows, start=1):
            if row[0].startswith(key + " /") or row[0] == key:
                ws.cell(row=i, column=1).fill = PatternFill("solid", start_color=color, end_color=color)
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 70
    ws.column_dimensions["C"].width = 60


def write_summary(wb, final, csvs):
    """总结 sheet：按结果/类型统计 + 家属数合计 + 需要处理的行清单（中葡双语）。final: row -> (结果, 类型, CSV 行)"""
    if SUMMARY_SHEET in wb.sheetnames:
        del wb[SUMMARY_SHEET]
    ws = wb.create_sheet(SUMMARY_SHEET, 1)
    bold = Font(bold=True)
    out = [
        ("家属导入与维护结果总结 · Resumo da importação e manutenção de dependentes", None),
        (f"生成时间 · Gerado em: {datetime.now():%Y-%m-%d %H:%M}", None),
        ("结果来源 · Arquivos de resultado: " + ", ".join(csvs), None),
        (f"处理人数 · Funcionários processados: {len(final)}", None),
        ("", None),
        ("一、按结果 · Por resultado", "h"),
    ]
    by_res, by_type = {}, {}
    for res, tipo, r in final.values():
        by_res[res] = by_res.get(res, 0) + 1
        by_type[(res, tipo)] = by_type.get((res, tipo), 0) + 1
    for key in RESULT:
        if key in by_res:
            out.append(((RESULT[key][0], by_res[key]), key))
    out += [("", None), ("二、按类型 · Por tipo", "h")]
    for key in RESULT:
        for (res, tipo), n in sorted(by_type.items()):
            if res == key:
                out.append(((RESULT[res][0], bilingual_tipo(tipo), n), res))
    tot = {k: sum(num(r, k) or 0 for _, _, r in final.values()) for k in ("F11", "Pagina", "Conferidos", "Alterados")}
    out += [("", None), ("三、家属数合计 · Totais de dependentes", "h"),
            ((HEADERS[4], tot["F11"]), None), ((HEADERS[5], tot["Pagina"]), None),
            ((HEADERS[6], tot["Conferidos"]), None), ((HEADERS[7], tot["Alterados"]), None),
            ("", None), ("四、需要处理的行 · Linhas para verificação", "h"),
            (("Excel 行 · Linha", "SRA", "Filial", HEADERS[0], HEADERS[1], HEADERS[2], "建议动作 · Ação sugerida"), "th")]
    for row in sorted(final):
        res, tipo, r = final[row]
        if res in ("待人工确认", "失败", "中断"):
            action = "；".join(ACTION.get(x, "人工查看现场后重跑 / Verificar a tela e reprocessar") for x in tipo.split("；"))
            out.append(((row, r.get("SRA"), r.get("Filial"), RESULT[res][0], bilingual_tipo(tipo), r.get("Motivo"), action), res))
    i = 0
    for item, tag in out:
        i += 1
        vals = item if isinstance(item, tuple) else (item,)
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=i, column=j, value=v if v != "" else None)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if tag in ("h", "th") or i == 1:
                c.font = bold
        if tag in RESULT:
            color = RESULT[tag][1]
            ws.cell(row=i, column=1 if not isinstance(item, tuple) or len(item) < 7 else 4).fill = PatternFill("solid", start_color=color, end_color=color)
    for col, w in zip("ABCDEFG", (34, 40, 12, 30, 40, 50, 60)):
        ws.column_dimensions[col].width = w


def apply(wb, sources):
    """把结果写进 xlsx（原地）：sources = [(名称, 日期, 字典行列表)]，按顺序写，同一行以后面的为准。返回 {行: (结果, 类型, 行)}。"""
    ws = wb.worksheets[0]
    header = [c.value for c in ws[1]]
    if HEADERS[0] in header:
        col = header.index(HEADERS[0]) + 1
    elif OLD_HEADERS[0] in header:  # 最早的格式：从旧列位置开始写新格式，并清空旧内容
        col = header.index(OLD_HEADERS[0]) + 1
        for row in range(2, ws.max_row + 1):
            for k in range(len(OLD_HEADERS)):
                ws.cell(row=row, column=col + k).value = None
                ws.cell(row=row, column=col + k).fill = PatternFill()
    else:
        col = ws.max_column + 1
    for k, title in enumerate(HEADERS):
        ws.cell(row=1, column=col + k, value=title)

    final = {}
    for name, day, rows in sources:
        for r in rows:
            if r["Resultado"] == "未处理":
                continue
            row = int(r["Linha"])
            result, tipo = classify(r)
            text, color = RESULT[result]
            reason = None
            if result in ("待人工确认", "失败", "中断"):
                reason = motivo_bilingual(r.get("Motivo", ""))
                if r.get("Detalhe"):
                    reason = f"{reason}（{r['Detalhe'][:300]}）"
            ajustes = nota_pt(r.get("Nota", "")) or None
            if "未保存" in r.get("Motivo", "") and ajustes:  # 保存被系统拒绝：页面上改了但没存进系统
                ajustes = "【未保存 · NÃO SALVO】拟修改 / Alterações propostas: " + ajustes
                r["Alterados"] = "0"
            values = [text, bilingual_tipo(tipo), reason, ajustes,
                      num(r, "F11"), num(r, "Pagina") if num(r, "Pagina") is not None else num(r, "Dependentes"),
                      num(r, "Conferidos"), num(r, "Alterados"),
                      evidence(r) or None, f"{day} {r.get('Hora', '')}".strip()]
            for k, v in enumerate(values):
                ws.cell(row=row, column=col + k, value=v)
            ws.cell(row=row, column=col).fill = PatternFill("solid", start_color=color, end_color=color)
            final[row] = (result, tipo, r)

    ws.auto_filter.ref = ws.dimensions
    write_legend(wb)
    write_summary(wb, final, [name for name, _, _ in sources])
    return final
