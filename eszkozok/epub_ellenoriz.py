# -*- coding: utf-8 -*-
"""Az elkészült EPUB szerkezeti ellenőrzése.

    python3 eszkozok/epub_ellenoriz.py KONYV.epub

Nem helyettesíti a hivatalos epubcheckot (az Java-t igényel), de azokat a
hibákat elkapja, amelyek ebben a kötetben előfordulhatnak, és amelyek
csendben rontják el az e-könyvet:

  * a `mimetype` bejegyzés hiánya, rossz helye vagy tömörítése – ettől több
    olvasó meg sem nyitja a fájlt;
  * a META-INF/container.xml és a csomagleíró (OPF) összhangja;
  * a csomagleíróban felsorolt, de a csomagból hiányzó fájl, és fordítva:
    a csomagban lévő, de fel nem sorolt fájl;
  * nem jól formált XHTML (a pandoc nyers HTML-blokkjai miatt ez a
    legvalószínűbb hiba) – ilyenkor az olvasó az egész fejezetet kihagyja;
  * törött képhivatkozás és törött belső (kereszt)hivatkozás;
  * elmaradt borító vagy hiányzó alapmetaadat.

Hibánál 1-es kilépési kóddal áll meg, hogy a fordítás ne menjen tovább.
"""
import os
import posixpath
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

OPF_NS = '{http://www.idpf.org/2007/opf}'
DC_NS = '{http://purl.org/dc/elements/1.1/}'
CNT_NS = '{urn:oasis:names:tc:opendocument:xmlns:container}'
XHTML_NS = '{http://www.w3.org/1999/xhtml}'


class Ellenorzes:
    def __init__(self, utvonal):
        self.utvonal = utvonal
        self.hibak = []
        self.megjegyzes = []

    def hiba(self, szoveg):
        self.hibak.append(szoveg)

    def fut(self):
        with zipfile.ZipFile(self.utvonal) as zf:
            self.zf = zf
            self.nevek = zf.namelist()
            self.mimetype()
            opf_ut = self.container()
            if opf_ut:
                self.csomagleiro(opf_ut)
        return self.hibak

    # ---- egyes ellenőrzések ------------------------------------------------

    def mimetype(self):
        if not self.nevek or self.nevek[0] != 'mimetype':
            self.hiba('a „mimetype” nem a csomag első bejegyzése')
            return
        info = self.zf.getinfo('mimetype')
        if info.compress_type != zipfile.ZIP_STORED:
            self.hiba('a „mimetype” tömörítve van (tömörítetlenül kell állnia)')
        tartalom = self.zf.read('mimetype').decode('ascii', 'replace').strip()
        if tartalom != 'application/epub+zip':
            self.hiba('a „mimetype” tartalma nem application/epub+zip: %r'
                      % tartalom)

    def container(self):
        if 'META-INF/container.xml' not in self.nevek:
            self.hiba('hiányzik a META-INF/container.xml')
            return None
        gyoker = ET.fromstring(self.zf.read('META-INF/container.xml'))
        utak = [r.get('full-path')
                for r in gyoker.iter('%srootfile' % CNT_NS)]
        if not utak:
            self.hiba('a container.xml nem nevez meg csomagleírót')
            return None
        if utak[0] not in self.nevek:
            self.hiba('a container.xml által megnevezett %s nincs a csomagban'
                      % utak[0])
            return None
        return utak[0]

    def csomagleiro(self, opf_ut):
        opf = ET.fromstring(self.zf.read(opf_ut))
        alap = posixpath.dirname(opf_ut)

        # --- metaadatok
        meta = opf.find('%smetadata' % OPF_NS)
        for mezo, nev in (('title', 'cím'), ('language', 'nyelv'),
                          ('creator', 'szerző')):
            if meta is None or meta.find('%s%s' % (DC_NS, mezo)) is None:
                self.hiba('hiányzó metaadat: %s' % nev)
        if meta is not None:
            borito = [m for m in meta.iter('%smeta' % OPF_NS)
                      if m.get('name') == 'cover'
                      or m.get('property') == 'cover-image']
            tulajdonsag = [i for i in opf.iter('%sitem' % OPF_NS)
                           if 'cover-image' in (i.get('properties') or '')]
            if not borito and not tulajdonsag:
                self.hiba('nincs borítókép a csomagleíróban')

        # --- manifest ↔ csomag
        manifest = {}
        for item in opf.iter('%sitem' % OPF_NS):
            href = item.get('href')
            if href is None or href.startswith(('http:', 'https:')):
                continue
            teljes = posixpath.normpath(posixpath.join(alap, href))
            manifest[teljes] = item
            if teljes not in self.nevek:
                self.hiba('a csomagleíró szerinti %s nincs a csomagban' % teljes)

        kivetel = {'mimetype', 'META-INF/container.xml', opf_ut}
        for nev in self.nevek:
            if nev.endswith('/') or nev in kivetel:
                continue
            if nev.startswith('META-INF/'):
                continue
            if nev not in manifest:
                self.hiba('a csomagban lévő %s nincs a csomagleíróban' % nev)

        # --- gerinc
        gerinc = [i.get('idref') for i in opf.iter('%sitemref' % OPF_NS)]
        if not gerinc:
            self.hiba('üres gerinc (spine)')

        # --- XHTML-fájlok
        azonositok = {}      # fájl -> id-k halmaza
        hivatkozasok = []    # (forrásfájl, cél)
        xhtml_db = kep_db = 0

        for ut, item in sorted(manifest.items()):
            tipus = item.get('media-type') or ''
            if tipus.startswith('image/'):
                kep_db += 1
            if tipus != 'application/xhtml+xml':
                continue
            xhtml_db += 1
            adat = self.zf.read(ut)
            try:
                fa = ET.fromstring(adat)
            except ET.ParseError as e:
                self.hiba('nem jól formált XHTML: %s (%s)' % (ut, e))
                continue
            azonositok[ut] = {e.get('id') for e in fa.iter() if e.get('id')}
            mappa = posixpath.dirname(ut)
            for elem in fa.iter():
                cim = elem.get('src') or elem.get('href')
                if not cim or cim.startswith(('http:', 'https:', 'mailto:',
                                              'data:', 'tel:')):
                    continue
                hivatkozasok.append((ut, mappa, cim))

        # --- hivatkozások feloldása
        torott_kep = torott_link = 0
        for forras, mappa, cim in hivatkozasok:
            ut, _, horgony = cim.partition('#')
            if ut:
                cel = posixpath.normpath(posixpath.join(mappa, ut))
                if cel not in self.nevek:
                    self.hiba('törött hivatkozás: %s → %s' % (forras, cim))
                    torott_link += 1
                    continue
            else:
                cel = forras
            if horgony and cel in azonositok and horgony not in azonositok[cel]:
                self.hiba('törött belső hivatkozás: %s → %s' % (forras, cim))
                torott_link += 1

        self.megjegyzes.append(
            '%d fejezetfájl, %d kép, %d gerincelem, %d törött hivatkozás'
            % (xhtml_db, kep_db, len(gerinc), torott_kep + torott_link))


def main():
    if len(sys.argv) != 2:
        sys.stderr.write(__doc__)
        sys.exit(2)
    e = Ellenorzes(sys.argv[1])
    hibak = e.fut()
    for sor in e.megjegyzes:
        print('epub_ellenoriz: %s' % sor)
    if hibak:
        sys.stderr.write('epub_ellenoriz: %d hiba\n' % len(hibak))
        for h in hibak[:40]:
            sys.stderr.write('  - %s\n' % h)
        if len(hibak) > 40:
            sys.stderr.write('  … és még %d\n' % (len(hibak) - 40))
        sys.exit(1)
    print('epub_ellenoriz: rendben')


if __name__ == '__main__':
    main()
