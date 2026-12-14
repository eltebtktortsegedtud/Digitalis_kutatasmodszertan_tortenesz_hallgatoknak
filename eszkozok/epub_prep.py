# -*- coding: utf-8 -*-
"""A közös Markdown átalakítása EPUB-kimenethez, és a képek kicsinyítése.

    python3 eszkozok/epub_prep.py BE.md KI.md KEPMAPPA META.yaml

Amit csinál:

  1. A 12 beágyazott interaktív blokkot (`<!-- INTERAKTIV KEZDET -->` …
     `<!-- INTERAKTIV VEG -->`) eltávolítja: e-könyvolvasóban nem fut a
     JavaScript, a widget üresen jelenne meg. A helyükön a forrásban eleve
     ott álló `::: {.statikus}` változat látszik – azt az `epub.css` teszi
     láthatóvá (a weben továbbra is rejtve marad). A kettő száma meg kell
     hogy egyezzen; ha nem, a szkript hibával leáll.

  2. A videóelemet a saját tartalmi (fallback) bekezdésére cseréli: marad a
     Wikimedia Commons-link, a 15 MB-os webm nem kerül az e-könyvbe.

  3. A képeket legfeljebb 900 px-es élhosszra kicsinyíti egy párhuzamos
     mappába, amelyet a pandoc `--resource-path`-ként kap meg. Így a kötet
     ~17 MB helyett ~7 MB. Az SVG-ábrák változatlanul, vektorosan mennek át.

  4. Kiírja az e-könyv metaadatait (cím, alcím, szerzők, kiadó, licenc,
     nyelv, verzió). Mindet a kötet meglévő forrásaiból olvassa ki – a
     címet, alcímet, nyelvet és dátumot az `index.Rmd` YAML-fejlécéből, a
     szerzőket, a kiadó műhelyt és a licencet a `00-kolofon.Rmd`
     táblázatából –, hogy ne kelljen két helyen karbantartani. Amit nem
     talál meg, azt figyelmeztetéssel kihagyja.

Amihez NEM nyúl: az önellenőrző kérdések `<details>` lenyílói érintetlenek
maradnak. Az EPUB3 megengedi őket (Apple Books, Thorium, Calibre, KOReader
kinyitja); ahol az olvasó nem ismeri a `<details>`-t, ott a válasz egyszerűen
kinyitva látszik – elveszni nem vész el.
"""
import io
import os
import re
import shutil
import sys

# A kicsinyítés hosszabbik élhossza képpontban. 900 px a Moodle-változatban is
# bevált: 6 hüvelykes olvasón és tableten is éles, de tizedannyi helyet foglal.
MAX_EL = 900
JPEG_MINOSEG = 82

KICSINYITENDO = ('.jpg', '.jpeg', '.png')
ATMASOLANDO = ('.svg',)

INTERAKTIV = re.compile(
    r'[ \t]*<!-- INTERAKTIV KEZDET -->.*?<!-- INTERAKTIV VEG -->[ \t]*\n?',
    re.S)
VIDEO = re.compile(r'<video\b.*?</video>', re.S)
VIDEO_FALLBACK = re.compile(r'<p>.*?</p>', re.S)


def markdown_atalakit(txt):
    """Az interaktív blokkok és a videó cseréje. Visszaadja a szöveget és a
    műveletek darabszámát, hogy a build.sh naplójában látszódjék."""
    statikus_db = len(re.findall(r'^::: *\{\.statikus\}', txt, re.M))
    interaktiv_db = len(INTERAKTIV.findall(txt))

    if interaktiv_db != statikus_db:
        sys.stderr.write(
            'epub_prep.py: %d interaktív blokk, de %d .statikus változat – '
            'minden interaktív blokkhoz kell egy statikus pótlás, különben az '
            'e-könyvből hiányozna az ábra vagy a gyakorló.\n'
            % (interaktiv_db, statikus_db))
        sys.exit(1)

    txt = INTERAKTIV.sub('', txt)

    # A videó helyére a saját tartalmi bekezdése kerül (benne a Commons-link).
    video_db = 0

    def video_csere(m):
        nonlocal video_db
        video_db += 1
        fallback = VIDEO_FALLBACK.search(m.group(0))
        return fallback.group(0) if fallback else ''

    txt = VIDEO.sub(video_csere, txt)

    # A pandoc markdown-olvasója a nyers HTML-blokkot a körülötte lévő üres
    # sorok alapján ismeri fel; a törlés után ne maradjon három üres sor.
    txt = re.sub(r'\n{4,}', '\n\n\n', txt)
    return txt, interaktiv_db, video_db


HONAPOK = {
    'január': '01', 'február': '02', 'március': '03', 'április': '04',
    'május': '05', 'június': '06', 'július': '07', 'augusztus': '08',
    'szeptember': '09', 'október': '10', 'november': '11', 'december': '12',
}


def iso_datum(szoveg):
    """„v0.1 – 2026. augusztus” → „2026-08”. Ugyanaz a dátum, csak abban az
    alakban, amit a csomagleíró `dc:date` mezője vár. Ha nem ismeri fel,
    üresen hagyja – kitalálni nem kell semmit."""
    m = re.search(r'(\d{4})\.\s*([a-záéíóöőúüű]+)', szoveg or '', re.I)
    if m and m.group(2).lower() in HONAPOK:
        return '%s-%s' % (m.group(1), HONAPOK[m.group(2).lower()])
    m = re.search(r'(\d{4})', szoveg or '')
    return m.group(1) if m else ''


def kolofon_sor(txt, cimke):
    """Egy sor a kolofon kétoszlopos táblázatából, a félkövér címke alapján."""
    m = re.search(r'\*\*%s[^|]*\*\*\s*\|\s*([^|\n]+)' % cimke, txt)
    return m.group(1).strip() if m else ''


def fejlec_adatok(gyoker):
    """A kötet metaadatai az index.Rmd fejlécéből és a kolofonból.

    Az `epub_borito.py` is ezt használja, hogy a borítóra és a csomagleíróba
    ugyanaz az adat kerüljön."""
    adat = {}
    fej = io.open(os.path.join(gyoker, 'index.Rmd'), encoding='utf-8').read()
    for kulcs in ('title', 'subtitle', 'date', 'author'):
        m = re.search(r'^%s:\s*"([^"]*)"' % kulcs, fej, re.M)
        if m:
            adat[kulcs] = m.group(1)
    m = re.search(r'^lang:\s*(\S+)', fej, re.M)
    adat['lang'] = m.group(1).strip('"') if m else 'hu'
    m = re.search(r'^description:\s*\|\n((?:[ \t]+\S.*\n)+)', fej, re.M)
    if m:
        adat['leiras'] = ' '.join(m.group(1).split()).replace('"', '')

    kol = os.path.join(gyoker, '00-kolofon.Rmd')
    if os.path.exists(kol):
        txt = io.open(kol, encoding='utf-8').read()
        # „Eötvös Loránd Tudományegyetem, … – **Történelem Segédtudományai
        # Tanszék**”: a csillagokat és a gondolatjeles tagolást megtartjuk,
        # csak a félkövér jelölést vesszük le.
        adat['kiado'] = kolofon_sor(txt, 'Kiadó műhely').replace('**', '')
        adat['tanszek'] = adat['kiado'].split('–')[-1].strip()
        adat['szerkeszto'] = kolofon_sor(txt, 'Szerkesztő')
        szerzok = kolofon_sor(txt, 'Szerzők')
        adat['szerzok'] = [s.strip() for s in szerzok.split(',') if s.strip()]
        # „[CC BY-NC-SA 4.0](https://…) – a kötet szövegére…”
        licenc = kolofon_sor(txt, 'Licenc')
        m = re.search(r'\[([^\]]+)\]', licenc)
        adat['licenc'] = m.group(1) if m else licenc
        # „<https://…>”: az e-könyv állandó azonosítója. Enélkül a pandoc
        # minden fordításkor új véletlen UUID-t ad, és az olvasóprogramok
        # minden letöltést külön könyvnek látnak.
        m = re.search(r'<(https?://[^>]+)>', kolofon_sor(txt, 'Online'))
        adat['url'] = m.group(1) if m else ''
    return adat


def meta_ir(gyoker, cel):
    """A pandoc `--metadata-file` bemenete. Idézőjelet nem tartalmazó
    értékekkel dolgozunk, ezért elég a sima idézőjeles forma."""
    a = fejlec_adatok(gyoker)
    hianyzik = [k for k in ('title', 'szerzok', 'kiado', 'licenc') if not a.get(k)]
    if hianyzik:
        sys.stderr.write('epub_prep.py: ezeket a metaadatokat nem találtam meg: '
                         '%s – nélkülük készül az e-könyv.\n' % ', '.join(hianyzik))

    sorok = ['---']
    if a.get('url'):
        sorok.append('identifier:')
        sorok.append('  - scheme: URI')
        sorok.append('    text: "%s"' % a['url'])
    if a.get('title'):
        sorok.append('title:')
        sorok.append('  - type: main')
        sorok.append('    text: "%s"' % a['title'])
        if a.get('subtitle'):
            sorok.append('  - type: subtitle')
            sorok.append('    text: "%s"' % a['subtitle'])
    if a.get('szerzok'):
        sorok.append('creator:')
        for sz in a['szerzok']:
            sorok.append('  - role: author')
            sorok.append('    text: "%s"' % sz)
    if a.get('szerkeszto'):
        sorok.append('contributor:')
        sorok.append('  - role: editor')
        sorok.append('    text: "%s"' % a['szerkeszto'])
    if a.get('kiado'):
        sorok.append('publisher: "%s"' % a['kiado'])
    if a.get('licenc'):
        sorok.append('rights: "%s"' % a['licenc'])
    datum = iso_datum(a.get('date', ''))
    if datum:
        sorok.append('date: "%s"' % datum)
    if a.get('date'):
        sorok.append('version: "%s"' % a['date'])
    if a.get('leiras'):
        sorok.append('description: "%s"' % a['leiras'])
    sorok.append('lang: %s' % a.get('lang', 'hu'))
    sorok.append('---')
    io.open(cel, 'w', encoding='utf-8').write('\n'.join(sorok) + '\n')
    return a


def kepek_kicsinyit(gyoker, cel):
    """Az images/ mappa másolata kicsinyített raszterképekkel. SVG változatlan."""
    try:
        from PIL import Image
    except ImportError:
        sys.stderr.write(
            'epub_prep.py: a képek kicsinyítéséhez Pillow kell '
            '(pip install pillow).\n')
        sys.exit(1)

    if os.path.exists(cel):
        shutil.rmtree(cel)

    kicsinyitve = atmasolva = 0
    for mappa, _, fajlok in os.walk(os.path.join(gyoker, 'images')):
        rel = os.path.relpath(mappa, gyoker)
        os.makedirs(os.path.join(cel, rel), exist_ok=True)
        for f in fajlok:
            be = os.path.join(mappa, f)
            ki = os.path.join(cel, rel, f)
            kit = os.path.splitext(f)[1].lower()
            if kit in ATMASOLANDO:
                shutil.copy2(be, ki)
                atmasolva += 1
                continue
            if kit not in KICSINYITENDO:
                continue
            kep = Image.open(be)
            if max(kep.size) > MAX_EL:
                kep.thumbnail((MAX_EL, MAX_EL), Image.LANCZOS)
                kicsinyitve += 1
            if kit == '.png':
                kep.save(ki, optimize=True)
            else:
                kep.convert('RGB').save(ki, 'JPEG',
                                        quality=JPEG_MINOSEG, optimize=True)
    return kicsinyitve, atmasolva


def main():
    if len(sys.argv) != 5:
        sys.stderr.write(__doc__)
        sys.exit(2)
    be, ki, kepmappa, meta = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    gyoker = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    txt = io.open(be, encoding='utf-8').read()
    txt, interaktiv_db, video_db = markdown_atalakit(txt)
    io.open(ki, 'w', encoding='utf-8').write(txt)

    adat = meta_ir(gyoker, meta)
    kicsinyitve, svg = kepek_kicsinyit(gyoker, kepmappa)
    print('epub_prep: %d interaktív blokk → statikus változat, %d videó → link, '
          '%d kép kicsinyítve (max %d px), %d SVG változatlan, '
          '%d szerző a metaadatokban'
          % (interaktiv_db, video_db, kicsinyitve, MAX_EL, svg,
             len(adat.get('szerzok', []))))


if __name__ == '__main__':
    main()
