"""道館額外陣容：把 data/dojo_raw/ 的三份來源整理成 data/dojo_extra.json，build_db.py 會併進去。

  python3 data/dojo_import.py

來源：stageguidehub.com（彙整 TataDex、Discord、Reddit、韓國與日本攻略站，逐關附原始連結）、
tatacalc.shop（玩家投稿）、TapTap 貼文截圖（看圖逐格謄寫，見 dojo_raw/taptap_boards.py）。抓法寫在 CLAUDE.md。
"""
import json,re,os,sys,collections,unicodedata
HERE=os.path.dirname(os.path.abspath(__file__));RAW=os.path.join(HERE,'dojo_raw')
DB=json.load(open(os.path.join(HERE,'..','docs','data','tata_db.json'),encoding='utf-8'))
form={t['id']:t for t in DB['tatari']};EL={'w':'water','f':'fire','g':'grass','r':'rock','l':'lightning'}
en={};zh={}
nk=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s.lower()))
for t in DB['tatari']:
    en[nk(t['en'])]=t['id'];en.setdefault(nk(t['id']),t['id'])
    for z in [t.get('zh')]+re.split('[、,]',t.get('zhAlias') or ''):
        if z: zh.setdefault(z,t['id'])
rows=[];bad=collections.Counter();skip=collections.Counter()
def add(st,board,by,src,site,kind,date='',note=''):
    m=re.match(r'([wfgrl])(\d+)-(\d+)',st);n=sum(1 for r in board for x in r if x)
    rows.append(dict(element=EL[m[1]],floor=int(m[2]),stage=int(m[3]),board=board,by=by,src=src,site=site,kind=kind,date=date,note=note,n=n))
for l in open(os.path.join(RAW,'stageguidehub.txt'),encoding='utf-8').read().strip().split('\n'):
    st,hd,li,lab,url=l.split('|')
    if ':' not in li: skip['無站位']+=1;continue
    B=[[None]*3 for _ in range(4)];ok=True
    for x in li.split(','):
        m=re.match(r'(\d)(\d)(.+):(\d?)$',x)
        r,c,nm,t=int(m[1]),int(m[2]),m[3],m[4]
        i=en.get(nk(nm))
        if not i or r>4 or c>3: bad[nm+(f' @{r},{c}' if i else '')]+=1;ok=False;continue
        if t and form[i]['tier']!=int(t): bad['階數不符 '+nm+' T'+t+'≠'+str(form[i]['tier'])]+=1
        B[r-1][c-1]=i
    if not ok: skip['名稱對不上']+=1;continue
    dt=re.search(r'20\d\d-\d\d-\d\d',hd);lv=re.search(r'Lv\. ?(\d+)',hd)
    by=lab.split(' · ')[1] if ' · ' in lab else ''
    add(st,B,by,url,lab.split(' · ')[0],hd.split(' ·')[0],dt[0] if dt else '')
for l in open(os.path.join(RAW,'tatacalc.txt'),encoding='utf-8').read().strip().split('\n'):
    p=l.split('|')
    if len(p)==5: p=[p[0],p[1],p[3],p[4]]
    st,by,li,note=p;B=[[None]*3 for _ in range(4)];ok=True
    for x in li.split(','):
        m=re.match(r'(\d+)(.+)$',x)
        if not m: ok=False;bad['格式 '+x]+=1;continue
        i=zh.get(m[2].strip());k=int(m[1])-1
        if not i: bad['zh '+m[2]]+=1;ok=False;continue
        B[k//3][k%3]=i
    if not ok: skip['tc 名稱對不上']+=1;continue
    add(st,B,by.strip(),'https://tatacalc.shop/zh-tw/gym/%s/'%{'l':'electric'}.get(st[0],EL[st[0]]),'tatacalc','玩家投稿',note=note)
sys.path.insert(0,RAW);import taptap_boards as taptap
fam={}
for t in DB['tatari']: fam.setdefault(t['family'],{})[t['tier']]=t['id']
def cell(c,el):
    if c=='-': return None
    i=zh.get(taptap.FAM[c[:-1]]);assert i,c
    f=form[i]['family'];assert form[i]['element'].lower()==el,(c,el,form[i]['element']);return fam[f][int(c[-1])]
TR=[]
for pid,(by,dt,L) in taptap.T.items():
    for el,fl,ss,b in L:
        rs=b.split('/');rs+=['-']*(4-len(rs));B=[]
        for r in rs:
            c=r.split();c=c if len(c)==3 else [ '-']*3 if c==['-'] else 1/0;B.append([cell(x,el) for x in c])
        n=sum(1 for q in B for x in q if x);assert n==5,(pid,el,fl,ss,n)
        for s in ss: TR.append(dict(element=el,floor=fl,stage=s,board=B,by=by,src='https://www.taptap.cn/moment/'+pid,site='TapTap',kind='',date=dt,note='',n=5))

SITE={'Original source':'Discord','Tatadex':'TataDex','뚜까이드':'뚜까이드（韓）','モンスターサバイバル@wiki':'日文攻略 wiki'}
G=collections.OrderedDict()
for r in rows+TR:
    if r['n']!=5 or any(form[x]['element'].lower()!=r['element'] for q in r['board'] for x in q if x): skip['隻數或屬性不對']+=1;continue
    if len({form[x]['family'] for q in r['board'] for x in q if x})<5: skip['同家族重複']+=1;continue
    site=SITE.get(r['site'],r['site'])
    if site=='Original source': site='Discord'
    if 'youtube' in r['src']: site='YouTube'
    k=(r['element'],r['floor'],json.dumps(r['board']))
    G.setdefault(k,[]).append((r['stage'],site,re.sub(r'\s*\|.*','',r['by']).strip(),r['src'],r['kind'].startswith('Post-clear') or (r['site']=='TapTap' and r['src'].split('/')[-1] not in taptap.GUIDE),r['date'],r['note']))
out=[]
for (el,fl,b),L in G.items():
    st=sorted({x[0] for x in L});runs=[]
    for s in st:
        if runs and runs[-1][1]==s-1: runs[-1][1]=s
        else: runs.append([s,s])
    for a,z in runs:
        seen={};note=''
        for x in L:
            if not a<=x[0]<=z: continue
            key=(x[1],x[2],re.sub(r'[#?].*','',x[3]) if x[1]!='TataDex' else '')
            c=seen.setdefault(key,{'site':x[1],'by':x[2],'url':x[3],'clear':False,'date':''})
            c['clear']|=x[4];c['date']=max(c['date'],x[5]);note=note or x[6]
        srcs=[{k:v for k,v in c.items() if v} for c in sorted(seen.values(),key=lambda c:(not c['clear'],c['site']))]
        out.append({'element':el,'floor':fl,'stages':[a,z],'board':json.loads(b),'srcs':srcs[:6],**({'note':note} if note else {})})
out.sort(key=lambda f:(f['element'],f['floor'],f['stages'][0]))
if len(out)<600: sys.exit('組數異常偏少：%d，不寫入'%len(out))
json.dump(out,open(os.path.join(HERE,'dojo_extra.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('道館額外陣容 %d 組；略過 %s；對不上的名稱 %s'%(len(out),dict(skip),dict(bad)))
