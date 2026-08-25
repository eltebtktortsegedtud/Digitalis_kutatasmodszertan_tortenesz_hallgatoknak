#!/usr/bin/env python3
"""Előállítja a 90-05-allapot.Rmd függeléket: fejezetenkénti készültségi állapot.
Futtatás: python3 eszkozok/allapot.py"""
import re, glob, os, io

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

REQ = ["Miről szól ez a fejezet?", "Tanulási célok", "Bevezetés", "Esettanulmány",
       "Önellenőrző kérdések", "Összefoglalás", "Kulcsfogalmak",
       "Felhasznált és ajánlott irodalom", "Linkek és eszközök"]
# A rész-elválasztó és a függelékfájlok kimaradnak. Pontos fájlnévre szűrünk,
# nem előtagra – így egy új fejezet (pl. 04-00b-…) nem esik ki véletlenül.
SKIP_FILES = {
    'index.Rmd', '00-hasznalati-utmutato.Rmd',
    '01-00-part-alapok.Rmd', '02-00-part-szakirodalom.Rmd',
    '03-00-part-forras.Rmd', '04-00-part-adat.Rmd',
    '05-00-part-tovabbi.Rmd', '90-00-part-fuggelek.Rmd',
}
SKIP_PREFIX = ('90-',)

rows = []
for f in sorted(glob.glob('*.Rmd')):
    if f in SKIP_FILES or f.startswith(SKIP_PREFIX):
        continue
    t = open(f, encoding='utf-8').read()
    m = re.search(r'^# (.+)$', t, re.M)
    if not m:
        continue
    title = re.sub(r'\s*\{.*?\}\s*$', '', m.group(1)).strip()
    if title.startswith(('(PART)', '(APPENDIX)')):
        continue
    anchor = ''
    am = re.search(r'^# .*\{#([A-Za-z0-9_-]+)', t, re.M)
    if am:
        anchor = am.group(1)
    secs = set(re.findall(r'^## (.+?)\s*(?:\{.*\})?\s*$', t, re.M))
    missing = [s for s in REQ if s not in secs]
    if "Esettanulmány" in secs:
        blk = re.search(r'^## Esettanulmány\s*$(.*?)(^## |\Z)', t, re.M | re.S)
        if blk and '.esettanulmany' not in blk.group(1):
            missing.append("Esettanulmány (csak jelölve)")
    rows.append(dict(
        title=title, anchor=anchor, file=f,
        words=len(t.split()),
        boxes=len(re.findall(r'^::: \{\.box', t, re.M)),
        tasks=len(re.findall(r'\{\.box \.feladat\}', t)),
        images=len(re.findall(r'!\[\]\(images/', t)),
        holes=len(re.findall(r'KÉP HELYE', t)),
        editorial=len(re.findall(r'^::: \{\.szerkesztoi\}', t, re.M)),
        missing=missing,
        stub='kidolgozás alatt' in title.lower(),
    ))

def status(r):
    if r['stub']:
        return "vázlat"
    if not r['missing'] and not r['holes']:
        return "kész"
    return "kiegészítendő"

out = io.StringIO()
out.write("# A kötet állapota {#allapot}\n\n")
out.write("Ez a függelék **automatikusan generált**: az "
          "`eszkozok/allapot.py` szkript állítja elő a fejezetfájlokból. "
          "Ha egy fejezet módosul, futtassa újra a szkriptet.\n\n")
out.write("A *Szerzőkalauz* szerint egy kész fejezet kilenc szekcióból áll, "
          "terjedelme kb. 3000–5000 szó, és gyakorlati fejezetben 4–8 "
          "képernyőképet tartalmaz.\n\n")

done = [r for r in rows if status(r) == 'kész']
part = [r for r in rows if status(r) == 'kiegészítendő']
stub = [r for r in rows if status(r) == 'vázlat']

out.write("## Összesítés {-}\n\n")
out.write("| Állapot | Fejezet | Szó |\n|---|---:|---:|\n")
out.write(f"| **Kész** (minden szekció megvan) | {len(done)} | {sum(r['words'] for r in done):,} |\n".replace(',', ' '))
out.write(f"| **Kiegészítendő** (van hiányzó szekció vagy kép) | {len(part)} | {sum(r['words'] for r in part):,} |\n".replace(',', ' '))
out.write(f"| **Vázlat** (nincs hozzá kézirat) | {len(stub)} | {sum(r['words'] for r in stub):,} |\n".replace(',', ' '))
out.write(f"| **Összesen** | {len(rows)} | {sum(r['words'] for r in rows):,} |\n\n".replace(',', ' '))

out.write("## Fejezetenkénti bontás {-}\n\n")
out.write("| Fejezet | Állapot | Szó | Doboz | Feladat | Kép | Hiányzó kép | Szerk. jelzés |\n")
out.write("|---|---|---:|---:|---:|---:|---:|---:|\n")
for r in rows:
    name = f"[{r['title']}](#{r['anchor']})" if r['anchor'] else r['title']
    out.write(f"| {name} | {status(r)} | {r['words']} | {r['boxes']} | "
              f"{r['tasks']} | {r['images']} | {r['holes'] or '–'} | "
              f"{r['editorial'] or '–'} |\n")

out.write("\n## Mi hiányzik fejezetenként? {-}\n\n")
any_missing = False
for r in rows:
    if not r['missing']:
        continue
    any_missing = True
    name = f"[{r['title']}](#{r['anchor']})" if r['anchor'] else r['title']
    out.write(f"**{name}** – hiányzó szekció: {', '.join(r['missing'])}")
    if r['holes']:
        out.write(f"; pótlandó képek: {r['holes']} db")
    out.write("\n\n")
if not any_missing:
    out.write("Minden fejezet tartalmazza az előírt szekciókat.\n\n")

out.write("## Pótlandó képanyag {-}\n\n")
holes = [r for r in rows if r['holes']]
if holes:
    out.write("| Fejezet | Hiányzó képek |\n|---|---:|\n")
    for r in holes:
        name = f"[{r['title']}](#{r['anchor']})" if r['anchor'] else r['title']
        out.write(f"| {name} | {r['holes']} |\n")
    out.write(f"\nÖsszesen **{sum(r['holes'] for r in holes)} képernyőkép** pótlása szükséges. "
              "A szövegben `[KÉP HELYE: …]` jelöléssel szerepelnek.\n")
else:
    out.write("Nincs pótlandó kép.\n")

open('90-05-allapot.Rmd', 'w', encoding='utf-8').write(out.getvalue())
print(f"90-05-allapot.Rmd kész – {len(rows)} fejezet "
      f"(kész: {len(done)}, kiegészítendő: {len(part)}, vázlat: {len(stub)})")
