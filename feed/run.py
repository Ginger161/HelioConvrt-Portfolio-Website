"""One refresh of every country's contracts into the folder given.  python feed/run.py FOLDER
UK every run, Canada every 2 hours, Australia every 6, the US when its daily file changes."""
import json, os, re, sys, time, datetime as D
os.environ['WORK'] = H = os.path.abspath(sys.argv[1]); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed, world
def age(c):
    try: return (D.datetime.now(D.timezone.utc) - D.datetime.fromisoformat(feed.load(f'{H}/feed-{c}.json', {})['checked'].replace('Z', '+00:00'))).total_seconds() / 3600
    except (KeyError, ValueError): return 1e9
def uk():
    S = feed.load(H + '/state.json', None)
    print('uk', feed.poll(S))
    S = feed.load(H + '/state.json', S); today = D.date.today().isoformat(); old = (D.date.today() - D.timedelta(days=90)).isoformat()
    S['open'] = {k: v for k, v in S['open'].items() if v['end'][:10] >= today}
    for part in ('won', 'awards'): S[part] = {k: v for k, v in S.get(part, {}).items() if v['date'] >= old}
    for v in S['open'].values(): v['det'] = v.get('det') or dict(desc=feed.scope(v.get('desc'))); v.pop('desc', None)
    h = feed.hidden(); plain = lambda s: re.sub(r'\W|limited|ltd', '', str(s).lower()); firms = {plain(f) for f in h['firms']}
    S['open'] = {k: v for k, v in S['open'].items() if v.get('url') not in h['tenders']}
    for part in ('won', 'awards'): S[part] = {k: v for k, v in S[part].items() if plain(v['firm']) not in firms and plain(feed.nice(v['firm'])) not in firms}
    json.dump(S, open(H + '/state.json', 'w'), ensure_ascii=False)
def us():
    if world.fetch('us') is True:
        for kind in ('feed', 'awards'):
            p = f'{H}/{kind}-us.json'; d = json.load(open(p)); d['checked'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()); json.dump(d, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
        return print('us unchanged')
    try: world.us()
    except Exception: os.remove(H + '/us.modified'); raise   # read the file again next time
def ca(): world.fetch('ca'); world.ca()
def au(): world.fetch('au'); world.au()
bad = []
for name, job, due in (('uk', uk, True), ('us', us, True), ('ca', ca, age('ca') > 2), ('au', au, age('au') > 6)):
    if not due: continue
    try: job()
    except Exception as e: bad.append(name); print(name, 'failed, keeping the last good copy:', repr(e)[:200])
for kind in ('feed', 'awards'): open(f'{H}/{kind}-all.json', 'wb').write(feed.every(kind))
n = 0
for c in ('gb', 'us', 'ca', 'au'):
    d = f'{H}/d/{c}'; os.makedirs(d, exist_ok=True); X = feed.load(f"{H}/details{'' if c == 'gb' else '-' + c}.json", {}); n += len(X)
    for f in os.listdir(d):
        if f[:-5] not in X: os.remove(f'{d}/{f}')
    for k, v in X.items(): json.dump(v, open(f'{d}/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('details', n, 'failed', bad)
sys.exit(1 if len(bad) == 4 else 0)
