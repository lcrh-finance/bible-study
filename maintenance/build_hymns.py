"""Build hymns/sdah.json and hymns/nzk.json from the downloaded Advent Hymnals data (read as text only).
SDAH words are kept only for hymns whose text also appears in a hymnal published before 1929
(Christ in Song 1908, Hymns and Tunes 1876/1869, Hymns for God's Peculiar People 1849, Millennial Harp 1843),
and only the stanzas that match that older text closely."""
import os, re, json, sys, glob, unicodedata
D = '/tmp/dl'
OUT = sys.argv[1:]

def md_files(root):
    for p in sorted(glob.glob(os.path.join(D, root, '**', '*.md'), recursive=True)):
        if '01.indices' in p or os.path.basename(p) in ('index.md', 'README.md'):
            continue
        yield p

def parse(p):
    s = open(p, encoding='utf-8', errors='replace').read()
    m = re.search(r'title: \|\s*\n\s*(.+)', s) or re.search(r'title: (.+)', s)
    title = m.group(1).strip() if m else ''
    b = re.search(r'```txt\n(.*?)```', s, re.S)
    body = b.group(1) if b else ''
    return title, body

def stanzas(body):
    body = re.sub(r'\^[^^]*\^', '', body)           # meter marks
    body = body.replace('==', '').replace('~~', '')     # highlight marks
    paras = [x.strip('\n') for x in re.split(r'\n\s*\n', body) if x.strip()]
    out = []; pend = None
    for para in paras:
        lines = [l.rstrip() for l in para.split('\n') if l.strip()]
        if not lines:
            continue
        first = lines[0].strip()
        m = re.match(r'^(\d+)\.?\s*(.*)$', first)
        lab = None
        if m:
            lab = m.group(1); rest = m.group(2).strip()
            lines = ([rest] if rest else []) + lines[1:]
        elif re.match(r'^(refrain|chorus)\s*:?\s*$', first, re.I):
            lab = 'Refrain'; lines = lines[1:]
        elif re.match(r'^(refrain|chorus)\s*:', first, re.I):
            lab = 'Refrain'; lines = [re.sub(r'^(refrain|chorus)\s*:\s*', '', first, flags=re.I)] + lines[1:]
        if not lines:
            pend = lab; continue
        if lab is None and pend:
            lab, pend = pend, None
        if lab is None and out:                        # continuation of previous stanza
            out[-1][1] += '\n' + '\n'.join(l.strip() for l in lines); continue
        out.append([lab or str(len(out) + 1), '\n'.join(l.strip() for l in lines)])
    return out

def norm(t):
    t = unicodedata.normalize('NFKD', t).replace('’', "'")
    return re.sub(r'[^a-z ]', ' ', t.lower())

def words(t):
    return [w for w in norm(t).split() if len(w) > 2]

def key(t, n=4):
    w = norm(t).split()
    return ' '.join(w[:n])

# ---------- older (pre-1929) hymnals ----------
OLD = [('christ-in-song-v4', 'Christ in Song (1908)'), ('hymns-and-tunes-1876-csycms', 'Hymns and Tunes (1876)'),
       ('hymns-and-tunes-1869-csycms', 'Hymns and Tunes (1869)'), ('Hymns-for-Gods-Peculiar-People-v4', "Hymns for God's Peculiar People (1849)"),
       ('millenial-harp-v4', 'Millennial Harp (1843)')]
old = []
for root, name in OLD:
    for p in md_files(root):
        t, b = parse(p)
        st = stanzas(b)
        if not st:
            continue
        txt = '\n'.join(x[1] for x in st)
        num = re.match(r'\s*(\d+)', t)
        old.append(dict(src=name, num=num.group(1).lstrip('0') if num else '', first=key(st[0][1]), first6=key(st[0][1], 6), vocab=set(words(txt)),
                        lines=set(norm(l).strip() for l in txt.split('\n') if l.strip())))
byfirst = {}
for o in old:
    byfirst.setdefault(key(o['first'], 3), []).append(o)
print('older hymns parsed:', len(old))

# ---------- SDA Hymnal (1985) ----------
site = os.popen('cd /tmp/dl/site && git ls-tree -r --name-only HEAD').read().split('\n')
slug = {}
for p in site:
    m = re.match(r'seventh-day-adventist-hymnal/(hymn-(\d+)-[^/]+)/index\.html$', p)
    if m:
        slug[int(m.group(2))] = m.group(1)
sd = []; pdn = 0; partial = 0
for p in md_files('sdah4'):
    t, b = parse(p)
    m = re.match(r'(\d+)\.\s*(.+?)\s*-\s*Seventh Day Adventist Hymnal', t)
    if not m:
        continue
    n, title = int(m.group(1)), m.group(2).strip().replace('`', '’').replace('Migthy', 'Mighty').replace('Jehova’s', 'Jehovah’s')
    st = stanzas(b)
    e = dict(n=n, t=title, u=slug.get(n, ''))
    if st:
        cands = byfirst.get(key(st[0][1], 3), [])
        w0 = words(st[0][1]); good = []
        for o in cands:
            sc = sum(1 for x in w0 if x in o['vocab']) / max(1, len(w0))
            if sc >= 0.7:
                good.append((sc, o))
        if good:
            good.sort(key=lambda z: -z[0]); best = good[0][1]
            vocab = set().union(*[o['vocab'] for _, o in good])
            keep = []; om = 0; seen_ref = set(); miss = []
            for lab, txt in st:
                if lab == 'Refrain':
                    if txt in seen_ref:
                        continue
                    seen_ref.add(txt)
                w = words(txt)
                sc = sum(1 for x in w if x in vocab) / max(1, len(w))
                if sc >= 0.75:
                    keep.append([lab, txt]); vocab |= set(w)
                else:
                    om += 1; miss.append(lab)
            if keep:
                e.update(s=keep, src=f"{best['src']}{', no. ' + best['num'] if best['num'] else ''}")
                if om:
                    e['om'] = [m for m in miss if m != 'Refrain'] or ['refrain']; partial += 1
                pdn += 1
    sd.append(e)
sd.sort(key=lambda x: x['n'])
print('SDAH hymns:', len(sd), 'with words:', pdn, 'partial:', partial, 'missing slugs:', sum(1 for x in sd if not x['u']))

# ---------- Nyimbo za Kristo (index only) ----------
nz = []
for p in md_files('adventHymnals_nyimbo-za-kristo-v4'):
    t, b = parse(p)
    m = re.match(r'(\d+[a-z]?)\.\s*(.+?)\s*-\s*Nyimbo Za Kristo', t, re.I)
    if not m:
        continue
    num, title = m.group(1).lstrip('0'), m.group(2).strip()
    title = re.sub(r'\s+,', ',', title)
    sl = re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode().lower()).strip('-')
    nz.append(dict(n=num, t=title, u=f'hymn-{num}-{sl}'))
def nk(x):
    m = re.match(r'(\d+)([a-z]?)', x['n']); return (int(m.group(1)), m.group(2))
nz.sort(key=nk)
print('NZK:', len(nz), nz[:3], nz[8])

for o in OUT:
    os.makedirs(os.path.join(o, 'hymns'), exist_ok=True)
    json.dump(sd, open(os.path.join(o, 'hymns', 'sdah.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(nz, open(os.path.join(o, 'hymns', 'nzk.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
