# 用法：python3 paste_req.py <WORK> <複製到目標試算表後的暫存工作表ID，依 t0、t1… 順序>
# 輸出一次 update_spreadsheet 要用的 requests（貼上數值、新列格式，最後刪除暫存工作表）
import json,sys
p=json.load(open(f'{sys.argv[1]}/pack.json'));tmp=[int(x) for x in sys.argv[2:]]
assert len(tmp)==len(p['tabs']),'暫存工作表數量不符'
rq=[]
for t,ts in zip(p['tabs'],tmp):
    R,C,g=t['rows'],t['cols'],t['sheetId']
    rg=lambda sid,a,b:{'sheetId':sid,'startRowIndex':a,'endRowIndex':b,'startColumnIndex':0,'endColumnIndex':C}
    rq.append({'copyPaste':{'source':rg(ts,0,R),'destination':rg(g,0,R),'pasteType':'PASTE_VALUES'}})
    for a,b in t['fmtRows']: rq.append({'copyPaste':{'source':rg(ts,a,b),'destination':rg(g,a,b),'pasteType':'PASTE_FORMAT'}})
    if t['oldRows']>R: rq.append({'updateCells':{'range':{'sheetId':g,'startRowIndex':R,'endRowIndex':t['oldRows']},'fields':'userEnteredValue'}})
rq+=p['other']
for ts in tmp: rq.append({'deleteSheet':{'sheetId':ts}})
print(json.dumps(rq,ensure_ascii=False,separators=(',',':')))
