# 把 poe2db 繁中站仍是英文的分類名稱、表頭、欄位標籤轉成中文
import re

WORDS = {
    'Kosis, The Revelation': '天譴啟示．科賽斯', 'Olroth, Origin of the Fall': '墮落起源．奧爾羅斯',
    'Xesht, We That Are One': '萬眾歸一．烈許', 'Zarokh, the Temporal': '時空之靈．澤洛克',
    'The King in the Mists': '迷霧之王', 'The Trialmaster': '試煉大師', 'Ytzara, Blood Oracle': '鮮血先知．伊查拉',
    'Large Abyssal Troves': '大型深淵寶庫', 'Unique item': '傳奇物品',
    'Skill Gems Gemcutting': '技能寶石切割', 'Spirit Gems Gemcutting': '精魂寶石切割',
    'Atlas passive skill': '輿圖天賦', 'Doodad Category': '藏身處裝飾', 'Text Audio': '台詞語音',
    'Map Device Recipes': '地圖裝置配方', 'Map Legends': '地圖圖例', 'EndGame Maps': '終局地圖',
    'Experience Levels': '經驗等級', 'Level Resist Penalty': '等級抗性懲罰', 'Kirac Levels': '基拉克等級',
    'Game Constants': '遊戲常數', 'Collected Points': '收集點數', 'Encounter Types': '遭遇類型',
    'Encounter Skill': '遭遇技能', 'Melee Skills': '近戰技能', 'Passive Overrides': '天賦覆寫',
    'Only Passives': '專屬天賦', 'Quest Choice Passive': '任務選擇天賦', 'Quest Rewards': '任務獎勵',
    'Quest Reward': '任務獎勵', 'Relic Inventory': '聖物欄', 'Rune Types': '符文類型', 'Trial Length': '試煉長度',
    'One Hand Axe': '單手斧', 'One Hand Mace': '單手錘', 'One Hand Sword': '單手劍',
    'Two Hand Axe': '雙手斧', 'Two Hand Mace': '雙手錘', 'Two Hand Sword': '雙手劍',
    'Support Gems': '輔助寶石', 'Character Default': '角色預設', 'Monster Default': '怪物預設',
    'Remnant Mod': '殘骸詞綴', 'Main Hand': '主手', 'Off Hand': '副手', 'Map Completed': '完成地圖數',
    'Map Level': '地圖等級', 'Level Min': '最低等級', 'Reroll Cost': '重骰費用', 'Resist Penalty': '抗性懲罰',
    'Stonefists Conversion': '磐石之拳轉換', 'Dropped by': '掉落', 'Atlas Cost': '輿圖花費',
    'Bastion Cost': '堡壘花費', 'Can Roll': '可出現', 'Pre/Suf': '前綴／後綴',
    'Character_class': '職業', 'Reforging_Bench': '重鑄台', 'HelpfulTips': '提示', 'Spirit_Gems': '精魂寶石',
    'Crest_Shields': '紋章盾', 'QuestRewards': '任務獎勵',
    'ContainsAbyss': '含深淵', 'ContainsBreach': '含裂痕', 'ContainsDelirium': '含譫妄',
    'ContainsExpedition': '含死境探險', 'ContainsRitual': '含祭祀', 'DistilledEmotion': '液態情感',
    'LineageSupports': '族裔輔助', 'SupportGem': '輔助寶石', 'TowerShield': '塔盾', 'CrestShield': '紋章盾',
    'TrapTool': '陷阱', 'GemTags': '寶石標籤', 'Abyssalify': '深淵化',
    'Abyss': '深淵', 'Affliction': '苦痛', 'Atlas': '輿圖', 'Attr': '屬性', 'Augment': '增幅', 'Bow': '弓',
    'Buckler': '輕盾', 'Targe': '圓盾', 'Buildings': '建築', 'Catalyst': '催化劑', 'Charm': '護符',
    'Classes': '職業', 'Claw': '爪', 'Commands': '指令', 'Creation': '創角', 'Crossbow': '十字弓',
    'Dagger': '匕首', 'Delirium': '譫妄', 'Desecrated': '褻瀆', 'Corrupt': '腐化', 'Druid': '德魯伊',
    'Duelist': '決鬥者', 'Essence': '精髓', 'Expedition': '死境探險', 'Flail': '鏈錘', 'Floors': '樓層',
    'Floor': '樓層', 'Focus': '法器', 'Forgemark': '熔爐標記', 'Gem': '寶石', 'Huntress': '女獵人',
    'Jewels': '珠寶', 'Jewel': '珠寶', 'Keystone': '關鍵天賦', 'Notable': '核心天賦', 'Liquid': '液態',
    'List': '清單', 'MTX': '外觀', 'Mercenary': '傭兵', 'Missionss': '任務', 'Monk': '僧侶', 'Mods': '詞綴',
    'Mod': '詞綴', 'Objectives': '目標', 'Omen': '預兆', 'Passives': '天賦', 'Passive': '天賦',
    'Pledges': '冥約', 'Quarterstaff': '細杖', 'Quest': '任務', 'Quiver': '箭袋', 'Ranger': '遊俠',
    'Recipe': '配方', 'Relics': '聖物', 'Relic': '聖物', 'Rewards': '獎勵', 'Rooms': '房間',
    'Sceptre': '權杖', 'Shadow': '暗影刺客', 'Sorceress': '女術者', 'Spear': '長矛', 'Splinter': '裂片',
    'Staff': '長杖', 'Strongbox': '保險箱', 'Subzone': '子區域', 'Summary': '總覽', 'Talisman': '魔符',
    'Tips': '提示', 'Trap': '陷阱', 'trap': '陷阱', 'Trinket': '飾品', 'Troops': '部隊', 'Troop': '部隊',
    'Uniques': '傳奇', 'Wager': '賭注', 'Wand': '法杖', 'Warrior': '戰士', 'Warstaff': '戰杖',
    'Waystone': '換界石', 'Witch': '女巫', 'lineage': '族裔', 'support': '輔助', 'Ref': '相關',
    'Characters': '角色', 'Code': '代碼', 'Desc': '說明', 'Description': '說明', 'Detail': '說明',
    'Domain': '範圍', 'English': '原指令', 'From': '原本', 'To': '改為', 'Generation': '類型',
    'IsShow': '顯示', 'Normal': '一般', 'Note': '備註', 'PosX': 'X 座標', 'PosY': 'Y 座標', 'Type': '類型',
    'Value': '數值', 'Weight': '權重', 'icons': '說明', 'name': '名稱', 'SubTree': '子樹', 'Faction': '陣營',
    'Tier': '階級', 'Cost': '花費', 'Genesis': '創世', 'Act': '章節', 'Supply': '補給', 'Power': '戰力',
    'Global': '全域', 'Gold': '金幣', 'Bastion': '堡壘',
}
_KEYS = sorted(WORDS, key=len, reverse=True)
_RE = re.compile(r'(?<![A-Za-z])(' + '|'.join(re.escape(k) for k in _KEYS) + r')(?![A-Za-z])')

def tidy(s):
    s = re.sub(r'\s+', ' ', s).strip()
    # 中文字之間不留空白
    return re.sub(r'(?<=[\u3000-\u9fff\uff00-\uffef])\s+(?=[\u3000-\u9fff\uff00-\uffef])', ' ', s)

def name(s):
    """分類名稱、表頭：整段翻譯"""
    if not s or not re.search(r'[A-Za-z]', s): return s
    s = _RE.sub(lambda m: WORDS[m.group(1)], s).replace('_', ' ')
    return tidy(_RE.sub(lambda m: WORDS[m.group(1)], s))

_LABEL = re.compile(r'(?<![A-Za-z])(' + '|'.join(re.escape(k) for k in _KEYS) + r')(\s*):')

def line(s):
    """物品說明：只翻「英文標籤:」與少數固定值"""
    if not s or not re.search(r'[A-Za-z]', s): return s
    s = _LABEL.sub(lambda m: WORDS[m.group(1)] + '：', s)
    s = re.sub(r'：\s+', '：', s)
    s = re.sub(r'[:：]\s*Global(?![A-Za-z])', '：全域', s)
    s = re.sub(r'(?<=\d) Gold(?![A-Za-z])', ' 金幣', s)
    s = re.sub(r'Has (\d+) (Augment|Jewel) Sockets? \(Hidden\)', lambda m: '擁有 ' + m.group(1) + ' 個' + ('增幅' if m.group(2) == 'Augment' else '珠寶') + '插槽（隱藏）', s)
    s = re.sub(r'\+(\d+) to Level of (.+?) Skills', lambda m: m.group(2).strip() + '技能等級 +' + m.group(1), s.replace('[Random Curse]', '隨機詛咒'))
    s = s.replace('MartialWeapon', '武器').replace('[Random Curse]', '隨機詛咒').replace('(Hidden)', '（隱藏）')
    s = re.sub(r'\b(Expedition|Breach|Ritual|Delirium|Abyss) Precursor Tablet\b', lambda m: _TAB[m.group(1)] + '先驅石板', s)
    return s

_TAB = {'Expedition': '死境探險', 'Breach': '裂痕', 'Ritual': '祭祀', 'Delirium': '譫妄', 'Abyss': '深淵'}

_CELL = {'Artifact': '文物', 'Any': '任意', 'Unarmed': '空手', 'Global': '全域', 'Normal': '一般', 'Yes': '是', 'No': '否', 'True': '是', 'False': '否'}

def cell(s):
    """表格儲存格：只換整格固定英文"""
    return _CELL.get(s, s)
