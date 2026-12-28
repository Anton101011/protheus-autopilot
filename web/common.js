// Protheus Autopilot — 页面公共函数 · funções comuns · shared page helpers
// 生成脚本时和各流程的 page.js 拼在同一个函数作用域里（tasks.bundle_js）。
const LANG = '/*__LANG__*/zh'.replace(/^\/\*__LANG__\*\//, '');
const NS = '/*__NS__*/'.replace(/^\/\*__NS__\*\//, '');   // 多窗口各存各的 · cada janela guarda o seu
const T = (zh, en, pt) => ({ zh, en, pt })[LANG] ?? zh;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const txt = (e) => (e?.innerText || e?.textContent || '').trim().replace(/\s+/g, ' ');
const norm = (s) => (s || '').toUpperCase().replace(/\s+/g, ' ').trim();
const deepAll = (root = document, out = []) => {
  for (const e of root.querySelectorAll('*')) { out.push(e); if (e.shadowRoot) deepAll(e.shadowRoot, out); }
  return out;
};
const vis = (e) => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
const heads = (g) => [...(g.shadowRoot?.querySelectorAll('thead th') || [])].map(txt);
const waitFor = async (fn, ms, step = 200) => {
  for (const t0 = Date.now(); ;) { const v = fn(); if (v) return v; if (Date.now() - t0 > ms) return null; await sleep(step); }
};
const cap = (el) => (el.getAttribute('caption') || '').replace(/<[^>]+>/g, '').trim();
const inner = (b) => b.shadowRoot?.querySelector('button') || b;
const buttonIn = (root, re) => deepAll(root).filter((x) => x.tagName === 'WA-BUTTON' && vis(x)).find((x) => re.test(cap(x) || txt(x)));
const dialogs = () => deepAll().filter((x) => x.tagName === 'WA-DIALOG' && vis(x));
// 最里层的弹窗（主窗口本身也是 wa-dialog）· só os diálogos mais internos
const leaf = () => { const ds = dialogs(); return ds.filter((x) => { const s = new Set(deepAll(x)); return !ds.some((y) => y !== x && s.has(y)); }); };
const fire = (el, type, detail = 1) => { const b = el.getBoundingClientRect();
  el.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, composed: true, view: window, detail,
    clientX: b.left + b.width / 2, clientY: b.top + b.height / 2, button: 0, buttons: type === 'mousedown' ? 1 : 0 })); };
const click1 = (el) => ['mousedown', 'mouseup', 'click'].forEach((t) => fire(el, t, 1));
const dbl = (el) => { click1(el); ['mousedown', 'mouseup', 'click', 'dblclick'].forEach((t) => fire(el, t, 2)); };
const KC = { Enter: 13, ArrowDown: 40, PageDown: 34, PageUp: 33, F3: 114, F11: 122, Escape: 27 };
const key = (el, k) => { for (const t of ['keydown', 'keypress', 'keyup']) el.dispatchEvent(new KeyboardEvent(t,
  { key: k, code: k, keyCode: KC[k], which: KC[k], bubbles: true, cancelable: true, composed: true })); };
// 写输入框：组件值 hv（null = 不写组件）+ 输入框值 v，再发 input/change · grava o campo e avisa o componente
const setVal = (el, v, hv = v) => {
  el.focus();
  const host = el.getRootNode().host;
  try { if (host && hv !== null) host.value = hv; } catch (e) { /* ignore */ }
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, v);
  for (const t of ['input', 'change']) el.dispatchEvent(new Event(t, { bubbles: true, composed: true }));
};
const trs = (g) => [...g.shadowRoot.querySelectorAll('tbody tr')];
const isSel = (tr) => tr.classList.contains('selected-row') || tr.classList.contains('lost-selected-row');
const blocked = () => !!document.querySelector('wa-dialog[blocked]');
const waitIdle = async (ms = 10000, a = 500, b = 300) => {
  const t0 = Date.now();
  await sleep(a);
  while (blocked() && Date.now() - t0 < ms) await sleep(100);
  await sleep(b);
};
const loadS = (k) => { try { return JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) { return {}; } };
const saveS = (k, o) => { try { localStorage.setItem(k, JSON.stringify(o)); } catch (e) { /* 存不下也继续 */ } };
