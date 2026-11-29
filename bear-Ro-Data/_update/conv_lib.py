import json,sys
def conv(lib):
    out=[]
    order=[c for c in lib if c['id'].startswith('hans_')]+[c for c in lib if not c['id'].startswith('hans_')]
    for ch in order:
        cat='本伺服器' if ch['id'].startswith('hans_') else '遊戲百科'
        base=[ch['id'],ch['name'],ch['sub'],cat]
        def emit(h,b):
            k=b.get('k')
            if k=='title': out.append(base+['', '副標', b.get('sub','')])
            elif k=='steps': out.append(base+[h,'步驟','\n'.join(f"{x['t']}｜{x['d']}" for x in b['items'])])
            elif k=='table' and b['rows']: out.append(base+[h,'表格','\n'.join('｜'.join(r) for r in [b['head']]+b['rows'])])
            elif k=='list': out.append(base+[h,'清單','\n'.join(b['items'])])
            elif k=='note': out.append(base+[h,'提示',b['v']])
            elif k=='p' and 'wk-' not in b['v']: out.append(base+[h,'段落',b['v']])
            elif k=='sec':
                for x in b['body']: emit(b['h'],x)
            elif k not in('table','p'): out.append(base+[h,'段落',json.dumps(b,ensure_ascii=False)])
        for b in ch['blocks']: emit('',b)
    return out
if __name__=='__main__':
    json.dump(conv(json.load(open(sys.argv[1]))),open(sys.argv[2],'w'),ensure_ascii=False)
