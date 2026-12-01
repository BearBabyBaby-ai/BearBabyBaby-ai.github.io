'use strict';

(() => {
  const root = 'https://raw.githubusercontent.com/BearBabyBaby-ai/bearbao/pet-assets/';
  const local = 'office/assets/outfit-';
  const clips = new Map();
  const taipei = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Taipei', year: 'numeric', month: 'numeric', day: 'numeric'
  });
  const chinese = new Intl.DateTimeFormat('en-u-ca-chinese', {
    timeZone: 'Asia/Taipei', month: 'numeric', day: 'numeric'
  });

  function outfitNow(date = new Date()) {
    const solar = taipei.formatToParts(date);
    const month = Number(solar.find(part => part.type === 'month').value);
    const day = Number(solar.find(part => part.type === 'day').value);
    if (month === 12 && (day === 24 || day === 25)) return 'christmas';
    const lunar = chinese.formatToParts(date);
    const lunarMonth = lunar.find(part => part.type === 'month').value;
    const lunarDay = Number(lunar.find(part => part.type === 'day').value);
    if (/^\d+$/.test(lunarMonth)) {
      if (Number(lunarMonth) === 1 && lunarDay >= 1 && lunarDay <= 5) return 'lunar_new_year';
      if (Number(lunarMonth) === 1 && lunarDay === 15) return 'lantern';
      if (Number(lunarMonth) === 5 && lunarDay === 5) return 'dragon_boat';
      if (Number(lunarMonth) === 8 && lunarDay === 15) return 'mid_autumn';
    }
    if (month >= 3 && month <= 5) return 'spring';
    if (month >= 6 && month <= 8) return 'summer';
    if (month >= 9 && month <= 11) return 'autumn';
    return 'winter';
  }

  let outfit = outfitNow();
  let manifest;
  let assets;

  function sourceFor(name) {
    const id = manifest?.outfits[outfit]?.variants[name];
    const path = assets?.get(id);
    if (!path) return;
    let image = clips.get(path);
    if (!image) {
      image = new Image();
      image.src = root + path;
      clips.set(path, image);
    }
    if (image.complete && image.naturalWidth) return image.src;
  }

  window.officeWardrobe = {
    sprite(frame) {
      let action;
      if (frame.startsWith('left-')) action = 'walk_left';
      else if (frame.startsWith('right-')) action = 'walk_right';
      else if (frame.startsWith('back-')) action = 'backstep';
      else if (frame.startsWith('front-')) return null;
      else if (frame === 'special-a') action = 'write_document';
      else if (frame === 'special-b') action = 'point_down';
      else action = 'idle_blink';
      const src = sourceFor(action);
      if (src) return {src, style:'animated'};
      if (frame.endsWith('-a') || frame.endsWith('-b')) {
        if (frame !== 'special-a' && frame !== 'special-b') return null;
      }
      return {src:local + outfit + '.webp', style:'still'};
    },
    outfitNow
  };

  fetch(root + 'manifest.json', {cache:'no-cache'})
    .then(response => response.ok ? response.json() : null)
    .then(json => {
      if (!json) return;
      manifest = json;
      assets = new Map(json.animations.map(record => [record.id, record.file]));
    }).catch(() => {});
  setInterval(() => { outfit = outfitNow(); }, 600000);
})();
