# -*- coding: utf-8 -*-
"""A nyilvános oldal összeállítása a lefordított olvasói kiadásból.

    python3 eszkozok/oldal.py [célmappa]        (alapértelmezés: _site)

Amit előállít:

    index.html    a könyv alakú nézet (külső képekkel)
    egyben.html   az egyhasábos, egybefüggő változat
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


def masol_html(be, ki):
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

    masol_html(konyv, os.path.join(cel, 'index.html'))
    masol_html(egyben, os.path.join(cel, 'egyben.html'))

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
