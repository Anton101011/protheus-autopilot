// 看板 / 历史记录 / 提示词。数字全部来自历史库（Python 算），图表用 ECharts（离线）。
// 配色：任务 = dataviz 参考色板 1–4 号（相邻配对已验证）；结果档位 = 状态色 + 文字，不只靠颜色。
'use strict';
(() => {
  const { t, esc, ic, btn, seg, head, dialog, toast, call, md, base, patch } = window.app;
  const TC = { afastamento: '#257de0', dependentes: '#f47230', rescisao: '#00b894', transfer: '#f2a600' };
  const TIER = [['ok', '#15803D', 'k_ok'], ['mid', '#D97706', 'k_mid'], ['bad', '#B91C1C', 'k_bad']];
  const TASKS = Object.keys(TC), DAY = 864e5;
  const D = { period: 'p_month', task: '', data: null, notes: [], snap: null, charts: {} };
  const ymd = (ms) => { const d = new Date(ms); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2,
      '0')}-${String(d.getDate()).padStart(2, '0')}`; };   // 本地日期
  const range = (p) => ({ p_today: [ymd(Date.now()), null], p_week: [ymd(Date.now() - 6 * DAY), null], p_month: [ymd(Date.now() - 29 * DAY),
      null], p_all: [null, null] })[p];
  const tname = (k) => t('t_' + k);
  const AX = { axisLine: { lineStyle: { color: '#CBD5E1' } }, axisTick: { show: false }, axisLabel: { color: '#5B6474' },
      splitLine: { lineStyle: { color: '#EEF0F4' } } };
  const BASE = { textStyle: { fontFamily: 'Segoe UI, Microsoft YaHei UI, sans-serif' }, grid: { left: 44, right: 16, top: 34, bottom: 28, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } }, legend: { top: 0, left: 0, icon: 'roundRect', itemWidth: 10,
        itemHeight: 10, textStyle: { color: '#0F172A' } }, animationDuration: 300 };
  // 堆叠柱：段与段之间 2px 白缝，只有最上面一段圆角
  const top = (i, n) => ({ barMaxWidth: 26, itemStyle: { borderRadius: i === n - 1 ? [4, 4, 0, 0] : 0, borderColor: '#fff', borderWidth: 2 } });
  const sel = (name, items, cur) => `<select data-v-sel="${name}">${items.map(([v,
      l]) => `<option value="${esc(v)}" ${v === cur ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select>`;
  const tsel = (cur) => sel('task', [['', t('all_tasks')], ...TASKS.map((k) => [k, tname(k)])], cur);
  const kpis = (k) => [['kpi_n', k.n.toLocaleString(), ''], ['kpi_rate', k.n ? ((100 * k.ok) / k.n).toFixed(1) + '%' : '—', 'ok'],
      ['kpi_mid', k.mid, 'mid'], ['kpi_bad', k.bad, 'bad'],
    ['kpi_sec', k.sec_per ? Math.round(k.sec_per) + ' s' : '—', '']].map(([l, v, c]) => `<div class="kpi ${c}"><span>${esc(t(l))}</span><b>` +
        `${v}</b></div>`).join('');

  // ---------- 看板 ----------
  function charts(d) {
    const days = [...new Set(d.daily.map((x) => x.day))], has = TASKS.filter((k) => d.daily.some((x) => x.task === k));
    const opt = {
      c1: { ...BASE, xAxis: { type: 'category', data: days.map((x) => x.slice(5)), ...AX }, yAxis: { type: 'value', ...AX },
        series: has.map((k, i) => ({ type: 'bar', stack: 'd', name: tname(k), color: TC[k], ...top(i, has.length),
            data: days.map((day) => d.daily.find((x) => x.day === day && x.task === k)?.n || 0) })) },
      c2: { ...BASE, tooltip: { trigger: 'item' }, series: [{ type: 'pie', radius: ['42%', '62%'], center: ['50%', '57%'],
          itemStyle: { borderColor: '#fff', borderWidth: 2, borderRadius: 4 },
        label: { formatter: '{b}\n{c} ({d}%)', color: '#0F172A' }, data: TIER.map(([k, c, l]) => ({ name: t(l), value: d.kpi[k],
            itemStyle: { color: c } })) }] },
      c3: { ...BASE, legend: { show: false }, grid: { ...BASE.grid, left: 8 }, xAxis: { type: 'value', ...AX },
        yAxis: { type: 'category', inverse: true, data: d.reasons.map((r) => `${tname(r.task)} · ${r.code}`), ...AX },
        series: [{ type: 'bar', barMaxWidth: 18, itemStyle: { borderRadius: [0, 4, 4, 0] }, label: { show: true, position: 'right', color: '#0F172A' },
          data: d.reasons.map((r) => ({ value: r.n, itemStyle: { color: TC[r.task] } })) }] },
      c4: { ...BASE, xAxis: { type: 'category', data: d.by_task.map((x) => tname(x.task)), ...AX }, yAxis: { type: 'value', ...AX },
        series: TIER.map(([k, c, l], i) => ({ type: 'bar', stack: 't', name: t(l), color: c, ...top(i, TIER.length), data: d.by_task.map((x) => x[k]) })) },
    };
    for (const [id, o] of Object.entries(opt)) {
      const el = document.getElementById(id);
      if (!el) continue;
      D.charts[id]?.dispose();
      (D.charts[id] = echarts.init(el, null, { renderer: 'canvas' })).setOption(o);
    }
  }
  async function load() {
    const [since, until] = range(D.period);
    D.data = D.snap ? D.data : await window.app.API.dashboard({ since, until, task: D.task || null });
    D.fresh = Date.now();
    window.app.render();
    paint();
  }
  function paint() {
    const d = D.data;
    if (!d || !document.getElementById('dk')) return;
    patch('dk', kpis(d.kpi));
    patch('dnotes', D.notes.length ? `<div class="card"><h2>${ic('bot')} ${esc(t('ai_t'))}</h2>${D.notes.map((n) => `<div class="msg ai">` +
        `${md(n)}</div>`).join('')}</div>` : '');
    const runs = `<table class="tbl"><thead><tr>${t('h_cols').map((h, i) => `<th class="${i > 3 ? 'n' : ''}">${esc(h)}</th>`).join('')}</tr>` +
        `</thead><tbody>${d.runs.map((r) => `<tr data-run="${r.id}">
      <td>${esc(r.started)}</td><td>${esc(tname(r.task))}</td><td>${esc(base(r.xlsx))}</td><td>${esc(r.mode)}</td><td class="n">${r.n}</td>` +
          `<td class="n">${r.ok}</td><td class="n">${r.mid}</td><td class="n">${r.bad}</td></tr>`).join('')}</tbody></table>`;
    patch('druns', runs);
    if (d.kpi.n) charts(d);
  }
  window.addNote = (text) => { D.notes.push(text); paint(); toast(t('saved'), 'ok'); };
  window.openSnap = async (id) => {
    const s = await window.app.API.snapshot('get', { id });
    Object.assign(D, { data: s.data, snap: s.name, notes: s.answer ? [s.answer] : [], period: s.filters.period || D.period, task: s.filters.task || '' });
    document.querySelector('[data-view="dashboard"]').click();
  };
  const exportDash = (kind) => {
    const d = D.data;
    if (kind === 'pdf') return window.print();
    if (kind === 'xlsx') return call('export', 'xlsx', { name: 'dashboard', columns: t('h_cols'), rows: d.runs.map((r) => [r.started,
        tname(r.task), base(r.xlsx), r.mode, r.n, r.ok, r.mid, r.bad]) });
  };
  VIEWS.dashboard = {
    sig: () => JSON.stringify([D.period, D.task, D.snap, !!D.data, D.data?.kpi?.n]),
    full() {
      const d = D.data, empty = d && !d.kpi.n;
      return head(D.snap ? `<span class="pill ok">${ic('cam')}${esc(D.snap)}</span>` : '') + `<div class="row noprint"><span class="muted">` +
          `${esc(t('d_period'))}</span>
        ${seg('period', ['p_today', 'p_week', 'p_month', 'p_all'].map((p) => [p, t(p)]), D.period)}${tsel(D.task)}<span class="grow"></span>
        ${btn('', t('snap'), 'cam', '', 'data-d="snap"')}${btn('', t('e_xlsx'), 'down', '', 'data-d="xlsx"')}${btn('', t('e_pdf'), 'file',
            '', 'data-d="pdf"')}</div>
        <div class="kpis" id="dk"></div>${empty ? `<div class="card empty">${esc(t('empty_hist'))}</div>` : `<div class="grid2">
        ${[['c1', 'c_daily'], ['c2', 'c_tiers'], ['c3', 'c_reasons'], ['c4', 'c_tasks']].map(([id, l]) => `<div class="card">` +
            `<div class="row"><h2 class="grow">${esc(t(l))}</h2>
        <button class="icon noprint" data-png="${id}" aria-label="PNG">${ic('down')}</button></div><div class="chart" id="${id}"></div>` +
            `</div>`).join('')}</div>`}
        <div id="dnotes"></div><div class="card"><h2>${esc(t('d_runs'))}</h2><div class="scroll" id="druns"></div></div>`;
    },
    mount() { D.snap || Date.now() - (D.fresh || 0) < 2000 ? paint() : load(); },   // 每次进看板重新取数；刚取过（重画引起的）就不重复取
    ctx: () => ({ name: 'dashboard', period: t(D.period), since: range(D.period)[0], task: D.task || 'all', snapshot: D.snap,
        ...(D.data ? { kpi: D.data.kpi, by_task: D.data.by_task, reasons: D.data.reasons, daily: D.data.daily } : {}) }),
  };

  // ---------- 历史记录 ----------
  const Hs = { tab: 'runs', run: null, rows: [], q: '', task: '', period: 'p_all' };
  async function hload() {
    const A = window.app.API, [since] = range(Hs.period);
    Hs.rows = Hs.run ? await A.history_q({ kind: 'results',
        run: Hs.run.id }) : Hs.tab === 'search' ? (Hs.q ? await A.history_q({ kind: 'search', q: Hs.q }) : [])
      : await A.history_q({ kind: Hs.tab, task: Hs.task || null, since });
    hpaint();
  }
  function hpaint() {
    const R = Hs.rows, tr = (cells) => `<tr>${cells.map((c) => `<td>${c}</td>`).join('')}</tr>`;
    const tbl = (cols, body, num = []) => `<table class="tbl"><thead><tr>${cols.map((h, i) => `<th class="${num.includes(i) ? 'n' : ''}">` +
        `${esc(h)}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table>`;
    const tier = (x) => window.app.S && `<span class="pill ${{ ok: 'ok', mid: 'wait', bad: 'bad' }[x]}">${esc(t({ ok: 'k_ok', mid: 'k_mid',
        bad: 'k_bad' }[x]))}</span>`;
    let html;
    if (Hs.run) html = `<div class="row" style="margin-bottom:8px">${btn('', t('back'), '', 'sm', 'data-h="back"')}<b>` +
        `${esc(tname(Hs.run.task))} · ${esc(base(Hs.run.xlsx))} · ${esc(Hs.run.started)}</b>
      <span class="grow"></span>${btn('', t('e_xlsx'), 'down', 'sm', 'data-h="xlsx"')}</div>` + tbl(t('r_cols'), R.map((r) => tr([r.row,
          esc(r.key), esc(r.code), tier(r.tier), esc(r.detail)])).join(''));
    else if (Hs.tab === 'runs') html = tbl(t('h_cols'), R.map((r) => `<tr data-hrun="${r.id}"><td>${esc(r.started)}</td><td>` +
        `${esc(tname(r.task))}</td><td>${esc(base(r.xlsx))}</td><td>${esc(r.mode)}</td>
      <td class="n">${r.n}</td><td class="n">${r.ok}</td><td class="n">${r.mid}</td><td class="n">${r.bad}</td></tr>`).join(''), [4, 5, 6, 7]);
    else if (Hs.tab === 'search') html = tbl([t('h_cols')[0], t('h_cols')[1], t('h_cols')[2], ...t('r_cols')],
        R.map((r) => tr([esc(r.started), esc(tname(r.task)), esc(base(r.xlsx)),
      r.row, esc(r.key), esc(r.code), tier(r.tier), esc(r.detail)])).join(''));
    else if (Hs.tab === 'snaps') html = tbl([t('snap_name'), t('h_cols')[0], ''], R.map((s) => tr([esc(s.name), esc(s.at), `${btn('',
        t('open'), 'eye', 'sm', `data-snap="${s.id}"`)}
      ${btn('', t('del'), 'x', 'sm', `data-sdel="${s.id}"`)}`])).join(''));
    else html = R.map((a) => `<div class="msg ai"><div class="muted small">${esc(a.at)} · ${esc(a.view)}</div><b>${esc(a.q)}</b><div>${md(a.a)}</div>
      <div class="muted small">${esc(t('ai_src'))}: ${esc(a.sources.join(' / '))}</div></div>`).join('');
    patch('hbody', R.length || Hs.tab !== 'search' ? html || `<div class="empty">${esc(t('empty_hist'))}</div>` : '');
  }
  VIEWS.history = {
    sig: () => JSON.stringify([Hs.tab, Hs.task, Hs.period, !!Hs.run]),
    full: () => head() + `<div class="tabs" style="padding:0">${['runs', 'search', 'snaps',
        'answers'].map((k) => `<button data-htab="${k}" class="${Hs.tab === k ? 'on' : ''}">${esc(t('h_' + k))}</button>`).join('')}</div>
      <div class="row">${Hs.tab === 'runs' ? `${seg('hperiod', ['p_today', 'p_week', 'p_month', 'p_all'].map((p) => [p, t(p)]),
          Hs.period)}${sel('htask', [['', t('all_tasks')], ...TASKS.map((k) => [k, tname(k)])], Hs.task)}` : ''}
      ${Hs.tab === 'search' ? `<input id="hq" value="${esc(Hs.q)}" placeholder="${esc(t('h_search'))}" size="30">${btn('', t('h_search'),
          'search', 'pri sm', 'data-h="search"')}` : ''}</div>
      <div class="card"><div class="scroll" style="max-height:none" id="hbody"></div></div>`,
    mount: hload,
    ctx: () => ({ name: 'history', tab: Hs.tab, run: Hs.run, rows: Hs.rows.slice(0, 50) }),
  };

  // ---------- 提示词 ----------
  const P = { module: 'general', cur: null, versions: [], answer: null };
  const MODS = ['general', 'afastamento', 'dependentes', 'rescisao', 'transfer', 'dashboard'];
  const mname = (m) => (TASKS.includes(m) ? tname(m) : t('m_' + m));
  async function pload() {
    const A = window.app.API;
    [P.cur, P.versions] = await Promise.all([A.prompts('get', { module: P.module }), A.prompts('versions', { module: P.module })]);
    const ta = document.getElementById('ptext');
    if (ta) ta.value = P.cur.system;
    ppaint();
  }
  function ppaint() {
    patch('pver', P.versions.map((v) => `<div class="row"><span class="muted small">${esc(v.at)}</span>${v.active ? `<span class="pill ok">` +
        `${esc(t('pr_active'))}</span>`
      : btn('', t('pr_use'), '', 'sm', `data-pv="${v.id}"`)}<span class="small grow">${esc(v.text.slice(0, 90))}</span></div>`).join('') || '—');
    patch('pquick', (P.cur?.quick || []).map((q) => `<span class="pill">${esc(q[window.app.S.lang])}</span>`).join(' '));
    patch('pans', P.answer ? `<div class="msg ai">${md(P.answer)}</div>` : '');
  }
  VIEWS.prompts = {
    sig: () => P.module,
    full: () => head() + `<div class="hint">${esc(t('pr_hint'))}</div><div class="row"><span class="muted">${esc(t('pr_module'))}</span>` +
        `${seg('pmod', MODS.map((m) => [m, mname(m)]), P.module)}</div>
      <div class="grid2"><div class="card" style="display:grid;gap:10px"><textarea id="ptext" rows="9"></textarea><div class="row">${btn('',
          t('pr_save'), 'check', 'pri', 'data-p="save"')}
      ${btn('', t('pr_default'), 'redo', '', 'data-p="default"')}</div><label class="f">${esc(t('pr_test_q'))}<input id="pq"></label>
      <div class="row">${btn('', t('pr_try'), 'play', '', 'data-p="try"')}</div><div id="pans"></div></div>
      <div class="card"><h2>${esc(t('pr_versions'))}</h2><div id="pver" style="display:grid;gap:6px"></div><h2 style="margin-top:14px">` +
          `${esc(t('pr_quick'))}</h2><div id="pquick"></div></div></div>`,
    mount: pload,
    ctx: () => ({ name: 'prompts', module: P.module, draft: document.getElementById('ptext')?.value }),
  };

  // ---------- 事件 ----------
  document.addEventListener('click', async (e) => {
    const el = e.target.closest('[data-seg],[data-d],[data-png],[data-htab],[data-h],[data-hrun],[data-snap],[data-sdel],[data-p],[data-pv]');
    if (!el) return;
    const d = el.dataset, A = window.app.API;
    if (d.seg === 'period') { D.period = d.v; D.snap = null; load(); }
    else if (d.seg === 'hperiod') { Hs.period = d.v; window.app.render(); hload(); }
    else if (d.seg === 'pmod') { P.module = d.v; P.answer = null; window.app.render(); pload(); }
    else if (d.d === 'snap') dialog(t('snap'), `<label class="f">` +
        `${esc(t('snap_name'))}<input id="snapn" value="${esc(t('v_dashboard') + ' ' + ymd(Date.now()))}"></label>`, [[t('cancel'), ''],
      [t('save'), 'pri', async () => { const r = await A.snapshot('save', { name: document.getElementById('snapn').value, view: 'dashboard',
          filters: { period: D.period, task: D.task },
        data: D.data, answer: D.notes.join('\n\n') }); if (r.ok) toast(t('snap_ok'), 'ok'); }]]);
    else if (d.d) exportDash(d.d);
    else if (d.png) call('export', 'png', { name: d.png, dataurl: D.charts[d.png].getDataURL({ pixelRatio: 2, backgroundColor: '#fff' }) });
    else if (d.htab) { Hs.tab = d.htab; Hs.run = null; window.app.render(); hload(); }
    else if (d.h === 'back') { Hs.run = null; window.app.render(); hload(); }
    else if (d.h === 'search') { Hs.q = document.getElementById('hq').value; hload(); }
    else if (d.h === 'xlsx') call('export', 'xlsx', { name: 'results', columns: t('r_cols'), rows: Hs.rows.map((r) => [r.row, r.key, r.code,
        r.tier, r.detail]) });
    else if (d.hrun) { Hs.run = Hs.rows.find((r) => r.id === +d.hrun); window.app.render(); hload(); }
    else if (d.snap) window.openSnap(+d.snap);
    else if (d.sdel) dialog(t('del'), esc(t('del_ask')), [[t('cancel'), ''], [t('ok'), 'pri', async () => { await A.snapshot('del',
        { id: +d.sdel }); hload(); }]]);
    else if (d.p === 'save') { await A.prompts('save', { module: P.module, text: document.getElementById('ptext').value }); toast(t('saved'), 'ok'); pload(); }
    else if (d.p === 'default') document.getElementById('ptext').value = P.cur.default;
    else if (d.p === 'try') { P.answer = t('ai_wait'); ppaint();
      const r = await A.ask({ name: 'prompts', module: P.module }, document.getElementById('pq').value || t('pr_test_q'), P.module,
          document.getElementById('ptext').value);
      P.answer = r.err ? t('e_' + r.err, r.kw) : r.blocked ? t('ai_blocked') : r.answer; ppaint(); }
    else if (d.pv) { await A.prompts('activate', { module: P.module, id: +d.pv }); pload(); }
  });
  document.addEventListener('change', (e) => {
    const d = e.target.dataset;
    if (d.vSel === 'task') { D.task = e.target.value; D.snap = null; load(); }
    if (d.vSel === 'htask') { Hs.task = e.target.value; hload(); }
  });
  document.addEventListener('click', (e) => { if (e.target.closest('[data-run]')) { const id = +e.target.closest('[data-run]').dataset.run;
    Hs.tab = 'runs'; Hs.run = D.data.runs.find((r) => r.id === id); document.querySelector('[data-view="history"]').click(); hload(); } });
})();
