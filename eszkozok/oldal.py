# -*- coding: utf-8 -*-
"""A nyilvános oldal összeállítása a lefordított olvasói kiadásból.

    python3 eszkozok/oldal.py [célmappa]        (alapértelmezés: _site)

Amit előállít:

    index.html    a könyv alakú nézet (külső képekkel)
    egyben.html   az egyhasábos, egybefüggő változat
    digitalis-kutatasmodszertan.epub   a letölthető e-könyv
    images/  media/  style.css  preview.css

Csak az OLVASÓI kiadás kerül bele – a szerkesztői változat nem publikus.
A szkript ezt ellenőrzi is: ha a bemeneti fájlban szerkesztői doboz maradt,
hibával leáll.
"""
import io
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ELONEZET = os.path.join(HERE, '_preview')


EPUB_FAJL = 'digitalis-kutatasmodszertan.epub'


def letoltes_blokk(meret_bajt):
    """A címoldalra kerülő letöltési sáv. A méret azért van kiírva, mert
    telefonos hálózaton nem mindegy, mibe kezd bele az olvasó."""
    return (
        '<p class="letoltes">'
        '<a href="%s" download>E-könyv letöltése (EPUB, %.1f MB)</a>'
        '<span class="letoltes-magyarazat">Offline olvasáshoz – telefonra, '
        'táblagépre, e-könyvolvasóra. A fájl EPUB formátumú: Apple Books, '
        'Google Play Könyvek, Calibre, Thorium nyitja, és a Kindle „Send to '
        'Kindle” szolgáltatása is elfogadja.</span></p>'
        % (EPUB_FAJL, meret_bajt / 1e6))


def masol_html(be, ki, letoltes=''):
    """Átmásolja a HTML-t, és a stíluslapok útvonalát az oldal gyökeréhez
    igazítja (a _preview mappából ezek `../` kezdetűek)."""
    t = io.open(be, encoding='utf-8').read()

    # A stíluslap `.szerkesztoi` szabályai beágyazva is ott vannak, ezért nem a
    # szó előfordulását nézzük, hanem a ténylegesen kirenderelt dobozt.
    gyanu = (re.search(r'class="[^"]*\bszerkesztoi\b', t)
             or 'Szerkesztői megjegyzés</span>' in t)
    if gyanu:
        sys.stderr.write(
            'oldal.py: a(z) %s szerkesztői tartalmat is tartalmaz – '
            'a nyilvános oldalra csak az olvasói kiadás kerülhet.\n'
            % os.path.basename(be))
        sys.exit(1)

    t = t.replace('href="../style.css"', 'href="style.css"')
    t = t.replace('href="../eszkozok/preview.css"', 'href="preview.css"')
    t = re.sub(r'href="\.\./eszkozok/([\w.-]+)"', r'href="\1"', t)

    # A letöltési sáv a címoldal aljára kerül. Kétféle címoldal van: a könyv
    # alakú nézeté (`#cimoldal`) és a pandoc egyhasábos fejléce.
    if letoltes:
        uj, db = re.subn(r'(<p class="verzio">.*?</p>)',
                         r'\1\n      ' + letoltes.replace('\\', '\\\\'),
                         t, count=1, flags=re.S)
        if not db:
            uj, db = re.subn(r'(<p class="date">.*?</p>)',
                             r'\1\n' + letoltes.replace('\\', '\\\\'),
                             t, count=1, flags=re.S)
        if not db:
            sys.stderr.write(
                'oldal.py: a(z) %s címoldalán nem találtam helyet a letöltési '
                'linknek – az e-könyv kikerül, de link nélkül.\n'
                % os.path.basename(ki))
        t = uj

    io.open(ki, 'w', encoding='utf-8').write(t)


def main():
    cel = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '_site')
    cel = os.path.abspath(cel)

    konyv = os.path.join(ELONEZET, 'digitalis-kutatasmodszertan-konyv-konnyu.html')
    egyben = os.path.join(ELONEZET, 'digitalis-kutatasmodszertan-konnyu.html')
    for f in (konyv, egyben):
        if not os.path.exists(f):
            sys.stderr.write('oldal.py: hiányzik %s – előbb fordítson '
                             '(bash eszkozok/build.sh --web)\n' % f)
            sys.exit(1)

    if os.path.exists(cel):
        shutil.rmtree(cel)
    os.makedirs(cel)

    epub = os.path.join(ELONEZET, EPUB_FAJL)
    letoltes = letoltes_blokk(os.path.getsize(epub)) if os.path.exists(epub) else ''
    if not letoltes:
        sys.stderr.write('oldal.py: nincs meg %s – az oldal e-könyv nélkül '
                         'készül el.\n' % epub)

    masol_html(konyv, os.path.join(cel, 'index.html'), letoltes)
    masol_html(egyben, os.path.join(cel, 'egyben.html'), letoltes)
    if letoltes:
        shutil.copy(epub, os.path.join(cel, EPUB_FAJL))

    for mappa in ('images', 'media'):
        forras = os.path.join(HERE, mappa)
        if os.path.isdir(forras):
            shutil.copytree(forras, os.path.join(cel, mappa))

    shutil.copy(os.path.join(HERE, 'style.css'), cel)
    shutil.copy(os.path.join(HERE, 'eszkozok', 'preview.css'), cel)

    # a GitHub Pages Jekyll-feldolgozásának kikapcsolása
    io.open(os.path.join(cel, '.nojekyll'), 'w').write('')

    meret = sum(os.path.getsize(os.path.join(gy, f))
                for gy, _, fs in os.walk(cel) for f in fs)
    print('oldal.py: %s kész (%.1f MB)' % (cel, meret / 1e6))


if __name__ == '__main__':
    main()
