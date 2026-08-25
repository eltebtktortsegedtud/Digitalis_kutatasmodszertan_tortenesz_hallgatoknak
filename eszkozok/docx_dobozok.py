# -*- coding: utf-8 -*-
"""A dobozokba ágyazott táblázatok beillesztése a doboz keretébe.

A pandoc a `custom-style` bekezdésstílust csak bekezdésekre teszi rá,
táblázatokra nem – így a doboz kerete a táblázat előtt megszakad. Ez a szkript
a kész .docx-ben megkeresi azokat a táblázatokat, amelyek egy dobozon belül
állnak (előttük és utánuk is ugyanannak a doboznak a bekezdése van), és
ráteszi a doboz háttérszínét és bal oldali színes szegélyét, hogy a táblázat
vizuálisan a dobozhoz tartozzon.
"""
import os, re, shutil, sys, zipfile

# stílusNÉV -> (fő szín, háttérszín); egyeznie kell a sablon.py-vel
SZINEK_NEV = {
    'Doboz Definíció': ('2B6CB0', 'EBF4FB'), 'Doboz Tipp': ('2F855A', 'ECF7F0'),
    'Doboz Figyelem': ('B7791F', 'FDF6E7'), 'Doboz Mélyebben': ('6B46C1', 'F3EEFC'),
    'Doboz Példa': ('4A5568', 'F2F4F7'), 'Doboz Esettanulmány': ('2C7A7B', 'E9F5F5'),
    'Doboz Feladat': ('C05621', 'FDF0E7'), 'Doboz Tanulási célok': ('2D3748', 'EEF1F5'),
    'Doboz Szerkesztői': ('C53030', 'FFF5F5'), 'Doboz Válasz': ('5C6B7A', 'F7F8FA'),
}


def styleid_terkep(styles_xml):
    """stílusazonosító -> szín, a kész fájl styles.xml-je alapján."""
    terkep = {}
    minta = r'<w:style[^>]*w:styleId="([^"]+)"[^>]*>\s*<w:name w:val="([^"]+)"'
    for m in re.finditer(minta, styles_xml):
        sid, nev = m.group(1), m.group(2)
        if nev in SZINEK_NEV:
            terkep[sid] = SZINEK_NEV[nev]
    return terkep


ELEM = re.compile(r'<w:(p|tbl)(?: [^>]*)?>.*?</w:\1>|<w:(p|tbl)(?: [^>]*)?/>', re.S)
PSTYLE = re.compile(r'<w:pStyle w:val="([^"]+)"')


def tabla_szinez(tbl, fo, hatter):
    """Cellaárnyékolás és színes keret a táblázatra, sémahelyes elemsorrenddel."""
    # --- 1. táblázatszintű tulajdonságok újraépítése kanonikus sorrendben ---
    m = re.search(r'<w:tblPr>(.*?)</w:tblPr>', tbl, re.S)
    if m:
        belso = m.group(1)

        def kivesz(nev):
            mm = re.search(r'<w:%s(?: [^>]*)?/>|<w:%s(?: [^>]*)?>.*?</w:%s>'
                           % (nev, nev, nev), belso, re.S)
            return mm.group(0) if mm else ''

        tblStyle = kivesz('tblStyle')
        tblW = kivesz('tblW')
        jc = kivesz('jc')
        tblInd = kivesz('tblInd')
        tblCellMar = kivesz('tblCellMar')
        tblLook = kivesz('tblLook')
        hatarok = (
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="%s"/>'
            '<w:left w:val="single" w:sz="18" w:space="0" w:color="%s"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="%s"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="%s"/>'
            '<w:insideH w:val="single" w:sz="2" w:space="0" w:color="%s"/>'
            '<w:insideV w:val="single" w:sz="2" w:space="0" w:color="%s"/>'
            '</w:tblBorders>' % ((fo,) * 6)
        )
        # kanonikus sorrend: tblStyle, tblW, jc, tblInd, tblBorders, shd,
        #                    tblCellMar, tblLook
        ujpr = ('<w:tblPr>' + tblStyle + tblW + jc + tblInd + hatarok +
                '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % hatter +
                tblCellMar + tblLook + '</w:tblPr>')
        tbl = tbl[:m.start()] + ujpr + tbl[m.end():]

    # --- 2. cellaárnyékolás ---
    def cella(mm):
        eleje = mm.group(0)
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % hatter
        return eleje + '<w:tcPr>' + shd + '</w:tcPr>'

    # ahol már van tcPr, oda a helyes pozícióba szúrjuk be
    def megleve(mm):
        belso = re.sub(r'<w:shd[^/]*/>', '', mm.group(1))
        tcW = re.search(r'<w:tcW(?: [^>]*)?/>', belso)
        gridSpan = re.search(r'<w:gridSpan(?: [^>]*)?/>', belso)
        elol = (tcW.group(0) if tcW else '') + (gridSpan.group(0) if gridSpan else '')
        maradek = belso
        for x in (tcW, gridSpan):
            if x:
                maradek = maradek.replace(x.group(0), '')
        return ('<w:tcPr>' + elol +
                '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % hatter +
                maradek + '</w:tcPr>')

    if '<w:tcPr>' in tbl:
        tbl = re.sub(r'<w:tcPr>(.*?)</w:tcPr>', megleve, tbl, flags=re.S)
    else:
        tbl = re.sub(r'<w:tc>', cella, tbl)
    return tbl


def feldolgoz(utvonal):
    zin = zipfile.ZipFile(utvonal)
    doc = zin.read('word/document.xml').decode('utf-8')
    SZINEK = styleid_terkep(zin.read('word/styles.xml').decode('utf-8'))
    if not SZINEK:
        print('docx_dobozok: FIGYELEM - egy dobozstilus sincs a styles.xml-ben!')

    darabok, pozicio = [], 0
    for m in ELEM.finditer(doc):
        darabok.append((m.start(), m.end(), m.group(0)))

    # melyik elem melyik doboznak a része?
    dobozok = []
    for _, _, szoveg in darabok:
        if szoveg.startswith('<w:p'):
            sm = PSTYLE.search(szoveg)
            dobozok.append(sm.group(1) if sm and sm.group(1) in SZINEK else None)
        else:
            dobozok.append('TBL')

    talalat = 0
    cserek = []
    for i, (kezd, veg, szoveg) in enumerate(darabok):
        if dobozok[i] != 'TBL':
            continue
        # előtte és utána (a táblázatokat átugorva) ugyanaz a doboz?
        e = i - 1
        while e >= 0 and dobozok[e] == 'TBL':
            e -= 1
        u = i + 1
        while u < len(dobozok) and dobozok[u] == 'TBL':
            u += 1
        elotte = dobozok[e] if e >= 0 else None
        utana = dobozok[u] if u < len(dobozok) else None
        if elotte and elotte == utana:
            fo, hatter = SZINEK[elotte]
            cserek.append((kezd, veg, tabla_szinez(szoveg, fo, hatter)))
            talalat += 1

    for kezd, veg, uj in reversed(cserek):
        doc = doc[:kezd] + uj + doc[veg:]

    ideiglenes = utvonal + '.tmp'
    with zipfile.ZipFile(ideiglenes, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            adat = zin.read(item.filename)
            if item.filename == 'word/document.xml':
                adat = doc.encode('utf-8')
            zout.writestr(item, adat)
    zin.close()
    shutil.move(ideiglenes, utvonal)
    print('docx_dobozok: %d dobozon belüli táblázat beszínezve' % talalat)


if __name__ == '__main__':
    feldolgoz(sys.argv[1])
