# POE2 查詢系統：抓 poe2db 繁中站資料、比對變動、輸出網頁讀取的資料檔
import json, os, re, sys, time, hashlib, datetime
import urllib.request
from bs4 import BeautifulSoup, NavigableString, Tag
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zh

# 解析方式改版時加 1：該次執行只更新資料、不記成資料變動
PARSER_VER = 24

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
BASE = 'https://poe2db.tw/tw/'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
TZ = datetime.timezone(datetime.timedelta(hours=8))
NOW = datetime.datetime.now(TZ)

def log(*a): print(*a, flush=True)

def fetch(slug, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(BASE + slug, headers={'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            log('  抓取失敗', slug, k + 1, e)
            time.sleep(4 * (k + 1))
    return None

def clean(s):
    s = s.replace('\xa0', ' ')
    s = re.sub(r'[ \t\r\f\v]+', ' ', s)
    s = re.sub(r'\s*\n\s*', '', s)
    return s.strip()

def node_text(n):
    if isinstance(n, NavigableString):
        return clean(str(n))
    for x in n.select('.secondary'):
        x.decompose()
    return clean(n.get_text(''))

def slug_of(href):
    if not href: return ''
    # 站上連結可能是完整網址或 /tw/xxx 相對路徑
    if re.match(r'https?://', href) and 'poe2db.tw' not in href: return ''
    m = re.search(r'(?:poe2db\.tw)?/tw/([^/?#"]+)', href) or re.match(r'^([A-Za-z0-9_%.,\'-]+)$', href)
    return m.group(1) if m else ''

def parse_card(d):
    it = {}
    img = d.select_one('.flex-shrink-0 img')
    if img and img.get('src'): it['i'] = img['src']
    g = d.select_one('.flex-grow-1')
    if not g: return None
    kids = [k for k in g.children if not (isinstance(k, NavigableString) and not k.strip())]
    if not kids: return None
    head = kids[0]
    un = head.select_one('.uniqueName') if isinstance(head, Tag) else None
    if un:
        it['n'] = clean(un.get_text(''))
        tl = head.select_one('.uniqueTypeLine')
        if tl: it['t'] = clean(tl.get_text(''))
    else:
        it['n'] = node_text(head) if isinstance(head, Tag) else clean(str(head))
    a = head.find('a') if isinstance(head, Tag) else None
    if a: it['u'] = slug_of(a.get('href'))
    lines, buf = [], []
    def flush():
        t = clean(''.join(buf))
        if t: lines.append(t)
        buf.clear()
    BLOCK = ('div', 'p', 'ul', 'li', 'table', 'br', 'hr')
    def walk(nodes):
        for k in nodes:
            if isinstance(k, Tag) and k.name in BLOCK:
                flush()
                if k.name in ('br', 'hr'): continue
                if k.find(BLOCK[:-2], recursive=False) or k.find(('br', 'hr')):
                    walk(k.children)
                    flush()
                else:
                    t = node_text(k)
                    if t: lines.append(t)
            elif isinstance(k, Tag) and k.find(('br', 'hr')):
                walk(k.children)
            else:
                buf.append(node_text(k) if isinstance(k, Tag) else str(k))
    walk(kids[1:])
    flush()
    lines = [p.strip() for x in lines for p in x.split('\\') if p.strip()]
    lines = [zh.line(x) for x in lines]
    if lines: it['l'] = lines
    return it if it.get('n') else None

def own_text(cell):
    # 儲存格自己的文字（站上 HTML 標籤沒關好時，不要把後面整列吃進來）
    parts = []
    for t in cell.find_all(string=True):
        p, skip = t.parent, False
        while p is not None and p is not cell:
            if p.name == 'table':  # 格子裡另一張表：照收
                skip = False; break
            if p.name in ('tr', 'td', 'th', 'thead', 'tbody', 'script', 'style'):
                skip = True
            p = p.parent
        if not skip: parts.append(str(t))
    return clean(' '.join(parts))

def parse_figs(figs):
    # 昇華試煉：一格是「基礎職業＋各昇華職業」，第一個是基礎職業
    out, base, bslug = [], '', ''
    for i, f in enumerate(figs):
        a = f.select_one('figcaption a') or f.select_one('a')
        img = f.select_one('img')
        n = clean(a.get_text('')) if a else clean(f.get_text(''))
        u = slug_of(a.get('href')) if a else ''
        if not n: continue
        if i == 0:
            base, bslug = n, u
            it = {'n': n, 'l': ['基礎職業'], 'b': u}
        else:
            it = {'n': n, 'l': ['昇華職業：' + base], 'b': bslug}
        if u: it['u'] = u
        if img and img.get('src'): it['i'] = img['src']
        out.append(it)
    return out

def asc_sections(asc, cls_slug, get=None):
    """從昇華試煉頁取出某基礎職業的昇華職業與各自的昇華天賦"""
    if not asc: return []
    names, items = [], []
    for s in asc['sections']:
        for it in s.get('items', []):
            if it.get('b') == cls_slug and it.get('l') and it['l'][0].startswith('昇華職業'):
                items.append(it); names.append(it['n'])
    if not items: return []
    out = [{'name': '昇華職業', 'items': items}]
    for n in names:
        ps = [it for s in asc['sections'] for it in s.get('items', []) if any(re.match(r'^昇華\s*[:：]\s*' + re.escape(n) + r'$', x) for x in it.get('l', []))]
        if not ps and get:
            # 昇華試煉頁沒有列出的昇華職業（例如深淵妖巫），改讀它自己的頁面
            it = next((x for x in items if x['n'] == n), None)
            pg = get(it['u']) if it and it.get('u') else None
            for sec in (pg or {}).get('sections', []):
                if '昇華試煉' in sec['name'] and sec.get('items'):
                    ps = sec['items']; break
        if ps: out.append({'name': n + ' 昇華天賦', 'items': ps})
    return out

def parse_table(tb):
    head, rows = [], []
    for tr in tb.find_all('tr'):
        if tr.find_parent('table') is not tb: continue
        cs = [c for c in tr.find_all(['td', 'th']) if c.find_parent('tr') is tr]
        if not cs: continue
        if not head and not rows and all(c.name == 'th' for c in cs):
            head = [zh.name(own_text(c)) for c in cs]
            continue
        if not any(c.name == 'td' for c in cs): continue
        cells = [zh.cell(own_text(c)) for c in cs]
        if any(cells) and cells != head: rows.append(cells)
    # 拿掉整欄都是空的欄位（例如只有圖示的欄）
    n = max([len(head)] + [len(r) for r in rows]) if rows else 0
    keep = [i for i in range(n) if any(i < len(r) and r[i] for r in rows)]
    if rows and len(keep) < n:
        head = [head[i] if i < len(head) else '' for i in keep] if head else head
        rows = [[r[i] if i < len(r) else '' for i in keep] for r in rows]
    return head, rows

def parse_mark(soup):
    mc = soup.select_one('#markContent')
    if not mc: return []
    out = []
    for el in mc.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'li', 'blockquote', 'table']):
        if el.find_parent('table'): continue
        if el.name == 'table':
            th = el.find('thead')
            if not th: continue
            head = [zh.cell(clean(c.get_text(' '))) for c in th.find_all(['th', 'td'])]
            rows = []
            for tr in (el.find('tbody') or el).find_all('tr'):
                if tr.find_parent('thead'): continue
                r = [zh.cell(zh.line(clean(c.get_text(' ')))) for c in tr.find_all(['td', 'th'])]
                if any(r): rows.append(r)
            cells = [c for r in rows for c in r if c]
            cjk = sum(1 for c in cells if re.search(r'[\u4e00-\u9fff]', c))
            if rows and cells and cjk * 2 >= len(cells): out.append({'k': 'table', 'h': head, 'r': rows})
            continue
        if el.name in ('h2', 'h3', 'h4', 'h5', 'h6') and not clean(el.get_text('')):
            if out and out[-1]['k'] != 'hr': out.append({'k': 'hr', 'x': ''})
            continue
        if el.name == 'li' and el.find('li'): continue
        if el.name == 'p' and (el.find_parent('li') or el.find_parent('blockquote')): continue
        t = clean(el.get_text(''))
        # 沒有中文的段落（站上未翻譯的英文說明）不收
        if not t or not re.search(r'[\u4e00-\u9fff]', t): continue
        k = el.name
        if k == 'li':
            par = el.find_parent(['ol', 'ul'])
            k = 'ol' if par is not None and par.name == 'ol' else 'li'
        elif k == 'blockquote':
            k = 'tip'
        elif k == 'h6':
            k = 'h5'
        out.append({'k': k, 'x': zh.line(t)})
    return out

DNT = re.compile(r'\[DNT')
CJK = re.compile(r'[\u4e00-\u9fff]')

ENG = re.compile(r'[A-Za-z]{4,}')
WRAP_END = re.compile(r'(?:[，、；於的在與及至為將對從以把被得其]|使你|讓你)$')
WRAP_START = re.compile(r'^[內的，、；]')

def join_wrapped(ls):
    """原站同一句被換行拆開的接回一行"""
    out = []
    for x in ls:
        if x in out and not x.startswith('•'): continue
        if out and not x.startswith('•') and (WRAP_END.search(out[-1]) or WRAP_START.match(x)):
            out[-1] = out[-1] + x
        else:
            out.append(x)
    return out

ENG3 = re.compile(r'[A-Za-z]{3,}')
STAT = re.compile(r'(?<![A-Za-z])[a-z][a-z0-9_]*(?:[ _]+[a-z0-9_+%\-]+|\s*[+%\-]+)*\s*\[[\d,.\-—\s]*\]')
MARKUP = re.compile(r'[a-z_]+:[^{}\s]*')
LINK = re.compile(r'\[[^\[\]|]*\|([^\[\]]*)\]')
LOWER = re.compile(r'(?<![A-Za-z])[a-z][a-z0-9_]{2,}(?![A-Za-z0-9_])')
CAP = re.compile(r'(?<![A-Za-z])[A-Z][A-Za-z\']{2,}(?![A-Za-z])')
ROMAN = re.compile(r'^[IVXLC]+$')
KEYS = {'Shift', 'Ctrl', 'Alt', 'Tab', 'Enter', 'Space', 'Esc', 'Home', 'Delete'}
ACT = re.compile(r'\bAct\s*(\d+)')
LEVEL = re.compile(r'\bLevel\s*(\d+)')
ILV = re.compile(r'iLv\s*(\d+)')
VOICE = re.compile(r'(?:^|\s+)(?:[A-Za-z][\w.]*\s+)+—\s+(?=\S+$)')
EN_ZH = {'Breach': '裂痕', 'Ritual': '祭祀', 'Trial of the Sekhemas': '絲克瑪試煉', 'Abyss': '深淵',
         'Delirium': '譫妄', 'Expedition': '死境探險', 'Strongbox': '保險箱', 'Tower': '高塔',
         'MapDevice': '地圖裝置', 'Atlas': '輿圖', 'Chest': '箱子', 'Jewel': '珠寶', 'Logbook': '日誌'}

SMALL = [(re.compile(r'\s+_\w*_?\s+[\d\-]+(?=\s+—)'), ''), (re.compile(r'\s+_\s*$'), ''),
         (re.compile(r'(?<![A-Za-z])x(\d+)'), r'×\1'), (re.compile(r'(\d+)x(?![A-Za-z])'), r'\1×'),
         (re.compile(r'(?<![A-Za-z])T(\d{1,2})(?!\d)'), r'\1 階'), (re.compile(r'\[X\]'), '[編號]'),
         (re.compile(r'\s+X\s*(?=[。，])'), ''), (re.compile(r'(?<![A-Za-z])ES\s*盾牌'), '能量護盾盾牌'),
         (re.compile(r'(?<![A-Za-z])HP(?![A-Za-z])'), '生命值'), (re.compile(r'(?<=[\u4e00-\u9fff\d%])\s+or\s+(?=[+\-\d\u4e00-\u9fff])'), ' 或 '),
         (re.compile(r'(?<![A-Za-z_])A(\d)(?![\d_])'), r'第 \1 章'), (re.compile(r'[（(]v\.?(\d[\d.]*)[）)]'), r'（\1 版）'), (re.compile(r'(?<![A-Za-z])x%'), '#%'), (re.compile(r'(?<=[\d\u4e00-\u9fff])\s+[a-z]{1,3}$'), ''), (re.compile(r'能力 A'), '能力甲'), (re.compile(r'能力 B'), '能力乙'), (re.compile(r'[:：]\s*[a-z]{1,3}(?:\s+[a-z]{1,3})*$'), '\x00')]

def small_fix(x):
    """短英文殘留：數量 x5→×5、地圖階級 T16→16 階、語音代碼、[X] 參數、縮寫換中文；落單括號拿掉"""
    if not isinstance(x, str) or not CJK.search(x): return x
    if re.search(r'[A-Za-z_]', x):
        for p, r in SMALL: x = p.sub(r, x)
    if '[' in x or ']' in x:
        x = re.sub(r'\[\s*\|', '', x)
        if x.count('[') != x.count(']'): x = x.replace('[', '').replace(']', '')
        x = x.replace('。.', '。')
    return '' if '\x00' in x else x

def zh_text(x):
    """原站夾雜的英文：能對應中文的換成中文，內部代碼拿掉；整段都是英文代碼時回傳空字串"""
    x = small_fix(x)
    if isinstance(x, str) and ('{' in x or '}' in x):
        x = MARKUP.sub(' ', x).replace('{', '').replace('}', '')
        x = re.sub(r'[ \t]{2,}', ' ', x).strip()
    if not isinstance(x, str) or not ENG3.search(x): return small_fix(x)
    t = ACT.sub(lambda m: '第 %s 章' % m.group(1), x)
    t = LEVEL.sub(lambda m: '等級 %s' % m.group(1), t)
    t = ILV.sub(lambda m: '物品等級 %s' % m.group(1), t)
    t = re.sub(r'^Completed:\s*', '完成：', t)
    if t.strip() in EN_ZH: return EN_ZH[t.strip()]
    if not CJK.search(t): return t if not ENG3.search(t) else ''
    t = LINK.sub(lambda m: m.group(1), t)
    t = VOICE.sub(' — ', t)
    t = STAT.sub(' ', t)
    t = MARKUP.sub(' ', t)
    t = t.replace('{', ' ').replace('}', ' ')
    t = LOWER.sub(' ', t)
    t = CAP.sub(lambda m: m.group(0) if m.group(0) in KEYS or ROMAN.match(m.group(0)) else EN_ZH.get(m.group(0), ' '), t)
    t = re.sub(r'\s*,\s*(?:,\s*)+', ', ', t)
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r'(^[\s,，]+|[\s,，]+$)', '', t)
    t = re.sub(r'[（(]\s*/?\s*[）)]', '', t)
    t = re.sub(r'(?<![\w/])/\s+(?=\S)', '', t)
    t = re.sub(r'\s*\d+x$', '', t).strip()
    t = small_fix(t)
    if re.match(r'^—\s*\S+$', t): return ''
    return t

TERMS = [(re.compile(r'(?<![A-Za-z])NPCs?(?![A-Za-z])'), '人物'), (re.compile(r'(?<![A-Za-z])(?:BOSS|Boss|boss)(?![A-Za-z])'), '頭目'),
         (re.compile(r'(?<![A-Za-z])(?:BUFF|buff)(?![A-Za-z])'), '增益'), (re.compile(r'(?<![A-Za-z])AoE(?![A-Za-z])'), '範圍'),
         (re.compile(r'(?<![A-Za-z])PlayStation(?: ?[45])?(?![A-Za-z])'), 'PS 主機'), (re.compile(r'(?<![A-Za-z])Xbox(?: Series X\|S| Series)?(?![A-Za-z])'), '微軟主機'),
         (re.compile(r'(?<![A-Za-z])macOS(?![A-Za-z])'), '蘋果電腦'), (re.compile(r'(?<![A-Za-z])Steam(?![A-Za-z])'), '蒸汽平台'),
         (re.compile(r'(?<![A-Za-z])PackCheck(?![A-Za-z])'), '檔案檢查工具'), (re.compile(r'(?<![A-Za-z])JSON(?![A-Za-z])'), '資料'),
         (re.compile(r'(?<![A-Za-z])Windows(?![A-Za-z])'), '視窗系統'),
         (re.compile(r'(?<![A-Za-z])Difficulty\s*(\d+\+?)'), r'難度 \1')]
URL = re.compile(r'(?:更多資訊請見[:：]\s*)?https?://\S+')
PAREN = re.compile(r'\s*[（(]([^（）()]*)[）)]')

def mark_text(x):
    """說明文字裡的英文：常用遊戲用語換中文、網址與括號英文原名拿掉"""
    x = small_fix(x)
    if not ENG3.search(x) and 'http' not in x and '{' not in x: return x
    if '{' in x or '}' in x:
        x = re.sub(r'[ \t]{2,}', ' ', MARKUP.sub(' ', x).replace('{', '').replace('}', '')).strip()
    t = URL.sub('', x)
    for p, r in TERMS: t = p.sub(r, t)
    t = re.sub(r'[ ]?(人物|頭目|增益|範圍)[ ]?(?=[^\s:：;,])', r'\1', t)
    t = PAREN.sub(lambda m: '' if not CJK.search(re.sub(r'[與和及、]', '', m.group(1))) else m.group(0), t)
    t = re.sub(r'(?<=[\u4e00-\u9fff])\s+Veronica(?![A-Za-z])', '', t)
    t = re.sub(r'\s+[a-z]+\s*$', '', t)
    rest = [w for w in re.findall(r'[A-Za-z]{3,}', t) if w not in KEYS and not ROMAN.match(w)]
    # 句子裡還有沒翻譯的英文名稱時整行不顯示，避免拿掉後句子不通
    if rest: return ''
    t = small_fix(t.strip())
    if re.search(r'影片$|請前往$', t): return ''
    return t

NAME_COLS = {'名稱', '寶石', '任務', '獎勵', '說明', '詞綴', ''}
DROP_COLS = {'代碼', '原指令', '權重'}

def scrub_rows(sec):
    head = sec.get('head') or []
    rows, had_eng = [], False
    src = sec['rows']
    drop = [ci for ci, h in enumerate(head) if h in DROP_COLS]
    if drop:
        head = [h for ci, h in enumerate(head) if ci not in drop]
        src = [[c for ci, c in enumerate(r) if ci not in drop] for r in src]
        had_eng = True
    for r in src:
        if any(DNT.search(str(c)) for c in r): continue
        nr, lost = [], False
        for ci, c in enumerate(r):
            v = zh_text(c)
            if isinstance(c, str) and c and v != c: had_eng = True
            if isinstance(c, str) and c and v == '' and (ci == 0 or (head[ci] if ci < len(head) else '') in NAME_COLS):
                lost = True
            nr.append(v)
        rows.append((nr, lost))
    ncol = max([len(r) for r, _ in rows] + [len(head)]) if rows else 0
    keep = [ci for ci in range(ncol) if any(ci < len(r) and str(r[ci]).strip() for r, _ in rows)]
    sec['rows'] = [[r[ci] if ci < len(r) else '' for ci in keep] for r, lost in rows if not lost]
    if head: sec['head'] = [head[ci] if ci < len(head) else '' for ci in keep]
    # 只剩數字、沒有任何中文的表格（內部常數）不顯示
    if had_eng and not any(CJK.search(str(c)) for r in sec['rows'] for c in r): sec['rows'] = []

def scrub(page):
    """移除原站未上線的佔位資料（[DNT]）與未翻譯的英文"""
    if re.search(r'[A-Za-z]{3,}', page.get('title', '')) and not re.match(r'^[\d.]+[a-z]?\s', page.get('title', '')):
        page['title'] = zh_text(page['title'])
    page['mark'] = [m for m in page['mark'] if not DNT.search(m.get('x', ''))]
    for m in page['mark']:
        if m.get('x'): m['x'] = mark_text(m['x'])
    page['mark'] = [m for m in page['mark'] if m.get('x') or not 'x' in m]
    for sec in page['sections']:
        if 'items' in sec:
            keep = []
            for it in sec['items']:
                if DNT.search(it.get('n', '')): continue
                ls = it.get('l', [])
                nl = [zh_text(x) for x in ls if not DNT.search(x)]
                nl = join_wrapped([x for x in nl if x])
                n = zh_text(it.get('n', ''))
                if not n:
                    # 名稱是英文代碼：有圖示且第一行是中文就拿來當名稱，否則不顯示
                    if it.get('i') and nl and CJK.search(nl[0]):
                        n = nl.pop(0)
                    else:
                        continue
                it['n'] = n
                if it.get('t'): it['t'] = zh_text(it['t'])
                if ls and not nl and (not it.get('i') or not CJK.search(n)): continue
                if nl != ls:
                    if nl: it['l'] = nl
                    else: it.pop('l', None)
                keep.append(it)
            sec['items'] = keep
        if 'rows' in sec:
            scrub_rows(sec)
    page['sections'] = [s for s in page['sections'] if s.get('items') or s.get('rows')]
    return page

def parse_page(html):
    soup = BeautifulSoup(html, 'html.parser')
    title = clean(soup.title.get_text('')) if soup.title else ''
    title = zh.name(re.sub(r'\s*-\s*流亡2編年史.*$', '', title))
    page = {'title': title, 'mark': parse_mark(soup), 'sections': []}
    main = soup.select_one('div.page-content') or soup
    for card in main.select('div.card'):
        h = card.find('h5', class_='card-header', recursive=False)
        if not h: continue
        name = clean(h.get_text(' '))
        name = zh.name(re.sub(r'\s*/\s*\d+\s*$', '', name).strip())
        body = card.find('div', class_='card-body', recursive=False) or card
        cards = body.select('div.d-flex.border-top')
        sec = {'name': name}
        if cards:
            items = []
            for c in cards:
                figs = c.select('figure')
                if len(figs) > 1:
                    items += parse_figs(figs)
                else:
                    x = parse_card(c)
                    if x: items.append(x)
            if items: sec['items'] = items
        else:
            tables = body.find_all('table')
            if tables:
                head, rows = parse_table(tables[0])
                if rows:
                    sec['head'] = head
                    sec['rows'] = rows
        if 'items' not in sec and 'rows' not in sec:
            # 沒有物品卡、也沒有表格的區塊（例如城堡統計）：逐行收中文內容
            lines = [clean(d.get_text(' ')) for d in body.find_all('div', recursive=False)]
            lines = [t for t in lines if t and re.search(r'[\u4e00-\u9fff]', t)]
            m = [re.match(r'^(.+?)[:：]\s*([\d,]+) Castles, ([\d,]+) Power, ([\d,]+) Commanders', t) for t in lines]
            if lines and all(m):
                sec['head'] = ['陣營', '城堡', '戰力', '指揮官']
                sec['rows'] = [list(x.groups()) for x in m]
            else:
                # 分類說明文字併到頁面說明；連結清單（沒有句子的）不收
                have = {m.get('x') for m in page['mark']}
                for t in lines:
                    t = zh.line(t)
                    if len(t) >= 20 and re.search(r'[。，]', t) and t not in have:
                        page['mark'].insert(1 if page['mark'] and page['mark'][0]['k'] == 'h1' else 0, {'k': 'p', 'x': t})
                        have.add(t)
        if 'items' in sec or 'rows' in sec:
            if sec['name'] == 'Castles': sec['name'] = '城堡'
            page['sections'].append(sec)
    return page

def item_key(sec, it): return sec + '|' + it.get('n', '') + '|' + it.get('t', '')
def item_sig(it): return hashlib.md5(json.dumps([it.get('l', []), it.get('t', '')], ensure_ascii=False).encode()).hexdigest()

def load(path, default):
    try:
        with open(path, encoding='utf-8') as f: return json.load(f)
    except Exception: return default

def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))

def diff_page(old, new, label):
    ch = []
    if not old: return ch
    def idx(p):
        m = {}
        for s in p.get('sections', []):
            for it in s.get('items', []): m[item_key(s['name'], it)] = (s['name'], it)
        return m
    a, b = idx(old), idx(new)
    for k, (s, it) in b.items():
        if k not in a: ch.append({'k': '新增', 'p': label, 's': s, 'n': it['n']})
        elif item_sig(a[k][1]) != item_sig(it): ch.append({'k': '修改', 'p': label, 's': s, 'n': it['n']})
    for k, (s, it) in a.items():
        if k not in b: ch.append({'k': '移除', 'p': label, 's': s, 'n': it['n']})
    return ch

def main():
    cfg = load(os.path.join(ROOT, 'crawler', 'pages.json'), {})
    changes = load(os.path.join(DATA, 'changes.json'), [])
    today = NOW.strftime('%Y/%m/%d')
    new_changes = []
    same_parser = load(os.path.join(DATA, 'site.json'), {}).get('pv') == PARSER_VER
    if not same_parser: log('解析方式改版，本次不記資料變動')
    cache = {}
    def get(slug):
        if slug not in cache:
            time.sleep(1.2)
            log('抓取', slug)
            html = fetch(slug)
            cache[slug] = scrub(parse_page(html)) if html else None
        return cache[slug]

    # 版本公告
    home = fetch('')
    if home is None: log('首頁抓取失敗')
    versions = load(os.path.join(DATA, 'versions.json'), [])
    vnames = [v['v'] for v in versions]
    had_versions = bool(vnames)
    if home:
        found = []
        for m in re.finditer(r'href=["\'](?:https?://poe2db\.tw)?/?(?:tw/)?(Version_[0-9A-Za-z.]+)["\'#?]', home):
            if m.group(1) not in found: found.append(m.group(1))
        log('版本公告', found)
        if not found: log('首頁內容片段', home.count('Version'), home[:300].replace('\n', ' '))
        for slug in found:
            v = slug.replace('Version_', '')
            p = get(slug)
            if not p or not p['mark']:
                continue
            old = load(os.path.join(DATA, 'v', v + '.json'), None)
            save(os.path.join(DATA, 'v', v + '.json'), {'v': v, 'title': p['title'], 'mark': p['mark']})
            if v not in vnames:
                versions.append({'v': v, 'title': p['title'], 'seen': today})
                vnames.append(v)
                if had_versions:
                    new_changes.append({'k': '新版本', 'p': '版本更新', 's': '', 'n': p['title']})
            elif old and old.get('mark') != p['mark'] and same_parser:
                new_changes.append({'k': '修改', 'p': '版本更新', 's': '', 'n': p['title']})
    def vkey(v):
        m = re.match(r'(\d+)\.(\d+)\.(\d+)([A-Za-z]*)', v['v'])
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)) if m else (0, 0, 0, v['v'])
    versions.sort(key=vkey, reverse=True)
    save(os.path.join(DATA, 'versions.json'), versions)

    # 各分類
    search = []
    counts = {}
    secs = {}
    for v in versions:
        vp = load(os.path.join(DATA, 'v', v['v'] + '.json'), None)
        if not vp: continue
        sec = ''
        for m in vp.get('mark', []):
            if m['k'] == 'h1': continue
            if m['k'] in ('h2', 'h3'): sec = m['x']; continue
            search.append(['v:' + v['v'], 0, sec, v['v'], m['x'], 0])
    for g in cfg['groups']:
        for item in g['items']:
            if item.get('static'): continue
            pid = item['id']
            path = os.path.join(DATA, 'p', pid + '.json')
            old = load(path, None)
            parts, ok = [], True
            for slug in item['slugs']:
                p = get(slug)
                if p is None:
                    ok = False
                    continue
                parts.append({'slug': slug, 'title': p['title'], 'mark': p['mark'], 'sections': p['sections']})
            if not ok and (old or not parts):
                log('  保留舊資料', pid)
                newp = old
            else:
                flat = {'sections': [dict(s, name=(pt['title'] + '｜' + s['name']) if len(parts) > 1 and not s['name'].startswith(pt['title']) else s['name']) for pt in parts for s in pt['sections']]}
                if pid.startswith('cls-'):
                    flat['sections'] = asc_sections(get('Ascendancy_class'), item['slugs'][0], get) + flat['sections']
                n_new = sum(len(s.get('items', [])) + len(s.get('rows', [])) for s in flat['sections'])
                n_old = sum(len(s.get('items', [])) + len(s.get('rows', [])) for s in (old or {}).get('sections', []))
                if old and same_parser and n_new < n_old * 0.5:
                    log('  資料量異常，保留舊資料', pid, n_new, n_old)
                    newp = old
                else:
                    newp = {'id': pid, 'name': item['name'], 'group': g['name'], 'parts': [{'slug': pt['slug'], 'title': pt['title'], 'mark': pt['mark']} for pt in parts], 'sections': flat['sections']}
                    if same_parser: new_changes += diff_page(old, newp, item['name'])
                    save(path, newp)
            if not newp: continue
            secs[pid] = [s['name'] for s in newp['sections']]
            c = 0
            for si, s in enumerate(newp['sections']):
                for ii, it in enumerate(s.get('items', [])):
                    c += 1
                    search.append([pid, si, it.get('n', ''), it.get('t', ''), '｜'.join(it.get('l', [])), ii])
                for ri, r in enumerate(s.get('rows', [])):
                    c += 1
                    nz = [x for x in r if x]
                    search.append([pid, si, nz[0] if nz else '', '', '｜'.join(nz[1:]), ri])
            for pi, pt in enumerate(newp.get('parts', [])):
                hd = pt.get('title', '') or newp.get('name', '')
                for mi, m in enumerate(pt.get('mark', [])):
                    k = m.get('k')
                    if k == 'h1': continue
                    if k in ('h2', 'h3'): hd = m['x']; continue
                    if k in ('h4', 'h5', 'hr', 'table') or not m.get('x'): continue
                    if re.match(r'^[^：:，。]{1,12}[:：]$', m['x']): hd = m['x'].rstrip(':：'); continue
                    search.append([pid, -1, hd, '', m['x'], pi * 1000 + mi])
            counts[pid] = c

    if new_changes:
        for c in new_changes: c['d'] = today
        changes = new_changes + changes
    save(os.path.join(DATA, 'changes.json'), changes)
    save(os.path.join(DATA, 'search.json'), search)
    site = {'groups': cfg['groups'], 'nav': cfg['nav'], 'counts': counts, 'secs': secs, 'versions': [v['v'] for v in versions],
            'checked': NOW.strftime('%Y/%m/%d %H:%M'), 'items': len(search), 'pv': PARSER_VER}
    save(os.path.join(DATA, 'site.json'), site)
    log('完成：', len(search), '筆，變動', len(new_changes), '筆')

if __name__ == '__main__':
    main()
