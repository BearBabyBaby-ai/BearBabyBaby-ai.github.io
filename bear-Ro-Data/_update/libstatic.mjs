import fs from 'fs'; import * as acorn from 'acorn'; import * as walk from 'acorn-walk';
const src = fs.readFileSync(process.argv[2], 'utf8');
const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module' });
const strip = s => String(s).replace(/<br\s*\/?>/g, '\n').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>');
// Block model
const T = (x) => ({ t: 'text', v: x });
function flat(v) { if (v == null) return ''; if (typeof v === 'string') return v; if (Array.isArray(v)) return v.map(flat).join(''); if (v.t === 'text') return v.v; return ''; }
function blocks(v, out = []) { if (v == null) return out; if (typeof v === 'string') { const s = strip(v).trim(); if (s) out.push({ k: 'p', v: s }); return out; }
  if (Array.isArray(v)) { let buf = ''; for (const x of v) { if (typeof x === 'string' || (x && x.t === 'text')) buf += typeof x === 'string' ? x : x.v; else { if (strip(buf).trim()) out.push({ k: 'p', v: strip(buf).trim() }); buf = ''; blocks(x, out); } } if (strip(buf).trim()) out.push({ k: 'p', v: strip(buf).trim() }); return out; }
  if (v.t === 'text') return blocks(v.v, out); out.push(v); return out; }
const str = v => strip(flat(v)).replace(/\s+\n/g, '\n').trim();
let consts = {};
function ev(n) {
  if (!n) return '';
  switch (n.type) {
    case 'Literal': return typeof n.value === 'string' ? n.value : (n.value == null ? '' : String(n.value));
    case 'TemplateLiteral': { const parts = []; n.quasis.forEach((q, i) => { parts.push(q.value.cooked); if (i < n.expressions.length) parts.push(ev(n.expressions[i])); }); return mergeParts(parts); }
    case 'BinaryExpression': if (n.operator === '+') return mergeParts([ev(n.left), ev(n.right)]); return '';
    case 'ArrayExpression': return n.elements.map(e => e && e.type === 'SpreadElement' ? ev(e.argument) : ev(e));
    case 'ConditionalExpression': return ev(n.consequent);
    case 'LogicalExpression': return ev(n.right).length ? ev(n.right) : ev(n.left);
    case 'ArrowFunctionExpression': case 'FunctionExpression': return n.body.type === 'BlockStatement' ? evBlock(n.body) : ev(n.body);
    case 'Identifier': return consts[n.name] ?? '';
    case 'ParenthesizedExpression': return ev(n.expression);
    case 'SequenceExpression': return ev(n.expressions[n.expressions.length - 1]);
    case 'CallExpression': return call(n);
    default: return '';
  }
}
function evBlock(b) { for (const s of b.body) if (s.type === 'ReturnStatement') return ev(s.argument); return ''; }
function mergeParts(parts) { const r = []; for (const p of parts) { if (Array.isArray(p)) r.push(...p); else r.push(p); } return r.every(x => typeof x === 'string') ? r.join('') : r; }
function name(c) { if (c.type === 'Identifier') return c.name; if (c.type === 'MemberExpression' && !c.computed) return '.' + c.property.name; return ''; }
function call(n) {
  const f = name(n.callee), a = n.arguments.map(ev);
  switch (f) {
    case 'b': return a.length >= 3 ? a[2] : a[0];
    case 'yt': return { k: 'title', v: str(a[0]), sub: str(a[1]) };
    case 'pe': return { k: 'sec', h: str(a[0]), body: blocks(a[1]) };
    case 'Pe': case 'Vt': case 'tip': return { k: 'note', v: str(a[0]) };
    case 'rs': return { k: 'table', head: (a[0] || []).map(str), rows: (a[1] || []).map(r => Array.isArray(r) ? r.map(str) : [str(r)]) };
    case 'ul': return { k: 'list', items: (a[0] || []).map(str) };
    case 'steps': return { k: 'steps', items: (a[0] || []).map(r => Array.isArray(r) ? { t: str(r[1]), d: str(r[2]) } : { t: str(r), d: '' }) };
    case 'mini': return { k: 'list', items: (a[0] || []).map(r => Array.isArray(r) ? str(r[1]) + '：' + str(r[2]) : str(r)) };
    case 'ho': case 'He': case 'art': case 'npc': case 'Is': case '$e': case 'Ve': return '';
    case '.join': return ev(n.callee.object);
    case '.map': { const arr = ev(n.callee.object); return Array.isArray(arr) ? arr : ''; }
    default: { const parts = a.filter(x => x && (typeof x !== 'string' || x.trim())); if (!parts.length) return ''; return mergeParts(parts.map(x => x)); }
  }
}
// collect chapter objects
const chapters = [];
walk.full(ast, n => {
  if (n.type === 'VariableDeclarator' && n.init && n.init.type === 'ObjectExpression') {
    const P = k => n.init.properties.find(p => p.key && (p.key.name === k || p.key.value === k));
    const id = P('id'), r = P('render');
    if (id && r && id.value.type === 'Literal') chapters.push({ id: id.value.value, nameN: P('name').value, subN: P('sub') && P('sub').value, rN: r.value, start: n.start });
  }
  if (n.type === 'VariableDeclarator' && n.id.name === 'verNote') consts.verNote = { k: 'note', v: '本頁是 HANS 伺服器的規則。之後有改動以遊戲內「最新消息」為準。' };
});
const out = chapters.map(c => {
  const body = ev(c.rN);
  return { id: c.id, name: str(ev(c.nameN)), sub: str(ev(c.subN)), blocks: blocks(body) };
});
fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 1));
console.log(out.map(c => c.id + ':' + c.name + ':' + c.blocks.length).join('\n'));
