// 离职勾选 · Rescisões em lote — 页面步骤（公共函数在 web/common.js）。只勾选，从不取消、从不点 Calculate。
const TARGETS = /*__TARGETS__*/[];

// ---------- 页面读取 ----------
const grid = () => [...document.querySelectorAll('wa-tgrid')].find((g) => g.shadowRoot?.textContent.includes('Registration'));
const cols = () => {
  const ths = [...grid().shadowRoot.querySelectorAll('thead th')].map(txt);
  return { reg: ths.indexOf('Registration'), name: ths.indexOf('Name'), branch: ths.indexOf('Branch') };
};
const rows = () => {
  const c = cols();
  return [...grid().shadowRoot.querySelectorAll('tbody tr')].map((tr) => ({
    tr, reg: txt(tr.children[c.reg]), name: txt(tr.children[c.name]), branch: txt(tr.children[c.branch]),
    regCell: tr.children[c.reg],
  })).filter((r) => /^\d{6}$/.test(r.reg));
};
const find = (reg) => rows().find((r) => r.reg === reg);
const stateOf = (tr) => {
  const s = tr?.querySelector('div.image-cell')?.getAttribute('style') || '';
  return s.includes('lbok') ? '已勾' : s.includes('lbno') ? '未勾' : '?';
};
const isSelected = (tr) => tr.classList.contains('selected-row') || tr.classList.contains('lost-selected-row');
const sig = () => rows().map((r) => r.reg).join(',');

// ---------- 操作 ----------
const blocked = () => !!document.querySelector('wa-dialog[blocked]');
const waitIdle = async (timeout = 10000) => {
  const t0 = Date.now();
  await sleep(300);
  while (blocked() && Date.now() - t0 < timeout) await sleep(100);
  await sleep(100);
};
const KEYCODES = { PageDown: 34, PageUp: 33, ArrowDown: 40, ArrowUp: 38 };
const pageKey = async (k) => {
  const el = grid().shadowRoot.querySelector('.horizontal-scroll') || grid();
  for (const type of ['keydown', 'keyup']) {
    el.dispatchEvent(new KeyboardEvent(type, { key: k, code: k, keyCode: KEYCODES[k], which: KEYCODES[k],
      bubbles: true, cancelable: true, composed: true }));
  }
  await waitIdle();
};

// ---------- 结果 ----------
const STORE = 'resc_results' + NS;
const results = new Map(Object.values(loadS(STORE)).map((v) => [v.reg, v])); // reg -> {row, status, detail, ts}
const persist = () => saveS(STORE, Object.fromEntries([...results.values()].map((v) => [v.row, v])));
const OK_STATUSES = ['成功', '原本已勾']; // 重跑时跳过这些人
const record = (t, status, detail = '') => {
  results.set(t.reg, { ...t, status, detail, runId, ts: new Date().toLocaleString('sv') }); persist();
  console.log(`[run] ${t.reg} ${t.name.slice(0, 25)} → ${status}${detail ? '（' + detail + '）' : ''}`);
};

const ctl = { stopping: false, running: false };
let runId = 0;
let consecutiveFail = 0;

async function processOne(t, dry) {
  let row = find(t.reg);
  if (!row) return false; // 不在屏幕上，稍后再处理
  if (!row.branch.startsWith(t.filial)) { record(t, '跳过-分支不一致', `表格: ${row.branch}`); return true; }
  const a = norm(row.name), b = norm(t.name);
  if (!(a.startsWith(b) || b.startsWith(a))) { record(t, '跳过-姓名不一致', `表格: ${row.name}`); return true; }
  if (stateOf(row.tr) === '已勾') { record(t, '原本已勾'); return true; }
  if (stateOf(row.tr) !== '未勾') { record(t, '失败', '读不到勾选状态'); consecutiveFail++; return true; }
  if (dry) { record(t, '试运行-找到'); return true; }

  // 1. 先选中
  for (let i = 0; i < 2 && !isSelected(row.tr); i++) {
    click1(row.regCell);
    await waitIdle();
    row = find(t.reg);
    if (!row) { record(t, '失败', '选中后行不在屏幕上'); consecutiveFail++; return true; }
    if (stateOf(row.tr) === '已勾') { record(t, '成功', '选中时已勾上'); consecutiveFail = 0; return true; }
  }
  if (!isSelected(row.tr)) { record(t, '失败', '无法选中该行'); consecutiveFail++; return true; }

  // 2. 双击勾选
  dbl(row.regCell);
  await waitIdle();
  row = find(t.reg);
  const after = row ? stateOf(row.tr) : '行不在屏幕上';
  if (after === '已勾') { record(t, '成功'); consecutiveFail = 0; }
  else { record(t, '失败', `双击后状态: ${after}`); consecutiveFail++; }
  return true;
}

async function start({ dry = false, limit = Infinity, from = '000000', to = '999999', rows: only } = {}) {
  if (ctl.running) { console.log('[run] 已经在运行'); return; }
  if (!grid()) { console.log('[run] 没找到表格，请确认在 Supplemental Termination in Batches 页面'); return; }
  ctl.running = true; ctl.stopping = false; consecutiveFail = 0; runId++;
  // 清掉上次的非成功记录（试运行、失败、未找到），成功的保留以便重跑时跳过
  for (const [reg, v] of results) if (dry || !OK_STATUSES.includes(v.status)) results.delete(reg);
  persist();
  const pending = new Map(TARGETS.filter((t) => !results.has(t.reg) && t.reg >= from && t.reg <= to && (!only || only.includes(t.row))).map((t) => [t.reg, t]));
  if (pending.size === 0) { console.log('[run] 名单里的人都已处理完'); ctl.running = false; return; }
  const minReg = [...pending.keys()].sort()[0];
  console.log(`[run] ${dry ? '试运行' : '正式运行'}开始，范围 ${from} ~ ${to}，待处理 ${pending.size} 人`);
  const t0 = Date.now();
  try {
    // 回到名单最小工号之前
    for (let i = 0; i < 3000 && rows()[0].reg > minReg; i++) {
      const before = sig(); await pageKey('PageUp');
      if (sig() === before) break;
    }
    let prevLast = null, stall = 0;
    while (!ctl.stopping && pending.size > 0) {
      let r = rows();
      const regs = r.map((x) => x.reg);
      if (regs.some((v, i) => i > 0 && v < regs[i - 1])) { console.log('[run] ⚠ 表格没有按 Registration 升序排列，停止'); break; }
      const first = regs[0], last = regs.at(-1);
      // 两屏之间的空隙里有待处理的人 → 记下来，不猜
      if (prevLast !== null) {
        for (const [reg, t] of pending) if (reg > prevLast && reg < first) { record(t, '未找到', `在翻页间隙 ${prevLast}~${first}`); pending.delete(reg); }
      }
      // 处理当前屏幕上的待处理人（点击后表格可能滚动，所以每次重新找）
      for (;;) {
        if (ctl.stopping) break;
        if (consecutiveFail >= 3) { console.log('[run] ⚠ 连续 3 次失败，自动停止'); ctl.stopping = true; break; }
        const vis = rows().find((x) => pending.has(x.reg));
        if (!vis) break;
        const t = pending.get(vis.reg);
        if (await processOne(t, dry)) pending.delete(t.reg);
        else break;
        if (!dry && [...results.values()].filter((v) => v.status === '成功' && v.runId === runId).length >= limit) {
          console.log(`[run] 已勾选 ${limit} 人，按 limit 停止`); ctl.stopping = true; break;
        }
      }
      if (ctl.stopping) break;
      // 当前屏幕范围内但表格里没有的人
      r = rows();
      const f2 = r[0].reg, l2 = r.at(-1).reg, seen = new Set(r.map((x) => x.reg));
      for (const [reg, t] of pending) if (reg >= f2 && reg <= l2 && !seen.has(reg)) { record(t, '未找到', '表格中没有这个工号'); pending.delete(reg); }
      if (pending.size === 0) break;
      prevLast = l2;
      const before = sig();
      await pageKey('PageDown');
      if (sig() === before) { if (++stall >= 3) break; } else stall = 0;
    }
    for (const [, t] of pending) if (!ctl.stopping) record(t, '未找到', '翻到表格末尾也没看到');
  } finally {
    ctl.running = false;
  }
  console.log(`[run] 结束（${ctl.stopping ? '已停止' : '完成'}），用时 ${Math.round((Date.now() - t0) / 1000)} 秒`);
  summary();
}

function summary() {
  const counts = {};
  for (const v of results.values()) counts[v.status] = (counts[v.status] || 0) + 1;
  console.log('[run] 统计 / Resumo / Summary:', JSON.stringify(counts));
  const bad = [...results.values()].filter((v) => !['成功', '原本已勾', '试运行-找到'].includes(v.status));
  if (bad.length) console.log('[run] 需要人工检查 / Verificar / Check:', bad.map((v) => `${v.reg} ${v.status} ${v.detail}`).join(' | '));
  return counts;
}

const json = () => JSON.stringify({ results: Object.fromEntries([...results.values()].map((v) => [v.row, v])) });
const progress = () => { const fin = TARGETS.filter((t) => results.has(t.reg)), counts = {};
  fin.forEach((t) => { const s = results.get(t.reg).status; counts[s] = (counts[s] || 0) + 1; });
  return { running: ctl.running, cur: null, n: TARGETS.length, done: fin.length, fin: fin.map((t) => t.row), counts, json: json() }; };
window.__a = window.__run = { start, stop: () => { ctl.stopping = true; console.log('[run] 收到停止指令，处理完当前这个人后停止'); },
  ready: () => !!grid(), progress, json, summary, results };
console.log(`[run] 已加载名单 ${TARGETS.length} 人（${TARGETS[0]?.reg} ~ ${TARGETS.at(-1)?.reg}）`);
