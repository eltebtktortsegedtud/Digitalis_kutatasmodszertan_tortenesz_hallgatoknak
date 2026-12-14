# -*- coding: utf-8 -*-
"""Tipográfiai borító az e-könyvhöz.

    python3 eszkozok/epub_borito.py KI.png

Szándékosan csak szöveget rajzol, és kizárólag olyan adatot, amely a
kolofonban (00-kolofon.Rmd) és az index.Rmd fejlécében már szerepel: cím,
alcím, szerkesztő, kiadó műhely, verzió. Egyetemi logó nincs rajta – ahhoz
a hivatalos arculati fájl kellene, az pedig nincs a repóban.

A méret 1600 × 2400 px (2:3), ez az e-könyvboltok és az olvasók szokásos
borítóaránya. A betűtípust a rendszerből keresi; ha egyet sem talál, a
szkript figyelmeztet és NEM állít elő borítót – a fordítás ilyenkor is
lefut, csak borító nélkül.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epub_prep import fejlec_adatok  # noqa: E402  (a saját mappából)

SZELES, MAGAS = 1600, 2400

# A style.css :root blokkjából – ugyanaz a kék, mint a definíciós dobozoké.
KEK = (43, 108, 176)
SOTET = (31, 41, 51)
HALVANY = (92, 107, 122)
HATTER = (247, 249, 251)

BETUK = [
    ('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',
     '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
     '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
    ('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf',
     '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
     '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'),
]


def tordel(rajz, szoveg, betu, max_szel):
    """Szóhatáron tördel a megadott pixelszélességre."""
    sorok, akt = [], ''
    for szo in szoveg.split():
        proba = (akt + ' ' + szo).strip()
        if rajz.textlength(proba, font=betu) <= max_szel or not akt:
            akt = proba
        else:
            sorok.append(akt)
            akt = szo
    if akt:
        sorok.append(akt)
    return sorok


def main():
    ki = sys.argv[1] if len(sys.argv) > 1 else '_preview/borito.png'
    gyoker = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        sys.stderr.write('epub_borito.py: Pillow kell hozzá – borító nélkül '
                         'folytatom.\n')
        return 1

    keszlet = next((k for k in BETUK if all(os.path.exists(f) for f in k)), None)
    if keszlet is None:
        sys.stderr.write('epub_borito.py: nem találtam alkalmas betűtípust – '
                         'borító nélkül folytatom.\n')
        return 1
    vastag_f, sima_f, sans_f = keszlet

    adat = fejlec_adatok(gyoker)
    kep = Image.new('RGB', (SZELES, MAGAS), HATTER)
    rajz = ImageDraw.Draw(kep)

    margo = 150
    szel = SZELES - 2 * margo

    # felső vonal
    rajz.rectangle([margo, 460, margo + 220, 474], fill=KEK)

    y = 580
    cim = ImageFont.truetype(vastag_f, 112)
    for sor in tordel(rajz, adat.get('title', ''), cim, szel):
        rajz.text((margo, y), sor, font=cim, fill=SOTET)
        y += 136

    y += 40
    alcim = ImageFont.truetype(sima_f, 58)
    for sor in tordel(rajz, adat.get('subtitle', ''), alcim, szel):
        rajz.text((margo, y), sor, font=alcim, fill=HALVANY)
        y += 78

    # alsó blokk
    kicsi = ImageFont.truetype(sans_f, 46)
    y = MAGAS - 560
    rajz.rectangle([margo, y, margo + 220, y + 6], fill=HALVANY)
    y += 70
    # Az index.Rmd `author` mezője: „Szerkesztette: Ring Orsolya”
    if adat.get('author'):
        rajz.text((margo, y), adat['author'], font=kicsi, fill=SOTET)
        y += 70
    for sor in tordel(rajz, adat.get('tanszek', ''), kicsi, szel):
        rajz.text((margo, y), sor, font=kicsi, fill=HALVANY)
        y += 62
    if adat.get('date'):
        rajz.text((margo, y + 20), adat['date'], font=kicsi, fill=HALVANY)

    os.makedirs(os.path.dirname(os.path.abspath(ki)), exist_ok=True)
    kep.save(ki, optimize=True)
    print('epub_borito: %s (%d×%d px, %.0f kB)'
          % (ki, SZELES, MAGAS, os.path.getsize(ki) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
