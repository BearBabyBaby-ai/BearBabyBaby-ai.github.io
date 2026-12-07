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

  /* 熊寶一律用熊寶桌寵的樣子：每個動作依頭部大小換算縮放、腳底對齊地面，不浮空、不忽大忽小 */
  const fitTable = {"spring": {"idle_blink": [1.251, 0.0688], "walk_left": [1.33, 0.072], "walk_right": [1.307, 0.0745], "backstep": [1.227, 0.0615], "write_document": [1.214, 0.0642], "point_down": [1.205, 0.067], "still": [0.96, 0.0041]}, "summer": {"idle_blink": [1.308, 0.0711], "walk_left": [1.373, 0.0774], "walk_right": [1.351, 0.0764], "backstep": [1.287, 0.0703], "write_document": [1.24, 0.0716], "point_down": [1.242, 0.0846], "still": [0.992, 0.0036]}, "autumn": {"idle_blink": [1.284, 0.0702], "walk_left": [1.337, 0.0758], "walk_right": [1.335, 0.0722], "backstep": [1.261, 0.0659], "write_document": [1.225, 0.0678], "point_down": [1.198, 0.0698], "still": [0.987, 0.0037]}, "winter": {"idle_blink": [1.321, 0.0717], "walk_left": [1.392, 0.0782], "walk_right": [1.365, 0.077], "backstep": [1.243, 0.0653], "write_document": [1.194, 0.0665], "point_down": [1.118, 0.0605], "still": [1.008, 0.0034]}, "lunar_new_year": {"idle_blink": [1.367, 0.0735], "walk_left": [1.418, 0.0793], "walk_right": [1.424, 0.0796], "backstep": [1.284, 0.0702], "write_document": [1.248, 0.0687], "point_down": [1.205, 0.0607], "still": [1.035, 0.003]}, "lantern": {"idle_blink": [1.352, 0.0729], "walk_left": [1.407, 0.0752], "walk_right": [1.431, 0.0799], "backstep": [1.271, 0.0696], "write_document": [1.252, 0.0689], "point_down": [1.174, 0.0688], "still": [1.035, 0.003]}, "dragon_boat": {"idle_blink": [1.386, 0.0743], "walk_left": [1.48, 0.082], "walk_right": [1.447, 0.0768], "backstep": [1.279, 0.07], "write_document": [1.267, 0.0695], "point_down": [1.212, 0.0609], "still": [1.048, 0.0028]}, "mid_autumn": {"idle_blink": [1.308, 0.0677], "walk_left": [1.398, 0.0748], "walk_right": [1.366, 0.0735], "backstep": [1.259, 0.0659], "write_document": [1.24, 0.0684], "point_down": [1.208, 0.0702], "still": [1.013, 0.0033]}, "christmas": {"idle_blink": [1.307, 0.0711], "walk_left": [1.347, 0.0727], "walk_right": [1.333, 0.0756], "backstep": [1.344, 0.0761], "write_document": [1.353, 0.073], "point_down": [1.33, 0.072], "still": [1.004, 0.0035]}};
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
    sprite(frame, horizontal) {
      let action;
      if (frame.startsWith('left-')) action = 'walk_left';
      else if (frame.startsWith('right-')) action = 'walk_right';
      else if (frame.startsWith('back-')) action = 'backstep';
      else if (frame.startsWith('front-')) action = horizontal < 0 ? 'walk_left' : 'walk_right';
      else if (frame === 'special-a') action = 'write_document';
      else if (frame === 'special-b') action = 'point_down';
      else action = 'idle_blink';
      const src = sourceFor(action);
      const [fit, drop] = src ? (fitTable[outfit]?.[action] || [1, 0]) : (fitTable[outfit]?.still || [1, 0]);
      return {src: src || local + outfit + '.webp', style: src ? 'animated' : 'still', fit, drop};
    },
    feedingSrc() { return local.replace('outfit-', 'feed-bear-') + outfit + '.webp'; },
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
