# -*- coding: utf-8 -*-
"""90-01-glosszarium.Rmd generálása a fejezetek 'Kulcsfogalmak' szakaszaiból."""
import io, os, re, unicodedata

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_FILES = {'index.Rmd','00-hasznalati-utmutato.Rmd'}

def files():
    yml = io.open(os.path.join(HERE,'_bookdown.yml'), encoding='utf-8').read()
    out=[]
    for line in yml.splitlines():
        m = re.match(r'\s*-\s+(\S+\.Rmd)\s*$', line)
        if m: out.append(m.group(1))
    return out

def chapter_title(text):
    m = re.search(r'^#\s+(.+?)\s*\{#([\w-]+)\}', text, re.M)
    if not m: return None
    return m.group(1).strip(), m.group(2)

entries = {}   # term -> list of (definition, title, anchor)
for f in files():
    if f in SKIP_FILES or '-part-' in f or f.startswith('90-'): continue
    path = os.path.join(HERE, f)
    if not os.path.exists(path): continue
    t = io.open(path, encoding='utf-8').read()
    ct = chapter_title(t)
    if not ct: continue
    title, anchor = ct
    m = re.search(r'^## Kulcsfogalmak\s*$(.*?)(?=^## |\Z)', t, re.M|re.S)
    if not m: continue
    block = m.group(1)
    for em in re.finditer(r'^\*\*(.+?)\*\*\s+–\s+(.+?)(?=\n\s*\n|\Z)', block, re.M|re.S):
        term = em.group(1).strip()
        definition = ' '.join(em.group(2).split())
        entries.setdefault(term, []).append((definition, title, anchor))

def sortkey(s):
    s = s.lower()
    n = unicodedata.normalize('NFD', s)
    n = ''.join(c for c in n if not unicodedata.combining(c))
    return (n, s)

out = []
out.append('# Szószedet {#szoszedet}\n')
out.append('A szószedet a fejezetek „Kulcsfogalmak” szakaszaiból épül fel, automatikusan. Minden tétel mellett feltüntetjük, melyik fejezetben vezettük be.\n')
out.append('::: {.szerkesztoi}\n[Szerkesztői megjegyzés]{.cimke}\nA szószedet a v0.1-ben a fejezetek kulcsfogalom-listáiból generált gyűjtés. Ahol ugyanaz a fogalom több fejezetben is szerepel, a definíciók egymás alatt olvashatók – ezek egységesítése a szerkesztés következő körének feladata.\n:::\n')

cur = None
for term in sorted(entries, key=lambda x: sortkey(x)):
    first = sortkey(term)[0][:1].upper() or '#'
    if first != cur:
        cur = first
        out.append('\n## %s {-}\n' % cur)
    out.append('**%s**\n' % term)
    for definition, title, anchor in entries[term]:
        out.append(': %s *(→ [%s](#%s))*\n' % (definition, title, anchor))

io.open(os.path.join(HERE,'90-01-glosszarium.Rmd'),'w',encoding='utf-8').write('\n'.join(out)+'\n')
print('90-01-glosszarium.Rmd kész – %d fogalom' % len(entries))
