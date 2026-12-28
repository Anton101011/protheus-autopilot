// 家属导入 · Dependentes — 页面步骤（公共函数在 web/common.js）
// 每人：搜姓名 → 选中 → F11 导入 → Maintenance → Branch → 填 eSoc / Fam.Al → Confirm。
// 卡住（弹窗不认识、超时、填写失败）不停：关掉现场（从不点 Confirm/Save）→ 跳过 → 全部做完后自动重试一次。
// 进度存在浏览器 localStorage，刷新/重新注入后已完成的人不重做。
// 控制台：__a.start()  __a.stop()  __a.summary()  copy(__a.json())
if (window.__a?.ctl?.running) { console.log('[run] ⚠ 已有脚本在运行，本次未加载'); return; }
const TARGETS = /*__TARGETS__*/[];
const NAME_MAX = 28; // 搜索框最多 28 字符
const SYS_NAME_MAX = 30; // 系统 Name 字段 30 字符：精确匹配时比较前 30 个字符
const STORE = 'dep_results' + NS; // 多窗口各存各的

// ---------- 页面读取 ----------
const grid = () => deepAll().filter((x) => x.tagName === 'WA-TGRID').find((g) => {
  const ths = [...(g.shadowRoot?.querySelectorAll('thead th') || [])].map(txt);
  return ths.includes('Registration') && ths.includes('Name');
});
const rows = () => {
  const g = grid(); if (!g) return [];
  const ths = [...g.shadowRoot.querySelectorAll('thead th')].map(txt);
  const c = { branch: ths.indexOf('Branch'), reg: ths.indexOf('Registration'), name: ths.indexOf('Name'),
    cdesc: ths.indexOf('C Center des'), admit: ths.findIndex((h) => h.startsWith('Admis')) };
  const iso = (s) => { const m = s.match(/^(\d{2})\/(\d{2})\/(\d{4})$/); return m ? `${m[3]}-${m[1]}-${m[2]}` : s; }; // MM/DD/YYYY
  return [...g.shadowRoot.querySelectorAll('tbody tr')].map((tr) => ({
    branch: txt(tr.children[c.branch]), reg: txt(tr.children[c.reg]), name: txt(tr.children[c.name]), cdesc: txt(tr.children[c.cdesc]),
    admit: c.admit >= 0 ? iso(txt(tr.children[c.admit])) : '',
  })).filter((r) => r.name || r.reg);
};
const sig = () => JSON.stringify(rows());
// 按 Registration + Branch 定位行（同一个人可能在多个网点有相同 Registration 的记录）
const rowEl = (reg, branch) => {
  const g = grid(); if (!g) return null;
  const h = [...g.shadowRoot.querySelectorAll('thead th')].map(txt);
  const ci = h.indexOf('Registration'), bi = h.indexOf('Branch');
  const trs = [...g.shadowRoot.querySelectorAll('tbody tr')].filter((r) => txt(r.children[ci]) === reg && (!branch || txt(r.children[bi]) === branch));
  if (trs.length !== 1) return null; // 找不到或仍不唯一 → 不猜
  return { tr: trs[0], cell: trs[0].children[ci] };
};
const parts = () => {
  const tis = deepAll().filter((x) => x.tagName === 'WA-TEXT-INPUT' && x.shadowRoot?.querySelector('input') &&
    x.getBoundingClientRect().width > 0);
  // 优先：placeholder 是 "Search (Column)…" 的表格搜索框；
  // 否则：紧贴在表格表头上方（0~80px）、位于表格右半边的输入框（排除顶部全局菜单搜索）
  const g = grid();
  const gb = g?.getBoundingClientRect();
  const h = tis.find((x) => (x.shadowRoot.querySelector('input').placeholder || '').startsWith('Search (Column)')) ||
    (gb && tis.find((x) => {
      const b = x.getBoundingClientRect();
      return b.bottom <= gb.top + 5 && gb.top - b.bottom < 80 && b.left > gb.left + gb.width / 2;
    }));
  const el = h?.shadowRoot.querySelector('input');
  const ib = el?.getBoundingClientRect();
  const btn = el && (h.querySelector('button.button-image') || deepAll().filter((x) => x.tagName === 'BUTTON' && x.classList.contains('button-image'))
    .find((x) => { const b = x.getBoundingClientRect(); return b.width > 0 && Math.abs(b.top - ib.top) < 30 && b.left > ib.left; }));
  return { h, el, btn };
};

// ---------- 操作 ----------
const blocked = () => !!document.querySelector('wa-dialog[blocked]');
const waitIdle = async (timeout = 10000) => {
  const t0 = Date.now();
  await sleep(500);
  while (blocked() && Date.now() - t0 < timeout) await sleep(100);
  await sleep(300);
};
// 等表格稳定：服务器空闲且表格内容 1.2 秒不再变化（最多 12 秒）
const waitStable = async (before) => {
  const t0 = Date.now();
  let last = sig(), since = Date.now();
  while (Date.now() - t0 < 12000) {
    await sleep(200);
    const s = sig();
    if (s !== last) { last = s; since = Date.now(); continue; }
    if (!blocked() && s !== before && Date.now() - since >= 1200) return true;
    if (!blocked() && s === before && Date.now() - t0 >= 6000) return false; // 6 秒都没变化
  }
  return sig() !== before;
};

// want：期望出现的系统姓名（Excel 前 30 字符）。表格里一出现它就提前结束等待
async function search(key, want) {
  const { h, el, btn } = parts();
  if (!el || !btn) throw new Error('没找到搜索框或放大镜');
  const before = sig();
  el.focus();
  try { h.value = key; } catch (e) { /* 忽略 */ }
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, key);
  el.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  el.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
  btn.focus(); // 焦点离开输入框 → 提交值
  // 提交信号：服务器把值补空格到字段长度；最多等 3 秒，没等到就按老办法等空闲
  if (!(await waitFor(() => el.value !== key && norm(el.value) === norm(key), 3000))) await waitIdle();
  if (norm(el.value) !== norm(key)) throw new Error(`搜索框值没写进去：${el.value}`);
  btn.click();
  const hasWant = () => want && rows().some((r) => norm(r.name) === want);
  const t0 = Date.now();
  let last = sig(), since = Date.now();
  while (Date.now() - t0 < 12000) {
    await sleep(150);
    const cur = sig();
    if (cur !== last) { last = cur; since = Date.now(); continue; }
    if (blocked()) continue;
    // 快速通道：已出现要找的人，且 0.3 秒不再变化
    if (cur !== before && hasWant() && Date.now() - since >= 300) return { changed: true, list: rows() };
    // 常规：表格变了且 1.2 秒不再变化（没找到人、或姓名不完全一致时走这里）
    if (cur !== before && Date.now() - since >= 1200) return { changed: true, list: rows() };
    if (cur === before && Date.now() - t0 >= 6000) return { changed: false, list: rows() };
  }
  return { changed: sig() !== before, list: rows() };
}

// ---------- 导入（F11） ----------
// 只收集看得见的文字（关掉的旧弹窗可能还留在页面里）
const allText = (root) => {
  const seen = new Set(), out = [];
  for (const el of [root, ...deepAll(root)]) {
    if (el.getBoundingClientRect && !vis(el)) continue;
    for (const s of [el.shadowRoot ? txt(el.shadowRoot) : '', el.getAttribute?.('caption') || '']) {
      const v = s.replace(/<[^>]+>/g, '').trim();
      if (v && !seen.has(v)) { seen.add(v); out.push(v); }
    }
  }
  return out.join(' | ');
};
const isSelected = (tr) => tr.classList.contains('selected-row') || tr.classList.contains('lost-selected-row');
async function closeDialog(d) {
  const b = deepAll(d).filter((x) => (x.tagName === 'WA-BUTTON' || x.tagName === 'BUTTON') && vis(x))
    .find((x) => /fechar/i.test(txt(x) + ' ' + (x.getAttribute('caption') || '')));
  if (!b) return false;
  click1(b.shadowRoot?.querySelector('button') || b);
  await waitIdle();
  return !dialogs().includes(d);
}
// 返回 true = 继续下一个人；false = 停止整个运行（遇到不认识的情况，留给人工看）
async function doImport(t) {
  const prev = results.get(t.row);
  const done = (status, reason, detail) => record(t, status, { ...prev, stage: '导入', reason, detail });
  // 1. 选中该行
  let r = rowEl(prev.reg, prev.branch);
  if (!r) { done('失败', '导入前找不到该行', ''); return true; }
  if (!isSelected(r.tr)) { click1(r.cell); await waitIdle(); r = rowEl(prev.reg, prev.branch); }
  if (!r || !isSelected(r.tr)) { done('失败', '无法选中该行', ''); return true; }
  // F11 结果弹窗：自身没被挡住、有 Fechar、文字是导入结果（Protheus 可能复用同一个弹窗元素，所以不只认“新出现”的）
  const F11RE = /Importados|existem dependentes/i;
  const f11Dialog = () => leaf().find((x) => !x.hasAttribute('blocked') && /fechar/i.test(allText(x)) && F11RE.test(allText(x)));
  // 2. 按 F11 前：清掉残留的 F11 弹窗，避免把上一个人的结果当成这个人的
  const stale = f11Dialog();
  if (stale && !(await closeDialog(stale)) && !(await back())) return false;
  const before = new Set(dialogs());
  const target = grid().shadowRoot.querySelector('.horizontal-scroll') || grid();
  const kc = { F11: 122, F12: 123 }[ctl.tecla];
  for (const type of ['keydown', 'keyup']) {
    target.dispatchEvent(new KeyboardEvent(type, { key: ctl.tecla, code: ctl.tecla, keyCode: kc, which: kc, bubbles: true, cancelable: true, composed: true }));
  }
  // 3. 等弹窗（最多 30 秒）：F11 结果弹窗，或其他新出现且带 Fechar 的弹窗
  // 弹出模态窗时，后面的主窗口也会带 blocked 属性，所以不能用 blocked() 判断
  let d = null;
  for (const t0 = Date.now(); Date.now() - t0 < 30000 && !d;) {
    await sleep(300);
    d = f11Dialog() || leaf().find((x) => !before.has(x) && !x.hasAttribute('blocked') && /fechar/i.test(allText(x)));
  }
  if (!d) { done('待确认', `${ctl.tecla} 后没有弹窗`, ''); return skip(t); }
  await sleep(500);
  const text = allText(d);
  // 4. 识别弹窗
  const known = (status, reason) => async () => {
    done(status, reason, text);
    return (await closeDialog(d)) || back();
  };
  // 顺序重要：“NÃO Importados” 也包含 “Importados”，先判失败
  // 证据：F11 弹窗里列出的家属数（如 "043715 01 GABRIELLY…"，按 Registration+序号去重）
  prev.f11n = /Dependentes Importados/i.test(text) && !/N[AÃ]O Importados/i.test(text) ? new Set(text.match(/\b\d{6} \d{2}\b/g) || []).size : 0;
  if (/J[aá] existem dependentes/i.test(text)) return known('失败', '重复录入')();
  if (/N[aã]o existem dependentes/i.test(text)) return known('失败', '无可导入家属')();
  if (/N[AÃ]O Importados/i.test(text)) return known('失败', '未导入（见详情）')();
  if (/Dependentes Importados/i.test(text)) return known(OK, '')();
  done('待确认', '未知弹窗', text);
  return skip(t);
}

// ---------- 维护（Maintenance → Branch → 填 eSoc / Fam.Al → Confirm） ----------
// Branch 窗口：含“表头有 Code 的表格 + OK 按钮”的最小 wa-dialog
const branchDlg = () => dialogs().filter((d) => {
  const all = deepAll(d);
  return all.some((x) => x.tagName === 'WA-TGRID' && vis(x) && heads(x).includes('Code')) && all.some((x) => x.tagName === 'WA-BUTTON' && vis(x) && /^ok$/i.test(cap(x)));
}).sort((a, b) => deepAll(a).length - deepAll(b).length)[0];
const branchSel = (d) => {
  const g = deepAll(d).find((x) => x.tagName === 'WA-TGRID' && vis(x) && heads(x).includes('Code'));
  const ci = heads(g).indexOf('Code');
  const sel = [...g.shadowRoot.querySelectorAll('tbody tr')].find(isSelected);
  return sel ? txt(sel.children[ci]) : '';
};
async function branchSearch(d, code) {
  const h = deepAll(d).find((x) => x.tagName === 'WA-TEXT-INPUT' && vis(x) && x.querySelector('button.button-image'));
  const el = h?.shadowRoot.querySelector('input');
  const btn = h?.querySelector('button.button-image');
  if (!el || !btn) return { ok: false, got: '(Branch 窗口没有搜索框)' };
  if (branchSel(d) === code) return { ok: true, got: code };
  el.focus();
  try { h.value = code; } catch (e) { /* 忽略 */ }
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, code);
  el.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  el.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
  btn.focus(); // 焦点离开 → 提交值（服务器补空格 = 已提交）
  if (!(await waitFor(() => el.value !== code && el.value.trim() === code, 1500))) await sleep(300);
  btn.click();
  await waitFor(() => branchSel(d) === code, 10000);
  await sleep(500);
  const got = branchSel(d);
  return { ok: got === code, got };
}
// 放大镜偶尔不生效或很慢 → 最多搜 3 次
async function branchSearchRetry(d, code) {
  let r;
  for (let i = 1; i <= 3; i++) {
    r = await branchSearch(d, code);
    if (r.ok) return r;
    if (i < 3) console.log(`[run] Branch 搜 ${code} 后选中 ${r.got || '(无)'}，第 ${i + 1} 次重试`);
  }
  return r;
}
// ---------- 卡住时自救：关弹窗 / Branch / 维护页（只点 Exit page·Cancel·Fechar·Close·OK，从不点 Confirm/Save），回到主列表 ----------
const SAFE = [/^exit page$/i, /^(cancel|cancelar)$/i, /^fechar$/i, /^close$/i, /^ok$/i];
const pops = () => leaf().filter((d) => { if (d.hasAttribute('blocked')) return false;   // 主窗口（含主表格 / Maintenance 按钮）不算弹窗
  const all = deepAll(d); return !all.includes(grid()) && !buttonIn(d, /^maintenance$/i) && SAFE.some((re) => buttonIn(d, re)); });
const atList = () => !depGrid() && !branchDlg() && !pops().length && !!parts().btn;
async function recover() {
  for (let i = 0; i < 8; i++) {
    if (atList()) { await sleep(600); return true; }
    // 弹窗叠在维护页上时，按优先级在所有弹窗里挑：Exit page > Cancel > Fechar > Close > OK
    const ps = pops();
    const b = SAFE.map((re) => ps.map((d) => buttonIn(d, re)).find(Boolean)).find(Boolean) || (depGrid() && buttonIn(document, /^close$/i));
    if (b) { console.log(`[run] 自救：点 ${cap(b) || txt(b)}`); click1(inner(b)); }
    await waitFor(() => atList() || !b || !b.isConnected || !vis(b) || pops().length !== ps.length, 5000);
    await sleep(400);
  }
  return atList();
}
const back = async () => (await recover()) || (console.log('[run] ⛔ 自救 8 次仍回不到主列表，停止'), false);
// 记“待确认”并跳过：回到主列表后继续下一个，全部做完再重试一次
const skip = async (t) => {
  const r = results.get(t.row);
  r.retry = true; persist();
  console.log(`[run] ⚠ 第${t.row}行 ${r.reason} → 关闭现场、跳过，最后自动重试`);
  return back();
};
// 子页面家属表格（表头含 eSoc）
const depGrid = () => deepAll().filter((x) => x.tagName === 'WA-TGRID' && vis(x)).find((g) => heads(g).some((h) => /eSoc/i.test(h)));
const depCols = (g) => { const h = heads(g); return { seq: h.findIndex((x) => /^Seq/i.test(x)), name: h.indexOf('Name'), esoc: h.findIndex((x) => /eSoc/i.test(x)),
  dob: h.indexOf('DOB'), kin: h.findIndex((x) => /^Kinship/i.test(x)), it: h.findIndex((x) => /^IT\s*Dep/i.test(x)), fam: h.findIndex((x) => /^Fam\.?\s*Al/i.test(x)),
  disab: h.findIndex((x) => /^Disab/i.test(x)) }; };
const depRows = (g) => { const c = depCols(g); return [...g.shadowRoot.querySelectorAll('tbody tr')].map((tr) => ({
  seq: txt(tr.children[c.seq]), name: txt(tr.children[c.name]), esoc: txt(tr.children[c.esoc]), dob: txt(tr.children[c.dob]),
  kin: txt(tr.children[c.kin]), it: c.it >= 0 ? txt(tr.children[c.it]) : '', fam: txt(tr.children[c.fam]), disab: c.disab >= 0 ? txt(tr.children[c.disab]) : '' }))
  .filter((r) => r.seq && (r.name || r.kin || r.dob)); }; // 跳过末尾只有序号的空白新增行
const isDisabled = (v) => !!v && !/^(no|n[aã]o|n|2)\b/i.test(v.trim()); // Disab Dep 有值且不是“否”
const depCell = (g, seq, col) => { const c = depCols(g); return [...g.shadowRoot.querySelectorAll('tbody tr')].find((tr) => txt(tr.children[c.seq]) === seq)?.children[c[col]]; };
// Kinship → 字母（表格里显示文字，可能带 "F - " 前缀）
const kinLetter = (s) => { const m = s.match(/^([CFEPO])\s*-/); if (m) return m[1];
  if (/stepchild/i.test(s)) return 'E'; if (/child/i.test(s)) return 'F'; if (/spouse|partner/i.test(s)) return 'C';
  if (/father|mother/i.test(s)) return 'P'; if (/aggregated|other/i.test(s)) return 'O'; return ''; };
const ESOC = { C: '01', F: '03', E: '02', P: '02', O: '02' };
const ageOf = (dob) => { const m = dob.match(/^(\d{2})\/(\d{2})\/(\d{4})$/); if (!m) return null; // MM/DD/YYYY
  const now = new Date(), y = +m[3], mo = +m[1], d = +m[2];
  return now.getFullYear() - y - ((now.getMonth() + 1 < mo || (now.getMonth() + 1 === mo && now.getDate() < d)) ? 1 : 0); };
// 双击单元格，返回盖在单元格上的编辑控件（input 或 select）
async function openEditor(g, seq, col) {
  let cell = depCell(g, seq, col);
  if (!cell) return null;
  try { cell.scrollIntoView({ block: 'nearest', inline: 'center' }); } catch (e) { /* 忽略 */ }
  click1(cell); await sleep(1000);
  cell = depCell(g, seq, col); dbl(cell);
  const cb = cell.getBoundingClientRect();
  return waitFor(() => deepAll().filter((x) => /^(SELECT|INPUT)$/.test(x.tagName) && vis(x)).find((x) => {
    const b = x.getBoundingClientRect();
    return Math.abs(b.top - cb.top) < 25 && b.left < cb.right && b.right > cb.left;
  }), 6000);
}
async function closeEditor(g, ed) {
  key(ed, 'Enter'); // 手动时就是按回车提交
  await waitFor(() => !vis(ed), 1500); await sleep(300);
  if (vis(ed)) { (g.shadowRoot.querySelector('.horizontal-scroll') || g).focus(); await sleep(1500); }
}
async function setEsoc(g, seq, code) {
  const ed = await openEditor(g, seq, 'esoc');
  if (!ed || ed.tagName !== 'INPUT') return false;
  const host = ed.getRootNode().host;
  ed.focus();
  try { if (host) host.value = code; } catch (e) { /* 忽略 */ }
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(ed, code);
  ed.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  ed.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
  await closeEditor(g, ed);
  return txt(depCell(g, seq, 'esoc')) === code;
}
async function setFam(g, seq, num, label) {
  const ed = await openEditor(g, seq, 'fam');
  if (!ed || ed.tagName !== 'SELECT') return false;
  const opt = [...ed.options].find((o) => o.text.trim().startsWith(num + ' '));
  if (!opt) return false;
  const host = ed.getRootNode().host;
  ed.focus();
  ed.value = opt.value;
  try { if (host) host.value = opt.value; } catch (e) { /* 忽略 */ }
  ed.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  ed.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
  await sleep(800);
  await closeEditor(g, ed);
  return txt(depCell(g, seq, 'fam')) === label;
}
// IT Dep. Type → Not Dependent（下拉框，按文字找选项；页面显示可能拼成 Not Dependant）
const NOT_DEP = /not\s*depend[ae]nt/i;
async function setItNotDep(g, seq) {
  const ed = await openEditor(g, seq, 'it');
  if (!ed || ed.tagName !== 'SELECT') return false;
  const opt = [...ed.options].find((o) => NOT_DEP.test(o.text));
  if (!opt) return false;
  const host = ed.getRootNode().host;
  ed.focus();
  ed.value = opt.value;
  try { if (host) host.value = opt.value; } catch (e) { /* 忽略 */ }
  ed.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  ed.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
  await sleep(800);
  await closeEditor(g, ed);
  return NOT_DEP.test(txt(depCell(g, seq, 'it')));
}
// 单元格填写偶尔不生效 → 关掉残留编辑框后再试一次
async function retryEdit(g, fn) {
  for (let i = 1; i <= 2; i++) {
    if (await fn()) return true;
    (g.shadowRoot.querySelector('.horizontal-scroll') || g).focus();
    await sleep(1200);
    if (i === 1) console.log('[run] 单元格填写没生效，重试一次');
  }
  return false;
}
// 返回 true = 继续下一个人；false = 回不到主列表，停止整个运行
async function doMaint(t) {
  const prev = results.get(t.row);
  const notes = prev.reason === '重复录入' ? ['F11 提示家属已存在（重复录入），本次只更新维护'] : [];
  const pend = [];
  const done = (status, reason, detail = '') => record(t, status, { ...prev, stage: '维护', reason, detail, nota: notes.join('；') });
  // 1. 选中员工行 → Maintenance
  let r = rowEl(prev.reg, prev.branch);
  if (!r) { done('失败', '维护前找不到该行'); return true; }
  if (!isSelected(r.tr)) { click1(r.cell); await sleep(1200); r = rowEl(prev.reg, prev.branch); }
  if (!r || !isSelected(r.tr)) { done('失败', '维护前无法选中该行'); return true; }
  const mb = buttonIn(document, /^maintenance$/i);
  if (!mb) { done('待确认', '没找到 Maintenance 按钮'); return skip(t); }
  click1(inner(mb));
  // 2. Branch 窗口：搜 Filial，核对选中行 Code
  const bd = await waitFor(branchDlg, 15000);
  if (!bd) { done('待确认', 'Branch 窗口没出现'); return skip(t); }
  await sleep(1500);
  const bs = await branchSearchRetry(bd, t.filial);
  if (!bs.ok) {
    done('失败', '网点编码不存在', `搜索 ${t.filial} 后选中的是 ${bs.got || '(无)'}`);
    let closed = false;
    for (let i = 0; i < 3 && !closed; i++) {
      const cb = branchDlg() && buttonIn(branchDlg(), /^cancel$/i);
      if (cb) click1(inner(cb));
      closed = !!(await waitFor(() => !branchDlg(), 6000));
    }
    if (!closed) return back();
    await sleep(800);
    return true;
  }
  const ob = buttonIn(bd, /^ok$/i);
  const beforeOk = new Set(dialogs());
  click1(inner(ob));
  // 3. 子页面（或 HELP 提示）
  const helpDlg = () => leaf().find((x) => !beforeOk.has(x) && !x.hasAttribute('blocked') && /problem|solution|help/i.test(allText(x)) && buttonIn(x, /^(close|fechar|ok)$/i));
  await waitFor(() => depGrid() || helpDlg(), 20000);
  const hd = helpDlg();
  if (hd) {
    const text = allText(hd);
    const m = text.match(/\(([0-9A-Z]{4})\)/);
    done('待人工确认', `网点不一致：Excel ${t.filial}${m ? '，系统要求 ' + m[1] : ''}`, text.slice(0, 300));
    click1(inner(buttonIn(hd, /^(close|fechar|ok)$/i)));
    await waitFor(() => !helpDlg(), 6000);
    for (let i = 0; i < 3 && branchDlg(); i++) {
      const cb = buttonIn(branchDlg(), /^cancel$/i);
      if (cb) click1(inner(cb));
      await waitFor(() => !branchDlg(), 6000);
    }
    if (branchDlg() || !(await waitFor(() => !depGrid() && parts().btn, 8000))) return back();
    await sleep(800);
    return true;
  }
  const g = depGrid();
  if (!g) { done('待确认', '点 OK 后没进入维护页面'); return skip(t); }
  // 等页面加载完：家属表格出现数据，且行数 1 秒内不再变化（最多 10 秒）
  await waitFor(() => depRows(g).length > 0, 10000);
  for (let last = -1, t0 = Date.now(); Date.now() - t0 < 6000;) { const n = depRows(g).length; if (n === last) break; last = n; await sleep(1000); }
  await waitFor(() => buttonIn(document, /^(close|fechar)$/i) && buttonIn(document, /^confirm$/i), 8000);
  const deps = depRows(g);
  if (!deps.length) pend.push('维护页面没有家属（等待 10 秒后仍为 0 行）');
  const cnt = { page: deps.length, checked: 0, modified: 0, pending: 0 };
  // 防漏 1：页面家属数少于 F11 刚导入的数 → 不修改、不保存，交人工
  const short = prev.f11n > 0 && deps.length < prev.f11n;
  if (short) pend.push(`家属数不一致：F11 导入 ${prev.f11n} 人，页面只有 ${deps.length} 人`);
  for (const d of short ? [] : deps) {
    const who = d.name || `Seq ${d.seq}`;
    if (!d.name) { pend.push(`Seq ${d.seq}：姓名为空`); cnt.pending++; continue; }
    const L = kinLetter(d.kin);
    if (!L) { pend.push(d.kin ? `${who}：Kinship 无法识别「${d.kin}」` : `${who}：Kinship 为空`); cnt.pending++; continue; }
    let changed = false, issue = false;
    const code = ESOC[L];
    if (d.esoc !== code) {
      if (await retryEdit(g, () => setEsoc(g, d.seq, code))) { notes.push(`${who} eSoc ${d.esoc || '空'}→${code}`); changed = true; }
      else { done('待确认', `${who} eSoc 填写失败`); return skip(t); }
    }
    if (L === 'F') {
      const age = ageOf(d.dob);
      if (age === null) { pend.push(`${who}：DOB 无法识别「${d.dob}」`); issue = true; }
      else if (isDisabled(d.disab)) { pend.push(`${who}：残障家属（Disab Dep=${d.disab}），Fam.Al 保留「${d.fam || '空'}」`); issue = true; }
      else if (/no age limit/i.test(d.fam)) { pend.push(`${who}：Fam.Al=No Age Limit（需残障证明，DOB ${d.dob}，${age} 岁），未修改`); issue = true; }
      else {
        const [num, label] = age < 14 ? ['2', 'Up to 14'] : ['3', 'Not Dependent']; // No Age Limit 已在上面交人工
        if (d.fam !== label) {
          if (await retryEdit(g, () => setFam(g, d.seq, num, label))) { notes.push(`${who} Fam.Al ${d.fam || '空'}→${label}（${age} 岁）`); changed = true; }
          else { done('待确认', `${who} Fam.Al 填写失败`); return skip(t); }
        }
      }
    }
    if (L === 'O') { // Aggregated/Others：IT Dep. Type = Not Dependent，Fam.Al = Not Dependent
      if (isDisabled(d.disab)) { pend.push(`${who}：残障家属（Disab Dep=${d.disab}），IT Dep/Fam.Al 保留原值`); issue = true; }
      else if (/no age limit/i.test(d.fam)) { pend.push(`${who}：Fam.Al=No Age Limit（需残障证明），未修改`); issue = true; }
      else {
        if (!NOT_DEP.test(d.it)) {
          if (await retryEdit(g, () => setItNotDep(g, d.seq))) { notes.push(`${who} IT Dep ${d.it || '空'}→Not Dependent`); changed = true; }
          else { done('待确认', `${who} IT Dep. Type 填写失败`); return skip(t); }
        }
        if (d.fam !== 'Not Dependent') {
          if (await retryEdit(g, () => setFam(g, d.seq, '3', 'Not Dependent'))) { notes.push(`${who} Fam.Al ${d.fam || '空'}→Not Dependent`); changed = true; }
          else { done('待确认', `${who} Fam.Al 填写失败`); return skip(t); }
        }
      }
    }
    if (issue) cnt.pending++; else cnt.checked++;
    if (changed) cnt.modified++;
  }
  // 防漏 2：核对数 + 待人工数 必须等于页面家属数；编辑后页面行数也不能变
  if (!short && (cnt.checked + cnt.pending !== deps.length || depRows(g).length !== deps.length)) {
    done('待确认', `家属数核对不一致：页面 ${deps.length}，核对 ${cnt.checked}，待人工 ${cnt.pending}，编辑后页面 ${depRows(g).length}`);
    return skip(t);
  }
  Object.assign(prev, { pageN: cnt.page, checkedN: cnt.checked, modN: cnt.modified, pendN: cnt.pending });
  // 4. 保存：有修改 → Confirm → "Success record changed" → Close；没有修改 → 直接点页面 Close
  const backToList = () => !depGrid() && parts().btn;
  const edited = notes.some((n) => n.includes('→'));
  if (!edited) {
    notes.push('值已正确，无需修改');
    const pc = await waitFor(() => buttonIn(document, /^(close|fechar)$/i), 8000);
    if (!pc) { done('待确认', '没找到页面 Close 按钮'); return skip(t); }
    const before0 = new Set(dialogs());
    click1(inner(pc));
    if (!(await waitFor(backToList, 10000))) {
      const dd = dialogs().find((x) => !before0.has(x) && !x.hasAttribute('blocked'));
      done('待确认', '关闭维护页面后没回到主列表', dd ? allText(dd) : '');
      return skip(t);
    }
  } else {
    const before = new Set(dialogs());
    const cf = await waitFor(() => buttonIn(document, /^confirm$/i), 8000);
    if (!cf) { done('待确认', '没找到 Confirm 按钮'); return skip(t); }
    click1(inner(cf));
    const newDlg = () => dialogs().find((x) => !before.has(x) && !x.hasAttribute('blocked') && buttonIn(x, /^(close|fechar|ok)$/i));
    let sd = await waitFor(newDlg, 20000);
    if (!sd && depGrid() && buttonIn(document, /^confirm$/i)) {  // 偶发：Confirm 点了没反应（仍停在维护页）→ 再点一次
      console.log('[run] Confirm 20 秒没反应，再点一次');
      notes.push('Confirm 第一次无反应，重点一次');
      click1(inner(buttonIn(document, /^confirm$/i)));
      sd = await waitFor(newDlg, 20000);
    }
    if (!sd) { done('待确认', 'Confirm 后没有弹窗（可能已保存，重试时复核）'); return skip(t); }
    await sleep(500);
    const text = allText(sd);
    const notEdited = /form not edited|does not need to be saved/i.test(text);
    if (!/success/i.test(text) && !notEdited && /help/i.test(text)) {  // 保存被系统校验拒绝（如 A020STIPIR）
      const code = (text.match(/Help:\s*([A-Z0-9_]+?)(?:Problem|\s|$)/i) || [])[1] || '';
      done('待人工确认', /A020STIPIR/i.test(text) ? '家属 CPF 不符合规则（A020STIPIR），未保存' : `保存被系统拒绝（Help ${code}），未保存`, text.slice(0, 300));
      console.log(`[run] ⚠ 第${t.row}行 保存被拒（Help ${code}），记为待人工确认，不保存，继续下一个`);
      // Help 可能叠了好几层（同一提示出现两次）→ 从最里层开始逐个点 Close，直到没有新弹窗
      const helpLeft = () => dialogs().filter((x) => !before.has(x) && !x.hasAttribute('blocked') && buttonIn(x, /^(close|fechar|ok)$/i))
        .sort((a, b) => deepAll(a).length - deepAll(b).length)[0];
      for (let i = 0, hd; i < 6 && (hd = helpLeft()); i++) {
        click1(inner(buttonIn(hd, /^(close|fechar|ok)$/i)));
        await waitFor(() => !dialogs().includes(hd), 4000);
        await sleep(600);
      }
      if (helpLeft()) return back();
      const before2 = new Set(dialogs());
      const pc = buttonIn(document, /^close$/i);
      if (pc) click1(inner(pc));
      // 系统会问 “There are changes not saved in the form!” → 点 Exit page（放弃修改，不保存）
      const exitBtn = () => { const d = dialogs().find((x) => !before2.has(x) && !x.hasAttribute('blocked') && buttonIn(x, /^exit page$/i));
        return d && buttonIn(d, /^exit page$/i); };
      const eb = await waitFor(() => backToList() || exitBtn(), 10000);
      if (eb && !backToList() && exitBtn()) { click1(inner(exitBtn())); console.log('[run] 未保存提示 → 点 Exit page（不保存）'); }
      if (!(await waitFor(backToList, 10000))) {
        const dd = dialogs().find((x) => !before2.has(x) && !x.hasAttribute('blocked'));
        return back();
      }
      await sleep(800);
      return true;
    }
    if (!/success/i.test(text) && !notEdited) {  // 例：record … is blocked by another User（别人正开着这个员工）→ Cancel，跳过，最后重试
      const who = (text.match(/User name:\s*(\S+)/i) || [])[1];
      done('待确认', /blocked by another user/i.test(text) ? `记录被其他用户占用${who ? '（' + who + '）' : ''}` : 'Confirm 后的提示不认识', text.slice(0, 300));
      return skip(t);
    }
    if (notEdited) notes.push('系统提示表单未修改，无需保存');
    click1(inner(buttonIn(sd, /^(close|fechar|ok)$/i)));
    // 回到主列表（若还停在维护页面，再点页面上的 Close）
    if (!(await waitFor(backToList, 8000))) {
      const pc = buttonIn(document, /^close$/i);
      if (pc) click1(inner(pc));
      if (!(await waitFor(backToList, 10000)) && !(await back())) return false;  // 已保存成功，只是页面没回来
    }
  }
  await sleep(800);
  if (pend.length) done('待人工确认', pend.join('；'));
  else done(OK, '');
  return true;
}

// ---------- 结果 ----------
const results = new Map(Object.entries((() => { try { return JSON.parse(localStorage.getItem(STORE) || '{}'); } catch (e) { return {}; } })()).map(([k, v]) => [+k, v]));
const persist = () => { try { localStorage.setItem(STORE, JSON.stringify(Object.fromEntries(results))); } catch (e) { /* 存不下也继续 */ } };
const record = (t, status, extra = {}) => {
  // status 和时间放在最后：extra 里带着上一阶段的记录（...prev），不能让它覆盖本次结果
  const r = { ...t, stage: '找人', reason: '', nota: '', sysName: '', reg: '', branch: '', cdesc: '', filialOk: '', detail: '', ...extra, status, retry: false, ts: new Date().toLocaleString('sv') };
  results.set(t.row, r); persist();
  console.log(`[run] 第${t.row}行 ${t.name.slice(0, 30)} → ${status}${r.reason ? ' [' + r.reason + ']' : ''} ${r.reg} ${r.cdesc}${r.detail ? '（' + r.detail + '）' : ''}`);
};
const OK = '成功';
const ctl = { stopping: false, running: false, importar: true, tecla: 'F11', manutencao: true, cur: null };

async function processOne(t) {
  const key = norm(t.name).slice(0, NAME_MAX).trim();
  const want = norm(t.name).slice(0, SYS_NAME_MAX).trim();
  const match = (list) => list.filter((r) => { const a = norm(r.name); return a && (a.startsWith(key) || key.startsWith(a)); });
  let res, cands = [];
  // 偶尔点击放大镜不生效、表格停在上一个人 → 没找到时最多再搜 2 次
  for (let attempt = 1; attempt <= 3; attempt++) {
    try { res = await search(key, want); }
    catch (e) { if (attempt === 3) { record(t, '失败', { reason: '搜索出错', detail: e.message }); return false; } continue; }
    cands = match(res.list);
    if (cands.length > 0) break;
    if (attempt < 3) console.log(`[run] 第${t.row}行 没搜到，第 ${attempt + 1} 次重试`);
  }
  if (cands.length === 0) {
    record(t, '失败', { reason: '未找到员工', detail: `${res.changed ? '' : '表格无变化，'}结果 ${res.list.length} 行` });
    return true;
  }
  // 精确匹配：系统姓名 = Excel 姓名前 30 个字符
  const full = norm(t.name).slice(0, SYS_NAME_MAX).trim();
  const exact = cands.filter((r) => norm(r.name) === full);
  if (exact.length === 0) {
    record(t, '失败', { reason: '姓名不完全一致', sysName: cands.map((r) => r.name).join(' / '),
      detail: cands.map((r) => `${r.reg} ${r.name}`).join(' / ') });
    return true;
  }
  cands = exact;
  // 调岗：同一个 Registration 出现在多个网点（紫色=调岗旧记录，绿色=当前在职）→ 不处理，交人工判定
  const regCount = {};
  cands.forEach((r) => { regCount[r.reg] = (regCount[r.reg] || 0) + 1; });
  const moved = cands.filter((r) => regCount[r.reg] > 1);
  if (moved.length) {
    record(t, '待人工确认', { reason: '调岗员工（同一 Registration 多网点）', sysName: moved[0].name, reg: moved[0].reg,
      detail: moved.map((r) => `${r.reg} ${r.branch}`).join(' / ') });
    return true;
  }
  const pick = (r, status, reason = '', detail = '') => record(t, status, {
    reason, sysName: r.name, reg: r.reg, branch: r.branch, cdesc: r.cdesc, filialOk: r.branch.startsWith(t.filial) ? '是' : '否', detail,
  });
  // 同名多条时，用 Filial 区分
  // 同名多条：先用 Filial 区分；同一网点仍有多条 → 再用入职日期（Data Admissão）区分；还分不出 → 异常，交人工
  const all = cands.map((r) => `${r.reg} ${r.branch} ${r.admit}`).join(' / ');
  const sameFilial = cands.filter((r) => r.branch.startsWith(t.filial));
  const sameAdmit = sameFilial.filter((r) => t.admit && r.admit === t.admit);
  if (cands.length === 1) pick(cands[0], OK);
  else if (sameFilial.length === 1) pick(sameFilial[0], OK);
  else if (sameFilial.length > 1 && sameAdmit.length === 1) pick(sameAdmit[0], OK, '', `同网点多条，按入职日期选中；全部: ${all}`);
  else if (sameFilial.length > 1) pick(sameFilial[0], '失败', '同网点多条数据', all);
  else pick(cands[0], '失败', '多条匹配且网点都不一致', all);
  // 系统网点与 Excel 的 Filial 不一致（Maintenance 只允许选员工自己的网点）→ 交人工
  const cur = results.get(t.row);
  if (cur.status === OK && cur.filialOk === '否') record(t, '待人工确认', { ...cur, reason: `网点不一致：Excel ${t.filial}，系统 ${cur.branch}` });
  // 找到了 → 导入（F11）→ 维护（Maintenance）
  if (results.get(t.row).status !== OK) return true;
  if (ctl.importar) {
    if (!(await doImport(t))) { ctl.stopping = true; return true; }
    const ir = results.get(t.row);
    // 重复录入（家属已存在）仍进入维护，重新填写并保存；其他未导入情况不进维护
    if (ir.status !== OK && ir.reason !== '重复录入') return true;
  }
  if (ctl.manutencao) {
    if (!(await doMaint(t))) ctl.stopping = true;
  }
  return true;
}

async function start({ limit = Infinity, from = 0, to = Infinity, rows: only, importar = true, tecla = 'F11', manutencao = true } = {}) {
  if (ctl.running) { console.log('[run] 已经在运行'); return; }
  const p = parts();
  if (!grid() || !p.el || !p.btn) { console.log(`[run] 页面元素没找全：表格=${!!grid()} 搜索框=${!!p.el} 放大镜=${!!p.btn}，请确认在 Dependants 页面（English）`); return; }
  const pick = (t) => (only ? only.includes(t.row) : t.row >= from && t.row <= to);
  const todo = TARGETS.filter((t) => pick(t) && !results.get(t.row)?.fin).slice(0, limit);
  Object.assign(ctl, { running: true, stopping: false, importar, tecla, manutencao });
  try {
    while (!document.hasFocus() && !ctl.stopping) await sleep(300);   // 工具注入时已模拟焦点；手动粘贴要点一下网页
    console.log(`[run] 开始，待处理 ${todo.length} 人`);
    const t0 = Date.now();
    let fails = 0;
    for (const round of [todo, null]) {           // 第 2 轮：本轮跳过的（待确认·retry）自动重试一次
      const list = round || TARGETS.filter((t) => pick(t) && results.get(t.row)?.retry);
      if (!round && list.length) console.log(`[run] ↻ 重试被跳过的 ${list.length} 人`);
      for (const t of list) {
        if (ctl.stopping) break;
        ctl.cur = t.row;
        const ok = await processOne(t);
        const r = results.get(t.row);
        if (r) { r.fin = !ctl.stopping || r.status !== OK; if (!round) r.retry = false; persist(); }
        fails = ok ? 0 : fails + 1;
        if (fails >= 3) { console.log('[run] ⛔ 连续 3 次搜索出错，停止（页面可能不对）'); ctl.stopping = true; }
      }
    }
    console.log(`[run] 结束，用时 ${Math.round((Date.now() - t0) / 1000)} 秒`);
  } finally {
    ctl.running = false; ctl.cur = null;
  }
  summary();
}

function save() {
  const head = 'Linha,SRA,Filial,Etapa,Resultado,Motivo,Nota,F11,Pagina,Conferidos,Alterados,Pendentes,Nome no sistema,Registration,Branch,C Center des,Filial OK,Detalhe,Hora';
  const esc = (s) => `"${String(s ?? '').replace(/"/g, '""')}"`;
  const lines = TARGETS.map((t) => {
    const r = results.get(t.row) || { ...t, status: '未处理' };
    return [t.row, t.name, t.filial, r.stage || '', r.status, r.reason, r.nota, r.f11n ?? '', r.pageN ?? '', r.checkedN ?? '', r.modN ?? '', r.pendN ?? '', r.sysName, r.reg, r.branch, r.cdesc, r.filialOk, r.detail, r.ts].map(esc).join(',');
  });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['﻿' + [head, ...lines].join('\r\n')], { type: 'text/csv' }));
  a.download = 'resultado_dependentes.csv';
  a.click();
}

function summary() {
  const counts = {};
  for (const v of results.values()) counts[v.status] = (counts[v.status] || 0) + 1;
  console.log('[run] 统计 / Resumo:', JSON.stringify(counts));
  const bad = [...results.values()].filter((v) => v.status !== OK);
  if (bad.length) console.log('[run] 需要人工检查 / Verificar:\n' + bad.map((v) => `第${v.row}行 ${v.name} ${v.reason} ${v.detail}`).join('\n'));
  return counts;
}

const json = () => JSON.stringify({ results: Object.fromEntries(results) });
const progress = () => { const fin = TARGETS.map((t) => results.get(t.row)).filter((r) => r?.fin), counts = {};
  fin.forEach((r) => { counts[r.status] = (counts[r.status] || 0) + 1; });
  return { running: ctl.running, cur: ctl.cur, n: TARGETS.length, done: fin.length, fin: fin.map((r) => r.row), counts, json: json() }; };
window.__a = window.__run = { ctl, start, stop: () => { ctl.stopping = true; console.log('[run] 收到停止指令，当前这个人做完后停'); },
  ready: () => !!grid() && !!parts().btn, progress, json, save, summary, results, _recover: recover,
  _maint: doMaint, _target: (row) => TARGETS.find((t) => t.row === row) };   // _x：测试用
console.log(`[run] 已加载名单 ${TARGETS.length} 人（Excel 第 ${TARGETS[0]?.row} ~ ${TARGETS.at(-1)?.row} 行）`);
