import json,sys,re
from bs4 import BeautifulSoup
def T(el): return re.sub(' ([。，])',r'\1',' '.join(el.get_text(' ',strip=True).split()))
def conv(html):
    s=BeautifulSoup(html,'html.parser');out=[]
    for sec in s.main.find_all('section',recursive=False):
        ch='';sub=''
        def walk(node):
            nonlocal ch,sub
            for c in node.find_all(recursive=False):
                n=c.name
                if n=='h2': ch=T(c);sub=''
                elif n in('h3','h4','summary','legend'): sub=T(c)
                elif n=='p':
                    t=T(c)
                    if t: out.append(['',ch,sub,'段落',t])
                elif n=='table':
                    rows=['｜'.join(T(td) for td in tr.find_all(['th','td'])) for tr in c.find_all('tr')]
                    out.append(['',ch,sub,'表格','\n'.join(rows)])
                elif n in('ul','ol'):
                    out.extend(['',ch,sub,'清單',T(li)] for li in c.find_all('li',recursive=False))
                elif n in('script','style','input','select','button','canvas','svg','output'): pass
                else: walk(c)
        walk(sec)
    return out
if __name__=='__main__':
    json.dump(conv(open(sys.argv[1],encoding='utf-8').read()),open(sys.argv[2],'w'),ensure_ascii=False)
