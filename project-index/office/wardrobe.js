'use strict';

(() => {
  const root = 'https://raw.githubusercontent.com/BearBabyBaby-ai/bearbao/pet-assets/';
  const local = 'office/assets/';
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

  // Scales align each desktop motion and table pose to the standing head size.
  const actions = ['idle_blink', 'walk_left', 'walk_right', 'backstep', 'write_document', 'point_down'];
  const placements = {
    spring: { clips: [1.251, 1.33, 1.307, 1.227, 1.214, 1.205], still: [0.96, 91.78], feeding: [1.304, 86.2] },
    summer: { clips: [1.308, 1.373, 1.351, 1.287, 1.24, 1.242], still: [0.992, 91.78], feeding: [1.358, 85.42] },
    autumn: { clips: [1.284, 1.337, 1.335, 1.261, 1.225, 1.198], still: [0.987, 91.78], feeding: [1.27, 86.2] },
    winter: { clips: [1.321, 1.392, 1.365, 1.243, 1.194, 1.118], still: [1.008, 91.78], feeding: [1.217, 86.46] },
    lunar_new_year: { clips: [1.367, 1.418, 1.424, 1.284, 1.248, 1.205], still: [1.035, 91.78], feeding: [1.315, 86.46] },
    lantern: { clips: [1.352, 1.407, 1.431, 1.271, 1.252, 1.174], still: [1.035, 91.78], feeding: [1.414, 86.2] },
    dragon_boat: { clips: [1.386, 1.48, 1.447, 1.279, 1.267, 1.212], still: [1.048, 91.78], feeding: [1.381, 86.72] },
    mid_autumn: { clips: [1.308, 1.398, 1.366, 1.259, 1.24, 1.208], still: [1.013, 91.78], feeding: [1.366, 86.46] },
    christmas: { clips: [1.307, 1.347, 1.333, 1.344, 1.353, 1.33], still: [1.004, 91.78], feeding: [1.336, 86.46] },
  };

  let outfit = outfitNow();
  let outfits;
  let desktopGround = 100 * 333 / 384;
  let assets = new Map();

  function preload(action) {
    const asset = assets.get(outfits?.[outfit]?.variants?.[action]);
    if (!asset) return;
    let image = clips.get(asset.file);
    if (!image) {
      image = new Image();
      image.src = root + asset.file;
      clips.set(asset.file, image);
    }
    return { image, asset };
  }

  function refreshOutfit() {
    outfit = outfitNow();
    actions.forEach(preload);
  }

  window.officeWardrobe = {
    sprite(frame, facing) {
      let action;
      if (frame.startsWith('left-')) action = 'walk_left';
      else if (frame.startsWith('right-')) action = 'walk_right';
      else if (frame.startsWith('back-')) action = 'backstep';
      else if (frame.startsWith('front-')) action = facing < 0 ? 'walk_left' : 'walk_right';
      else if (frame === 'special-a') action = 'write_document';
      else if (frame === 'special-b') action = 'point_down';
      else action = 'idle_blink';

      const placement = placements[outfit];
      const clip = preload(action);
      if (clip?.image.complete && clip.image.naturalWidth) {
        const angle = ((clip.asset.nominal_facing_deg ?? 0) % 360 + 360) % 360;
        const nativeFacing = angle === 0 || angle === 180 ? 0 : angle < 180 ? 1 : -1;
        const flip = !action.startsWith('walk_') && nativeFacing && nativeFacing !== facing;
        return {
          src: clip.image.src,
          fit: placement.clips[actions.indexOf(action)],
          ground: desktopGround,
          facing: flip ? -1 : 1,
        };
      }
      const [fit, ground] = placement.still;
      return { src: local + 'outfit-' + outfit + '.webp', fit, ground, facing: 1 };
    },
    feedingSprite() {
      const [fit, ground] = placements[outfit].feeding;
      return { src: local + 'feed-bear-' + outfit + '.webp?v=3', fit, ground };
    },
  };

  fetch(root + 'manifest.json', {cache:'no-cache'})
    .then(response => response.ok ? response.json() : null)
    .then(json => {
      if (!json?.outfits || !Array.isArray(json.animations)) return;
      outfits = json.outfits;
      assets = new Map(json.animations.map(record => [record.id, record]));
      if (json.anchor_px?.y > 0 && json.height_px >= json.anchor_px.y) {
        desktopGround = 100 * json.anchor_px.y / json.height_px;
      }
      refreshOutfit();
    }).catch(() => {});
  setInterval(refreshOutfit, 600000);
})();
