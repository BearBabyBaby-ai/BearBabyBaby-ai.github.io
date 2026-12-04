# 把 plan.json 的寫入步驟打包：最終表格做成 xlsx（上傳雲端暫用），試算表端只需少量指令
import json,sys,csv,io,re,urllib.request
WORK=sys.argv[1] if len(sys.argv)>1 else '/tmp/roupd'
SID='1DPn6Wo1dRqDWUuxVA5MAcW6sLT_muWMQLpLh8iHcNEQ'
d=json.load(open(f'{WORK}/plan.json'))
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as r: return r.read()
grids={};titles={};fmt=[];other=[]
def grid(g):
    if g not in grids:
        rows=list(csv.reader(io.StringIO(get(f'https://docs.google.com/spreadsheets/d/{SID}/export?format=csv&gid={g}').decode('utf-8'))))
        while rows and not any(rows[-1]): rows.pop()
        grids[g]=rows;titles[g]=len(rows)
    return grids[g]
def val(c):
    v=c.get('userEnteredValue',{})
    if 'numberValue' in v:
        n=v['numberValue'];return int(n) if float(n).is_integer() else n
    return v.get('stringValue','')
for st in d['plan']:
    if st['type']!='batch': continue
    for rq in st['requests']:
        if 'updateCells' in rq:
            u=rq['updateCells'];s=u['start'];g=grid(s['sheetId'])
            for i,row in enumerate(u['rows']):
                ri=s['rowIndex']+i
                while len(g)<=ri: g.append([])
                r=g[ri]
                for j,c in enumerate(row['values']):
                    ci=s.get('columnIndex',0)+j
                    while len(r)<=ci: r.append('')
                    r[ci]=val(c)
        elif 'deleteDimension' in rq:
            rg=rq['deleteDimension']['range'];g=grid(rg['sheetId']);del g[rg['startIndex']:rg['endIndex']]
        elif 'appendDimension' in rq: pass
        elif 'repeatCell' in rq: fmt.append(rq)
        else: other.append(rq)
from openpyxl import Workbook
wb=Workbook();wb.remove(wb.active);tabs=[]
INT=re.compile(r'^(0|-?[1-9]\d{0,14})$')
for k,(g,rows) in enumerate(grids.items()):
    w=max(len(r) for r in rows);ws=wb.create_sheet(f't{k}')
    for r in rows:
        ws.append([(int(v) if isinstance(v,str) and INT.match(v) else v) if v!='' else None for v in list(r)+['']*(w-len(r))])
    tabs.append({'sheetId':g,'rows':len(rows),'cols':w,'oldRows':titles[g],'temp':f't{k}'})
for ws in wb.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value,str): c.data_type='s'
# 顏色格式直接做進 xlsx，試算表端用貼上格式套用
from openpyxl.styles import PatternFill,Font,Alignment
idx={t['sheetId']:t for t in tabs};spans={}
def hx(c): return '%02X%02X%02X'%tuple(round(c.get(k,0)*255) for k in ('red','green','blue'))
for rq in fmt:
    rc=rq['repeatCell'];rg=rc['range'];t=idx.get(rg['sheetId'])
    if not t: other.append(rq); continue
    ws=wb[t['temp']];f=rc['cell']['userEnteredFormat']
    bg=f.get('backgroundColor');fc=f.get('textFormat',{}).get('foregroundColor')
    for r in range(rg['startRowIndex'],rg['endRowIndex']):
        cov=spans.setdefault(rg['sheetId'],set());cov.add(r)
        for c in range(rg.get('startColumnIndex',0),min(rg.get('endColumnIndex',t['cols']),t['cols'])):
            cell=ws.cell(row=r+1,column=c+1)
            if bg: cell.fill=PatternFill('solid',fgColor=hx(bg))
            cell.font=Font(name='Arial',size=10,color=hx(fc) if fc else None)
            if f.get('verticalAlignment')=='TOP': cell.alignment=Alignment(vertical='top',wrap_text=cell.alignment.wrap_text)
for t in tabs:
    cov=sorted(spans.get(t['sheetId'],[]))
    t['fmtRows']=[]
    for r in cov:
        if t['fmtRows'] and r==t['fmtRows'][-1][1]: t['fmtRows'][-1][1]=r+1
        else: t['fmtRows'].append([r,r+1])
    ws=wb[t['temp']]
    for row in ws.iter_rows():
        for c in row:
            if c.font.name!='Arial': c.font=Font(name='Arial',size=10)
fmt=[]
wb.save(f'{WORK}/pack.xlsx')
json.dump({'tabs':tabs,'fmt':fmt,'other':other},open(f'{WORK}/pack.json','w'),ensure_ascii=False)
print(json.dumps({'tabs':tabs,'fmt':len(fmt),'fmtsize':len(json.dumps(fmt)),'other':other},ensure_ascii=False))
