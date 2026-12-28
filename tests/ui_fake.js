// 测试 / 截图用的假 api（数据全是假的）：window.SCN 选场景；window.CALLS 记录界面调用了什么。
(() => {
  const CALLS = (window.CALLS = []);
  const rec = (name, ...a) => { CALLS.push([name, ...a]); };
  const card = (k, st, did, ok, mid, bad, cur) => ({ k, st, did, ok, mid, bad, cur, tab: st !== 'idle', hidden: false, share: 24 });
  const job = (id, extra) => ({ id, xlsx: '', n: 0, modes: { afastamento: ['start', 'check'], dependentes: ['run', 'check'], rescisao: ['tick', 'dry'] }[id],
    parallel: id !== 'rescisao', page: { afastamento: 'Leave File', dependentes: 'Dependants', rescisao: 'Supplemental Termination in Batches' }[id],
    opts: { mode: id === 'afastamento' ? 'start' : id === 'dependentes' ? 'run' : 'tick', win: id === 'rescisao' ? '1' : '4', from: '', to: '', limit: '', rows: '' },
    sel: 0, cards: [], total: { done: 0, n: 0, ok: 0, mid: 0, bad: 0, eta: null }, last: null, msg: null, busy: false, ...extra });
  const dep = (s) => job('dependentes', { xlsx: 'C:\\Users\\colega\\Desktop\\Dependentes_demo.xlsx', n: 96, rmin: 2, rmax: 97, sel: 96, ...s });
  const NAMES = ['ANA PAULA TESTE', 'BRUNO DEMO LIMA', 'CARLA EXEMPLO', 'DIEGO FICTICIO', 'ELISA MODELO', 'FABIO AMOSTRA', 'GABI TESTE', 'HUGO DEMO',
    'IARA EXEMPLO', 'JOAO FICTICIO', 'KATIA MODELO', 'LUIS AMOSTRA', 'MARA TESTE', 'NINA DEMO'];
  const groups = (cur) => NAMES.map((nm, i) => {
    const g = i + 1, done = g < cur, n = g === 14 ? 20 : 20;
    return { g, redo: false, rows: `${2 + i * 20}-${21 + i * 20}`, first: `9${String(10000 + i * 20).padStart(5, '0')} ${nm}`, warn: g === 11, n,
      sub: done ? 20 : 0, ok: done ? (g === 8 ? 19 : 20) : 0, dis: done && g === 8 ? 1 : 0, no: 0, q: 0, none: done ? 0 : n,
      status: done ? 'done' : g === cur ? 'current' : 'queued', win: g === cur ? 1 : null };
  });
  const tr = (st, cur, extra = {}) => ({ id: 'transfer', xlsx: 'C:\\Users\\colega\\Desktop\\TRANSFER_demo.xlsx', n: 280, opts: { win: '1', skip: '', start: '2' },
    groups: groups(cur), cards: st ? [{ k: 1, st, g: cur, stage: 'wait', logs: st === 'stopped' ? ['[run] ⚠ 人数对不上：少了 900140'] : [], tab: true, rows: `${2 + (cur - 1) * 20}-${21 + (cur - 1) * 20}`, n: 20 }] : [],
    total: { n: 280, sub: (cur - 1) * 20, ok: (cur - 1) * 20 - 1, dis: 1, no: 0, q: 0, none: 280 - (cur - 1) * 20 }, msg: null, last: null,
    work: 'C:\\Users\\colega\\Desktop\\Transfer_TRANSFER_demo', bad: [], info: { n: 280, a: 2, b: 281, g: 14, bad: 0 }, busy: !!st,
    cfg: { rules: [{ re: 'Confirm transfer\\?', action: 'yes', zh: 'Confirm transfer?（不可撤销）', pt: 'Confirmar transferência' },
      { re: 'employees with status Dismissed', action: 'stop', zh: '有离职员工，是否继续', pt: 'Há demitidos; continuar?' }],
      steps: { tick: 'auto', confirm_sel: 'auto', fill: 'auto', retry: 'auto', submit: 'auto', top: 'manual', print_ok: 'auto', exit: 'auto' } }, ...extra });
  const SC = {
    empty: () => ({}),
    running: () => ({ dependentes: dep({ cards: [card(1, 'running', 13, 11, 2, 0, 54), card(2, 'running', 13, 11, 2, 0, 55), card(3, 'running', 13, 10, 2, 1, 56), card(4, 'running', 13, 11, 2, 0, 57)],
      total: { done: 52, n: 96, ok: 43, mid: 8, bad: 1, eta: ['21:00', '17:46'] }, busy: true }) }),
    stalled: () => ({ dependentes: dep({ cards: [card(1, 'running', 20, 18, 2, 0, 61), card(2, 'stalled', 9, 8, 1, 0, 33), card(3, 'running', 21, 19, 1, 1, 64), card(4, 'login', 0, 0, 0, 0)],
      total: { done: 50, n: 96, ok: 45, mid: 4, bad: 1, eta: ['20:10', '18:30'] }, busy: true }) }),
    done: () => ({ dependentes: dep({ cards: [1, 2, 3, 4].map((k) => card(k, 'done', 24, 21, 3, 0)), total: { done: 96, n: 96, ok: 84, mid: 11, bad: 1, eta: null },
      last: ['C:\\Users\\colega\\Desktop\\Dependentes_demo_resultado.xlsx', '成功 84 · 待人工确认 11 · 失败 1'] }) }),
    transfer_filter: () => ({ transfer: tr('need_filter', 9) }),
    transfer_top: () => ({ transfer: tr('top', 9) }),
    transfer_groups: () => ({ transfer: tr(null, 15) }),
  };
  const DASH = { kpi: { n: 1284, ok: 1203, mid: 64, bad: 17, runs: 23, sec_per: 41.5 },
    daily: [['12-01', 'afastamento', 80], ['12-01', 'dependentes', 120], ['12-02', 'afastamento', 95], ['12-03', 'transfer', 140], ['12-04', 'dependentes', 210],
      ['12-05', 'rescisao', 60], ['12-08', 'afastamento', 130], ['12-09', 'transfer', 140], ['12-10', 'dependentes', 180], ['12-11', 'afastamento', 129]]
      .map(([d, task, n]) => ({ day: '2026-' + d, task, n })),
    reasons: [['dependentes', '待人工确认', 31], ['afastamento', 'overlap', 18], ['transfer', '⚠/❓待确认', 9], ['afastamento', 'notfound', 6], ['dependentes', '失败', 5],
      ['afastamento', 'fail', 4], ['rescisao', '没找到', 3], ['transfer', '❌未转岗', 2]].map(([task, code, n]) => ({ task, code, n })),
    by_task: [['afastamento', 434, 404, 24, 6], ['dependentes', 510, 467, 36, 7], ['rescisao', 60, 57, 0, 3], ['transfer', 280, 275, 4, 1]].map(([task, n, ok, mid, bad]) => ({ task, n, ok, mid, bad })),
    runs: [] };
  DASH.runs = DASH.by_task.map((t, i) => ({ id: i + 1, task: t.task, xlsx: `C:\\Users\\colega\\Desktop\\${t.task}_demo.xlsx`, mode: '', started: `2026-12-1${i} 09:0${i}:00`, ended: '', ...t }));
  const ok = (x = {}) => Promise.resolve({ ok: true, ...x });
  window.FAKE_API = {
    state: () => { const s = SC[window.SCN || 'empty'](); const tasks = {};
      for (const id of ['afastamento', 'dependentes', 'rescisao']) tasks[id] = s[id] || job(id);
      tasks.transfer = s.transfer || { ...tr(null, 1), xlsx: '', n: 0, groups: [], cards: [] };
      return Promise.resolve({ lang: window.LANG || 'zh', browsers: ['chrome', 'edge'], browser: 'chrome', ai: { ready: true, provider: 'Anthropic (Claude)' }, tasks, msgs: window.MSGS || [] }); },
    act: (tid, a, args) => { rec('act', tid, a, args); return ok(); },
    pick: (tid) => { rec('pick', tid); return ok({ task: tid }); },
    open_file: (p) => { rec('open_file', p); return ok(); },
    open: (p) => { rec('open', p); return ok(); },
    manual: () => { rec('manual'); return ok(); },
    settings: (n) => { rec('settings', n); if (n && n.lang) window.LANG = n.lang;
      return Promise.resolve({ lang: window.LANG || 'zh', browser: 'chrome', browsers: ['chrome', 'edge'], providers: ['Anthropic (Claude)', 'DeepSeek'],
        defaults: { 'Anthropic (Claude)': ['', 'claude-opus-5-5'], DeepSeek: ['https://api.deepseek.com/v1', 'deepseek-chat'] },
        ai: { provider: 'Anthropic (Claude)', base_url: '', model: 'claude-opus-5-5', has_key: true } }); },
    dashboard: (f) => { rec('dashboard', f); return Promise.resolve(DASH); },
    history_q: (f) => { rec('history_q', f);
      if (f.kind === 'results') return Promise.resolve(NAMES.slice(0, 8).map((nm, i) => ({ row: i + 2, key: nm, code: i === 3 ? '待人工确认' : '成功', tier: i === 3 ? 'mid' : 'ok', detail: i === 3 ? 'Kinship 为空' : '' })));
      if (f.kind === 'snaps') return Promise.resolve([{ id: 1, name: '12 月看板', view: 'dashboard', filters: '{}', answer: '…', at: '2026-12-28 10:00:00' }]);
      if (f.kind === 'answers') return Promise.resolve([{ id: 1, q: '这个月哪个问题最多？', a: '待人工确认最多 [D1]', sources: ['看板'], view: 'dashboard', at: '2026-12-28 10:01:00' }]);
      return Promise.resolve(DASH.runs); },
    export: (k, p) => { rec('export', k, p); return ok({ path: 'C:\\x.' + k }); },
    snapshot: (op, a) => { rec('snapshot', op, a); return op === 'save' ? ok({ id: 2 }) : Promise.resolve({ id: 1, name: '12 月看板', view: 'dashboard', filters: {}, data: DASH, answer: 'AI 结论' }); },
    prompts: (op, a) => { rec('prompts', op, a); return op === 'versions' ? Promise.resolve([{ id: 2, text: 'v2', at: '2026-12-28 09:00:00', active: 1 }, { id: 1, text: 'v1', at: '2026-12-20 09:00:00', active: 0 }])
      : Promise.resolve({ module: a.module, system: 'Dashboard and history. Numbers come only from [D#] blocks.', default: 'Dashboard and history.', quick: [] }); },
    prompt_modules: () => Promise.resolve({ general: { quick: [{ zh: '解释这页', pt: 'Explicar esta página', en: 'Explain this page' }], system: 'g' },
      dashboard: { quick: [{ zh: '写一份这段时间的总结', pt: 'Resumo do período', en: 'Summary of this period' }, { zh: '异常分析：哪些问题最多？', pt: 'Análise', en: 'Problems' }], system: 'd' },
      afastamento: { quick: [], system: '' }, dependentes: { quick: [{ zh: '待人工确认的有哪些原因？', pt: 'Motivos?', en: 'Why manual?' }], system: '' }, rescisao: { quick: [], system: '' },
      transfer: { quick: [{ zh: '这组为什么停下了？', pt: 'Por que parou?', en: 'Why did it stop?' }], system: '' } }),
    ask: (view, q, module, draft) => { rec('ask', view, q, module, draft);
      const L = { zh: ['12 月共处理 **1,284** 条，成功率 **93.7%** [D1]。待确认最多的是「待人工确认」（31 条，家属导入），主要是 Kinship 为空 [K12]。\n\n建议：先把这 31 人的 Kinship 补齐再复核。', '家属导入 · Dependentes · 维护规则'],
        pt: ['Em dezembro foram **1,284** registros, taxa de sucesso **93.7%** [D1]. O motivo pendente mais comum é "Verificação manual" (31, Dependentes), quase sempre Kinship vazio [K12].\n\nSugestão: complete o Kinship dessas 31 pessoas e rode a conferência.', 'Dependentes · Regras de manutenção'],
        en: ['December: **1,284** records, success rate **93.7%** [D1]. The most common pending reason is "manual check" (31, Dependants), mostly an empty Kinship [K12].\n\nSuggestion: fill in Kinship for these 31 people, then run the check.', 'Dependants · Maintenance rules'] }[window.LANG || 'zh'];
      return Promise.resolve(/天气/.test(q) ? { blocked: true, answer: '', sources: [] } : { blocked: false, answer: L[0],
        sources: [{ id: 'K12', title: L[1], text: '## …\nKinship → …' }] }); },
  };
})();
