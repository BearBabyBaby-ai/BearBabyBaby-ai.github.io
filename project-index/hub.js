import { CATS, load, esc } from './systems.js?v=3';

const get = id => document.getElementById(id);
const places = get('places');
const room = get('office-screen');
const shortcut = get('baby-shortcut');
const systemFrame = get('sysv');
const side = get('side');
const info = get('info');
const queryPanel = get('query-panel');
const desk = get('desk');
const pause = get('pause');
const eventStatus = get('event-status');
const sysList = get('sys-list');
/* 電腦端系統名稱在右邊，手機端照舊用門牌 */
const phone = matchMedia('(max-width:760px)');
const hint = () => phone.matches ? '點門牌開啟系統，點熊寶寶查詢。' : '點右邊系統名稱開啟系統，點熊寶寶查詢。';

const pins = {
  '熊熊綜合系統': [[13.3, 28.5], [13.3, 34.8], '#1565c0'],
  '熊寶系統': [[50.8, 28.3], [50.8, 32.5], '#8d5524'],
  '2027澎湖元宵': [[32.5, 39], [32.5, 34.8], '#c62828'],
  '熊熊澎湖之旅': [[80.7, 29.2], [80.7, 34.3], '#2e7d32'],
  '澎湖資訊推薦': [[14.5, 70.4], [14.5, 66.1], '#9a7d0a'],
  '澎湖報價系統': [[66, 62], [66, 67.4], '#455a64'],
  '熊寶小資訊': [[89.2, 53.1], [92.6, 57.7], '#00838f'],
  '熊寶桌寵': [[88.5, 94.6], [88.5, 90.6], '#6a1b9a'],
  '澎湖電影場景之旅': [[13, 94.6], [13, 90.6], '#e65100']
};
const features = new Set(CATS.flatMap(([, , group]) => group.map(([name]) => name)));
let systems = [];
let activeSystem = '';
let detail = null;
let queryOpen = false;
let lastRequest = 0;
let queryPhase = 'closed';
let queryFocus = null;

function systemByName(name) {
  return systems.find(system => system.n === name);
}

function setLocation(element, [x, y]) {
  element.style.left = x + '%';
  element.style.top = y + '%';
}

function showPins() {
  const guides = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  guides.classList.add('map-lines');
  guides.setAttribute('viewBox', '0 0 100 100');
  guides.setAttribute('preserveAspectRatio', 'none');
  guides.setAttribute('aria-hidden', 'true');
  const markers = [guides];
  let extra = 0;
  for (const system of systems) {
    const x = 30 + (extra % 4) * 15;
    const y = 82 + (Math.floor(extra / 4) % 3) * 6;
    const pin = pins[system.n] ?? [[x, y], [x, y + 3], '#5d7765'];
    if (!pins[system.n]) extra++;
    const [at, foot, color] = pin;
    const line = document.createElementNS(guides.namespaceURI, 'line');
    const [x1, y1] = at;
    const [x2, y2] = foot;
    line.setAttribute('x1', x1);
    line.setAttribute('y1', y1);
    line.setAttribute('x2', x2);
    line.setAttribute('y2', y2);
    guides.append(line);

    const pinDot = document.createElement('span');
    pinDot.className = 'map-pin';
    pinDot.setAttribute('aria-hidden', 'true');
    setLocation(pinDot, foot);

    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'map-sign';
    button.dataset.system = system.n;
    button.setAttribute('aria-pressed', String(system.n === activeSystem));
    button.style.setProperty('--sign-color', color);
    setLocation(button, at);
    const dot = document.createElement('span');
    dot.className = 'map-sign-dot';
    dot.setAttribute('aria-hidden', 'true');
    button.append(dot, system.n === '2027澎湖元宵' ? '2027 澎湖元宵' : system.n);
    button.addEventListener('click', () => selectSystem(system.n));
    markers.push(pinDot, button);
  }
  places.replaceChildren(...markers);
  sysList.replaceChildren(...systems.map(system => {
    const color = (pins[system.n] ?? [, , '#5d7765'])[2];
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'list-sign';
    button.dataset.system = system.n;
    button.setAttribute('aria-pressed', String(system.n === activeSystem));
    button.style.setProperty('--sign-color', color);
    const dot = document.createElement('span');
    dot.className = 'map-sign-dot';
    dot.setAttribute('aria-hidden', 'true');
    button.append(dot, system.n === '2027澎湖元宵' ? '2027 澎湖元宵' : system.n);
    button.addEventListener('click', () => selectSystem(system.n));
    return button;
  }));
}

function setSystemFrame(system) {
  const web = system && new URL(system.u).hostname !== 'github.com';
  room.hidden = Boolean(web);
  systemFrame.hidden = !web;
  shortcut.hidden = !web;
  pause.hidden = Boolean(web);
  if (web && systemFrame.dataset.url !== system.u) {
    systemFrame.src = system.u;
    systemFrame.dataset.url = system.u;
  }
  if (web) systemFrame.title = system.n;
  for (const button of [...places.querySelectorAll('.map-sign'), ...sysList.querySelectorAll('.list-sign')]) {
    button.setAttribute('aria-pressed', String(button.dataset.system === activeSystem));
  }
  fitSystem();
  fitList();
}

function fitSystem() {
  const width = get('wrap').clientWidth;
  const desktop = !systemFrame.hidden && systemFrame.dataset.url?.includes('/penghu-food/') && width > 0 && width < 1100;
  if (desktop) {
    const factor = width / 1100;
    systemFrame.style.width = '1100px';
    systemFrame.style.height = get('wrap').clientHeight / factor + 'px';
    systemFrame.style.transformOrigin = '0 0';
    systemFrame.style.transform = 'scale(' + factor + ')';
    systemFrame.style.flex = 'none';
  } else {
    for (const property of ['width','height','transformOrigin','transform','flex']) systemFrame.style[property] = '';
  }
}

/* 熊寶寶工作中浮在底板上：一般在右下角，縮小只留標題列在最右下角，放到最大蓋滿底板 */
function placeQuery() {
  if (queryPanel.hidden) return;
  const wrap = get('wrap').getBoundingClientRect();
  const base = (room.hidden ? systemFrame : room.querySelector('.office-scroll')).getBoundingClientRect();
  const s = queryPanel.style;
  const gap = queryPanel.classList.contains('max') ? 0 : 8;
  s.right = (wrap.right - base.right + gap) + 'px';
  s.bottom = (wrap.bottom - base.bottom + gap) + 'px';
  if (queryPanel.classList.contains('max')) { s.left = (base.left - wrap.left) + 'px'; s.top = (base.top - wrap.top) + 'px'; }
  else s.left = s.top = '';
}
/* 縮小：熊寶寶回到平常的樣子；恢復：熊寶寶回去工作 */
window.deskMini = on => {
  queryPanel.classList.toggle('mini', !!on); if (on) queryPanel.classList.remove('max'); placeQuery();
  if (queryOpen) setQueryPhase(on ? 'closed' : 'ready');
};
window.deskMax = on => { queryPanel.classList.toggle('max', !!on); if (on) queryPanel.classList.remove('mini'); placeQuery(); };

function renderSide() {
  queryPanel.hidden = !queryOpen;
  info.hidden = queryOpen || !detail;
  side.hidden = info.hidden;
  placeQuery();
  shortcut.setAttribute('aria-pressed', String(queryOpen));
  if (!info.hidden) {
    const close = '<button type="button" class="close" aria-label="關閉系統資訊">×</button>';
    const tags = (items, type) => '<div class="tags">' + items.map(([id, label]) =>
      '<button type="button" data-' + type + '="' + esc(id) + '">' + esc(label) + '</button>').join('') + '</div>';
    if (detail.kind === 'system') {
      const system = systemByName(detail.name);
      if (!system) { detail = null; renderSide(); return; }
      const owns = system.f.filter(feature => features.has(feature));
      const shared = systems.filter(other => other.n !== system.n).map(other =>
        [other.n, owns.filter(feature => other.f.includes(feature)).length])
        .filter(([, count]) => count > 0).sort((a, b) => b[1] - a[1]);
      info.innerHTML = close + '<h2>' + esc(system.n) + '</h2><h3>功能（' + owns.length + '）</h3>' +
        tags(owns.map(name => [name, name]), 'feature') + '<h3>共用功能的系統</h3>' +
        tags(shared.map(([name, count]) => [name, name + ' · ' + count + ' 項']), 'system') +
        '<p><a href="' + esc(system.u) + '" target="_blank" rel="noopener">' +
        (new URL(system.u).hostname === 'github.com' && system.n === '熊寶桌寵' ? '開啟安裝下載頁' : '開啟系統') + '</a></p>';
    } else {
      const owners = systems.filter(system => system.f.includes(detail.name));
      info.innerHTML = close + '<h2>' + esc(detail.name) + '</h2><h3>有這項功能的系統（' + owners.length + '）</h3>' +
        tags(owners.map(system => [system.n, system.n]), 'system');
    }
  }
  requestAnimationFrame(fitSystem);
}

function setQueryPhase(phase) {
  queryPhase = phase;
  document.dispatchEvent(new CustomEvent('office-query-phase', {detail: phase}));
  const image = shortcut.querySelector('img');
  const name = phase === 'closed' ? 'baby-idle' : phase === 'result' ? 'baby-work-wave' : 'baby-work-tap';
  image.setAttribute('src', 'office/assets/' + name + '.webp');
}

function showQuery(open, restoreFocus = false) {
  queryOpen = open;
  setQueryPhase(open ? 'ready' : 'closed');
  if (open && !desk.hasAttribute('src')) desk.src = 'desk.html?office=1';
  renderSide();
  if (open) { try { if (queryPanel.classList.contains('mini')) desk.contentWindow.deskFocus?.(false); } catch {} desk.focus(); }
  else if (restoreFocus && queryFocus?.isConnected && !queryFocus.hidden) queryFocus.focus();
}
function toggleQuery(origin) {
  /* 縮小中點熊寶寶：恢復對話框 */
  if (queryOpen && queryPanel.classList.contains('mini')) {
    try { desk.contentWindow.deskFocus?.(false); } catch {}
    if (queryPanel.classList.contains('mini')) window.deskMini(false);
    return;
  }
  if (!queryOpen) queryFocus = origin;
  showQuery(!queryOpen, true);
}
function selectSystem(name) {
  const system = systemByName(name);
  if (!system) return;
  if (queryOpen) showQuery(false);
  if (activeSystem === name) { reset(); return; }
  activeSystem = name;
  detail = {kind:'system', name};
  setSystemFrame(system);
  renderSide();
}
function reset() {
  activeSystem = '';
  detail = null;
  showQuery(false);
  setSystemFrame(null);
  room.querySelector('.office-scroll').scrollLeft = 0;
  systemFrame.removeAttribute('src');
  delete systemFrame.dataset.url;
}
document.addEventListener('office-query-toggle', event => toggleQuery(event.detail));
shortcut.addEventListener('click', () => toggleQuery(shortcut));
get('bHome').addEventListener('click', reset);
get('home-link').addEventListener('click', event => { event.preventDefault(); reset(); });
info.addEventListener('click', event => {
  const target = event.target.closest('button');
  if (!target) return;
  if (target.dataset.feature) { detail = {kind:'feature', name:target.dataset.feature}; renderSide(); }
  else if (target.dataset.system) {
    const system = systemByName(target.dataset.system);
    if (system) { activeSystem = system.n; detail = {kind:'system', name:system.n}; setSystemFrame(system); renderSide(); }
  } else if (target.classList.contains('close')) { detail = null; renderSide(); }
});
window.addEventListener('message', event => {
  const data = event.data;
  if (event.origin !== location.origin || event.source !== desk.contentWindow || data?.type !== 'baby-query') return;
  if (!Number.isInteger(data.request) || data.request < lastRequest) return;
  lastRequest = data.request;
  if (!queryOpen || queryPanel.classList.contains('mini') || !['busy','ready','result'].includes(data.phase)) return;
  setQueryPhase(data.phase);
  if (data.phase === 'result') {
    const request = lastRequest;
    setTimeout(() => { if (queryOpen && lastRequest === request && queryPhase === 'result') setQueryPhase('ready'); }, 1400);
  }
});
phone.addEventListener('change', () => { if (systems.length && /^點/.test(eventStatus.textContent)) eventStatus.textContent = hint(); });
/* 電腦端右邊系統名稱的高度跟辦公室（或系統畫面）一樣高，上下對齊 */
function fitList() {
  const base = room.hidden ? systemFrame : room.querySelector('.office-scroll');
  sysList.style.height = base.offsetHeight ? base.offsetHeight + 'px' : '';
}
const watch = new ResizeObserver(() => { fitSystem(); placeQuery(); fitList(); });
watch.observe(get('wrap'));
watch.observe(room.querySelector('.office-scroll'));

function setSystems(records) {
  const byName = new Map(records.map(item => [item.n, item]));
  systems = [...Object.keys(pins).map(name => byName.get(name)).filter(Boolean),
    ...records.filter(item => !Object.hasOwn(pins,item.n))];
  showPins();
  if (detail && !queryOpen) renderSide();
}
try {
  const saved = await fetch('data.json?' + Date.now(), { cache: 'no-store' }).then(response => {
    if (!response.ok) throw new Error('Catalog unavailable');
    return response.json();
  });
  setSystems(saved.systems);
  eventStatus.textContent = hint();
} catch {
  eventStatus.textContent = '正在讀取系統入口。';
}
try {
  const current = await load();
  setSystems(current);
  if (eventStatus.textContent === '正在讀取系統入口。') eventStatus.textContent = hint();
} catch {
  if (!systems.length) eventStatus.textContent = '無法讀取系統入口，請重新整理。';
}
