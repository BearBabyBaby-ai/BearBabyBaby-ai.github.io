#!/usr/bin/env python3
# bear-Ro-Data 每日更新：抓三個來源 → 產生資料 → 與試算表比對 → 輸出 plan.json（由執行的 Claude 依序套用）
import json,os,sys,subprocess,csv,io,re,hashlib,urllib.request,datetime
HERE=os.path.dirname(os.path.abspath(__file__))
WORK=sys.argv[1] if len(sys.argv)>1 else '/tmp/roupd'
os.makedirs(WORK,exist_ok=True)
SID='1DPn6Wo1dRqDWUuxVA5MAcW6sLT_muWMQLpLh8iHcNEQ'
TABS={'equip':('裝備',1454166665),'cards':('卡片',834371468),'mons':('怪物',972134059),'stages':('關卡',650337606),
 'raids':('團隊副本',151822767),'jobs':('職業',883477934),'skills':('技能',1890609765),'talents':('天賦',445639826),
 'pets':('寵物',1503421609),'mech':('遊戲機制',613518107),'lib':('圖書館',233459349),'news':('最新消息',812105092),
 'img':('圖片',2073913290),'upd':('更新',2133743108)}
FOLDER={'cards':'1HTciVq0nKKNC-wG4wHNBe3PGdYqdNUfH','equip':'1llLJt420WI8mxeaGv4SO2op7pQZQamt2','maps':'1c-jNCiiRowKYU3PpHOv8iUIjuRacQcBm'}
CAT={'equip':2,'cards':2,'mons':3,'skills':2,'talents':0,'mech':1,'lib':1,'news':0}
KEYS=['C62828','AD1457','6A1B9A','283593','1565C0','00838F','00695C','2E7D32','9E7B00','EF6C00','D84315','4E342E','37474F','880E4F','1B5E20','5D4037','0277BD','7B1FA2','BF360C','424242']
OFF='https://ro.hans-webgametw.com/'
def sh(c,cwd=None): return subprocess.run(c,shell=True,cwd=cwd,check=True,capture_output=True,text=True).stdout
def get(u):
    import time
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as r: return r.read()
        except Exception:
            if k==5: raise
            time.sleep(10*(k+1))
report=[]
# ---------- 1. 抓來源
for name,url in [('wiki','https://github.com/hans-ro-fanwiki/hans-ro-fanwiki.github.io.git'),('kb','https://github.com/sylvianliao/ro-hans-knowledge-base.git')]:
    d=f'{WORK}/{name}'
    if os.path.isdir(d+'/.git'): sh('git fetch -q --depth 1 origin && git reset -q --hard FETCH_HEAD',d)
    else: sh(f'git clone -q --depth 1 {url} {d}')
ver={'wiki':sh('git rev-parse --short HEAD',f'{WORK}/wiki').strip(),'kb':sh('git rev-parse --short HEAD',f'{WORK}/kb').strip()}
OFFOK=True
try:
    idx=get(OFF).decode('utf-8')
    mj=re.search(r'src="\./(build/main-[^"]+\.js)"',idx).group(1)
    open(f'{WORK}/main.js','wb').write(get(OFF+mj)); ver['official']=mj.split('/')[-1]
except Exception:
    OFFOK=False
    report.append('官方網站維修中或連不上，這次跳過最新消息、圖書館與新圖片，其他來源照常更新')
# ---------- 2. 產生資料
sh(f'python3 {HERE}/build.py {WORK}/wiki {WORK}/tables.json {WORK}')
if not os.path.isdir(f'{HERE}/node_modules'): sh('npm install --silent --no-audit --no-fund',HERE)
if OFFOK: sh(f'node {HERE}/libstatic.mjs {WORK}/main.js {WORK}/library.json')
sys.path.insert(0,HERE)
from conv_lib import conv as conv_lib
from conv_news import conv as conv_news, extract
from conv_kb import conv as conv_kb
G=json.load(open(f'{WORK}/tables.json'))
if OFFOK:
    G['lib']=[['章節代號','章節','副標題','分類','段落標題','類型','內容'],conv_lib(json.load(open(f'{WORK}/library.json')))]
    G['news']=[['版本','日期','標題','分類','標籤','內容'],conv_news(extract(open(f'{WORK}/main.js',encoding='utf-8').read()))]
G['mech']=[['章節代號','章節','小節','類型','內容'],conv_kb(open(f'{WORK}/kb/index.html',encoding='utf-8').read())]
# ---------- 2a. 團隊副本入場費（官方最新消息「副本入場費」）
OLDFEE={'V0.18.0'}  # 這版公告的副本入場費已被遊戲內 GM 公告調降，不再採用
def _fees(news):
    fee={}
    for r in news:
        if str(r[0]) in OLDFEE: continue
        c=str(r[5]) if len(r)>5 else ''
        m=re.search(r'副本入場費[^：:\n]{0,6}[：:]([^（(\n]+)',c)
        if not m: continue
        f={}
        for seg in m.group(1).split('；'):
            mm=re.match(r'\s*(.+?)\s*([\d,.]+\s*萬)\s*$',seg)
            if mm:
                for n in mm.group(1).split('、'): f[n.strip()]=re.sub(r'\s+',' ',mm.group(2)).strip()
        if f: fee=f
    return fee
# ---------- 2b. 三轉職業名稱以遊戲內圖書館「二轉、三轉與轉生」為準
def _nz(x): return re.sub(r'[\s／/]','',re.sub(r'（[一二三]轉）','',x or ''))
RENAME={}
try:
    talj=json.load(open(f'{WORK}/wiki/public/data/talents.json'))
    NM={j['job']:j['name'] for j in talj['jobs']}
    off={}
    if 'lib' in G:
        for r in G['lib'][1]:
            if r[5]=='表格' and r[6].startswith('二轉｜三轉'):
                for line in r[6].split('\n')[1:]:
                    c=line.split('｜')
                    for k in range(0,len(c)-1,2): off[_nz(c[k])]=c[k+1].strip()
    for j in talj['jobs']:
        if j.get('rank')==3:
            o=off.get(_nz(NM.get(j.get('base'),'')))
            if o and o!=j['name']: RENAME[j['name']]=o
except Exception as e:
    report.append('三轉官方名稱比對失敗：'+str(e))
def _rn(v):
    if not isinstance(v,str) or not RENAME: return v
    return '、'.join(RENAME.get(x,x) for x in v.split('、'))
for t,cols in (('jobs',['名稱']),('skills',['職業']),('talents',['職業']),('equip',['可用職業'])):
    h,rows=G[t]
    for cn in cols:
        if cn in h:
            ci=h.index(cn)
            for r in rows: r[ci]=_rn(r[ci])
# ---------- 3. 讀試算表現況
def sheet(t):
    gid=TABS[t][1]
    if gid is None: return None
    txt=get(f'https://docs.google.com/spreadsheets/d/{SID}/export?format=csv&gid={gid}').decode('utf-8')
    rows=list(csv.reader(io.StringIO(txt)))
    while rows and not any(rows[-1]): rows.pop()
    return rows
S={t:sheet(t) for t in TABS if TABS[t][1]}
FEE=_fees(G['news'][1] if 'news' in G else S['news'][1:])
_rh,_rr=G['raids']
if '入場費' not in _rh:
    _rh.insert(_rh.index('入場GS')+1,'入場費')
    _sh=S['raids'];_old={x[_sh[0].index('名稱')]:x[_sh[0].index('入場費')] for x in _sh[1:]} if '入場費' in _sh[0] else {}
    for r in _rr: r.insert(_rh.index('入場費'),FEE.get(r[_rh.index('名稱')]) or _old.get(r[_rh.index('名稱')],''))
IMGN={r[0]:r[1] for r in S['img'][1:]}
def norm(v):
    if v is None: return ''
    if isinstance(v,float) and v.is_integer(): v=int(v)
    return str(v).strip()
plan=[]
def rgb(h,f=0):
    r,g,b=(int(h[i:i+2],16) for i in (0,2,4))
    if f: r,g,b=(int(v+(255-v)*f) for v in (r,g,b))
    return {'red':r/255,'green':g/255,'blue':b/255}
def cval(v):
    if isinstance(v,(int,float)) and not isinstance(v,bool): return {'userEnteredValue':{'numberValue':v}}
    v=norm(v)
    return {'userEnteredValue':{'stringValue':v}} if v!='' else {}
def write_rows(t,start,rows):
    gid=TABS[t][1]
    for i in range(0,len(rows),80):
        ch=rows[i:i+80]
        plan.append({'type':'batch','tab':TABS[t][0],'requests':[{'updateCells':{'start':{'sheetId':gid,'rowIndex':start+i,'columnIndex':0},
          'rows':[{'values':[cval(v) for v in r]} for r in ch],'fields':'userEnteredValue'}}]})
CELLQ=[]
def write_cells(t,ri,cols,row):
    gid=TABS[t][1];cols=sorted(set(cols));runs=[]
    for c in cols:
        if runs and c==runs[-1][1]+1: runs[-1][1]=c
        else: runs.append([c,c])
    for a,b in runs:
        plan.append({'type':'batch','tab':TABS[t][0],'requests':[{'updateCells':{'start':{'sheetId':gid,'rowIndex':ri,'columnIndex':a},
          'rows':[{'values':[cval(v) for v in row[a:b+1]]}],'fields':'userEnteredValue'}}]})
def fmt_rows(t,start,rows,allrows):
    gid=TABS[t][1];cc=CAT.get(t);cmap={}
    def col(i,r):
        k=r[cc] if cc is not None else i
        if k not in cmap: cmap[k]=KEYS[len(cmap)%20]
        return cmap[k]
    colors=[col(i,r) for i,r in enumerate(allrows)]
    reqs=[];n=len(allrows[0]) if allrows else 1
    i=0
    while i<len(rows):
        j=i;c=colors[start-1+i]
        while j+1<len(rows) and colors[start-1+j+1]==c: j+=1
        rng=lambda a,b:{'sheetId':gid,'startRowIndex':start+i,'endRowIndex':start+j+1,'startColumnIndex':a,'endColumnIndex':b}
        reqs.append({'repeatCell':{'range':rng(0,1),'cell':{'userEnteredFormat':{'backgroundColor':rgb(c),'textFormat':{'foregroundColor':rgb('FFFFFF')},'verticalAlignment':'TOP'}},'fields':'userEnteredFormat.backgroundColor,userEnteredFormat.textFormat.foregroundColor,userEnteredFormat.verticalAlignment'}})
        reqs.append({'repeatCell':{'range':rng(1,n),'cell':{'userEnteredFormat':{'backgroundColor':rgb(c,.85),'textFormat':{'foregroundColor':rgb('000000')},'verticalAlignment':'TOP'}},'fields':'userEnteredFormat.backgroundColor,userEnteredFormat.textFormat.foregroundColor,userEnteredFormat.verticalAlignment'}})
        i=j+1
    for k in range(0,len(reqs),300): plan.append({'type':'batch','tab':TABS[t][0],'requests':reqs[k:k+300]})
# ---------- 4. 新圖片 → 新圖集
NEWIMG={'cards':[],'equip':[]}
def ensure_img(t,row,head,key,path):
    i=head.index('圖集')
    if row[i]: return
    NEWIMG[t].append((row,i,path))
# ---------- 5. 比對
KEYF={'equip':lambda r:norm(r[0]),'cards':lambda r:norm(r[0]),'mons':lambda r:norm(r[0]),'stages':lambda r:norm(r[0]),'raids':lambda r:norm(r[0]),
 'skills':lambda r:norm(r[0]),'jobs':lambda r:norm(r[0]),'pets':lambda r:norm(r[0]),'talents':lambda r:'|'.join(norm(r[k]) for k in (0,1,3,4,14))}
SHEETOWN={'equip':['圖集','圖集欄','圖集列'],'cards':['圖集','圖集欄','圖集列'],'stages':['地圖圖片']}
changed={}
def _runs(ix):
    out=[]
    for i in ix:
        if out and i==out[-1][1]+1: out[-1][1]=i
        else: out.append([i,i])
    return out
for t in ['equip','cards','mons','stages','raids','skills','jobs','talents','pets']:
    gh,gr=G[t];cur=S[t];sh_h=cur[0];body=cur[1:]
    if t=='talents' and len(gr)==len(body):
        idx=[sh_h.index(h) if h in sh_h else None for h in gh];tch=[]
        for i,r in enumerate(gr):
            row=list(body[i])+['']*(len(sh_h)-len(body[i]));d=False;cc=[]
            for j,h in enumerate(gh):
                si=idx[j]
                if si is None: continue
                gv=norm(r[j])
                if h in ('圖示欄','圖示列') and gv=='': continue
                if gv!=norm(row[si]): row[si]=r[j];d=True;cc.append(si)
            if d: body[i]=row;tch.append(i);write_cells(t,i+1,cc,row)
        if tch:
            changed[t]=(len(tch),0,0)
        continue
    pos={KEYF[t](r):i for i,r in enumerate(body)}
    out=[list(r)+['']*(len(sh_h)-len(r)) for r in body];touched=[];new=[];seen=set()
    for r in gr:
        k=KEYF[t]([norm(v) for v in r]);seen.add(k)
        if k in pos:
            row=out[pos[k]];diff=False;cc=[]
            for j,h in enumerate(gh):
                if h not in sh_h: continue
                si=sh_h.index(h)
                if h in SHEETOWN.get(t,[]) and row[si]: continue
                gv=norm(r[j])
                if gv!=norm(row[si]):
                    if h in ('圖示欄','圖示列') and gv=='' : continue
                    row[si]=r[j];diff=True;cc.append(si)
            if diff: touched.append(pos[k]);CELLQ.append((t,pos[k]+1,cc,row))
        else:
            row=['']*len(sh_h)
            for j,h in enumerate(gh):
                if h in sh_h: row[sh_h.index(h)]=r[j]
            if t in('equip','cards') and not norm(row[sh_h.index('圖集')]):
                row[sh_h.index('圖集')]=''
            new.append(row)
    gone=[i for i,r in enumerate(body) if KEYF[t](r) not in seen]
    if t=='equip': gone=[i for i in gone if not str(body[i][0]).startswith('39')]
    if gone and len(gone)>max(3,len(body)*0.2):
        report.append(f'{TABS[t][0]}：來源少了 {len(gone)} 筆，比例過高先不刪，請人工確認'); gone=[]
    if not(touched or new or gone): continue
    changed[t]=(len(touched),len(new),len(gone))
    allrows=out+new
    for (tt,ri,cc,row) in [q for q in CELLQ if q[0]==t]: write_cells(tt,ri,cc,row)
    if new:
        plan.append({'type':'batch','tab':TABS[t][0],'requests':[{'appendDimension':{'sheetId':TABS[t][1],'dimension':'ROWS','length':len(new)+5}}]})
        st=len(body)+1
        if t in ('equip','cards'):
            for r in new: NEWIMG[t].append(r)
        write_rows(t,st,new); fmt_rows(t,st,new,allrows)
        if t in ('skills','talents','jobs'): report.append(f'{TABS[t][0]}：新增 {len(new)} 筆，若有新圖示需另外補進圖集')
        if t=='stages': report.append(f'關卡：新增 {len(new)} 個關卡，地圖圖片需上傳到關卡資料夾並填入「地圖圖片」')
    if gone:
        plan.append({'type':'batch','tab':TABS[t][0],'requests':[{'deleteDimension':{'range':{'sheetId':TABS[t][1],'dimension':'ROWS','startIndex':i+1,'endIndex':i+2}}} for i in sorted(gone,reverse=True)]})
# 整頁型（遊戲機制、圖書館、最新消息）
for t in ['mech','lib','news']:
    if t not in G: continue
    gh,gr=G[t];cur=S[t][1:]
    if t=='lib':
        old={(r[0],r[5],r[4]):r for r in cur}
        for r in gr:
            o=old.get((r[0],r[5],r[4]))
            if o and o[2]!=r[2] and o[2].endswith(r[2]): r[2]=o[2]
        # 依原本章節順序，新章節排最後
        order=list(dict.fromkeys(r[0] for r in cur));gid=list(dict.fromkeys(r[0] for r in gr))
        ordd={c:i for i,c in enumerate(order+[c for c in gid if c not in order])}
        gr=sorted(gr,key=lambda r:ordd[r[0]])
    if [[norm(v) for v in r] for r in gr]==[[norm(v) for v in r] for r in cur]: continue
    if t=='mech' and len(gr)<len(cur)*0.5: report.append('遊戲機制：來源內容大幅減少，先不更新'); continue
    p0=0
    while p0<min(len(gr),len(cur)) and [norm(v) for v in gr[p0]]==[norm(v) for v in cur[p0]]: p0+=1
    changed[t]=(len(gr)-p0,len(gr)-len(cur),0)
    extra=len(gr)-len(cur)
    if extra>0: plan.append({'type':'batch','tab':TABS[t][0],'requests':[{'appendDimension':{'sheetId':TABS[t][1],'dimension':'ROWS','length':extra+5}}]})
    write_rows(t,1+p0,gr[p0:]); fmt_rows(t,1+p0,gr[p0:],gr)
    if extra<0: plan.append({'type':'batch','tab':TABS[t][0],'requests':[{'deleteDimension':{'range':{'sheetId':TABS[t][1],'dimension':'ROWS','startIndex':len(gr)+1,'endIndex':len(cur)+1}}}]})
# ---------- 6. 新圖片做成新圖集
import importlib
for t,(kind,w,h,cols,sub) in {'cards':('cards',225,300,8,'卡片圖集'),'equip':('items',75,100,30,'裝備圖集')}.items():
    rows=NEWIMG[t]
    if not rows or not OFFOK: continue
    from PIL import Image
    hd=S[t][0];ii=hd.index('圖集');n=1
    while f'{sub}{n}' in IMGN or (sub=='裝備圖集' and n==1): n+=1
    name=f'{sub}{n}';cells=[]
    for r in rows:
        try:
            im=Image.open(io.BytesIO(get(f'{OFF}assets/{kind}/{norm(r[0])}.png'))).convert('RGBA')
        except Exception: report.append(f'{TABS[t][0]}：{r[1]} 圖片抓不到'); continue
        cells.append((r,im))
    if not cells: continue
    rr=(len(cells)+cols-1)//cols;at=Image.new('RGBA',(w*min(cols,len(cells)) if len(cells)<cols else w*cols,h*rr),(0,0,0,0))
    at=Image.new('RGBA',(w*cols,h*rr),(0,0,0,0))
    for k,(r,im) in enumerate(cells):
        im.thumbnail((w,h));at.paste(im,((k%cols)*w+(w-im.width)//2,(k//cols)*h+(h-im.height)//2))
        r[ii]=name;r[ii+1]=k%cols;r[ii+2]=k//cols
    p=f'{WORK}/{name}.webp';at.save(p,'WEBP',quality=90)
    plan.insert(0,{'type':'upload_atlas','path':p,'sha256':hashlib.sha256(open(p,'rb').read()).hexdigest(),'title':name+'.webp','folderId':FOLDER[t],'name':name,
      'format':f'{w}×{h} 每格；{cols} 欄','note':'上傳後把檔案分享成知道連結者可檢視，再把 名稱、雲端ID、格式 新增到圖片分頁最後一列'})
    # 重新寫入帶圖集位置的新列
    body=S[t][1:];st=len(body)+1
    plan[:]=[s for s in plan if not(s['type']=='batch' and s.get('tab')==TABS[t][0] and 'updateCells' in s['requests'][0] and s['requests'][0]['updateCells']['start']['rowIndex']>=st)]
    write_rows(t,st,[r for r in rows])
# ---------- 7. 更新時間與版本
if not OFFOK:
    try: ver['official']=S['upd'][1][3]
    except Exception: ver['official']=''
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y/%m/%d %H:%M')
plan.append({'type':'batch','tab':'更新','requests':[{'updateCells':{'start':{'sheetId':TABS['upd'][1],'rowIndex':1,'columnIndex':0},'rows':[{'values':[cval(v) for v in [now,ver['wiki'],ver['kb'],ver['official']]]}],'fields':'userEnteredValue'}}]})
_m=[];_cur=None;_sz=0
for st in plan:
    if st['type']!='batch': _m.append(st); continue
    for rq in st['requests']:
        L=len(json.dumps(rq,ensure_ascii=False))
        if _cur is None or _sz+L>60000:
            _cur={'type':'batch','requests':[]};_m.append(_cur);_sz=0
        _cur['requests'].append(rq);_sz+=L
plan=_m
json.dump({'changed':changed,'report':report,'plan':plan},open(f'{WORK}/plan.json','w'),ensure_ascii=False)
print(json.dumps({'changed':changed,'report':report,'steps':len(plan),'time':now,'ver':ver},ensure_ascii=False))
