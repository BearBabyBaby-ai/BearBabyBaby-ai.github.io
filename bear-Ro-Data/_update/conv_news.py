import json,sys,re
def extract(js):
    i=js.find('# HANS 伺服器更新公告'); j=js.find('`',i); return js[i:j]
def conv(md):
    out=[];ver=date=title='';cat=''
    for line in md.split('\n'):
        m=re.match(r'^## (\S+) .*? — (\d{1,2})/(\d{1,2}) (.*)$',line)
        if m:
            ver=m.group(1);mo,d=int(m.group(2)),int(m.group(3))
            y=2026 if mo>=11 else 2027
            date=f'{y}/{mo:02d}/{d:02d}';title=re.sub(r'^\S+ ','',m.group(4)).strip();cat='';continue
        m=re.match(r'^### (.*)$',line)
        if m: cat=m.group(1).strip();continue
        m=re.match(r'^- (?:\[([^\]]+)\] )?(.*)$',line)
        if m and ver: out.append([ver,date,title,cat,m.group(1) or '',m.group(2).replace('**','').strip()])
    out.reverse()
    # keep within-version original order: re-group
    vers=list(dict.fromkeys(r[0] for r in out))
    res=[]
    for v in vers: res+= [r for r in reversed(out) if r[0]==v]
    return res
if __name__=='__main__':
    json.dump(conv(extract(open(sys.argv[1],encoding='utf-8').read())),open(sys.argv[2],'w'),ensure_ascii=False)
