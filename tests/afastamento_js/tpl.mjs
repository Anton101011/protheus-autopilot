// 测试用：公共函数 + 请假录入页面脚本拼成一份（和 tasks.bundle_js 一样，占位符留给各测试替换）
import { readFileSync } from 'node:fs';
const read = (f) => readFileSync(new URL('../../' + f, import.meta.url), 'utf8');
export const tpl = '(() => {\n' + read('web/common.js') + read('tasks/afastamento/page.js') + '\n})();\n';
