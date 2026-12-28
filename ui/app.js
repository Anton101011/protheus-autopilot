// 外壳：侧边栏、任务页（请假 / 家属 / 离职）、调动页（B 模式）、设置、AI 抽屉、Toast。每秒拉一次 api.state()，只在结构变了时重画。
'use strict';
// 图标：Lucide（ISC 许可）路径子集
const ICONS = {
  cal: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
  userx: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="m17 8 5 5M22 8l-5 5"/>',
  swap: '<path d="M8 3 4 7l4 4M4 7h16M16 21l4-4-4-4M20 17H4"/>',
  dash: '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/>' +
    '<rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
  hist: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5M12 7v5l4 2"/>',
  prompt: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 9h8M8 13h5"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1 7 17M17 7l2.1-2.1"/>',
  book: '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2zM22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
  bot: '<path d="M12 8V4H8"/><rect x="4" y="8" width="16" height="12" rx="2"/><path d="M2 14h2M20 14h2M15 13v2M9 13v2"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>', pause: '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
  file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h8"/>',
  more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>', x: '<path d="M18 6 6 18M6 6l12 12"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4M12 17h.01"/>',
  xc: '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>',
  copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  paste: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
  down: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  cam: '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"/><circle cx="12" cy="13" r="3"/>',
  redo: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8M21 3v5h-5"/>', skip: '<polygon points="5 4 15 12 5 20 5 4"/><path d="M19 5v14"/>',
  eye: '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/>',
      send: '<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>',
  filter: '<polygon points="22 3 2 3 10 12.5 10 19 14 21 14 12.5 22 3"/>', search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
};
const ic = (n) => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[n] || ''}</svg>`;
const LANGS = ['zh', 'pt', 'en'], TASKS = ['afastamento', 'dependentes', 'rescisao', 'transfer'];
const TICON = { afastamento: 'cal', dependentes: 'users', rescisao: 'userx', transfer: 'swap', dashboard: 'dash', history: 'hist', prompts: 'prompt' };
const TONE = { running: 'run', connecting: 'run', verifying: 'run', login: 'wait', ready: 'ok', need_filter: 'wait', top: 'wait',
    halted: 'wait', verify_wait: 'wait',
  stopped: 'wait', stalled: 'bad', done: 'ok', manual: 'ok' };
const TIC = { ok: 'check', wait: 'alert', bad: 'xc', run: 'play' };
let API, S = null, VIEW = localStorage.getItem('view') || 'afastamento', MODS = {}, CACHE = {}, SELG = new Set(), CHAT = [], LANGSIG = '';
const VIEWS = (window.VIEWS = {});
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const base = (p) => String(p || '').split(/[\\/]/).pop();
const li = () => Math.max(0, LANGS.indexOf(S?.lang || 'zh'));
const t = (k, kw = {}) => { const v = I18N[k]; if (!v) return k; const s = v[li()]; return typeof s === 'string' ? s.replace(/\{(\w+)\}/g,
    (m, x) => (x in kw ? kw[x] : m)) : s; };
const pill = (st, label) => { const tone = TONE[st] || ''; return `<span class="pill ${tone}">${tone ? ic(TIC[tone]) : ''}${esc(label)}</span>`; };
const cnt = (ok, mid, bad) => `<span class="cnt ok">${ic('check')}${ok}</span><span class="cnt mid">${ic('alert')}${mid}</span>` +
    `<span class="cnt bad">${ic('xc')}${bad}</span>`;
const btn = (act, label, icon = '', cls = '', extra = '') => `<button class="btn ${cls}" data-act="${act}" ${extra}>` +
    `${icon ? ic(icon) : ''}${esc(label)}</button>`;
const seg = (name, items, cur) => `<div class="seg" role="group">${items.map(([v,
    l]) => `<button data-seg="${name}" data-v="${esc(v)}" class="${String(v) === String(cur) ? 'on' : ''}">${esc(l)}</button>`).join('')}</div>`;
const patch = (id, html) => { const el = document.getElementById(id); if (el && CACHE[id] !== html) { el.innerHTML = html; CACHE[id] = html; } };
const job = () => S.tasks[VIEW];

// ---------- 提示 / 对话框 / 调用 ----------
function toast(msg, tone = '') {
  if (!msg) return;
  const el = document.createElement('div');
  el.className = `toast ${tone}`; el.textContent = msg; $('#toasts').append(el);
  setTimeout(() => el.remove(), tone === 'bad' ? 9000 : 4500);
}
function dialog(title, body, buttons) {      // buttons: [[label, cls, fn(dlg) → false 不关]]
  const d = $('#dlg');
  d.innerHTML = `<div class="dh"><h2>${esc(title)}</h2></div><div class="db">${body}</div><div class="df">${buttons.map(([l, c],
      i) => `<button class="btn ${c}" data-i="${i}">${esc(l)}</button>`).join('')}</div>`;
  d.querySelectorAll('.df button').forEach((b) => (b.onclick = async () => {
    const fn = buttons[+b.dataset.i][2];
    if (!fn || (await fn(d)) !== false) d.close();
  }));
  d.showModal();
  return d;
}
const confirmDlg = (title, text, ok) => dialog(title, `<p style="white-space:pre-wrap">${esc(text)}</p>`, [[t('cancel'), ''], [t('ok'), 'pri', ok]]);
async function call(fn, ...a) {
  const r = await API[fn](...a);
  if (r && r.err) {
    if (r.err === 'cancel') return r;
    if (r.err === 'regen') return confirmDlg(t('title'), t('e_regen'), () => call(fn, a[0], a[1], { ...a[2], force: true }));
    if (r.err === 'bad_list') return confirmDlg(t('bad_list'), r.kw.bad.join('\n') + (r.kw.n > 30 ? '\n…' : '') + '\n\n' + t('bad_cont'),
      () => (fn === 'act' ? call('act', a[0], a[1], { ...a[2], force: true }) : call('open_file', r.kw.path, true)));
    toast(t('e_' + r.err, r.kw), 'bad');
  }
  await poll();
  return r;
}
const act = (a, args = {}, tid = VIEW) => call('act', tid, a, args);

// ---------- 侧边栏 ----------
function navDot(id) {
  const j = S.tasks[id];
  const sts = (j.cards || []).map((c) => c.st);
  const tone = sts.some((s) => s === 'stalled') ? 'bad' : sts.some((s) => TONE[s] === 'wait') ? 'wait' : sts.some((s) => TONE[s] === 'run') ? 'run'
    : sts.length && sts.every((s) => s === 'done') ? 'ok' : '';
  return `<span class="dot ${tone}"></span>`;
}
function renderNav() {
  const item = (v, dot = '') => `<button data-view="${v}" class="${VIEW === v ? 'on' : ''}">` +
      `${ic(TICON[v])}${esc(t(TASKS.includes(v) ? 't_' + v : 'v_' + v))}${dot}</button>`;
  patch('nav', `<div class="grp">${t('g_tasks')}</div>${TASKS.map((v) => item(v, navDot(v))).join('')}<div class="grp">${t('g_data')}</div>` +
      `${['dashboard', 'history', 'prompts'].map((v) => item(v)).join('')}`);
}
function applyLang() {
  if (LANGSIG === S.lang) return;
  LANGSIG = S.lang; CACHE = {}; document.documentElement.lang = S.lang;
  document.querySelectorAll('[data-t]').forEach((e) => (e.textContent = t(e.dataset.t)));
  $('#btn-settings').innerHTML = ic('gear') + esc(t('settings')); $('#btn-help').innerHTML = ic('book') + esc(t('help'));
  $('#langs').innerHTML = LANGS.map((l, i) => `<button data-lang="${l}" class="${l === S.lang ? 'on' : ''}">${['中', 'Pt', 'En'][i]}</button>`).join('');
  $('#fab').innerHTML = ic('bot'); $('#ai-close').innerHTML = ic('x');
  $('#ai-send').innerHTML = ic('send') + esc(t('ai_send')); $('#ai-q').placeholder = t('ai_ph');
  document.title = t('title');
}

// ---------- 主循环 ----------
async function poll() {
  S = await API.state();
  for (const [, code, kw] of S.msgs || []) code === 'locked_final' ? dialog(t('title'), esc(t('e_locked_final', kw)), [[t('cancel'), ''],
      [t('retry'), 'pri', () => act('write')]])
    : toast(code === 'autosaved' ? t('autosaved', kw) + '   ' + (kw.s || '') : t('e_' + code, kw), code === 'autosaved' ? 'ok' : 'bad');
  render();
}
function render() {
  applyLang(); renderNav();
  const v = VIEWS[VIEW] || VIEWS.afastamento, sig = VIEW + S.lang + (v.sig ? v.sig() : '');
  if (CACHE.main !== sig) { CACHE = { nav: CACHE.nav, main: sig }; $('#main').innerHTML = v.full(); v.mount?.(); }
  v.update?.();
  $('#ai-watch').textContent = t('ai_watch', { v: t(TASKS.includes(VIEW) ? 't_' + VIEW : 'v_' + VIEW) });
}

// ---------- 任务页：请假 / 家属 / 离职 ----------
const head = (extra = '') => `<div class="head">${ic(TICON[VIEW])}<h1>${esc(t(TASKS.includes(VIEW) ? 't_' + VIEW : 'v_' + VIEW))}</h1>${extra}</div>`;
const emptyFile = (more = '') => `<div class="card empty">${ic('file')}<p>${esc(t('nofile'))}</p>` +
    `<div class="row" style="justify-content:center">${btn('pick', t('pick'), 'file', 'pri')}${more}</div></div>`;
function cardBtns(c) {
  const st = c.st, a = ['idle', 'manual'].includes(st) ? ['resume', 'b_open'] : ['ready', 'login'].includes(st) ? ['go', 'b_go']
    : ['paused', 'stopped'].includes(st) ? ['resume', 'b_resume'] : ['pause', 'b_pause'];
  const second = !c.tab && st !== 'done' ? ['open', 'open_b', 'globe'] : [c.hidden ? 'show' : 'hide', c.hidden ? 'b_show' : 'b_hide', 'eye'];
  return `<div class="row"><button class="btn pri sm" data-a="${a[0]}" data-k="${c.k}" ${st === 'done' ? 'disabled' : ''}>` +
      `${ic(a[0] === 'pause' ? 'pause' : 'play')}${esc(t(a[1]))}</button>
    <button class="btn sm" data-a="${second[0]}" data-k="${c.k}" ${second[0] !== 'open' && !c.tab ? 'disabled' : ''}>` +
        `${ic(second[2])}${esc(t(second[1]))}</button></div>`;
}
const MENU = (k, items) => `<div class="menu"><button class="icon" data-menu aria-label="${esc(t('more'))}">${ic('more')}</button><div>` +
    `${items.map(([a, l, i]) => `<button data-a="${a}" data-k="${k}">${ic(i)}${esc(t(l))}</button>`).join('')}</div></div>`;
for (const id of ['afastamento', 'dependentes', 'rescisao']) VIEWS[id] = {
  sig: () => { const j = job(); return JSON.stringify([j.xlsx, j.n, j.opts, j.cards.length, j.sel, S.browser]); },
  full() {
    const j = job();
    if (!j.xlsx) return head() + emptyFile();
    const o = j.opts, rng = j.sel !== null && j.sel !== j.n ? t('sel_n', { n: j.sel }) : t('all_n', { n: j.n });
    return head(`<span class="pill">${esc(j.page)}</span>`) + `<div class="hint">${esc(t('steps', { page: j.page }))}</div>
    <div class="card" style="display:grid;gap:12px"><div class="row">${ic('file')}<b>${esc(base(j.xlsx))}</b><span class="muted small">` +
        `${esc(t('stat', { n: j.n, a: j.rmin, z: j.rmax }))}</span>
      ${btn('pick', t('change'), '', 'sm')}<span class="grow"></span>${btn('open_all', t('open_b'), 'globe')}${btn('start', t('start'), 'play', 'pri')}</div>
      <div class="row"><span class="muted">${esc(t('mode'))}</span>${seg('mode', j.modes.map((m) => [m, t('m_' + m)]), o.mode)}
      ${j.parallel ? `<span class="muted">${esc(t('win'))}</span>${seg('win', [1, 2, 3, 4, 5, 6].map((n) => [n, n]), o.win)}` : ''}
      <span class="muted">${esc(t('browser'))}</span>${seg('browser', S.browsers.map((b) => [b, b[0].toUpperCase() + b.slice(1)]), S.browser)}</div>
      <details><summary class="muted">${esc(t('range'))}: ${esc(rng)}</summary><div class="row" style="margin-top:8px">
      ${['from', 'to', 'limit', 'rows'].map((k) => `<label class="f">` +
          `${esc(t(k))}<input data-opt="${k}" value="${esc(o[k])}" size="${k === 'rows' ? 28 : 6}"></label>`).join('')}</div></details></div>
    <div class="kpis" id="kpis"></div>` +
    `<div id="cards" class="${['grid3', '', 'grid2', 'grid3', 'grid2'][j.cards.length] ?? 'grid3'}"></div><div id="foot"></div>`;
  },
  update() {
    const j = job();
    if (!j.xlsx) return;
    const tot = j.total, n = tot.n;
    patch('kpis', [['k_prog', `${tot.done}/${n}`, ''], ['k_ok', tot.ok, 'ok'], ['k_mid', tot.mid, 'mid'], ['k_bad', tot.bad, 'bad']]
      .map(([k, v, c]) => `<div class="kpi ${c}"><span>${esc(t(k))}</span><b>${v}</b></div>`).join(''));
    patch('cards', j.cards.length ? j.cards.map((c) => { const tone = TONE[c.st] || '';
      return `<div class="card wcard ${tone === 'ok' && c.st === 'done' ? 'ok' : tone === 'bad' ? 'bad' : ''}"><header><b>${esc(t('w_t',
          { k: c.k }))}</b>${pill(c.st, t('st_' + c.st, { page: j.page }))}
        <span class="grow"></span>${MENU(c.k, [['copy', 'm_copy', 'copy'], ['paste', 'm_paste', 'paste'], ['log', 'm_log', 'list']])}</header>
        <div class="bar ${tone === 'bad' ? 'bad' : c.st === 'done' ? 'ok' : ''}"><i style="width:${Math.min(100, (100 * c.did) / Math.max(1,
            c.share))}%"></i></div>
        <div>${esc(t('w_did', { d: c.did }))}　${cnt(c.ok, c.mid, c.bad)}</div><div class="muted small">${c.cur ? esc(t('w_cur',
            { r: c.cur })) : '&nbsp;'}</div>${cardBtns(c)}</div>`; }).join('')
      : `<div class="card empty">${esc(t('w_none'))}</div>`);
    patch('foot', `<div class="foot"><b>${esc(t('total'))}</b><div class="bar"><i style="width:${n ? (100 * tot.done) / n : 0}%"></i></div>` +
        `<span>${n ? `${tot.done}/${n}` : ''}
      ${tot.eta ? `　<span class="muted">${esc(t('w_eta', { e: tot.eta[0], r: tot.eta[1] }))}</span>` : ''}</span><span class="grow"></span>` +
          `${n ? cnt(tot.ok, tot.mid, tot.bad) : ''}
      ${j.busy ? btn('pause_all', t('pause_all'), 'pause') : ''}${j.last ? btn('open_last', t('open') + ' ' + base(j.last[0]),
          'file') : ''}${btn('write', t('write'), 'down', 'okb')}</div>`);
  },
  ctx() { const j = job(); return { name: VIEW, file: base(j.xlsx), n: j.n, opts: j.opts, total: j.total, cards: j.cards.map(({ k, st, did,
      ok, mid, bad, cur }) => ({ k, st, did, ok, mid, bad, cur })) }; },
};
ICONS.list = '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>';

// ---------- 调动页（B 模式） ----------
const TPMSG = { need_filter: 'tp_need_filter', top: 'tp_top', halted: 'tp_halted', stopped: 'tp_stopped', verify_wait: 'tp_verify_wait', done: 'tp_done' };
VIEWS.transfer = {
  sig: () => { const j = job(); return JSON.stringify([j.xlsx, j.n, j.opts, (j.groups || []).length, (j.cards || []).length, j.info?.bad]); },
  full() {
    const j = job(), fr = `<label class="row muted">${esc(t('from_row'))}<input data-topt="start" value="${esc(j.opts.start)}" size="4"></label>`;
    if (!j.n) return head() + emptyFile(btn('paste_tbl', t('paste_tbl'), 'paste') + fr);
    const i = j.info;
    return head(`<span class="pill">Transfers</span>`) + `<div class="card" style="display:grid;gap:10px"><div class="row">${ic('file')}<b>` +
        `${esc(j.xlsx ? base(j.xlsx) : t('paste_tbl'))}</b>
      <span class="muted small">${esc(t('info', i))}</span>${i.bad ? pill('stopped', t('chk_bad', { n: i.bad })) : pill('done', t('chk_ok'))}
      <span class="grow"></span>${btn('pick', t('change'), '', 'sm')}${btn('paste_tbl', t('paste_tbl'), 'paste', 'sm')}</div>
      <div class="row">${fr}<label class="row muted">` +
          `${esc(t('skip'))}<input data-topt="skip" value="${esc(j.opts.skip)}" placeholder="${esc(t('skip_ph'))}" size="26"></label>
      <span class="muted">${esc(t('win'))}</span>${seg('twin', [1, 2, 3].map((n) => [n, n]), j.opts.win)}<span class="muted">${esc(t('browser'))}</span>
      ${seg('browser', S.browsers.map((b) => [b, b[0].toUpperCase() + b.slice(1)]), S.browser)}<span class="grow"></span>${btn('start',
          t('start'), 'play', 'pri')}</div>
      <div class="muted small">${esc(t('folder'))}: <a href="#" data-act="open_work">${esc(j.work)}</a></div></div>
      <div id="tcards" class="grid2"></div>
      <div class="card"><div class="row" style="margin-bottom:8px"><h2 style="margin:0">${esc(t('groups_n', { n: j.groups.length }))}</h2>` +
          `<span id="ttotal"></span><span class="grow"></span>
        ${btn('v_sel', t('v_sel'), 'search', 'sm')}${btn('v_all', t('v_all'), 'search', 'sm')}${btn('v_pending', t('v_pending'), 'redo', 'sm')}
        <input id="vregs" placeholder="${esc(t('v_regs'))}" size="18">${btn('v_regs', t('v_regs'), '', 'sm')}${btn('redo', t('redo'), 'redo',
            'sm')}${btn('write', t('write'), 'down', 'okb sm')}
        ${MENU(0, [['paste_res', 'paste_res', 'paste'], ['copy_script', 'copy_script', 'copy'], ['copy_filter', 'copy_filter', 'filter']])}</div>
      <div class="scroll"><table class="tbl" id="groups"><thead><tr>${t('g_cols').map((h, i) => `<th class="${[2, 4, 5, 6, 7, 8,
          9].includes(i) ? 'n' : ''}">${esc(h)}</th>`).join('')}</tr></thead><tbody></tbody></table></div></div>`;
  },
  update() {
    const j = job();
    if (!j.n) return;
    patch('tcards', j.cards.map((c) => { const tone = TONE[c.st] || '', m = TPMSG[c.st];
      const b = c.st === 'need_filter' ? btn('', t('b_refilter'), 'filter', 'sm', `data-ta="refilter" data-k="${c.k}"`) + btn('',
          t('b_skip'), 'skip', 'sm', `data-ta="skip" data-k="${c.k}"`)
        : ['top', 'halted', 'stopped'].includes(c.st) ? btn('', t('b_continue'), 'play', 'pri sm',
            `data-ta="continue" data-k="${c.k}"`) + (c.st !== 'top' ? btn('', t('b_skip'), 'skip', 'sm', `data-ta="skip" data-k="${c.k}"`) : '') : '';
      const pr = c.st === 'paused' ? btn('', t('b_resume'), 'play', 'sm', `data-ta="resume" data-k="${c.k}"`) : c.st !== 'done' ? btn('',
          t('b_pause'), 'pause', 'sm', `data-ta="pause" data-k="${c.k}"`) : '';
      return `<div class="card wcard ${tone === 'wait' ? 'wait' : tone === 'bad' ? 'bad' : c.st === 'done' ? 'ok' : ''}"><header><b>` +
          `${esc(t('w_t', { k: c.k }))}</b>${pill(c.st, t('st_' + c.st, { page: 'Transfers' }))}</header>
        ${c.g ? `<div><b>${esc(t('tp_group', { g: c.g, rows: c.rows, n: c.n }))}</b></div>` : ''}${m ? `<div>${esc(t(m))}</div>` : ''}
        ${c.logs && c.logs.length ? `<div class="logs">${esc(c.logs.join('\n'))}</div>` : ''}<div class="row">` +
            `${b}${pr}${!c.tab && c.st !== 'done' ? btn('', t('open_b'), 'globe', 'sm', `data-ta="open" data-k="${c.k}"`) : ''}</div></div>`; }).join(''));
    const T = j.total;
    patch('ttotal', `<span class="muted small">${cnt(T.ok + T.dis, T.q, T.no)} ${esc(t('g_cols')[9])} ${T.none}</span>`);
    const tb = $('#groups tbody');
    const rows = j.groups.map((g) => `<tr data-g="${g.g}" class="${SELG.has(g.g) ? 'sel' : ''} ${g.status === 'current' ? 'cur' : ''}"><td>` +
        `${g.warn ? ic('alert') : ''}G${g.g}${g.redo ? ' · ' + esc(t('redo_tag')) : ''}</td>
      <td>${g.rows}</td><td class="n">${g.n}</td><td>${esc(g.first)}</td>${['sub', 'ok', 'dis', 'no', 'q',
          'none'].map((k) => `<td class="n">${g[k] || ''}</td>`).join('')}
      <td>${pill(g.status === 'done' ? 'done' : g.status === 'current' ? 'running' : '', t('gs_' + g.status))}</td></tr>`).join('');
    if (tb && CACHE.gtb !== rows) { tb.innerHTML = rows; CACHE.gtb = rows; }
  },
  ctx() { const j = job(); return { name: 'transfer', info: j.info, total: j.total, cards: j.cards, groups: (j.groups || []).map(({ g, rows,
      n, ok, dis, no, q, none, status }) => ({ g, rows, n, ok, dis, no, q, none, status })) }; },
};

// ---------- 事件 ----------
const H = {
  pick: () => call('pick', VIEW),
  start: () => act('start', { arm: true }), open_all: () => act('start', { arm: false }), pause_all: () => act('pause_all'),
  write: async () => { const r = await act('write'); if (r.ok && r.path) toast(t('written', { p: r.path }), 'ok'); },
  open_last: () => API.open(job().last[0]), open_work: () => API.open(job().work),
  paste_tbl: () => act('paste_table', { start: job().opts.start }),
  paste_res: () => act('paste_result'),
  copy_script: () => selOne((g) => act('copy_script', { g }).then((r) => r.ok && toast(t('copied'), 'ok'))),
  copy_filter: () => selOne((g) => act('copy_filter', { g }).then((r) => r.ok && toast(t('filter_copied', { g }), 'ok'))),
  v_sel: () => SELG.size ? verify({ groups: [...SELG] }) : toast(t('e_nobody'), 'bad'), v_all: () => verify({}), v_pending: () => verify({ pending: true }),
  v_regs: () => verify({ regs: $('#vregs').value }),
  redo: () => { const K = t('kinds');
    dialog(t('redo'), `<p class="muted">${esc(t('redo_hint'))}</p>${Object.entries(K).map(([k, l]) => `<label class="row">` +
        `<input type="checkbox" value="${esc(k)}" ${k[0] === '❌' ? 'checked' : ''}>${esc(l)}</label>`).join('')}
      <label class="f">${esc(t('redo_add'))}<input id="r-add"></label><label class="f">${esc(t('redo_ex'))}<input id="r-ex"></label>`,
    [[t('cancel'), ''], [t('ok'), 'pri', async (d) => { const r = await act('redo',
        { kinds: [...d.querySelectorAll('input:checked')].map((x) => x.value), add: $('#r-add').value, ex: $('#r-ex').value });
      if (r.ok) toast(t('redo_ok', { gs: r.groups.map((g) => 'G' + g).join(' ') }), 'ok'); }]]); },
};
const selOne = (fn) => (SELG.size === 1 ? fn([...SELG][0]) : toast(t('pick_group'), 'bad'));
const verify = async (a) => { const r = await act('verify', a); if (r.ok) toast(t('verify_queued'), 'ok'); };
async function cardAct(a, k) {
  if (a === 'log') { const r = await API.act(VIEW, 'log', { k }); return dialog(t('m_log'), `<pre class="logs" style="color:var(--ink)">` +
      `${esc((r.log || []).map((x) => x.join('  ')).join('\n') || '—')}</pre>`, [[t('close'), 'pri']]); }
  if (a === 'copy') return act('copy', { k }).then((r) => r.ok && toast(t('copied'), 'ok'));
  if (a === 'paste') return act('paste', { k });
  return act('card', { k, a });
}
document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-view],[data-act],[data-a],[data-ta],[data-seg],[data-lang],[data-menu],tr[data-g]');
  document.querySelectorAll('.menu.open').forEach((m) => m !== el?.parentElement && m.classList.remove('open'));
  if (!el) return;
  const d = el.dataset;
  if (d.view) { VIEW = d.view; localStorage.setItem('view', VIEW); CACHE.main = ''; render(); $('#main').focus(); }
  else if ('menu' in d) el.parentElement.classList.toggle('open');
  else if (d.lang) call('settings', { lang: d.lang });
  else if (d.act) { e.preventDefault(); H[d.act]?.(); }
  else if (d.a) cardAct(d.a, +d.k);
  else if (d.ta) act('card', { k: +d.k, a: d.ta });
  else if (d.seg === 'browser') call('settings', { browser: d.v });
  else if (d.seg === 'twin') act('set', { win: d.v });
  else if (d.seg) act('set', { [d.seg]: d.v });
  else if (d.g) {                                   // 点组：单选；Ctrl / Shift 多选；再点一次取消
    const g = +d.g;
    if (e.ctrlKey || e.shiftKey) SELG.has(g) ? SELG.delete(g) : SELG.add(g);
    else SELG = new Set(SELG.has(g) && SELG.size === 1 ? [] : [g]);
    CACHE.gtb = ''; render();
  }
});
document.addEventListener('change', (e) => {
  const d = e.target.dataset;
  if (d.opt) act('set', { [d.opt]: e.target.value });
  if (d.topt) act('set', { [d.topt]: e.target.value });
});
$('#btn-help').onclick = () => call('manual');
$('#btn-settings').onclick = () => settingsDlg();

// ---------- 设置（三页同时在，切页只换显示，保存一次写全部） ----------
async function settingsDlg(tab = 'general') {
  const s = await API.settings(null), tr = S.tasks.transfer.cfg || { rules: [], steps: {} };
  const rules = JSON.parse(JSON.stringify(tr.rules || [])), steps = { ...(tr.steps || {}) }, lf = S.lang === 'zh' ? 'zh' : 'pt';
  const opts = (xs, cur) => xs.map(([v, l]) => `<option value="${esc(v)}" ${v === cur ? 'selected' : ''}>${esc(l)}</option>`).join('');
  const ruleRows = () => rules.map((r, i) => `<tr><td><input data-r="${i}" data-f="re" value="${esc(r.re)}" size="30"></td>
    <td><input data-r="${i}" data-f="action" value="${esc(r.action)}" size="8" list="acts"></td><td>` +
        `<input data-r="${i}" data-f="${lf}" value="${esc(r[lf])}" size="24"></td>
    <td><button class="icon" data-del="${i}" aria-label="${esc(t('del'))}">${ic('x')}</button></td></tr>`).join('');
  const pane = {
    general: `<label class="f">${esc(t('lang'))}<select id="set-lang">${opts(LANGS.map((l, i) => [l, ['中文', 'Português', 'English'][i]]),
        s.lang)}</select></label>
      <label class="f">${esc(t('browser'))}<select id="set-br">${opts(s.browsers.map((b) => [b, b]), s.browser)}</select></label>`,
    ai: `<label class="f">${esc(t('set_prov'))}<select id="set-prov">${opts(s.providers.map((p) => [p, p]), s.ai.provider)}</select></label>
      <label class="f">${esc(t('set_url'))}<input id="set-url" value="${esc(s.ai.base_url)}"></label><label class="f">` +
          `${esc(t('set_model'))}<input id="set-model" value="${esc(s.ai.model)}"></label>
      <label class="f">${esc(t('set_key'))}<input id="set-key" type="password" placeholder="${s.ai.has_key ? esc(t('key_saved')) : ''}">` +
          `</label><p class="muted small">${esc(t('set_note'))}</p>`,
    transfer: `<h3>${esc(t('rules'))}</h3><datalist id="acts">${['yes', 'no', 'continue', 'ok', 'confirm', 'cancel',
        'stop'].map((a) => `<option>${a}</option>`).join('')}</datalist>
      <table class="tbl"><thead><tr>${t('rule_cols').map((h) => `<th>${esc(h)}</th>`).join('')}<th></th></tr></thead><tbody id="rules">` +
          `${ruleRows()}</tbody></table>
      <div class="row">${btn('', t('add'), '', 'sm', 'id="r-new"')}${btn('', t('imp'), 'paste', 'sm', 'id="r-imp"')}${btn('', t('exp'),
          'copy', 'sm', 'id="r-exp"')}${btn('', t('reset'), 'redo', 'sm', 'id="r-reset"')}</div>
      <p class="muted small">${esc(t('rule_hint'))}</p><h3>${esc(t('steps_t'))}</h3>${Object.entries(t('step_names')).map(([k,
          l]) => `<label class="row"><span class="grow">${esc(l)}</span>
      <select data-step="${k}" ${k === 'top' ? 'disabled' : ''}>${opts([['auto', t('auto')], ['manual', t('manual')]],
          steps[k] === 'manual' ? 'manual' : 'auto')}</select></label>`).join('')}`,
  };
  const d = dialog(t('settings'), Object.entries(pane).map(([k, h]) => `<div data-pane="${k}">${h}</div>`).join(''), [[t('cancel'), ''],
      [t('save'), 'pri', async () => {
    await API.settings({ lang: $('#set-lang').value, browser: $('#set-br').value,
      ai: { provider: $('#set-prov').value, base_url: $('#set-url').value, model: $('#set-model').value, key: $('#set-key').value } });
    const r = await act('cfg_set', { cfg: { ...tr, rules, steps } }, 'transfer');
    if (r.err) return false;
    toast(t('saved'), 'ok');
  }]]);
  d.querySelector('.df .pri').id = 'set-save';
  d.querySelector('.dh').insertAdjacentHTML('afterend', `<div class="tabs">${Object.keys(pane).map((k) => `<button data-tab="${k}">` +
      `${esc(t('s_' + k))}</button>`).join('')}</div>`);
  const show = (k) => {
    d.querySelectorAll('[data-pane]').forEach((p) => (p.hidden = p.dataset.pane !== k));
    d.querySelectorAll('.tabs button').forEach((b) => b.classList.toggle('on', b.dataset.tab === k));
  };
  const wireRules = () => {
    d.querySelectorAll('[data-r]').forEach((x) => (x.oninput = () => (rules[+x.dataset.r][x.dataset.f] = x.value)));
    d.querySelectorAll('[data-del]').forEach((x) => (x.onclick = () => { rules.splice(+x.dataset.del, 1); $('#rules').innerHTML = ruleRows(); wireRules(); }));
  };
  d.querySelectorAll('.tabs button').forEach((b) => (b.onclick = () => show(b.dataset.tab)));
  d.querySelectorAll('[data-step]').forEach((x) => (x.onchange = () => (steps[x.dataset.step] = x.value)));
  $('#set-prov').onchange = (e) => { const [u, m] = s.defaults[e.target.value] || ['', '']; $('#set-url').value = u; $('#set-model').value = m; };
  $('#r-new').onclick = () => { rules.push({ re: '', action: 'stop', zh: '', pt: '' }); $('#rules').innerHTML = ruleRows(); wireRules(); };
  const reopen = async (r) => { if (r.ok) { d.close(); await poll(); settingsDlg('transfer'); } };
  $('#r-reset').onclick = () => confirm(t('reset_ask')) && act('cfg_reset', {}, 'transfer').then(reopen);   // 设置框占着 #dlg，这里用原生确认
  $('#r-imp').onclick = () => act('cfg_paste', {}, 'transfer').then(reopen);
  $('#r-exp').onclick = () => API.clipboard(JSON.stringify({ ...tr, rules, steps }, null, 2)).then(() => toast(t('copied'), 'ok'));
  wireRules();
  show(tab);
}

// ---------- AI 抽屉 ----------
const md = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\[([KD]\d+)\]/g, '<span class="cite">[$1]</span>').replace(/\n/g, '<br>');
const module_ = () => (TASKS.includes(VIEW) ? VIEW : VIEW === 'prompts' ? 'general' : 'dashboard');
function renderChat() {
  $('#chat').innerHTML = CHAT.length ? '' : `<div class="chat-empty">${esc(t('ai_hello'))}</div>`;
  $('#chat').innerHTML += CHAT.map((m, i) => m.who === 'me' ? `<div class="msg me">` +
      `${esc(m.text)}</div>` : m.who === 'err' ? `<div class="msg err">${esc(m.text)}</div>`
    : `<div class="msg ai">${md(m.text)}${m.sources?.length ? `<div class="src"><b>${esc(t('ai_src'))}</b>${m.sources.map((s,
        j) => `<button data-src="${i}.${j}">${esc(s.id)} · ${esc(s.title)}</button>`).join('')}</div>` : ''}
      ${m.sources ? `<div class="acts">${btn('', t('ai_copy'), 'copy', 'sm', `data-copy="${i}"`)}${VIEW === 'dashboard' ? btn('',
          t('ai_insert'), 'dash', 'sm', `data-ins="${i}"`) : ''}<span class="muted small">${esc(t('ai_mask'))}</span></div>` : ''}</div>`).join('');
  $('#chat').scrollTop = 1e9;
  const qs = [...((MODS[module_()] || {}).quick || []), ...(module_() !== 'general' ? (MODS.general || {}).quick || [] : [])];
  $('#quick').innerHTML = qs.map((q) => `<button data-q="${esc(q[S.lang])}">${esc(q[S.lang])}</button>`).join('');
}
async function ask(q) {
  q = q.trim();
  if (!q) return;
  const at = CHAT.push({ who: 'me', text: q }, { who: 'ai', text: t('ai_wait') }) - 1;   // 连着问时回答各回各的位置
  renderChat();
  const v = (VIEWS[VIEW].ctx || (() => ({ name: VIEW })))();
  const r = S.ai.ready ? await API.ask(v, q, module_(), null).catch((e) => ({ err: 'internal', kw: { e: String(e?.message || e) } }))
    : { err: 'nokey' };
  CHAT[at] = r.err ? { who: 'err', text: r.err === 'nokey' ? t('ai_nokey') : t('e_' + r.err, r.kw) } : r.blocked ? { who: 'ai',
      text: t('ai_blocked') }
    : { who: 'ai', text: r.answer, sources: r.sources };
  renderChat();
}
$('#fab').onclick = () => { $('#drawer').classList.toggle('open'); renderChat(); $('#ai-q').focus(); };
$('#ai-close').onclick = () => $('#drawer').classList.remove('open');
$('#ai-form').onsubmit = (e) => { e.preventDefault(); const q = $('#ai-q').value; $('#ai-q').value = ''; ask(q); };
$('#ai-q').onkeydown = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#ai-form').requestSubmit(); } };
$('#drawer').addEventListener('click', (e) => {
  const d = e.target.closest('[data-q],[data-src],[data-copy],[data-ins]')?.dataset;
  if (!d) return;
  if (d.q) ask(d.q);
  if (d.src) { const [i, j] = d.src.split('.').map(Number), s = CHAT[i].sources[j]; dialog(s.title, `<pre style="white-space:pre-wrap">` +
      `${esc(s.text)}</pre>`, [[t('close'), 'pri']]); }
  if (d.copy) API.clipboard(CHAT[+d.copy].text).then(() => toast(t('copied'), 'ok'));
  if (d.ins) window.addNote?.(CHAT[+d.ins].text);
});
window.app = { t, esc, ic, btn, seg, head, dialog, toast, call, act, md, base, patch, get S() { return S; }, get API() { return API; },
    get VIEW() { return VIEW; }, render };

// ---------- 启动 ----------
async function boot(api) {
  window.__booted = 'starting';                     // 防止事件和直接启动各来一次
  if (document.readyState === 'loading') await new Promise((r) => addEventListener('DOMContentLoaded', r));   // 等 views.js 也加载完
  API = api;
  MODS = await API.prompt_modules();
  await poll();
  setInterval(poll, 1000);
  window.__booted = true;
}
// pywebviewready 可能在这里注册监听之前就发过了：api 已经在就直接启动
const real = () => !window.__booted && window.pywebview?.api?.state && boot(window.pywebview.api);
if (window.FAKE_API) boot(window.FAKE_API);
else if (!real()) window.addEventListener('pywebviewready', real);
