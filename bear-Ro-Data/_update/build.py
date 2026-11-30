import json,re,collections
import sys,os
W=sys.argv[1].rstrip('/')+'/'
OUT=sys.argv[2]
HERE=os.path.dirname(os.path.abspath(__file__))
c=json.load(open(W+'public/data/catalog.json'))
skj=json.load(open(W+'public/data/skills.json'))
tal=json.load(open(W+'public/data/talents.json'))
rules=json.load(open(W+'src/data/hans-equipment-rules.json'))
labels=json.load(open(W+'src/data/hans-stat-labels.json'))
mvpd=json.load(open(W+'src/data/hans-mvp-descriptions.json'))['descriptions']
raids=json.load(open(W+'src/data/hans-raids.json'))
pets=json.load(open(W+'src/data/hans-pets.json'))
pp=os.path.join(sys.argv[3] if len(sys.argv)>3 else HERE,'pos.json')
pos=json.load(open(pp)) if os.path.exists(pp) else {}
ids=json.load(open(os.path.join(HERE,'maps.json')))
SLOTS={'weapon':'武器','head_top':'頭飾（上）','head_mid':'頭飾（中）','head_low':'頭飾（下）','armor':'衣服','shield':'盾牌','garment':'披肩','shoes':'鞋子','acc':'飾品'}
CSLOTS={'weapon':'武器','armor':'盔甲','shield':'盾牌','garment':'披肩','shoes':'鞋子','accessory':'飾品','headgear':'頭飾'}
WT={'검':'單手劍','양손검':'雙手劍','단검':'短劍','창':'單手槍','양손창':'雙手槍','도끼':'單手斧','양손도끼':'雙手斧','클럽':'鈍器','너클':'拳套','카타르':'拳刃','롯드':'法杖','책':'書本','활':'弓','악기':'樂器','채찍':'鞭子','권총':'手槍','라이플':'步槍','샷건':'霰彈槍','수리검':'手裏劍'}
STATID={'crit':'critChance','flee':'flee','cd':'haste','spd':'speedMult','area':'areaMult','cast':'castHaste','hp':'maxHp','armor':'armor','dr':'damageReduction','regen':'regen','critDmg':'critMult','stun':'stunChance','boss':'bossUndeadMult','dot':'dotDmg','reach':'reachMult','proj':'projSpeedMult','zeny':'zenyMult','pickup':'pickupRadius','potion':'potionMult','lowHp':'lowHpDamage','pierce':'pierceChance'}
def lab(k):
    k2=STATID.get(k,k); return labels.get(k2,{}).get('label',k.upper())
JOB={j['id']:j['name'] for j in skj['jobs']}
# ---------- 三轉天賦中文化（依粉絲維基 src/talent-zh.ts 的規則與路線譯名）
def _zh_talents():
    import re as _re
    ts=open(W+'src/talent-zh.ts',encoding='utf-8').read()
    body=ts[ts.index('PATH_NAMES'):ts.index('};',ts.index('PATH_NAMES'))]
    PN={}
    for m in _re.finditer(r'(\w+):\[\s*((?:\[[^\]]*\],?\s*)+)\]',body):
        PN[m.group(1)]=[_re.findall(r"'([^']*)'",g) for g in _re.findall(r'\[([^\]]*)\]',m.group(2))]
    def ac(x):
        x=x or ''
        x=x.replace('Flee（迴避）','迴避率');x=_re.sub(r'\bFlee\b','迴避率',x);x=_re.sub(r'\bEXP\b','經驗值',x);return _re.sub(r'\bINT\b','智力',x)
    def eff(n):
        src=(n.get('summary') or '').replace('（終極天賦）','').strip()
        if n.get('ultimate'): return '終極・'+(src or '天賦強化')
        m=_re.match(r'^(.+?)每級\s*\+',src)
        if m: return m.group(1).strip().replace('Flee（迴避）','迴避')+'提升'
        return src if src and not _re.search(r'[A-Za-z]{3}',src) else '天賦效果強化'
    SO={k['originalName']:k for k in skj['skills'] if k.get('originalName')}
    PIDS=['s1a','s1b','s2a','s2b']
    for j in tal['jobs']:
        rank=j.get('rank') or 1
        if rank!=3:
            for b in j['branches']:
                b['desc']=ac(b.get('desc'))
                for n in b['talents']:
                    n['name']=ac(n['name']);n['summary']=ac(n.get('summary'));n['maxEffect']=ac(n.get('maxEffect'));n['notes']=[ac(x) for x in n.get('notes') or []]
            j['description']=ac(j.get('description'))
            continue
        paths=PN[j['job']]
        for bi,b in enumerate(j['branches']):
            names=paths[bi]
            for n in b['talents']:
                if n.get('learn'):
                    k=SO[n.get('originalName','')]
                    n['name']=k['name'];n['summary']='學會技能：'+k['name']+('。'+k['description'] if k.get('description') else '')
                else:
                    pi=PIDS.index(n['path']) if n.get('path') in PIDS else -1
                    pn=names[pi] if pi>=0 else None
                    n['name']=(pn+'・' if pn else '')+eff(n)
                    n['summary']=n.get('officialDesc') or n.get('summary')
                    n['notes']=['路線：'+pn] if pn else []
            cnt={}
            for n in b['talents']: cnt[n['name']]=cnt.get(n['name'],0)+1
            used={}
            for n in b['talents']:
                if cnt[n['name']]>1:
                    used[n['name']]=used.get(n['name'],0)+1; n['name']=n['name']+'（'+str(used[n['name']])+'）'
            b['desc']='核心技能：'+'、'.join(n['name'] for n in b['talents'] if n.get('learn'))+'。依下方路線選擇強化方向。'
        j['description']='三轉天賦專精：'+'、'.join(b['name'] for b in j['branches'])+'。'
_zh_talents()
JOB.update({'kagerou':'影狼／朧','rebellion':'叛亂者'})
ST={s['id']:s for s in c['stages']}
MON={m['id']:m for m in c['monsters']}
ITEM={i['id']:i for i in c['items']}
def tiers(ts):
    ts=sorted(set(t for t in ts if t is not None)); out=[]; i=0
    while i<len(ts):
        j=i
        while j+1<len(ts) and ts[j+1]==ts[j]+1: j+=1
        out.append(f'T{ts[i]}' if i==j else f'T{ts[i]}–T{ts[j]}'); i=j+1
    return '／'.join(out)
def chap(s): return {1:'第一章',2:'第二章',3:'第三章'}.get(s.get('chapter'),'')+('（節慶）' if s.get('season') else '')
raid_of=collections.defaultdict(list)
for r in raids['raids']:
    for g in r['gear']: raid_of[g].append((r['name'],r['tier']))
def img(kind,key):
    p=pos.get(f'{kind}:{key}')
    return (p[0],p[1],p[2]) if p else ('','','')
# ---------- 裝備
equip=[]
for it in c['items']:
    rec=rules['records'].get(str(it['id']),{})
    st=[];mons=[];boss=False
    for s in it['sources']:
        if s['sourceType']=='starter': st.append('角色初始裝備'); continue
        if s.get('monsterId'): mons.append(MON.get(s['monsterId'],{}).get('name',s['monsterId']))
        for r in s.get('stageRefs',[]):
            st.append(ST.get(r['stageId'],{}).get('name',r['stageId'])); boss=boss or r.get('boss')
    tl=[]
    for s in it['sources']:
        for r in s.get('stageRefs',[]):
            if r['stageId'] in ST: tl+=ST[r['stageId']]['lapTiers']
    rd=raid_of.get(it['id'],[])
    bs=it.get('baseStats') or {}
    a=img('item',it['id'])
    equip.append([it['id'],it['name'],SLOTS.get(it['slot'],it['slot']),WT.get(rec.get('weaponType',''),'') if it['slot']=='weapon' else '',
      '、'.join(dict.fromkeys(JOB.get(j,j) for j in it['jobs'])) or '全職業',
      tiers(tl), '、'.join(f'{n} T{t}' for n,t in rd),
      bs.get('atk',''),bs.get('matk',''),bs.get('def',''),bs.get('wlv',''),bs.get('elv',''),
      '、'.join(lab(k) for k in rec.get('fixed',[])) or '',
      '、'.join(dict.fromkeys(mons)),'、'.join(dict.fromkeys(st)),'是' if boss else '', '是' if it.get('chapterThree') else '', a[0],a[1],a[2]])
equipH=['編號','名稱','部位','武器類型','可用職業','Tier','團隊副本','ATK','MATK','DEF','武器等級','裝備等級','固定詞綴','掉落怪物','掉落關卡','首領掉落','第三章','圖集','圖集欄','圖集列']
# ---------- 卡片
RANK={'normal':'一般','mini':'小王','mvp':'MVP'}
cards=[]
for x in c['cards']:
    mons=[];st=[]
    for s in x['sources']:
        if s.get('monsterId'): mons.append(MON.get(s['monsterId'],{}).get('name',s['monsterId']))
        for r in s.get('stageRefs',[]): st.append(ST.get(r['stageId'],{}).get('name',r.get('stageId','')))
        if s['sourceType']!='monsterDrop' and s.get('detail'): st.append(s['detail'])
    rc=[r['name'] for r in raids['raids'] if x['id'] in r['cards']]
    if rc:
        stn=set(v['name'] for v in ST.values()); st=[v for v in st if v in stn]+rc
    d=mvpd.get(str(x['id']))
    a=img('card',x['id'])
    cards.append([x['id'],x['name'],CSLOTS.get(x.get('equipSlot'),x.get('equipSlot') or ''),RANK.get(x.get('bossRank'),''),'、'.join(x['bonuses']),
      (d[0] if d else ''),'、'.join(dict.fromkeys(mons)),'、'.join(dict.fromkeys(st)),a[0],a[1],a[2]])
cardsH=['編號','名稱','鑲嵌部位','卡片等級','卡片效果','專屬效果（一周目）','掉落怪物','掉落關卡','圖集','圖集欄','圖集列']
# ---------- 怪物
mons=[]
for m in c['monsters']:
    sts=[ST[s['id']] for s in m['stages'] if s['id'] in ST]
    mons.append([m['id'],m['name'],'首領' if m.get('boss') else '一般',chap(sts[0]) if sts else '','、'.join(s['name'] for s in sts)])
monsH=['代號','名稱','種類','章節','出沒關卡']
# ---------- 關卡
stages=[]
for s in c['stages']:
    stages.append([s['id'],s['name'],chap(s),s['levels'],s['tier'],tiers(s['lapTiers']),'／'.join(str(g) for g in s.get('lapGS',[])),
      '、'.join(MON.get(m,{}).get('name',m) for m in s.get('normalMonsterIds',[])),'、'.join(MON.get(m,{}).get('name',m) for m in s.get('bossMonsterIds',[])),
      '是' if s.get('story') else '', ids['maps'].get(s['id'],'')])
stagesH=['代號','名稱','章節','等級','Tier','各周目Tier','各周目GS門檻（一～六周目）','一般怪','首領','劇情關卡','地圖圖片']
# ---------- 團隊副本
rd=[]
for r in raids['raids']:
    gear=[ITEM[g]['name'] if g in ITEM else raids['extraItems'].get(str(g),{}).get('name',str(g)) for g in r['gear']]
    rd.append([r['id'],r['name'],r['boss'],r['tier'],r['gs'],r['minutes'],r['gearPer10'],'、'.join(r['traits']),
      '、'.join(f"{x['label']} {x['percent']}%" for x in r['recommendedRoles']),'\n'.join(r['zones']),'\n'.join(r['materials']),r['firstClear'],
      '、'.join(next((k['name'] for k in c['cards'] if k['id']==cid),str(cid)) for cid in r['cards']),'、'.join(gear)])
rdH=['代號','名稱','首領','Tier','入場GS','時間（分）','每10人裝備件數','特性','推薦配置','流程','通關材料','首通獎勵','副本卡片','擲骰裝備']
# ---------- 職業 / 技能
job_of=collections.defaultdict(list)
for j in skj['jobs']:
    for sid in j['skills']: job_of[sid].append(j['name'])
TYPE={'aoe':'範圍','buff':'增益','single':'單體','projectile':'投射','control':'控制','zone':'區域','multi':'多段','orbit':'環繞'}
skills=[]
for k in skj['skills']:
    a=img('icon',k['icon'])
    skills.append([k['id'],k['name'],'、'.join(job_of.get(k['id'],[])),TYPE.get(k.get('type'),''),k.get('cooldown') if k.get('cooldown') is not None else '',k.get('description') or '',k.get('upgradeDescription') or '','基本技能' if k.get('sourceType')=='basic' else '進階技能',a[1],a[2]])
skillsH=['代號','名稱','職業','類型','冷卻（秒）','說明','強化說明','分類','圖示欄','圖示列']
RANKN={1:'一轉',2:'二轉',3:'三轉'}
jobs=[]
for j in tal['jobs']:
    jobs.append([j['job'],j['name'],RANKN.get(j['rank'],''),j.get('description',''),j.get('rule',''),'、'.join(next((k['name'] for k in skj['skills'] if k['id']==s['id']),s['id']) for s in j['skills'])])
jobsH=['代號','名稱','轉職階段','說明','天賦規則','技能']
talents=[]
for j in tal['jobs']:
    for b in j['branches']:
        tn={t['id']:t['name'] for t in b['talents']}
        for t in sorted(b['talents'],key=lambda t:(t['row'],t['col'])):
            a=img('icon',t['icon'])
            talents.append([j['name'],b['name'],b.get('desc',''),t['name'],t['row']+1,t['maxRank'],t.get('summary',''),t.get('maxEffect',''),'；'.join(t.get('notes',[])),
              '、'.join(tn.get(r,r.split('.')[-1]) for r in t.get('requires',[])),'是' if t.get('ultimate') else '','是' if t.get('learn') else '',a[1],a[2],t['col'],'是' if t.get('weapon') else ''])
talentsH=['職業','分支','分支說明','天賦','層','最高等級','效果','滿級效果','備註','前置天賦','終極天賦','學會技能','圖示欄','圖示列','欄位','武器限制']
# ---------- 寵物
def eff(e):
    l=labels.get(e['stat'],{}).get('label',e['stat']); v=e['value']
    return f"{l} +{round(v*100,2):g}%" if abs(v)<1 and e['stat'] not in ('str','agi','vit','int','dex','luk','armor','maxHp','revives','extraProjectiles') else f"{l} +{v:g}"
petrows=[[p['id'],p['name'],'、'.join(eff(e) for e in p['effects'])] for p in pets['pets']]
petsH=['代號','名稱','效果']
# ---------- 團隊副本專屬裝備
EQ={r[0]:r for r in equip}
for rid,rec in raids['extraItems'].items():
    b=EQ.get(rec['baseId'])
    if not b: continue
    rr=list(b); rr[0]=int(rid); rr[1]=rec['name']; rr[5]=''
    rr[6]='、'.join(f"{r['name']} T{r['tier']}" for r in raids['raids'] if int(rid) in r['gear'])
    rr[13]='';rr[14]='';rr[15]='';rr[16]=''
    equip.append(rr)
# ---------- 團隊副本怪物
CN={k['id']:k for k in c['cards']}
m2r={}
for r in raids['raids']:
    m2r.setdefault(r['boss'],(r['name'],'首領'))
    for cid in r['cards']:
        mid=CN.get(cid,{}).get('monsterId')
        if mid and MON.get(mid): m2r.setdefault(MON[mid]['name'],(r['name'],'中王'))
for m in mons:
    if m[1] in m2r:
        rn,k=m2r[m[1]]
        if not m[3]: m[2]=k; m[3]='團隊副本'; m[4]=rn
        elif rn not in m[4].split('、'): m[4]=m[4]+'、'+rn
# ---------- 寵物取得
PN={p['id']:p['name'] for p in pets['pets']}
for row,p in zip(petrows,pets['pets']):
    if p.get('from'): row+= [PN.get(p['from'],p['from']),'','']
    else:
        mm=MON.get(p['id']); 
        sts=[ST[s['id']]['name'] for s in (mm or {}).get('stages',[]) if s['id'] in ST]
        row+= ['',mm['name'] if mm else '','、'.join(sts)]
petsH+=['進化自','掉落怪物','掉落地']
json.dump({'equip':[equipH,equip],'cards':[cardsH,cards],'mons':[monsH,mons],'stages':[stagesH,stages],'raids':[rdH,rd],'skills':[skillsH,skills],'jobs':[jobsH,jobs],'talents':[talentsH,talents],'pets':[petsH,petrows]},open(OUT,'w'),ensure_ascii=False)
for k,v in [('equip',equip),('cards',cards),('mons',mons),('stages',stages),('raids',rd),('skills',skills),('jobs',jobs),('talents',talents),('pets',petrows)]: print(k,len(v),v[0][:8])
