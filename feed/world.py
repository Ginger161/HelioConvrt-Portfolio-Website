"""US, Canadian and Australian contracts for the site.  python world.py fetch us|ca|au | build
US: SAM.gov public extract. Canada: CanadaBuys open data. Australia: AusTender awards (OCDS) and Tasmania's open tenders list."""
import csv,json,os,re,sys,time,html,datetime as D,urllib.request
from zoneinfo import ZoneInfo
import feed as f
csv.field_size_limit(10**9); W=os.environ.get('RAW','/tmp/raw')+'/'; os.makedirs(W,exist_ok=True); UA=f.UA['User-Agent']
f.CONTACT=re.compile(f.CONTACT.pattern+r"|sam\.gov|\bpoc\b|point of contact|contracting (?:officer|specialist)|contract specialist|\bpiee\b|merx|canadabuys|buyandsell|bids ?(?:and|&) ?tenders|biddingo|\bsap ariba|contact (?:officer|person)|contact:|\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b|\b04\d\d[ ]?\d{3}[ ]?\d{3}\b|\bfax\b|telecopier|questions? (?:must|should|shall|may) be|submit(?:ted)? (?:by|via) e",re.I)
US=dict(x.split(':') for x in 'AL:Alabama,AK:Alaska,AZ:Arizona,AR:Arkansas,CA:California,CO:Colorado,CT:Connecticut,DE:Delaware,DC:Washington DC,FL:Florida,GA:Georgia,HI:Hawaii,ID:Idaho,IL:Illinois,IN:Indiana,IA:Iowa,KS:Kansas,KY:Kentucky,LA:Louisiana,ME:Maine,MD:Maryland,MA:Massachusetts,MI:Michigan,MN:Minnesota,MS:Mississippi,MO:Missouri,MT:Montana,NE:Nebraska,NV:Nevada,NH:New Hampshire,NJ:New Jersey,NM:New Mexico,NY:New York,NC:North Carolina,ND:North Dakota,OH:Ohio,OK:Oklahoma,OR:Oregon,PA:Pennsylvania,PR:Puerto Rico,RI:Rhode Island,SC:South Carolina,SD:South Dakota,TN:Tennessee,TX:Texas,UT:Utah,VT:Vermont,VA:Virginia,WA:Washington,WV:West Virginia,WI:Wisconsin,WY:Wyoming'.split(','))
CA=dict(x.split(':') for x in 'ON:Ontario,QC:Quebec,BC:British Columbia,AB:Alberta,MB:Manitoba,SK:Saskatchewan,NS:Nova Scotia,NB:New Brunswick,NL:Newfoundland and Labrador,PE:Prince Edward Island,NT:Northwest Territories,YT:Yukon,NU:Nunavut'.split(','))
AU=dict(x.split(':') for x in 'NSW:New South Wales,VIC:Victoria,QLD:Queensland,WA:Western Australia,SA:South Australia,TAS:Tasmania,ACT:ACT,NT:Northern Territory'.split(','))
KEEP={w for w in 'VA HVAC NPS NWR US USA USDA USFS USACE AFB NAS NAVFAC GSA FBI IT AC DC II III IV VI RTU UPS LED ADA MEP BOQ FCI FPC USP CBOC VAMC NCA JB MCB NSA HQ BLDG ANG CBP DHS EPA NASA NIH FDA CDC USCG DLA DFAS CFB RCMP DND HMCS EV PV LTHW HV LV MRI CT OR ICU ER SPS AHU'.split()}|set(US)-{'IN','OR','ME','OK','HI','LA','PA','MA','AL','ID','DE','OH','CO'}
UNFIT=re.compile(r"highway|\broads?\b|roadway|street|asphalt|paving|pavement|parking lot|dredg|\bdams?\b|levee|bridge|culvert|runway|taxiway|airfield|\brail|trail|fenc|landscap|grounds|mow|tree|vegetation|erosion|river|creek|beach|wetland|\bwells?\b|dock|pier|marina|boat|vessel|ship|crane|vehicle|aircraft|hangar door|simulator|janitor|custodial|snow|trash|refuse|septic|sewer|lagoon|water main|storm ?drain|demolition|excavat|quarry|furniture|supply of|lease|rental|consult|architect|engineer(?:ing)? services|a/e|design services|survey|study|source list|prequalif|qualified supplier|panel|multi-use|supply arrangement|standing offer|\bidiq\b|\bmacc\b|matoc|satoc|job order|environmental|radio|antenna|fuel|tank|range\b|ammunition|cemeter|headstone|gravesite|software|laborator|new construction|construct new|housing development|playground|superintend|wharf|jetty|scaffold|lawn|bin wall|construction management|construction of (?:a )?new|new (?:facility|headquarters|building)|batter(?:y|ies)|multiple award|pool |shoring|breakwater|leach field|crawl space|training building|athletic|kiosk|x-?ray|scanner|sterili|^apn|advance notice|expression of interest|request for (?:information|solutions)|\brfso\b|condition reports|decommission|aids to navigation|cattle|grinding|fiber cable|border crossing|canal|hatchery|copy of",re.I)
FIT=re.compile(f.FIT.pattern+r"|renovat|replac|rehab|restor|chiller|elevator|floor|carpet|generator|bathroom|restroom|washroom|kitchen|upgrade|moderni|siding|gutter|ceiling|masonry|concrete|electric|sprinkler|alarm|lighting|panel board|switchgear|interior|exterior|office|building|facilit|quarters|dorm|barracks|water damage|rectification|maintenance|install",re.I)
f.TR=[(n,w+{'Heating and plumbing':'|chillers?|air handl\\w+|cooling|ahus?|rtus?','Lifts':'','Refurbishment':'|rehab\\w*|restor\\w*|remodel\\w*|floor\\w*|carpet\\w*|restrooms?|washrooms?|interior','Electrical':'|generators?|switchgear|power|lights?','Fire safety':'|sprinklers?'}.get(n,'')) for n,w in f.TR]
def case(s):
    s=' '.join(re.sub(r'(?<=\w)\ufffd(?=s\b)','’',html.unescape(s or '')).replace('\ufffd',' ').split()); L=re.sub('[^A-Za-z]','',s)
    if len(L)>3 and sum(c.isupper() for c in L)/len(L)>.7: s=re.sub(r"[A-Za-z][A-Za-z’']*",lambda m:m[0] if m[0].upper() in KEEP else m[0].lower() if m[0].lower() in('of','and','for','the','in','at','to','on','with','a','by') and m.start() else m[0].capitalize(),s)
    return s[:1].upper()+s[1:]
NOISE=re.compile(r'^(?:con|csc|it[tb]?|amend\w*\.?\s?\d*|rfp|rfq|ifb|solicitation|construction|z\d\w*|y\d\w*|(?:phase|stage) \w+|combined synopsis\S*|[\d\s.-]+|(?=\S*\d)[\w./&-]+)$',re.I)
def seg(s):
    """the part of a coded title that names the job"""
    s=re.sub(r'(?<=\w)_|_(?=\w)',' ',s or '')
    if '|' in s: P=[p.strip() for p in s.split('|') if p.strip() and not NOISE.match(p.strip())]; s=next((p for p in P if FIT.search(p)),P[0] if P else s)
    s=re.sub(r'\s*[-–,(]*\s*(?:request for (?:proposals?|quotes?|quotations?).*|\(?RF[PQ]\)?|(?<=\w )amend(?:ment|ed)?\s*#?\d*|\bIT[TBQ]\b)\s*$','',s,flags=re.I)
    s=re.sub(r'\(?\bPROJ(?:ECT)?\.? (?=[\w&-]*\d)[\w&-]+\)?\s*(?:BB)?\s*[-–:]?','',s,flags=re.I); s=re.sub(r'^\s*(?:(?:solicitation|NRM(?:-\w+)?|station|IT[TB]|request for proposals?|copy of)\s*[-–:]*\s*(?<=[\s-])|(?:solicitation|construction)\s*-\s*|(?:phase|stage) \d+\s*[-–]?\s+)(?=.{12})','',s,flags=re.I)
    P=[p for p in re.split(r'\s+[-–]+\s+',s) if p.strip() and not NOISE.match(p.strip())]; return ' - '.join(P) if P else s
def ustitle(s):
    st=None; s=' '.join(seg(s).split()); s=re.sub(r'^[A-Z]\w{0,3}\s?--+\s*','',s); m=re.match(r'^([A-Z]{2})[- ]+(?=[A-Z])',s)
    if m and m[1] in US and s[2] in '-': st=m[1]; s=s[m.end():]
    m=re.search(r'[-,–]\s*([A-Z]{2})\.?$',s)
    if not st and m and m[1] in US: st=m[1]
    s=re.sub(r'^(?:PN\s?#?\d+|PROJECT(?: NO\.?| #)?\s?[\d-]+|\d{3}-\d\d-\d+|[A-Z0-9]*\d[A-Z0-9-]{5,}|\d{4,}|FY\s?\d\d|\([^)]*\d[^)]*\))\s*[-–:|,]*\s*','',s,flags=re.I); s=re.sub(r'\s*[(\[][^)\]]*\d{3,}[^)\]]*[)\]]\s*$','',s)
    return case(s.strip(' -–|:,"')),st
def agency(d,s):
    if re.search(r'departmental|office of (?:the )?secretary|^office$',s or '',re.I): s=d
    s=case((s or d).split(' / ')[-1]); s=re.sub(r'^Dept\b\.?','Department',s); s=re.sub(r'^(.*), (Department|Office|Bureau) of(?: the)?$',r'\2 of \1',s); return re.sub(r'\bUs\b','US',s)
CORP=re.compile(r"^(.*?\b(?:L\.?L\.?C|INC(?:ORPORATED)?|CORP(?:ORATION)?|LTD|LIMITED|LLP|L\.?P|COMPANY|CO|JV|JOINT VENTURE|LT[ÉE]E|PTY)\b\.?(?:\s*(?:INC|LTD|LIMITED|LLC|LT[ÉE]E)\b\.?)?)(?=[\s,]|$)",re.I)
def firm(s):
    m=CORP.match(' '.join((s or '').split())); 
    if not m: return
    n=case(m[1]).rstrip('.,'); return re.sub(r'\b(Llc|Inc|Llp|Lp|Jv|Pty|Ltd|Corp|Limited|Incorporated)\b',lambda x:{'Llc':'LLC','Llp':'LLP','Lp':'LP','Jv':'JV','Limited':'Ltd','Incorporated':'Inc'}.get(x[0],x[0]),n)
def num(s):
    try: return float(re.sub(r'[^\d.]','',s or '') or 0)
    except ValueError: return 0
SET=[('8a|8\\(a','8(a) certified firms'),('service-?disabled','Service-disabled veteran-owned firms'),('hubzone','HUBZone firms'),('women','Women-owned small businesses'),('veteran','Veteran-owned small businesses'),('indian|buy indian','Indian-owned firms'),('partial','Part reserved for small businesses'),('small business','Small businesses only')]
RES=lambda:set(f.hidden()['tenders'])
now=lambda:D.datetime.now(D.timezone.utc)
def put(c,O,Wn,A,X,checked):
    def dump(o,p): json.dump(o,open(p+'.tmp','w'),ensure_ascii=False,separators=(',',':')); os.replace(p+'.tmp',p)
    O.sort(key=lambda o:D.datetime.fromisoformat(o['e'])); s=set(); O=[o for o in O if not((k:=(re.sub(r'\W','',o['t'].lower())[:40],o['r'])) in s or s.add(k))]
    for L in(Wn,A): L.sort(key=lambda w:w['p'],reverse=True)
    dump(dict(checked=checked,count=len(O),open=O,won=Wn[:200]),f'{f.H}/feed-{c}.json'); dump(dict(checked=checked,won=A[:400]),f'{f.H}/awards-{c}.json'); ids={i['id'] for i in O+Wn[:200]+A[:400]}; dump({k:v for k,v in X.items() if k in ids},f'{f.H}/details-{c}.json'); print(c,'open',len(O),'won',len(Wn[:200]),'awards',len(A[:400]),flush=True)
stamp=lambda p:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(os.path.getmtime(p)))
def us():
    res=RES(); n=now(); cut=(n-D.timedelta(days=60)).date().isoformat(); O,Wn,A,X={},[],[],{}
    for r in csv.DictReader(open(W+'us.csv',encoding='cp1252',errors='replace')):
        nc=r['NaicsCode'] or ''; cl=(r['ClassificationCode'] or '')[:2]; b=nc[:3] in('236','238') or nc[:4]=='5612' or cl in('Z1','Z2')
        aw=r['Type']=='Award Notice'
        if not(b or aw and nc[:4] in('5617','2371','3323','3334','3351')): continue
        if (r['PopCountry'] or 'USA') not in('USA','US','UNITED STATES') or r['State'] in('AP','AE'): continue
        t,st=ustitle(r['Title']); st=(r['PopState'] if r['PopState'] in US else None) or st or where((r['Title'] or '')+' . '+(r['Description'] or '')[:3000],US); bu=agency(r['Department/Ind.Agency'],r['Sub-Tier']); d=dict(desc=f.scope(re.sub(r'(?<=\w)\ufffd(?=s\b)','’',r['Description'] or '').replace('\ufffd',' ')))
        if len(t)<8: continue
        if aw:
            fm=firm(r['Awardee']); v=num(r['Award$']); dt=(r['AwardDate'] or '')[:10]
            if not fm or not 5000<=v<=5e7 or not cut<=dt<=n.date().isoformat(): continue
            o=dict(id=f.rid('us'+r['NoticeId']),t=t[:150],b=bu,v=round(v),f=fm,d=dt,p=r['PostedDate'],k=f.trade(t),r=US.get(st)); X[o['id']]=d; A.append(o)
            if b and v<=3e6 and FIT.search(t) and not UNFIT.search(t): Wn.append(o)
        elif r['Type'] in('Solicitation','Combined Synopsis/Solicitation') and r['Active']=='Yes' and len(r['ResponseDeadLine'] or '')>=16:
            try: e=D.datetime.fromisoformat(r['ResponseDeadLine'])
            except ValueError: continue
            if r['Link'] in res or e.tzinfo is None or e<n or (e-n).days>200 or UNFIT.search(t) or not FIT.search(t): continue
            sa=r['SetASide'] or ''; d['how']=next((w for p,w in SET if re.search(p,sa,re.I)),'Open to any firm'); m=re.search(r'between \$ ?([\d,]{5,}\d)(?:\.00)? (?:and|to) \$ ?([\d,]{5,}\d)',r['Description'] or ''); sz=f'${m[1]} to ${m[2]}' if m else None
            i=f.rid('us'+(r['Sol#'] or r['NoticeId'])); o=dict(id=i,t=t[:150],b=bu,v=None,s=sz,e=e.isoformat(),x=True,w=r['ResponseDeadLine'][:16],k=f.trade(t),r=US.get(st),p=r['PostedDate'])
            if i not in O or O[i]['p']<o['p']: O[i]=o; X[i]=d
    put('us',list(O.values()),Wn,A,X,stamp(W+'us.csv'))
def where(s,M):
    """state or province named in the text itself: 'City, XX', a zip code, or the full name. None when the text does not say, or names several"""
    a=[x for x in re.findall(r',\s*([A-Z]{2})\b\.?(?=\s*(?:\d{5}|[.,;)\s]|$))',s) if x in M]
    if a: return max(set(a),key=a.count)
    n={k for k,v in M.items() if re.search(rf'\b{v}\b(?! (?:street|st|ave|avenue|road|river))',s)}
    return n.pop() if len(n)==1 else None
def ca():
    res=RES(); n=now(); cut=(n-D.timedelta(days=90)).date().isoformat(); ET=ZoneInfo('America/Toronto'); O,Wn,A,X=[],[],[],{}
    def rows(p):
        it=csv.DictReader(open(W+p,encoding='utf-8-sig')); h={k.split('-')[0]+('F' if k.endswith('-fra') else ''):k for k in it.fieldnames}
        for r in it: yield lambda k,r=r:(r.get(h.get(k)) or '').strip()
    prov=lambda s:CA.get(s.upper()) or next((v for v in CA.values() if v.lower()==s.lower().replace('é','e')),None)
    tt=lambda s:case(re.sub(r'^(?:(?=[A-Z0-9_./-]*\d)[A-Z0-9_./-]{4,}|CSC)\s*[-–:|]*\s*','',re.sub(r'\s*[(\[][^)\]]*\d{3,}[^)\]]*[)\]]\s*$','',seg(s))).strip(' -–|:,'))
    for g in rows('ca.csv'):
        if '*CNST' not in g('procurementCategory') and not g('unspsc').lstrip('*').startswith('72'): continue
        t=tt(g('title')); c=g('tenderClosingDate')
        if len(c)<16 or re.search(r'[àèêôûç]|\b(des?|du|travaux|remplacement|réfection)\b',t,re.I) or UNFIT.search(t) or not FIT.search(t): continue
        e=D.datetime.fromisoformat(c).replace(tzinfo=ET)   # the file gives every closing time in Eastern time
        if e<n or (e-n).days>200 or g('noticeURL') in res: continue
        i=f.rid('ca'+g('referenceNumber')); rg=re.findall(r'\*([^*\n]+)',g('regionsOfDelivery')); rp=next((p for x in rg for p in CA.values() if p.lower() in x.lower()),None) or CA.get(where(g('title')+' . '+g('tenderDescription')[:3000],CA)) or (None if re.search('Public Works|National|Mounted|Correctional|Fisheries|Defence|Environment|Transport|Parks',g('contractingEntityName')) else prov(g('contractingEntityAddressProvince')))
        X[i]={k:v for k,v in dict(desc=f.scope(g('tenderDescription')),start=g('expectedContractStartDate')[:10],end=g('expectedContractEndDate')[:10],how='Open to any firm' if 'ompetitive' in g('procurementMethod') else '').items() if v}
        O.append(dict(id=i,t=t[:150],b=case(re.sub(r'\s+-\s+[A-Z]{2,}\s*$','',g('contractingEntityName'))),v=None,e=e.isoformat(),x=True,w=c[:16],z='ET',k=f.trade(t),r=rp,p=g('publicationDate')))
    for g in rows('ca_aw.csv'):
        cat=g('procurementCategory'); un=g('unspsc').lstrip('*')[:2]; dt=(g('contractAwardDate') or g('publicationDate'))[:10]; v=num(g('totalContractValue')) or num(g('contractAmount')); fm=firm(g('supplierLegalName')); t=tt(g('title'))
        if '*CNST' not in cat and un not in('72','30','40','76') or not fm or not 5000<=v<=5e7 or not cut<=dt<=n.date().isoformat() or g('contractCurrency') not in('CAD','') or len(t)<8: continue
        i=f.rid('ca'+g('referenceNumber')+fm); o=dict(id=i,t=t[:150],b=case(g('contractingEntityName')),v=round(v),f=fm,d=dt,p=g('publicationDate'),k=f.trade(t),r=CA.get(where(g('title')+' . '+g('awardDescription')[:2000],CA)))
        X[i]={k:v for k,v in dict(desc=f.scope(g('awardDescription')),start=g('contractStartDate')[:10],end=g('contractEndDate')[:10]).items() if v}; A.append(o)
        if v<=3e6 and FIT.search(t) and not UNFIT.search(t): Wn.append(o)
    put('ca',O,Wn,A,X,stamp(W+'ca.csv'))
def au():
    n=now(); O,Wn,A,X=[],[],[],{}; tz=ZoneInfo('Australia/Hobart')
    for r in json.load(open(W+'au.json')):
        T=r.get('tender') or {}; pa={p['id']:p for p in r.get('parties') or []}; bu=next((p['name'] for p in pa.values() if 'procuringEntity' in p.get('roles',[])),None)
        for c in r.get('contracts') or []:
            u=[i['classification']['id'] for i in c.get('items') or [] if i.get('classification')]; a=next((a for a in r.get('awards') or [] if a['id']==c.get('awardID')),{}); s=(a.get('suppliers') or [{}])[0]; fm=firm(s.get('name')); v=num((c.get('value') or {}).get('amount')); t=case(re.sub(r'^[\w/-]*\d[\w/-]*\s*[-–:]\s*','',c.get('description') or '')); dt=(c.get('dateSigned') or '')[:10]
            if not any(x.startswith(('72','7215','40','3017','3913')) for x in u) or not fm or not bu or not 5000<=v<=5e7 or len(t)<8: continue
            i=f.rid('au'+c['id']); pe=c.get('period') or {}; o=dict(id=i,t=t[:150],b=case(bu),v=round(v),f=fm,d=dt,p=r['date'],k=f.trade(t),r=AU.get((pa.get(s.get('id'),{}).get('address') or {}).get('region')))
            X[i]={k:v for k,v in dict(start=(pe.get('startDate') or '')[:10],end=(pe.get('endDate') or '')[:10],how=T.get('procurementMethodDetails')).items() if v}; A.append(o)
            if v<=3e6 and FIT.search(t) and not UNFIT.search(t): Wn.append(o)
    for t0 in json.load(open(W+'tas.json')):
        if not re.match(r'\d\d/',t0['c']): continue
        t=case(re.sub(r'\s*\([^)]*\d[^)]*\)\s*$','',t0['t'])); e=D.datetime.strptime(t0['c'],'%d/%m/%Y, at %I:%M %p').replace(tzinfo=tz)
        if 'https://www.tenders.tas.gov.au/OpenForBids/Details/'+t0['id'] in RES() or e<n or (e-n).days>200 or 'Building and' not in t0['k'] or re.search(r'superintend|highway|\broad|panel|bridge|source list|panel',t,re.I): continue
        i=f.rid('au'+t0['id']); X[i]=dict(desc=f.scope(t0['d']),how='Open to any firm'); O.append(dict(id=i,t=t[:150],b=t0['b'],v=None,e=e.isoformat(),x=True,w=e.strftime('%Y-%m-%dT%H:%M'),k=f.trade(t),r='Tasmania',p=t0['id']))
    seen=set(); Wn=[o for o in Wn if o['id'] not in seen and not seen.add(o['id'])]; seen=set(); A=[o for o in A if o['id'] not in seen and not seen.add(o['id'])]; put('au',O,Wn,A,X,stamp(W+'tas.json'))
def get(u,t=60): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=t)
def save(u,p,least):
    with get(u) as r,open(W+p+'.part','wb') as o:
        while b:=r.read(1<<20): o.write(b)
        want=int(r.headers.get('Content-Length') or 0)
    n=os.path.getsize(W+p+'.part')
    if n<least or want and n!=want: raise RuntimeError(f'{p} came down incomplete ({n} of {want})')
    os.replace(W+p+'.part',W+p)
def fetch(c):
    if c=='us':
        u='https://s3.amazonaws.com/falextracts/Contract%20Opportunities/datagov/ContractOpportunitiesFullCSV.csv'; r=urllib.request.urlopen(urllib.request.Request(u,method='HEAD',headers={'User-Agent':UA}),timeout=30); m=r.headers['Last-Modified']; mf=f.H+'/us.modified'
        if os.path.exists(mf) and open(mf).read()==m: return True
        save(u,'us.csv',10**8); open(mf,'w').write(m)
    elif c=='ca':
        y=now().year-(now().month<4); save('https://canadabuys.canada.ca/opendata/pub/openTenderNotice-ouvertAvisAppelOffres.csv','ca.csv',10**6); save(f'https://canadabuys.canada.ca/opendata/pub/{y}-{y+1}-awardNotice-avisAttribution.csv','ca_aw.csv',10**5)
    else:
        a=now()-D.timedelta(days=21); R=[]; u=f"https://api.tenders.gov.au/ocds/findByDates/contractPublished/{a:%Y-%m-%dT00:00:00Z}/{now():%Y-%m-%dT%H:%M:%SZ}"
        for _ in range(120):
            for n in range(4):
                try: d=json.load(get(u,90)); break
                except OSError:
                    if n==3: raise
                    time.sleep(10*(n+1))
            R+=[r for r in d.get('releases') or [] if any(str((i.get('classification') or {}).get('id','')).startswith(('72','40','3017','3913')) for c in r.get('contracts') or [] for i in c.get('items') or [])]; u=(d.get('links') or {}).get('next')
            if not u: break
            time.sleep(.6)
        json.dump(R,open(W+'au.json','w')); t=get('https://www.tenders.tas.gov.au/OpenForBids/List/Public/ClosingDate').read().decode('utf-8','replace'); L=[]; c0=None
        for m in re.finditer(r'<b>(Closes: ([^<]+)|Perpetually Open)</b>|Details/(\d+)">([^<]+)</a>.*?Category: ([^<]+)</li>.*?<td>([^<]+)</td>',t,re.S):
            if m[1]: c0=m[2]
            elif c0 and c0[:1].isdigit() and 'Building and' in m[5]:
                time.sleep(1); d=get('https://www.tenders.tas.gov.au/OpenForBids/Details/'+m[3]).read().decode('utf-8','replace'); d=re.sub(r'<(script|style).*?</\1>','',d,flags=re.S); x=html.unescape(re.sub(r'[ \t\r]+',' ',re.sub(r'<[^>]+>','\n',d))); x=re.search(r'\n\s*Description\s*\n(.*?)\n\s*(?:Location|Conditions for Participation|Opening Date)\s*\n',x,re.S); L.append(dict(id=m[3],t=html.unescape(m[4]).strip(),k=m[5].strip(),b=html.unescape(m[6]).strip(),c=c0.strip(),d=x[1].strip() if x else ''))
        json.dump(L,open(W+'tas.json','w'))
