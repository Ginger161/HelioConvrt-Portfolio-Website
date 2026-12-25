"""UK open bids and awards from Find a Tender's public API (Open Government Licence)."""
import urllib.error,json,os,re,sys,glob,time,html,hashlib,datetime as D,urllib.request,urllib.parse
H=os.environ.get('WORK') or os.path.dirname(os.path.abspath(__file__)); OUT=H+'/feed.json'
PRIVATE_HOME=re.compile(r"\bproperty \d|wheelchair|disabled|adaptation",re.I)   # work on one person's home: not ours to publish
def hidden():
    try: h=json.loads(os.environ.get('HIDDEN') or '{}')
    except ValueError: h={}
    return dict(firms=h.get('firms',[]),tenders=h.get('tenders',[]))
API='https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages'; UA={'User-Agent':'tender-leads/1.0 (contact research)','Accept':'application/json'}
TR=[('Roofing',r'roof(s|ing)?|re-?roof(ing)?|slating|cladding'),('Lifts',r'lifts?|elevators?|hoists?'),('Heating and plumbing',r'boilers?|heating|hot water|hvac|plumbing|ventilation|heat pumps?|gas|water hygiene|legionella|air conditioning|mechanical'),('Electrical',r'light(s|ing)?|electrical?|fire alarms?|rewir(e|ing|es)|solar|pv'),('Fire safety',r'fire'),('Play and sport',r'play ?(area|ground|park)s?|playground|gym(s|nasium)?|leisure|sports?|pitch|skatepark|pump track'),('Doors and windows',r'doors?|windows?|glazing'),('Refurbishment',r'refurb\w*|fit-?out|redecorat\w*|decorat\w*|painting|renovat\w*|kitchens?|bathrooms?|toilets?')]
RG={'London':'E EC N NW SE SW W WC BR CR DA EN HA IG KT RM SM TW UB','South East':'BN CT GU HP ME MK OX PO RG RH SL SO TN','South West':'BA BH BS DT EX GL PL SN SP TA TQ TR','East of England':'AL CB CM CO IP LU NR PE SG SS WD','East Midlands':'DE LE LN NG NN','West Midlands':'B CV DY HR ST SY TF WR WS WV','Yorkshire':'BD DN HD HG HU HX LS S WF YO','North West':'BB BL CA CH CW FY L LA M OL PR SK WA WN','North East':'DH DL NE SR TS','Scotland':'AB DD DG EH FK G HS IV KA KW KY ML PA PH TD ZE','Wales':'CF LD LL NP SA','Northern Ireland':'BT'}
AREA={a:r for r,v in RG.items() for a in v.split()}
trade=lambda t:next((n for n,w in TR if re.search(rf'\b({w})\b',t,re.I)),'General building')
region=lambda pc:AREA.get((re.match(r'[A-Z]+',(pc or '').strip().upper()) or [''])[0])
key=lambda t,b:re.sub(r'\W','',(t or '').lower())[:60]+'|'+(b or '')
def nice(s):
    s=' '.join((s or '').split()); 
    if s.isupper() and len(s)>5: s=re.sub(r"\b(Of|And|For|The|In|At|To)\b",lambda m:m[0].lower(),s.title()); s=s[:1].upper()+s[1:]
    return re.sub(r'\b(Ltd|Llp|Plc|Nhs|Ltd\.)\b',lambda m:{'Llp':'LLP','Plc':'plc','Nhs':'NHS'}.get(m[0],'Ltd'),s)
REF=re.compile(r'^(?:\((?:[A-Z]{2,5} ?)?\d+\)|(?:[A-Z]{1,5}[ -]?)?(?!20\d\d\b)\d{4,}[A-Z]?(?![/\d])|ITT \d+/\d+|Mids(?= - CDF))\s*[-–:,]*\s+')
def title(s):
    s=nice(s)
    s=re.sub(r'^(?=\S*[A-Za-z])(?=\S*\d\S*\d)[\w/-]+\s+[-–]\s*','',s); s=re.sub(r'^(?:T\d\d/\d\d-\d+|\d\d[A-Z]{3}\d+|Uow\d+|COV -)\s*','',s)
    for _ in range(3): s=REF.sub('',s).lstrip('-–: ')
    s=re.sub(r'(\s+(at|of|for|and|the|in|to|on|with))+$','',s); return s[:1].upper()+s[1:]
rid=lambda k:hashlib.sha1(k.encode()).hexdigest()[:8].upper()
CONTACT=re.compile(r'https?:|\be-?tender|e-?procurement|pro-?contract|proactis|in-?tend\b|jaggaer|delta ?e|mytenders|sell2wales|contracts scotland|find a tender|contracts finder|mercell|atamis|multiquote|bravo|\bportal\b|\bitt_|log ?in|telephone|e-?mail|e-?sourcing|help ?desk|registering|how to register|\bregister (?:on|via|at|your|for)|\bplease contact|www\.|\S+@\S+|\b[\w-]+\.(?:co\.uk|gov\.uk|com|org|net|uk)\b|\b0\d{2,4}[ -]?\d{3,4}[ -]?\d{3,4}\b',re.I)
def scope(s):
    """description without web addresses, emails or phone numbers"""
    s=re.sub(r'<[^>]+>',' ',html.unescape(s or '')); P=[]
    for p in re.split(r'\n\s*|\r+',s):
        q=' '.join(x for x in re.split(r'(?<=[.!?;:])\s+',' '.join(p.split())) if x and not CONTACT.search(x))
        q=re.sub(r'(?:^|(?<=[.!?] ))[^.!?]*:-?$','',q).strip() if len(q)<90 or q.endswith(':-') else q
        if len(q)>2 and q not in P: P.append(q)
    o=[];n=0
    for p in P:
        if n+len(p)>2600:
            cut=p[:max(0,2600-n)]; cut=cut[:cut.rfind('. ')+1]; 
            if cut: o.append(cut)
            break
        o.append(p); n+=len(p)
    return o
def detail(r,a=None,c=None):
    t=r.get('tender') or {}; L=t.get('lots') or []; per=[l.get('contractPeriod') or {} for l in L]+[t.get('contractPeriod') or {}]
    if c and c.get('period'): per=[c['period']]
    elif a and a.get('contractPeriod'): per=[a['contractPeriod']]
    g=lambda f,k:f([p[k][:10] for p in per if p.get(k)],default=None); d=dict(desc=scope(t.get('description') or next((l.get('description') for l in L if l.get('description')),'')),start=g(min,'startDate'),end=g(max,'endDate'))
    if len(L)>1: d['lots']=[dict(t=title(l.get('title') or 'Lot '+str(l.get('id'))),v=(l.get('value') or {}).get('amount')) for l in L[:12]]; d['nlots']=len(L)
    crit=[]
    if len({json.dumps((l.get('awardCriteria') or {}).get('criteria'),sort_keys=True) for l in L})==1:
        for x in (L[0].get('awardCriteria') or {}).get('criteria') or []:
            w=next((n.get('number') for n in x.get('numbers') or [] if n.get('weight')=='percentageExact'),None); 
            if w: crit.append([re.sub(r'\s*\(?\d+ ?%\)?','',nice(x.get('name') or x.get('type') or ''))[:60] or 'Quality',w,x.get('type') in('price','cost')])
    if crit and 99<=sum(x[1] for x in crit)<=101: d['crit']=crit
    m={'open':'Open to any firm','selective':'Shortlist first, then full bids','limited':'Selected firms','direct':'Direct award'}.get(t.get('procurementMethod')); 
    if m: d['how']=m
    if a is None:
        d['ask']=(t.get('enquiryPeriod') or {}).get('endDate'); d['dec']=((t.get('awardPeriod') or {}).get('endDate') or '')[:10] or None
        s=[(l.get('suitability') or {}).get('sme') for l in L]+[(t.get('suitability') or {}).get('sme')]; d['sme']=any(s) or None
        loc=((t.get('otherRequirements') or {}).get('reservedParticipationLocation') or {}).get('description'); d['local']=' '.join(loc.split())[:200] if loc and not CONTACT.search(loc) else None
        x=next((l['renewal'].get('description') for l in L if (l.get('renewal') or {}).get('description')),None); d['ext']=' '.join(scope(x))[:260] or None if x else None
    else:
        b=[s.get('value') for s in (r.get('bids') or {}).get('statistics') or [] if s.get('measure')=='bids']; d['bids']=int(b[0]) if len(b)==1 and b[0] else None
    return {k:v for k,v in d.items() if v}
def cpv(r):
    t=r.get('tender') or {}; return [(t.get('classification') or {}).get('id') or '']+[a.get('id') or '' for i in t.get('items') or [] for a in i.get('additionalClassifications') or []]+[c.get('id') or '' for a in r.get('awards') or [] for i in a.get('items') or [] for c in i.get('additionalClassifications') or []]
def pc(r): return next(((p.get('address') or {}).get('postalCode') for p in r.get('parties') or [] if 'buyer' in (p.get('roles') or [])),None)
def digest(r):
    """-> (kind, key, record) for building work only"""
    if not any(c.startswith(('45','507')) for c in cpv(r)): return
    t=r.get('tender') or {}; b=(r.get('buyer') or {}).get('name'); k=key(t.get('title'),b); tags=r.get('tag') or []
    if 'tender' in tags or 'tenderUpdate' in tags:
        e=(t.get('tenderPeriod') or {}).get('endDate')
        if e: yield 'open',k,dict(end=e,title=t.get('title'),buyer=b,pc=pc(r),value=(t.get('value') or {}).get('amount'),url=next((d.get('url') for d in t.get('documents') or [] if d.get('documentType')=='tenderNotice'),None),pub=r.get('date'),det=detail(r))
    if t.get('status') in('cancelled','unsuccessful') or 'tenderCancellation' in tags: yield 'gone',k,None
    for a in r.get('awards') or []:
        c=next((c for c in r.get('contracts') or [] if c.get('awardID')==a.get('id')),{}); n=[s.get('name') for s in a.get('suppliers') or [] if s.get('name')]
        v=(a.get('value') or c.get('value') or {}).get('amount'); s=c.get('dateSigned') or a.get('date')
        if len(n)==1 and v and s: yield 'won',k,dict(title=t.get('title'),buyer=b,pc=pc(r),value=v,firm=n[0],date=s[:10],pub=r.get('date'),det=detail(r,a,c))
NEAR=('45','507','517','511','315','44','71','77','703','799930','7999','909','90','391','425')   # building, property and the trades around them
def awards(r):
    """every named company that won, for the corner feed"""
    C=[c for c in cpv(r) if c]
    if not C or not C[0].startswith(NEAR): return
    t=r.get('tender') or {}; b=(r.get('buyer') or {}).get('name')
    for a in r.get('awards') or []:
        c=next((c for c in r.get('contracts') or [] if c.get('awardID')==a.get('id')),{}); n=[s.get('name') for s in a.get('suppliers') or [] if s.get('name')]; v=(a.get('value') or c.get('value') or {}).get('amount'); s=c.get('dateSigned') or a.get('date'); ti=t.get('title') or a.get('title')
        if len(n)==1 and v and 5000<=v<=5e7 and s and ti and b and re.search(r'\b(ltd|limited|llp|plc)\b',n[0],re.I) and not PRIVATE_HOME.search(ti): yield key(ti,b)+n[0],dict(title=ti,buyer=b,pc=pc(r),value=v,firm=n[0],date=s[:10],pub=r.get('date'),det=detail(r,a,c))
def load(f,d):
    try: return json.load(open(f))
    except Exception: return d
# the site only shows work a building repair or maintenance firm would bid for
FIT=re.compile(r"\broof|re-?roof|\blifts?\b|stairlift|boiler|heating|hot water|\bhvac\b|ventilation|plumb|\bgas\b|air.?con|air handling|\bfire\b|electrical|re-?wir|emergency lighting|decorat|paint(?!ing of road)|refurb|repair|voids?\b|window|\bdoors?\b|\bdamp\b|asbestos|toilet|convenience|\bbms\b|building management|mechanical|fabric|water hygiene|legionella|decent homes|remedial|cladding|scaffold|solar|decarbon|retrofit|insulation|fit-?out|healthy homes|property|building maintenance|building works|minor works|medium works|reconfigur|internal works|electric gates|low rise",re.I)
UNFIT=re.compile(r"highway|\broads?\b|carriageway|street light|street clean|tarmac|resurfac|surfac|surface|\bmains?\b(?! contractor)|water main|digester|landscap|grounds maint|green ?space|\bplay|playground|pitch|\bmuga\b|multi-use|pump track|\bbmx\b|new.?build|new housing|affordable|land,? design|construction of|development|groyne|coastal|river|beach|slipway|weir|fountain|bandstand|\bpark (?:pond|redev)|crude|consultancy|surveying|professional services|supply and delivery|materials|\bgoods\b|treatment plant|landfill|effluent|vehicle|fleet|crossing|bridge|white good|charg|laborator|blowers|compressors|christmas|disposable|archaeolog|signage|traffic|point light|lift estate|movement|gas detection|passenger goo|exhaust|crushing|demolition|disconnect|diagnostic|cleaning|spa plant",re.I)
fits=lambda t:bool(FIT.search(t or '')) and not UNFIT.search(t or '')
def build(S):
    now=D.datetime.now(D.timezone.utc); used=hidden(); uf={re.sub(r'\W|limited|ltd','',str(x).lower()) for x in used['firms']}; ut=set(used['tenders']); O=[];n=0;X={}
    for k,o in S['open'].items():
        e=o['end']; 
        try: t=D.datetime.fromisoformat((e if len(e)>10 else e+'T23:59:00+00:00').replace('Z','+00:00'))
        except Exception: continue
        if t<now or (t-now).days>400: continue
        n+=1
        if not o['title'] or o['url'] in ut or PRIVATE_HOME.search(o['title']) or not fits(o['title']) or not o['url']: continue
        v=o['value']; X[rid(k)]=o.get('det') or dict(desc=scope(o.get('desc'))); O.append(dict(id=rid(k),t=title(o['title'])[:150],b=nice(o['buyer']),v=round(v) if v and v>=1000 else None,e=t.isoformat(),x=len(e)>10,k=trade(o['title']),r=region(o['pc'])))
    O.sort(key=lambda o:o['e']); W=[]
    for wk,w in S['won'].items():
        f=nice(w['firm'])
        if not re.search(r'\b(ltd|limited|llp|plc)\b',f,re.I) or re.sub(r'\W|limited|ltd','',f.lower()) in uf or not 5000<=w['value']<=3e6 or PRIVATE_HOME.search(w['title'] or '') or not fits(w['title']): continue
        if w['date']<(now-D.timedelta(days=60)).date().isoformat() or w['date']>now.date().isoformat(): continue
        X[rid(wk)]=w.get('det') or {}; W.append(dict(id=rid(wk),t=title(w['title'])[:150],b=nice(w['buyer']),v=round(w['value']),f=re.sub(r'\bLimited\b','Ltd',f),d=w['date'],p=w['pub'],k=trade(w['title'] or ''),r=region(w['pc'])))
    W.sort(key=lambda w:w['p'] or '',reverse=True); W=W[:200]; today=now.date().isoformat(); A=[]
    for ak,w in S.get('awards',{}).items():
        f=nice(w['firm'])
        if w['date']>today or w['date']<(now-D.timedelta(days=60)).date().isoformat() or re.sub(r'\W|limited|ltd','',f.lower()) in uf: continue
        X[rid(ak)]=w['det']; A.append(dict(id=rid(ak),t=title(w['title'])[:150],b=nice(w['buyer']),v=round(w['value']),f=re.sub(r'\bLimited\b','Ltd',f),d=w['date'],p=w['pub'],r=region(w['pc'])))
    json.dump(dict(checked=S['checked'],won=A),open(H+'/awards.tmp','w'),ensure_ascii=False,separators=(',',':')); os.replace(H+'/awards.tmp',H+'/awards.json'); json.dump(dict(checked=S['checked'],count=n,open=O,won=W),open(OUT+'.tmp','w'),ensure_ascii=False,separators=(',',':')); os.replace(OUT+'.tmp',OUT); json.dump({k:X[k] for k in {i['id'] for i in O+W+A}},open(H+'/details.tmp','w'),ensure_ascii=False); os.replace(H+'/details.tmp',H+'/details.json'); return n,len(O),len(W),len(A)
def apply(S,L):
    for kind,k,v in L:
        if kind=='gone': S['open'].pop(k,None)
        elif kind=='open': S['open'][k]={**S['open'].get(k,{}),**{a:b for a,b in v.items() if b is not None}}; S['open'][k].setdefault('url',None); S['open'][k].setdefault('value',None); S['open'][k].setdefault('pc',None)
        else: S['won'][k+v['firm']]=v
def poll(S):
    # no "stages" filter: it silently drops most tender notices. Read every page, then apply oldest first so a cancellation is never undone.
    start=time.strftime('%Y-%m-%dT%H:%M:%S',time.gmtime()); R=[]; u=API+'?'+urllib.parse.urlencode(dict(updatedFrom=S['since'],limit=100))
    for _ in range(150):
        try: d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60))
        except urllib.error.HTTPError as e:
            if e.code!=429: raise
            w=e.headers.get('Retry-After') or ''; w=int(w) if w.isdigit() else 60; print('asked to wait',w,'s',flush=True); time.sleep(min(w,600)+1); continue
        R+=d['releases']; u=(d.get('links') or {}).get('next')
        if not u: break
        time.sleep(3)
    else: raise RuntimeError('too many pages, will retry from the same point')
    for r in sorted(R,key=lambda r:r.get('date') or ''): apply(S,list(digest(r))); S.setdefault('awards',{}).update(awards(r)) if set(r.get('tag') or [])&{'award','awardUpdate'} else None
    S['awards']=dict(sorted(S.get('awards',{}).items(),key=lambda x:x[1]['pub'] or '',reverse=True)[:600]); print('read',len(R),'notices',flush=True); S['since']=start; S['checked']=start+'Z'; json.dump(S,open(H+'/state.json.tmp','w')); os.replace(H+'/state.json.tmp',H+'/state.json'); return build(S)
def every(kind):
    """all four countries in one list, each record marked with its country"""
    L=[(c,load(f"{H}/{kind}{'' if c=='gb' else '-'+c}.json",{})) for c in('gb','us','ca','au')]; L=[(c,d) for c,d in L if d]
    g=lambda k:[dict(o,c=c) for c,d in L for o in d.get(k,[])]
    def when(o):
        e=D.datetime.fromisoformat(o['e'].replace('Z','+00:00')); return e if e.tzinfo else e.replace(tzinfo=D.timezone.utc)
    out=dict(checked=min(d['checked'] for _,d in L),won=sorted(g('won'),key=lambda o:o['d'][:10],reverse=True))
    if kind=='feed': out['open']=sorted(g('open'),key=when); out['count']=len(out['open'])
    return json.dumps(out,ensure_ascii=False).encode()
