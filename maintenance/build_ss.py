"""Merge one quarter's data module into the app's Sabbath School data files.

Usage: python3 -I build_ss.py quarters/2027-01.py OUTDIR [OUTDIR ...]
Each OUTDIR is a folder holding bible.json and ss/ (the repo root, and the artifact copy).
Writes ss/answers.json, ss/summaries.json and ss/mission.json, keeping the latest
KEEP quarters and dropping mission entries more than 200 days old.
"""
import json, re, os, sys, importlib.util, datetime

KEEP = 2
mod_path, outs = sys.argv[1], sys.argv[2:]
spec = importlib.util.spec_from_file_location('quarter', mod_path)
Qm = importlib.util.module_from_spec(spec); spec.loader.exec_module(Qm)
assert re.fullmatch(r'\d{4}-0[1-4]', Qm.Q), Qm.Q

bad = []


def resolver(B):
    names = [b[0] for b in B]
    norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
    ALIAS = {'psalm': 'Psalms', 'songofsongs': 'Song of Solomon'}
    SINGLE = {i for i, b in enumerate(B) if len(b[1]) == 1}

    def ref(r):
        m = re.match(r'^(.+?)\s+(\d+)(?:[:.](\d+))?', r)
        if not m:
            bad.append(r); return None
        k = norm(m.group(1)); k = norm(ALIAS.get(k, '')) or k
        b = next((i for i, n in enumerate(names) if norm(n) == k), None)
        if b is None:
            bad.append(r); return None
        c, v = int(m.group(2)), int(m.group(3)) if m.group(3) else 0
        if b in SINGLE and not m.group(3):
            c, v = 1, int(m.group(2))
        if c > len(B[b][1]) or v > len(B[b][1][c - 1]):
            bad.append(r); return None
        e = v
        m2 = re.match(r'^.+?\s+\d+[:.]\d+\s*[-–]\s*(\d+)\s*$', r)
        if m2 and v:
            e = min(int(m2.group(1)), len(B[b][1][c - 1]))
        return [r, b, c, v, e]
    return ref


def load(p, default):
    try:
        d = json.load(open(p, encoding='utf-8'))
    except FileNotFoundError:
        return default
    if 'quarter' in d and 'quarters' not in d:  # old single-quarter format
        d = {'quarters': {d['quarter']: {k: v for k, v in d.items() if k != 'quarter'}}}
    return d


def prune(d):
    ks = sorted(d['quarters'])
    for k in ks[:-KEEP]:
        del d['quarters'][k]
    return d


for out in outs:
    B = json.load(open(os.path.join(out, 'bible.json'), encoding='utf-8'))
    ref = resolver(B)
    os.makedirs(os.path.join(out, 'ss'), exist_ok=True)
    pa, ps, pm = (os.path.join(out, 'ss', f) for f in ('answers.json', 'summaries.json', 'mission.json'))

    if getattr(Qm, 'L', None):
        A = load(pa, {'quarters': {}})
        lessons = {}
        for n, L in Qm.L.items():
            days = {str(d): [{'q': q['q'], 'a': q['a'], 'r': [x for x in map(ref, q['refs']) if x], 'x': 1 if q.get('extra') else 0}
                             for q in qs] for d, qs in L['days'].items()}
            lessons[str(n)] = {'title': L['title'], 'memory': ref(L['memory']), 'days': days}
        A['quarters'][Qm.Q] = {'title': Qm.TITLE, 'lessons': lessons}
        json.dump(prune(A), open(pa, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    if getattr(Qm, 'W', None) or getattr(Qm, 'STORIES', None):
        S = load(ps, {'quarters': {}})
        weeks = {}
        for n, w in (getattr(Qm, 'W', {}) or {}).items():
            L = dict(w['lesson']); L['memory'] = ref(L['memory']); L['texts'] = [x for x in map(ref, L['texts']) if x]
            weeks[str(n)] = {'lesson': L}
        stories = {}
        for k, st in (getattr(Qm, 'STORIES', {}) or {}).items():
            st = dict(st)
            if st.get('verse'):
                st['verse'] = ref(st['verse'])
            stories[k] = st
        S['quarters'][Qm.Q] = {'title': Qm.TITLE, 'weeks': weeks, 'stories': stories, 'missionInfo': getattr(Qm, 'MINFO', None)}
        json.dump(prune(S), open(ps, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    M = load(pm, {}) if os.path.exists(pm) else {}
    M.update(getattr(Qm, 'MISSION', {}) or {})
    cut = (datetime.date.today() - datetime.timedelta(days=200)).isoformat()
    M = dict(sorted((k, v) for k, v in M.items() if k >= cut))
    json.dump(M, open(pm, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    print(out, '| answers lessons', len(getattr(Qm, 'L', {}) or {}), '| summary weeks', len(getattr(Qm, 'W', {}) or {}),
          '| mission entries', len(M))

if bad:
    print('UNRESOLVED REFERENCES:', sorted(set(bad))); sys.exit(1)
