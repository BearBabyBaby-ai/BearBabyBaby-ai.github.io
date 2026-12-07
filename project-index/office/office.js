'use strict';

const zones = {
  control: { name: '總控桌', marker: [50, 27], point: [53, 46] },
  archive: { name: '資料架', marker: [13, 22], point: [24, 44] },
  strategy: { name: '智囊桌', marker: [82, 24], point: [77, 46] },
  snacks: { name: '茶水區', marker: [93, 47], point: [75, 60] },
  dining: { name: '餐桌', marker: [13, 67], point: [27, 68] },
  hall: { name: '走道', marker: [52, 92], point: [52, 78] },
  play: { name: '遊戲角', marker: [89, 94], point: [84, 86] }
};

const adultWidth = 13.8;
/* 各角色頭部大小一致（以熊寶為準量耳朵寬度換算）；熊寶寶是嬰兒，維持較小 */
const roleWidths = { shadow: 16.7, mage: 17.25, lantern: 15.3, kaiju: 15.2, baby: 8.8 };
const gait = { bear: 174, shadow: 110, kaiju: 286, mage: 690, lantern: 230, baby: 147 };
const movement = { bear: 'walk', shadow: 'sneak', kaiju: 'stomp', mage: 'hover', lantern: 'sniff-walk', baby: 'crawl' };
const meal = { caretaker: [27, 68], infant: [32.3, 68], center: [31, 68] };

/* 各動作圖的角色比例不同：依頭部大小換算，讓同一角色每個動作、發呆都一樣大 */
const frameFit = {"bear": {"back-a": 1.07, "back-b": 1.071, "front-a": 1.018, "front-b": 1.013, "idle": 0.949, "left-a": 0.996, "left-b": 0.999, "right-a": 1.002, "right-b": 1.0, "special-a": 0.976, "special-b": 0.989}, "shadow": {"back-a": 1.0, "back-b": 0.992, "front-a": 0.89, "front-b": 0.876, "idle": 0.82, "inspect": 1.016, "left-a": 1.092, "left-b": 1.098, "report": 1.017, "right-a": 1.095, "right-b": 1.116, "special-a": 0.849, "special-b": 0.893}, "mage": {"back-a": 1.048, "back-b": 1.057, "front-a": 0.955, "front-b": 0.961, "idle": 0.83, "left-a": 0.964, "left-b": 1.0, "page-turn": 1.003, "repair": 1.082, "right-a": 1.0, "right-b": 1.004, "special-a": 0.949, "special-b": 0.946}, "kaiju": {"idle": 0.9, "back-a": 0.938, "back-b": 0.938, "front-a": 0.841, "front-b": 0.841, "left-a": 1.034, "left-b": 1.034, "right-a": 1.034, "right-b": 1.034, "special-a": 1.0, "special-b": 1.154}, "lantern": {"back-a": 1.198, "back-b": 1.0, "chew": 0.968, "front-a": 0.99, "front-b": 0.921, "idle": 0.9, "left-a": 1.119, "left-b": 1.148, "right-a": 1.095, "right-b": 1.117, "sniff": 1.017, "special-a": 0.933, "special-b": 0.857}, "baby": {"back-a": 1.071, "back-b": 1.071, "front-a": 0.966, "front-b": 0.971, "idle": 0.901, "left-a": 1.002, "left-b": 1.015, "right-a": 1.007, "right-b": 1.012, "special-a": 0.884, "special-b": 0.834, "work-ready": 0.998, "work-tap": 0.994, "work-wave": 1.034}};
function fitOf(key, frame) {
  const table = frameFit[key] || {};
  return table[frame] ?? table[frame.replace(/-[ab]$/, '')] ?? 1;
}

const cast = [
  { key: 'bear', name: '熊寶', role: '總管', route: ['control', 'archive'], action: '核對各區進度', travel: '巡視辦公室', delay: 4900, wait: 7800, speed: 15 },
  { key: 'shadow', name: '熊影', role: '特勤人員', route: ['archive', 'hall'], action: '留意周遭動靜', travel: '低身潛行巡查', delay: 1700, wait: 4200, speed: 24 },
  { key: 'mage', name: '熊法師', role: '智囊團', route: ['strategy', 'control'], action: '翻閱法典', travel: '浮行前往討論', delay: 8900, wait: 5800, speed: 16 },
  { key: 'kaiju', name: '熊吉拉', role: '搗亂分子', route: ['hall'], action: '等大家一轉身', travel: '正在找機會搗亂', delay: 1850, wait: 5500, speed: 22 },
  { key: 'lantern', name: '元宵熊', role: '貪吃鬼', route: ['snacks', 'hall'], action: '聞著點心香味', travel: '尋找點心', delay: 5800, wait: 4600, speed: 17 },
  { key: 'baby', name: '熊寶寶', role: '撒嬌求陪玩', route: ['play'], action: '想找人陪玩', travel: '爬去找人陪玩', delay: 1250, wait: 4200, speed: 19 }
];

const scene = document.querySelector('#scene');
const pauseButton = document.querySelector('#pause');
const pauseText = document.querySelector('#pause-text');
const characters = document.querySelector('#characters');
const roomChanges = document.querySelector('#room-changes');
const annotations = document.querySelector('#annotations');
const eventStatus = document.querySelector('#event-status');
const feedButton = document.querySelector('#feed-baby');

const imageSources = new Map();
let babyWork = {phase: 'closed', start: 0};
const directions = ['left', 'right', 'back', 'front'];
const walkingFrames = directions.flatMap(direction => [direction + '-a', direction + '-b']);
const actionFrames = ['idle', 'special-a', 'special-b', ...walkingFrames];
const roleFrames = {
  shadow: ['inspect', 'report'],
  mage: ['page-turn', 'repair'],
  lantern: ['sniff', 'chew'],
  baby: ['work-ready', 'work-tap', 'work-wave']
};
for (const role of cast) {
  for (const frame of [...actionFrames, ...(roleFrames[role.key] ?? [])]) {
    const url = 'office/assets/' + role.key + '-' + frame + '.webp';
    const img = new Image();
    img.src = url;
    imageSources.set(role.key + ':' + frame, img);
  }
}

let elapsedTime = 0;
let paused = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let previousFrame;

const propDefinitions = [
  { key: 'counter', name: '茶水櫃', zone: 'snacks', region: [83, 29, 17, 42], breakPoint: [87, 65], repairPoint: [83, 71] },
  { key: 'cabinet', name: '資料架', zone: 'archive', region: [0, 13, 26, 31], breakPoint: [23, 43], repairPoint: [28, 47] },
  { key: 'desk', name: '智囊桌', zone: 'strategy', region: [73, 15, 18, 27], breakPoint: [76, 42], repairPoint: [72, 46] }
];

function makeProp(definition) {
  const element = document.createElement('div');
  const [x, y, width, height] = definition.region;
  element.className = 'room-prop';
  element.style.left = x + '%';
  element.style.top = y + '%';
  element.style.width = width + '%';
  element.style.height = height + '%';
  element.setAttribute('aria-hidden', 'true');
  const image = document.createElement('img');
  image.alt = '';
  image.className = 'prop-broken';
  image.src = 'office/assets/damage-' + definition.key + '.webp';
  element.append(image);
  const particles = document.createElement('div');
  particles.className = 'prop-particles';
  for (let i = 0; i < 11; i += 1) {
    const fragment = document.createElement('i');
    const angle = i / 11 * Math.PI * 2;
    fragment.style.setProperty('--fragment-x', Math.round(Math.cos(angle) * (58 + i % 4 * 10)) + 'px');
    fragment.style.setProperty('--fragment-y', Math.round(-24 + Math.sin(angle) * (37 + i % 3 * 10)) + 'px');
    fragment.style.setProperty('--fragment-angle', Math.round(angle * 180 / Math.PI) + 'deg');
    particles.append(fragment);
  }
  element.append(particles);
  roomChanges.append(element);
  return { ...definition, element, state: 'intact', changedAt: 0 };
}

const props = propDefinitions.map(makeProp);
const REPAIR_DURATION = 1900;
let incident = null;

const feedingArt = document.createElement('div');
feedingArt.className = 'feeding-art';
feedingArt.hidden = true;
feedingArt.style.left = meal.center[0] + '%';
feedingArt.style.top = meal.center[1] + '%';
feedingArt.style.setProperty('--adult-size', 'calc(' + adultWidth + ' * var(--u, 1cqw))');
feedingArt.style.zIndex = String(Math.round(meal.center[1] * 10));
const feedingImages = ['a', 'b'].map(frame => {
  const image = document.createElement('img');
  image.src = 'office/assets/feeding-' + frame + '.webp';
  image.alt = '熊寶用奶瓶餵熊寶寶喝牛奶';
  feedingArt.append(image);
  return image;
});
characters.append(feedingArt);

let feeding = { phase: 'rest', due: 14700, started: 0 };

function reportEvent(message) {
  eventStatus.textContent = message;
}

function runPropAction(actor, prop, action) {
  if (action === 'windup' && prop.state === 'intact') {
    incident = { prop, phase: 'impact', readyAt: elapsedTime + 660, actor };
    actor.actionStarted = elapsedTime;
    actor.currentAction = '抬腳準備搞破壞';
  } else if (action === 'break' && prop.state === 'intact') {
    prop.state = 'broken';
    prop.changedAt = elapsedTime;
    actor.actionStarted = elapsedTime;
    actor.currentAction = '撞壞了' + prop.name;
    incident = { prop, phase: 'damage', readyAt: elapsedTime + 720, actor: scout };
    actor.deadline = elapsedTime + 1700;
    setBubble(actor, '砰！', 1000);
    reportEvent('熊吉拉撞壞了' + prop.name + '。');
  } else if (action === 'inspect') {
    incident.phase = 'inspection';
    incident.readyAt = elapsedTime + 1280;
    actor.currentAction = '正在查看' + prop.name;
    reportEvent('熊影正在查看' + prop.name + '的損壞情況。');
  } else if (action === 'dispatch') {
    incident.phase = 'dispatch';
    incident.readyAt = elapsedTime + 1450;
    actor.actionStarted = elapsedTime;
    actor.currentAction = '指派修復' + prop.name;
    setBubble(actor, '熊法師，請修復。', 2100);
    reportEvent('熊寶接到通報，請熊法師處理' + prop.name + '。');
  } else if (action === 'repair' && prop.state === 'broken') {
    prop.state = 'repairing';
    prop.changedAt = elapsedTime;
    actor.currentAction = '施法修復' + prop.name;
    incident.phase = 'repair';
    actor.deadline = elapsedTime + REPAIR_DURATION + 1150;
    setBubble(actor, '復原！', 1550);
    reportEvent('熊法師正在修復' + prop.name + '。');
  }
}

function drawProps() {
  for (const prop of props) {
    const age = elapsedTime - prop.changedAt;
    if (prop.state === 'repairing' && age >= REPAIR_DURATION) {
      prop.state = 'intact';
      prop.changedAt = elapsedTime;
      reportEvent('熊法師修好了' + prop.name + '。');
      if (!mage.motion) mage.currentAction = '已復原' + prop.name;
      incident = null;
      troublemaker.deadline = Math.max(troublemaker.deadline, elapsedTime + 3200);
    }
    const progress = Math.min(1, age / REPAIR_DURATION);
    const restoring = prop.state === 'repairing';
    prop.element.dataset.condition = prop.state;
    prop.element.style.setProperty('--rebuild', String(restoring ? Math.max(0, (progress - 0.33) / 0.67) : 0));
    prop.element.style.setProperty('--fragment-progress', String(restoring ? 1 - progress : Math.min(1, age / 680)));
    prop.element.style.setProperty('--flash', String(restoring ? Math.sin(progress * Math.PI) : prop.state === 'broken' ? Math.max(0, 1 - age / 820) : 0));
  }
}

function button(label, className, handler) {
  const element = document.createElement('button');
  element.className = className;
  element.type = 'button';
  element.textContent = label;
  element.addEventListener('click', handler);
  return element;
}

function requestBabyQuery(event) {
  document.dispatchEvent(new CustomEvent('office-query-toggle', {detail: event.currentTarget}));
}

function makeActor(role, index) {
  const actorButton = role.key === 'baby'
    ? button('', 'actor', requestBabyQuery) : document.createElement('div');
  actorButton.className = 'actor';
  actorButton.setAttribute('aria-label', role.key === 'baby' ? '熊寶寶查詢' : role.name + '，' + role.role);
  if (role.key === 'baby') actorButton.setAttribute('aria-pressed', 'false');
  actorButton.dataset.role = role.key;
  const size = roleWidths[role.key] ?? adultWidth;
  actorButton.style.setProperty('--actor-size', 'calc(' + size + ' * var(--u, 1cqw))');
  const shadow = document.createElement('span');
  shadow.className = 'actor-shadow';
  shadow.setAttribute('aria-hidden', 'true');
  const effect = document.createElement('span');
  effect.className = 'actor-effect';
  effect.setAttribute('aria-hidden', 'true');
  const art = document.createElement('img');
  art.alt = '';
  art.draggable = false;
  const speech = document.createElement('span');
  speech.className = 'speech';
  actorButton.append(shadow, effect, art);
  characters.append(actorButton);
  annotations.append(speech);

  const zone = role.route[0];
  const actor = {
    ...role, index, size, actorButton, art, effect, speech,
    zone, point: [...zones[zone].point], deadline: role.delay, lastFrame: '',
    currentAction: role.action, visitNumber: 0, actionStarted: 0,
    motion: null, reaction: null, bubbleUntil: 0, bubble: ''
  };
  return actor;
}

const actors = cast.map(makeActor);
const caretaker = actors.find(actor => actor.key === 'bear');
const infant = actors.find(actor => actor.key === 'baby');
const scout = actors.find(actor => actor.key === 'shadow');
const mage = actors.find(actor => actor.key === 'mage');
const troublemaker = actors.find(actor => actor.key === 'kaiju');
const feedingActors = [caretaker, infant];
const feedQuery = button('', 'feed-query', requestBabyQuery);
feedQuery.hidden = true;
feedQuery.style.left = meal.infant[0] + '%';
feedQuery.style.top = meal.infant[1] + '%';
feedQuery.setAttribute('aria-label', '熊寶寶查詢');
characters.append(feedQuery);

document.addEventListener('office-query-phase', event => {
  const phase = event.detail;
  if (!['ready', 'busy', 'result', 'closed'].includes(phase)) return;
  const wasOpen = babyWork.phase !== 'closed';
  babyWork = {phase, start: elapsedTime};
  if (!wasOpen && phase !== 'closed') {
    if (feeding.phase !== 'rest') finishFeeding();
    infant.motion = null;
    infant.reaction = null;
    infant.bubbleUntil = 0;
    infant.currentAction = '熊寶寶工作中';
    feedButton.disabled = true;
  } else if (wasOpen && phase === 'closed') {
    infant.currentAction = infant.action;
    infant.deadline = elapsedTime + 180;
    feedButton.disabled = false;
  }
  infant.actorButton.setAttribute('aria-pressed', String(phase !== 'closed'));
  drawActor(infant);
});


function canTakeTask(actor) {
  return !actor.motion && !(actor.reaction?.until > elapsedTime)
    && (feeding.phase === 'rest' || !feedingActors.includes(actor));
}

function updateIncident() {
  if (!incident || incident.readyAt > elapsedTime) return;
  const { prop, phase, actor } = incident;
  if (phase === 'impact') {
    runPropAction(actor, prop, 'break');
  } else if (phase === 'damage' && canTakeTask(scout)) {
    const spot = nearSpot(prop.zone, scout, prop.repairPoint);
    beginWalk(scout, prop.zone, spot, '潛行前往' + prop.name, { prop, task: 'inspect' });
  } else if (phase === 'inspection') {
    scout.actionStarted = elapsedTime;
    scout.currentAction = '回報' + prop.name + '損壞';
    setBubble(scout, prop.name + '損壞！', 2000);
    reportEvent('熊影確認' + prop.name + '損壞，向熊寶回報。');
    incident.phase = 'request';
    incident.readyAt = elapsedTime + 500;
    incident.actor = caretaker;
  } else if (phase === 'request' && canTakeTask(caretaker)) {
    if (caretaker.zone === 'control') runPropAction(caretaker, prop, 'dispatch');
    else beginWalk(caretaker, 'control', freeSpot('control', caretaker), '回總控桌接收回報', { prop, task: 'dispatch' });
  } else if (phase === 'dispatch' && canTakeTask(mage)) {
    incident.phase = 'planning';
    incident.readyAt = elapsedTime + 1120;
    incident.actor = mage;
    mage.actionStarted = elapsedTime;
    mage.currentAction = '推演' + prop.name + '的修法';
    setBubble(mage, '先穩住支架。', 1450);
    reportEvent('熊法師翻閱法典，推演修復方法。');
  } else if (phase === 'planning' && actor === mage && canTakeTask(mage)) {
    approachProp(mage, prop, 'repair');
  }
}

function startFeeding() {
  if (feeding.phase !== 'rest' || babyWork.phase !== 'closed') return;
  feeding.phase = 'walking';
  feedButton.disabled = true;
  for (const actor of feedingActors) actor.reaction = null;
  /* 熊寶寶不爬行：熊寶把牛奶帶到熊寶寶身邊餵 */
  meal.infant = [...infant.point];
  meal.caretaker = [infant.point[0] - 5.3, infant.point[1]];
  meal.center = [infant.point[0] - 1.3, infant.point[1]];
  feedingArt.style.left = meal.center[0] + '%';
  feedingArt.style.top = meal.center[1] + '%';
  feedingArt.style.zIndex = String(Math.round(meal.center[1] * 10));
  feedQuery.style.left = meal.infant[0] + '%';
  feedQuery.style.top = meal.infant[1] + '%';
  beginWalk(caretaker, infant.zone, meal.caretaker, '帶牛奶去給熊寶寶');
  reportEvent('熊寶帶著牛奶去找熊寶寶。');
}

function finishFeeding() {
  feeding = { phase: 'rest', due: elapsedTime + 25000, started: 0 };
  feedingArt.hidden = true;
  feedQuery.hidden = true;
  feedButton.disabled = babyWork.phase !== 'closed';
  for (const actor of feedingActors) {
    actor.actorButton.classList.remove('in-feeding-scene');
    if (actor.motion?.zone === 'dining') actor.motion = null;
    actor.currentAction = actor.action;
    actor.deadline = elapsedTime + 900 + actor.index * 340;
  }
}

function updateFeeding() {
  if (feeding.phase === 'rest') {
    const dispatching = incident?.actor === caretaker;
    if (babyWork.phase === 'closed' && elapsedTime >= feeding.due && !dispatching && feedingActors.every(canTakeTask)) startFeeding();
    return;
  }
  if (feeding.phase === 'walking' && feedingActors.every(actor => !actor.motion)) {
    feeding.phase = 'feeding';
    feeding.started = elapsedTime;
    feedingArt.hidden = false;
    feedQuery.hidden = false;
    for (const actor of feedingActors) actor.actorButton.classList.add('in-feeding-scene');
    caretaker.currentAction = '用奶瓶餵牛奶';
    infant.currentAction = '乖乖喝牛奶';
    reportEvent('熊寶正在餵熊寶寶喝牛奶。');
  }
  if (feeding.phase !== 'feeding') return;
  const time = elapsedTime - feeding.started;
  if (time >= 6300) {
    finishFeeding();
    reportEvent('熊寶寶喝完牛奶了。');
    return;
  }
  const frame = Math.floor(time / 680) % feedingImages.length;
  feedingImages.forEach((image, index) => { image.hidden = index !== frame; });
}

function freeSpot(zone, actor, origin = zones[zone].point) {
  const [x, y] = origin;
  const offsets = [[0, 0], [-10, 3], [10, 3], [-6, 11], [6, 11], [0, -12], [-12, -6], [12, -6], [-18, 5], [18, 5], [0, 17]];
  const choices = offsets.map(([dx, dy]) => [x + dx, y + dy]);
  const others = actors.filter(member => member !== actor);
  const mealSeats = feedingActors.includes(actor) ? [] : [meal.caretaker, meal.infant];
  return choices.find(spot => spot[0] >= 21 && spot[0] <= 91 && spot[1] >= 41 && spot[1] <= 88
    && mealSeats.every(seat => distance(spot, seat) >= 9.5)
    && others.every(other => distance(spot, other.motion?.end ?? other.point) >= (actor.size + other.size) * 0.38))
    ?? origin;
}

/* 查看、修復損壞家具時，一定站在家具旁邊，不被其他角色擠到別處 */
function nearSpot(zone, actor, origin) {
  const [x, y] = origin;
  const offsets = [[0, 0], [-5, 2], [5, 2], [-3, 5], [3, 5], [-8, 3], [8, 3]];
  const others = actors.filter(member => member !== actor);
  return offsets.map(([dx, dy]) => [x + dx, y + dy])
    .find(spot => others.every(other => distance(spot, other.motion?.end ?? other.point) >= (actor.size + other.size) * 0.2))
    ?? origin;
}

function distance(pointA, pointB) {
  return Math.hypot(pointA[0] - pointB[0], (pointA[1] - pointB[1]) * 0.68);
}

function beginWalk(actor, zone, end, status, encounter = {}) {
  const { partner = null, prop = null, task = '', tries = 0 } = encounter;
  const start = [...actor.point];
  const waypoints = [start, end];
  if (!partner && Math.abs(start[0] - end[0]) > 15 && Math.min(start[1], end[1]) < 66) {
    const lane = Math.min(78, Math.max(69, Math.min(start[1], end[1]) + 8));
    waypoints.splice(1, 0, [start[0], lane], [end[0], lane]);
  }
  const segments = [];
  for (let i = 1; i < waypoints.length; i += 1) {
    const from = waypoints[i - 1];
    const to = waypoints[i];
    const duration = distance(from, to) / actor.speed * 1000;
    if (duration >= 5) segments.push({ from, to, duration });
  }
  actor.currentAction = status;
  actor.bubbleUntil = 0;
  actor.motion = { zone, end, segments, partner, prop, task, tries, segmentIndex: 0, passed: 0, started: elapsedTime };
  if (!segments.length) finishWalk(actor);
}

function setBubble(actor, message, duration = 2300) {
  actor.bubble = message;
  actor.bubbleUntil = elapsedTime + duration;
}

function finishWalk(actor) {
  const { zone, end, partner, prop, task, tries } = actor.motion;
  actor.zone = zone;
  actor.point = end;
  actor.motion = null;
  actor.actionStarted = elapsedTime;
  actor.deadline = elapsedTime + (actor.key === 'kaiju' && incident ? 1300 : actor.wait + (actor.visitNumber % 3) * 360);
  actor.currentAction = actor.action;

  if (prop) runPropAction(actor, prop, task);
  if (task === 'play' && !infant.motion && babyWork.phase === 'closed' && feeding.phase === 'rest') {
    actor.reaction = { message: '停下來陪熊寶寶玩', started: elapsedTime, until: elapsedTime + 3400 };
    setBubble(actor, '好，一起玩。', 2200);
    infant.actionStarted = elapsedTime;
    infant.currentAction = '撒嬌討陪玩';
  }
  if (partner && partner !== incident?.actor && !(partner === caretaker && feeding.phase !== 'rest')) {
    if (distance(actor.point, partner.point) < 12 && !partner.motion) {
      partner.reaction = { message: '停下來陪熊寶寶玩', started: elapsedTime, until: elapsedTime + 3400 };
      setBubble(actor, '陪我玩嘛！', 3000);
      setBubble(partner, '好，一起玩。', 2200);
      actor.currentAction = '撒嬌討陪玩';
    } else if (tries < 2) {
      followPlaymate(actor, partner, tries + 1);
    }
  }
  if (actor.key === 'lantern' && zone === 'snacks') {
    setBubble(actor, '有點心嗎？', 2150);
  }
}

function visitNext(actor) {
  if (actor.key === 'kaiju') {
    if (incident) {
      /* 撞壞後不在原地發呆：躲到走道、遊戲角一帶晃來晃去，等修好再找下一個 */
        const hideouts = ['hall', 'play', 'dining'];
      const zone = hideouts[Math.floor(elapsedTime / 997) % hideouts.length];
      const base = zones[zone].point;
      const target = [base[0] + (Math.random() * 16 - 8), base[1] + (Math.random() * 8 - 4)];
      beginWalk(actor, zone, freeSpot(zone, actor, target), '躲到一旁看熱鬧');
      return;
    }
    actor.visitNumber += 1;
    const prop = props[(actor.visitNumber - 1) % props.length];
    if (prop.state === 'intact') {
      approachProp(actor, prop, 'break');
    } else {
      actor.deadline = elapsedTime + 900;
    }
    return;
  }
  actor.visitNumber += 1;
  if (actor.key === 'baby') {
    /* 熊寶寶不爬行：坐在原地撒嬌，請大家過來陪玩 */
    const others = actors.filter(member => member !== actor && member !== incident?.actor && member.key !== 'kaiju');
    const partner = others[(actor.visitNumber + 2) % others.length];
    actor.deadline = elapsedTime + actor.wait;
    if (!canTakeTask(partner)) return;
    actor.actionStarted = elapsedTime;
    actor.currentAction = '撒嬌討陪玩';
    setBubble(actor, '陪我玩嘛！', 3000);
    const goal = [actor.point[0] + (actor.point[0] > 72 ? -8.5 : 8.5), actor.point[1]];
    beginWalk(partner, actor.zone, freeSpot(actor.zone, partner, goal), '過去陪熊寶寶玩', { task: 'play' });
    return;
  }
  const zone = actor.route.find(key => key !== actor.zone) ?? actor.route[0];
  beginWalk(actor, zone, freeSpot(zone, actor), actor.travel);
}

function followPlaymate(actor, partner, tries = 0) {
  const goal = partner.motion?.end ?? partner.point;
  const side = goal[0] > 72 ? -1 : 1;
  const zone = partner.motion?.zone ?? partner.zone;
  const nextToPartner = [goal[0] + side * 8.5, Math.min(goal[1] + 5, 88)];
  beginWalk(actor, zone, freeSpot(zone, actor, nextToPartner), '爬去找' + partner.name + '陪玩', { partner, tries });
}

function approachProp(actor, prop, task) {
  const status = task === 'break' ? '衝向' + prop.name : '前往修復' + prop.name;
  const origin = task === 'break' ? prop.breakPoint : prop.repairPoint;
  beginWalk(actor, prop.zone, nearSpot(prop.zone, actor, origin), status, { prop, task: task === 'break' ? 'windup' : task });
}

function travelDirection(segment) {
  const dx = segment.to[0] - segment.from[0];
  const dy = (segment.to[1] - segment.from[1]) * 2 / 3;
  if (Math.abs(dx) >= Math.abs(dy)) return dx < 0 ? 'left' : 'right';
  return dy < 0 ? 'back' : 'front';
}

function updatePosition(actor, delta) {
  if (actor.key === 'baby' && babyWork.phase !== 'closed') return;
  if (!actor.motion) {
    if (feeding.phase !== 'rest' && feedingActors.includes(actor)) return;
    if (actor.reaction?.until > elapsedTime) return;
    if (incident?.actor === actor) return;
    if (elapsedTime >= actor.deadline) visitNext(actor);
    return;
  }
  const move = actor.motion;
  const stepAge = elapsedTime - move.started;
  move.passed += delta * movementPace(actor.key, stepAge);
  let segment = move.segments[move.segmentIndex];
  while (segment && move.passed >= segment.duration) {
    move.passed -= segment.duration;
    move.segmentIndex += 1;
    segment = move.segments[move.segmentIndex];
  }
  if (!segment) {
    finishWalk(actor);
    return;
  }
  const progress = move.passed / segment.duration;
  actor.point = segment.from.map((position, i) => position + (segment.to[i] - position) * progress);
}

function movementPace(role, time) {
  switch (role) {
    case 'shadow': return time % 950 < 720 ? 1.28 : 0;
    case 'kaiju': return time % 572 < 155 ? .34 : 1.17;
    case 'lantern': return time % 1000 < 700 ? 1 : 0;
    default: return 1;
  }
}

function stationaryFrame(actor, time) {
  const reaction = actor.reaction;
  if (reaction?.until > elapsedTime) {
    return companionFrame(actor.key, elapsedTime - reaction.started);
  }
  switch (actor.key) {
    case 'bear': {
      if (actor.zone === 'dining') return 'idle';
      if (incident?.phase === 'dispatch') return time < 200 ? 'special-a' : 'special-b';
      return actor.zone === 'control' && time % 5100 < 3950 ? 'special-a' : 'idle';
    }
    case 'shadow': {
      if (actor.currentAction.startsWith('正在查看')) return 'inspect';
      if (actor.currentAction.startsWith('回報') && time < 2000) return 'report';
      return time < 1800 ? 'special-a' : 'idle';
    }
    case 'mage':
      if (actor.currentAction.startsWith('施法修復')) return time < 300 ? 'special-b' : 'repair';
      if (incident?.phase === 'planning' || actor.zone === 'strategy') return time % 3300 < 700 ? 'page-turn' : 'special-a';
      return 'idle';
    case 'kaiju':
      if (incident?.phase === 'impact') return 'special-a';
      return actor.currentAction.startsWith('撞壞了') && time < 1600 ? 'special-b' : 'idle';
    case 'lantern':
      if (actor.zone !== 'snacks') return 'idle';
      if (time < 1500) return 'sniff';
      if (time < 3500) return 'chew';
      return 'idle';
    case 'baby':
      if (actor.currentAction !== '撒嬌討陪玩') return 'idle';
      if (time < 550 || time > 2350) return 'special-a';
      return 'special-b';
    default:
      return 'idle';
  }
}

function companionFrame(role, age) {
  switch (role) {
    case 'bear': return age < 1400 ? 'special-b' : 'idle';
    case 'shadow': return age < 1700 ? 'special-a' : 'idle';
    case 'mage': return age < 2400 ? 'special-a' : 'idle';
    case 'lantern': return age < 1200 ? 'special-b' : 'idle';
    default: return 'idle';
  }
}

function drawActor(actor) {
  const [x, y] = actor.point;
  const el = actor.actorButton;
  el.style.left = x.toFixed(2) + '%';
  el.style.top = y.toFixed(2) + '%';
  el.style.zIndex = String(Math.round(y * 10));
  actor.speech.style.left = x.toFixed(2) + '%';
  actor.speech.style.top = Math.max(4, y - actor.size * 1.3).toFixed(2) + '%';
  el.dataset.walking = String(Boolean(actor.motion));
  el.dataset.locomotion = actor.motion ? movement[actor.key] : 'still';
  let frame, bounce = 0, tilt = 0;
  const stride = elapsedTime - (actor.motion?.started ?? actor.actionStarted);
  const working = actor.key === 'baby' && babyWork.phase !== 'closed';
  el.dataset.working = String(working);
  if (working) {
    const age = elapsedTime - babyWork.start;
    const duration = babyWork.phase === 'busy' ? 185 : 710;
    frame = babyWork.phase === 'result' ? 'work-wave' : Math.floor(age / duration) % 2 === 0 ? 'work-ready' : 'work-tap';
  } else if (actor.motion) {
    const rate = gait[actor.key];
    const move = actor.motion;
    const direction = travelDirection(move.segments[move.segmentIndex]);
    el.dataset.direction = direction;
    const secondPose = actor.key === 'lantern' ? stride % 1000 >= 700
      : movementPace(actor.key, stride) > 0 && Math.floor(stride / rate) % 2 === 1;
    frame = direction + (secondPose ? '-b' : '-a');
    const step = Math.sin(stride / rate * Math.PI / 2);
    if (actor.key === 'mage') {
      bounce = .64 + .08 * step;
    } else if (actor.key === 'kaiju') {
      const stamp = Math.max(0, step);
      bounce = .46 * stamp;
      tilt = 2.2 * step;
    } else if (actor.key === 'bear') {
      bounce = .20 * Math.abs(step);
    }
  } else {
    frame = stationaryFrame(actor, stride);
  }
  const segment = actor.motion?.segments[actor.motion.segmentIndex];
  const wardrobe = actor.key === 'bear' ? window.officeWardrobe?.sprite(frame, segment ? segment.to[0] - segment.from[0] : 1) : null;
  el.dataset.wardrobe = wardrobe?.style || '';
  const artSource = wardrobe?.src || imageSources.get(actor.key + ':' + frame).src;
  if (actor.art.getAttribute('src') !== artSource) actor.art.src = artSource;
  actor.lastFrame = frame;
  el.style.setProperty('--fit', String(wardrobe ? wardrobe.fit : fitOf(actor.key, frame)));
  el.style.setProperty('--drop', wardrobe ? (wardrobe.drop * 100).toFixed(2) + '%' : '0%');
  el.style.setProperty('--lift', 'calc(' + (-bounce).toFixed(2) + ' * var(--u, 1cqw))');
  el.style.setProperty('--tilt', tilt.toFixed(2) + 'deg');
  const isCasting = actor.key === 'mage' && (frame === 'special-b' || frame === 'repair');
  const isStomping = actor.key === 'kaiju' && frame === 'special-b' && stride < 470;
  el.dataset.effect = isCasting ? 'magic' : actor.key === 'mage' && actor.motion ? 'hover' : isStomping ? 'stomp' : '';
  actor.effect.style.setProperty('--effect-size', (0.9 + .22 * (elapsedTime % 620) / 620).toFixed(2));
  const bubble = actor.bubbleUntil > elapsedTime ? actor.bubble : '';
  if (actor.speech.textContent !== bubble) actor.speech.textContent = bubble;
}

function updatePause() {
  pauseButton.setAttribute('aria-pressed', String(paused));
  pauseText.textContent = paused ? '繼續動畫' : '暫停動畫';
  scene.dataset.paused = String(paused);
}

pauseButton.addEventListener('click', () => {
  paused = !paused;
  updatePause();
});
feedButton.addEventListener('click', () => {
  if (paused) {
    paused = false;
    updatePause();
  }
  startFeeding();
});
updatePause();
actors.forEach(drawActor);
drawProps();

function tick(now) {
  const delta = Math.min(45, now - (previousFrame ?? now));
  previousFrame = now;
  if (!paused) {
    elapsedTime += delta;
    updateIncident();
    for (const actor of actors) updatePosition(actor, delta);
    updateFeeding();
    drawProps();
    for (const actor of actors) drawActor(actor);
  }
  window.requestAnimationFrame(tick);
}
window.requestAnimationFrame(tick);
