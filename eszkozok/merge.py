#!/usr/bin/env python3
"""A _bookdown.yml sorrendje szerint egyetlen markdown fájllá fűzi a fejezeteket.
Az index.Rmd YAML fejlécét eltávolítja, a (PART)/(APPENDIX) jelöléseket
rendes címsorrá alakítja, a fejezetcímeket pedig eggyel lejjebb tolja,
hogy a részcímek legyenek a legfelső szinten."""
import re, sys, io, os

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

# --szerkesztoi: a belső, munkapéldány – benne maradnak a szerkesztői
# megjegyzések és a csak a szerkesztőnek szóló fejezetek.
# Alapértelmezés: OLVASÓI változat (ezt kérte a 2026. 08. 23-i korrektúra).
SZERKESZTOI = '--szerkesztoi' in sys.argv
# Csak a szerkesztői változatban szereplő fejezetek:
CSAK_SZERKESZTOI = {
    '04-05-tovabbi-adatbazisok.Rmd',
    '90-03-forrasjegyzek.Rmd',
    '90-04-szerzoknek.Rmd',
    '90-05-allapot.Rmd',
}


def szerkesztoi_dobozok_ki(txt):
    """A ::: {.szerkesztoi} ... ::: blokkok eltávolítása."""
    ki, sorok, benne = [], txt.split('\n'), False
    for sor in sorok:
        if not benne and re.match(r'^::: *\{\.szerkesztoi\}', sor):
            benne = True
            continue
        if benne:
            if sor.strip() == ':::':
                benne = False
            continue
        ki.append(sor)
    return '\n'.join(ki)

files = []
with open('_bookdown.yml', encoding='utf-8') as fh:
    inlist = False
    for line in fh:
        if line.startswith('rmd_files:'):
            inlist = True; continue
        if inlist:
            m = re.match(r'\s+-\s+(\S+)', line)
            if m: files.append(m.group(1))
            elif line.strip() and not line.startswith(' '): break

def index_fejlec(kulcs, tartalek):
    """Egy mező kiolvasása az index.Rmd YAML fejlécéből.

    A cím, az alcím, a szerkesztő és a verzió EGYETLEN helyen, az index.Rmd-ben
    van karbantartva – itt csak átvesszük. (Korábban ez a fejléc külön be volt
    ide írva, és a kettő szétcsúszott: az alcím az index.Rmd-ben már javítva
    volt, a kimenetben viszont a régi szöveg maradt.)
    """
    try:
        txt = io.open('index.Rmd', encoding='utf-8').read()
    except IOError:
        return tartalek
    m = re.match(r'^---\n(.*?)\n---', txt, re.S)
    if not m:
        return tartalek
    m2 = re.search(r'^%s:\s*"?(.*?)"?\s*$' % re.escape(kulcs), m.group(1), re.M)
    return m2.group(1) if m2 else tartalek


out = io.StringIO()
# A címet és a nyelvet YAML-fejlécként írjuk ki, nem parancssori --metadata-ként:
# így az ékezetek biztosan UTF-8-ként jutnak el a pandochoz.
out.write("---\n"
          'title: "%s"\n' % index_fejlec(
              'title', 'Digitális kutatásmódszertan történészeknek')
          + 'subtitle: "%s"\n' % index_fejlec(
              'subtitle', 'Online tankönyv történelem szakos hallgatóknak')
          + 'author: "%s"\n' % index_fejlec(
              'author', 'Szerkesztette: Ring Orsolya')
          + 'date: "%s"\n' % index_fejlec('date', 'v0.1 – 2026. augusztus')
          + "lang: hu\n"
          'toc-title: "Tartalomjegyzék"\n'
          "---\n\n")
for f in files:
    if not SZERKESZTOI and f in CSAK_SZERKESZTOI:
        continue
    if not os.path.exists(f):
        sys.stderr.write(f"HIÁNYZIK: {f}\n"); continue
    txt = open(f, encoding='utf-8').read()
    txt = re.sub(r'\A---\n.*?\n---\n', '', txt, flags=re.S)      # YAML fejléc
    txt = re.sub(r'^# \(PART\)\s*(.+?)\s*\{-\}\s*$',
                 lambda m: f"# {m.group(1)} {{-}}", txt, flags=re.M)
    txt = re.sub(r'^# \(APPENDIX\)\s*(.+?)\s*\{-\}\s*$',
                 lambda m: f"# {m.group(1)} {{-}}", txt, flags=re.M)
    if not SZERKESZTOI:
        txt = szerkesztoi_dobozok_ki(txt)
        txt = re.sub(r'\n{3,}', '\n\n', txt)
    out.write(txt.rstrip() + "\n\n")
sys.stdout.write(out.getvalue())
