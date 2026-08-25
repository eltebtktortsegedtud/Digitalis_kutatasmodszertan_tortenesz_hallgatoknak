# -*- coding: utf-8 -*-
"""90-02-linkgyujtemeny.Rmd generálása a fejezetek 'Linkek és eszközök' szakaszaiból."""
import io, os, re, unicodedata

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def files():
    yml = io.open(os.path.join(HERE,'_bookdown.yml'), encoding='utf-8').read()
    return [m.group(1) for m in re.finditer(r'^\s*-\s+(\S+\.Rmd)\s*$', yml, re.M)]

rows = {}   # (name, url) -> {'chapters': [(title,anchor)], 'dates': set}
for f in files():
    if '-part-' in f or f.startswith('90-') or f == 'index.Rmd': continue
    path = os.path.join(HERE, f)
    if not os.path.exists(path): continue
    t = io.open(path, encoding='utf-8').read()
    m = re.search(r'^#\s+(.+?)\s*\{#([\w-]+)\}', t, re.M)
    if not m: continue
    title, anchor = m.group(1).strip(), m.group(2)
    sec = re.search(r'^## Linkek és eszközök\s*$(.*?)(?=^## |\Z)', t, re.M|re.S)
    if not sec: continue
    for line in sec.group(1).splitlines():
        line = line.strip()
        if not line.startswith('- '): continue
        parts = [p.strip() for p in line[2:].split(' – ')]
        name = parts[0]
        url = ''
        date = ''
        for p in parts[1:]:
            u = re.match(r'^<(https?://[^>]+)>$', p)
            if u: url = u.group(1)
            elif p.startswith('elérve'):
                date = p.split(':',1)[1].strip() if ':' in p else ''
        if not url: continue
        key = (name, url)
        r = rows.setdefault(key, {'ch': [], 'dates': set()})
        if (title, anchor) not in r['ch']: r['ch'].append((title, anchor))
        if date: r['dates'].add(date)

def sortkey(s):
    n = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in n if not unicodedata.combining(c))

out = ['# Linkgyűjtemény {#linkgyujtemeny}\n',
       'A könyvben hivatkozott online eszközök és felületek gyűjteménye, a fejezetek „Linkek és eszközök” szakaszai alapján. A webes tartalmak változnak: minden tétel mellett szerepel az elérés dátuma.\n',
       '| Eszköz / oldal | URL | Hol szerepel | Elérve |',
       '|---|---|---|---|']
for (name, url) in sorted(rows, key=lambda k: (sortkey(k[0]), k[1])):
    r = rows[(name, url)]
    ch = ', '.join('[%s](#%s)' % (t,a) for t,a in r['ch'])
    d = ', '.join(sorted(r['dates']))
    out.append('| %s | <%s> | %s | %s |' % (name, url, ch, d))
out.append('')
io.open(os.path.join(HERE,'90-02-linkgyujtemeny.Rmd'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
print('90-02-linkgyujtemeny.Rmd kész – %d link' % len(rows))
