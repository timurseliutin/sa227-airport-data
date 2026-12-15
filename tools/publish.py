"""Build the current and the next AIRAC cycle if missing, then write the manifests.

Two series, so an app only gets the data its texts describe:
  manifest.json     airports-<cycle>.json     US, Canada, Mexico              (app 1.0)
  manifest-v3.json  airports-v3-<cycle>.json  US, Canada, Mexico, Australia   (app 1.1 and later)

FAA posts NASR subscriber files 28 days before their effective date, so the
next cycle is normally available for the whole current cycle. The app downloads
both and switches to the next one on its effective date, even offline.
"""
import datetime as dt, hashlib, io, json, os, subprocess, sys, urllib.request, zipfile
import airac

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
WORK = os.path.join(ROOT, '.work')
UA = {'User-Agent': 'sa227-airport-data-build (github.com/timurseliutin/sa227-airport-data)'}
OA = 'https://davidmegginson.github.io/ourairports-data/'
KEEP = 4  # cycle files kept in dist/, per series
SERIES = (  # (manifest version, manifest file, cycle file pattern, build_db.py extra arguments)
    (2, 'manifest.json', 'airports-%s.json', []),
    (3, 'manifest-v3.json', 'airports-v3-%s.json', ['--au']),
)

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()

def oa_files():
    d = os.path.join(WORK, 'oa')
    if not os.path.exists(os.path.join(d, 'runways.csv')):
        os.makedirs(d, exist_ok=True)
        for n in ('airports.csv', 'runways.csv'):
            open(os.path.join(d, n), 'wb').write(get(OA + n))
    return d

def nasr_files(eff):
    d = os.path.join(WORK, 'nasr-' + eff.isoformat())
    if not os.path.exists(os.path.join(d, 'APT_RWY_END.csv')):
        try:
            data = get(airac.nasr_csv_url(eff))
        except Exception as e:
            print('NASR %s not available: %s' % (eff, e)); return None
        os.makedirs(d, exist_ok=True)
        zipfile.ZipFile(io.BytesIO(data)).extractall(d)
    return d

def entry(cyc, pat):
    p = os.path.join(DIST, pat % cyc)
    if not os.path.exists(p): return None
    b = open(p, 'rb').read(); m = json.loads(b)['meta']
    return {'cycle': cyc, 'eff': m['eff'], 'exp': m['exp'], 'file': os.path.basename(p),
            'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'counts': m['counts']}

def ensure(eff, today, pat, extra):
    cyc = airac.cycle_id(eff)
    if entry(cyc, pat): return True
    nd = nasr_files(eff)
    if not nd: return False
    out = os.path.join(DIST, pat % cyc)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_db.py'), '--nasr', nd, '--oa', oa_files(),
                        '--eff', eff.isoformat(), '--oa-date', today.isoformat(), '--out', out] + extra, cwd=os.path.join(ROOT, 'tools'))
    if r.returncode: raise SystemExit('build failed for cycle %s (%s)' % (cyc, pat))
    return True

def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    os.makedirs(DIST, exist_ok=True)
    cur = airac.cycle_start(today); nxt = cur + airac.STEP
    failed = []
    for v, man_name, pat, extra in SERIES:     # a failed series does not stop the others
        try:
            if not ensure(cur, today, pat, extra): raise SystemExit('current cycle %s not available from FAA' % airac.cycle_id(cur))
            ensure(nxt, today, pat, extra)  # optional: posted 28 days ahead
        except SystemExit as e:
            print('%s FAILED: %s' % (man_name, e)); failed.append(man_name); continue
        man = {'v': v, 'current': entry(airac.cycle_id(cur), pat), 'next': entry(airac.cycle_id(nxt), pat),
               'base': 'https://raw.githubusercontent.com/timurseliutin/sa227-airport-data/main/dist/'}
        old_p = os.path.join(DIST, man_name)
        old = json.load(open(old_p)) if os.path.exists(old_p) else {}
        if {k: old.get(k) for k in ('current', 'next')} != {k: man[k] for k in ('current', 'next')}:
            man['updated'] = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
            json.dump(man, open(old_p, 'w'), indent=1)
            print(man_name, 'updated:', man['current']['cycle'], man['next'] and man['next']['cycle'])
        else:
            print(man_name, 'unchanged')
        prefix, suffix = pat.split('%s')
        files = sorted(f for f in os.listdir(DIST) if f.startswith(prefix) and f.endswith(suffix)
                       and f[len(prefix):len(f) - len(suffix)].isdigit())
        keep = {man['current']['file']} | ({man['next']['file']} if man['next'] else set())
        for f in files[:-KEEP]:
            if f not in keep: os.remove(os.path.join(DIST, f))
    if failed: raise SystemExit('failed: ' + ', '.join(failed))

if __name__ == '__main__':
    main()
