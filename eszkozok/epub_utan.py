# -*- coding: utf-8 -*-
"""Az elkészült EPUB utómunkája: az SVG-ábrák kiterjesztésének javítása.

    python3 eszkozok/epub_utan.py KONYV.epub

Miért kell. A pandoc az `image/svg+xml` MIME-típushoz az első ismert
kiterjesztést rendeli, ami nála a `.svgz` (a tömörített SVG kiterjesztése).
A kötet 45 SVG-ábrája ezért `media/fileNNN.svgz` néven kerül a csomagba,
tömörítetlen tartalommal. A csomagleíró (content.opf) MIME-típusa helyes,
így a legtöbb olvasó megjeleníti, de az olvasók egy része a kiterjesztésből
következtet a típusra, és ilyenkor az ábra helyén üres keret marad.

Ez a szkript a csomagot újracsomagolja `.svg` kiterjesztéssel, és a
hivatkozásokat is átírja a content.opf-ben, a nav.xhtml-ben, a toc.ncx-ben
és a fejezetfájlokban. A `mimetype` bejegyzés – ahogy az EPUB-szabvány
megköveteli – tömörítetlenül, a csomag első elemeként marad.
"""
import os
import shutil
import sys
import zipfile

SZOVEGES = ('.opf', '.xhtml', '.html', '.ncx', '.xml', '.css')


def javit(utvonal):
    be = zipfile.ZipFile(utvonal, 'r')
    ideiglenes = utvonal + '.uj'

    atnevezve = 0
    with zipfile.ZipFile(ideiglenes, 'w', zipfile.ZIP_DEFLATED) as ki:
        # a mimetype kötelezően az első, tömörítetlen bejegyzés
        if 'mimetype' in be.namelist():
            info = zipfile.ZipInfo('mimetype')
            info.compress_type = zipfile.ZIP_STORED
            ki.writestr(info, be.read('mimetype'))

        for nev in be.namelist():
            if nev == 'mimetype':
                continue
            adat = be.read(nev)
            uj_nev = nev
            if nev.lower().endswith('.svgz'):
                uj_nev = nev[:-5] + '.svg'
                atnevezve += 1
            if os.path.splitext(nev)[1].lower() in SZOVEGES:
                szoveg = adat.decode('utf-8')
                szoveg = szoveg.replace('.svgz', '.svg').replace('_svgz', '_svg')
                adat = szoveg.encode('utf-8')
            ki.writestr(uj_nev, adat)

    be.close()
    shutil.move(ideiglenes, utvonal)
    return atnevezve


def main():
    if len(sys.argv) != 2:
        sys.stderr.write(__doc__)
        sys.exit(2)
    utvonal = sys.argv[1]
    atnevezve = javit(utvonal)
    print('epub_utan: %d SVG-ábra kiterjesztése javítva (.svgz → .svg), %.1f MB'
          % (atnevezve, os.path.getsize(utvonal) / 1e6))


if __name__ == '__main__':
    main()
