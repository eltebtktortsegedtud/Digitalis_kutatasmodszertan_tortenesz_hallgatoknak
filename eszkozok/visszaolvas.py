# -*- coding: utf-8 -*-
"""Word-beli javítások kiolvasása visszaszerkesztéshez.

Használat:
    python3 eszkozok/visszaolvas.py javitott.docx [kimenet.md] [--kepek MAPPA]

A `--kepek` kapcsolóval a beágyazott képfájlokat ki is menti a megadott
mappába, a dokumentumbeli sorrendjük szerinti sorszámmal.

Kiolvassa a .docx-ből
  * a korrektúrázott (Változások követése) beszúrásokat és törléseket,
  * a megjegyzéseket (a megjegyzéssel megjelölt szövegrésszel együtt),
  * a beágyazott képeket (KÉP sorként, a fölöttük álló bekezdéssel),
és mindegyikhez megadja, melyik FEJEZETBEN és melyik ALCÍM alatt található,
valamint hogy melyik .Rmd fájlt kell javítani.

A fejezethez tartozó fájlt a Word-könyvjelzőkből (a fejezetcímek horgonyai)
azonosítjuk, ezért akkor is működik, ha közben átfogalmazta a címet.
"""
import io, os, re, sys, zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

# az utolsó feldolgozás nyers tétellistája (ellenőrző szkripteknek)
UTOLSO_TALALATOK = []


def horgony_fajl_terkep():
    """{#horgony} -> Rmd fájlnév, a fejezetfájlok első címsora alapján."""
    terkep = {}
    for f in sorted(os.listdir(HERE)):
        if not f.endswith('.Rmd'):
            continue
        t = io.open(os.path.join(HERE, f), encoding='utf-8').read()
        for m in re.finditer(r'^#{1,3}\s+.+?\{#([\w-]+)\}', t, re.M):
            terkep.setdefault(m.group(1), f)
    return terkep


def _cimkulcs(s):
    """Fejezetcím összehasonlítható alakja."""
    s = (s or '').lower()
    s = re.sub(r'\{#[\w-]+\}', '', s)
    s = re.sub(r'[^0-9a-záéíóöőúüű]+', ' ', s)
    return ' '.join(s.split())


def cim_fajl_terkep():
    """Fejezetcím -> Rmd fájlnév. Tartalék, ha a könyvjelző nem azonosít.

    A Wordben átfogalmazott címeknél a könyvjelző a megbízhatóbb, de ha az
    hiányzik (például mert a fejezet címe a build óta változott), a cím
    szövege alapján is meg tudjuk találni a fájlt."""
    terkep = {}
    for f in sorted(os.listdir(HERE)):
        if not f.endswith('.Rmd'):
            continue
        t = io.open(os.path.join(HERE, f), encoding='utf-8').read()
        m = re.search(r'^#\s+(.+)$', t, re.M)
        if m:
            terkep.setdefault(_cimkulcs(m.group(1)), f)
    return terkep


def szoveg(elem):
    """Egy XML-részlet látható szövege."""
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', elem)).strip()


def elemek(doc):
    """Bekezdések ÉS könyvjelzők sorrendben.

    A pandoc a fejezethorgony könyvjelzőjét a címsor-bekezdés ELÉ teszi, nem
    bele – ezért a kettőt együtt, sorrendben kell végigolvasni."""
    minta = (r'<w:bookmarkStart [^>]*/>'
             r'|<w:p(?: [^>]*)?>.*?</w:p>'
             r'|<w:p(?: [^>]*)?/>')
    return re.findall(minta, doc, re.S)


def kep_rels(z):
    """rId -> word/media/... útvonal."""
    terkep = {}
    if 'word/_rels/document.xml.rels' not in z.namelist():
        return terkep
    rx = z.read('word/_rels/document.xml.rels').decode('utf-8')
    for m in re.finditer(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', rx):
        cel = m.group(2)
        if 'media/' in cel:
            terkep[m.group(1)] = 'word/' + cel.lstrip('/').replace('../', '')
    return terkep


def feldolgoz(utvonal, kimenet=None, kepmappa=None):
    z = zipfile.ZipFile(utvonal)
    doc = z.read('word/document.xml').decode('utf-8')
    relek = kep_rels(z)
    megj = {}
    if 'word/comments.xml' in z.namelist():
        cx = z.read('word/comments.xml').decode('utf-8')
        for m in re.finditer(
                r'<w:comment [^>]*w:id="(\d+)"[^>]*?(?:w:author="([^"]*)")?[^>]*>(.*?)</w:comment>',
                cx, re.S):
            megj[m.group(1)] = (m.group(2) or '', szoveg(m.group(3)))

    terkep = horgony_fajl_terkep()
    cimterkep = cim_fajl_terkep()
    talalatok = []
    aktualis_fejezet = aktualis_fajl = aktualis_alcim = None
    nyitott_megj = {}

    fuggo_konyvjelzok = []
    elozo_szoveg = ''
    kepszam = 0
    for p in elemek(doc):
        if p.startswith('<w:bookmarkStart'):
            nev = re.search(r'w:name="([^"]+)"', p)
            if nev:
                fuggo_konyvjelzok.append(nev.group(1))
            continue
        stilus = re.search(r'<w:pStyle w:val="([^"]+)"', p)
        stilus = stilus.group(1) if stilus else ''
        # fejezet- és alcímkövetés a könyvjelzők alapján
        if stilus.startswith('Heading') or stilus.startswith('Cmsor'):
            konyvjelzok = (fuggo_konyvjelzok +
                           re.findall(r'<w:bookmarkStart [^>]*w:name="([^"]+)"', p))
            cim = szoveg(p)
            if stilus in ('Heading1', 'Cmsor1'):
                aktualis_fejezet, aktualis_alcim = cim, None
                aktualis_fajl = None
                for k in konyvjelzok:
                    if k in terkep:
                        aktualis_fajl = terkep[k]
                        break
                if not aktualis_fajl:
                    aktualis_fajl = cimterkep.get(_cimkulcs(cim))
            else:
                aktualis_alcim = cim

        fuggo_konyvjelzok = []

        # megjegyzések kezdete/vége
        for m in re.finditer(r'<w:commentRangeStart w:id="(\d+)"', p):
            nyitott_megj[m.group(1)] = []
        for azon in list(nyitott_megj):
            nyitott_megj[azon].append(szoveg(p))
        for m in re.finditer(r'<w:commentRangeEnd w:id="(\d+)"', p):
            azon = m.group(1)
            if azon in nyitott_megj:
                jelolt = ' '.join(x for x in nyitott_megj.pop(azon) if x)
                szerzo, mtxt = megj.get(azon, ('', ''))
                talalatok.append(('MEGJEGYZÉS', aktualis_fejezet, aktualis_fajl,
                                  aktualis_alcim, jelolt, mtxt, szerzo))

        # beágyazott képek: a bekezdésben álló blip-hivatkozások sorrendben
        for m in re.finditer(r'<a:blip[^>]*r:embed="([^"]+)"', p):
            forras = relek.get(m.group(1))
            if not forras:
                continue
            kepszam += 1
            nev = os.path.basename(forras)
            if kepmappa:
                kiterjesztes = os.path.splitext(nev)[1]
                cel = os.path.join(kepmappa, '%02d-%s' % (kepszam, nev))
                io.open(cel, 'wb').write(z.read(forras))
                nev = '%s (%s)' % (os.path.basename(cel), nev)
            talalatok.append(('KÉP', aktualis_fejezet, aktualis_fajl,
                              aktualis_alcim, elozo_szoveg, nev, ''))

        sajat = szoveg(p)
        if sajat:
            elozo_szoveg = sajat

        # korrektúra
        for m in re.finditer(r'<w:ins [^>]*w:author="([^"]*)"[^>]*>(.*?)</w:ins>', p, re.S):
            uj = szoveg(m.group(2))
            if uj:
                talalatok.append(('BESZÚRÁS', aktualis_fejezet, aktualis_fajl,
                                  aktualis_alcim, szoveg(p), uj, m.group(1)))
        for m in re.finditer(r'<w:del [^>]*w:author="([^"]*)"[^>]*>(.*?)</w:del>', p, re.S):
            torolt = szoveg(m.group(2))
            if torolt:
                talalatok.append(('TÖRLÉS', aktualis_fejezet, aktualis_fajl,
                                  aktualis_alcim, szoveg(p), torolt, m.group(1)))

    sorok = ['# Word-beli javítások – visszaszerkesztési lista', '',
             'Forrás: `%s`' % os.path.basename(utvonal), '',
             '| # | Típus | Fejezet | Fájl | Alcím | Mit? | Kontextus |',
             '|---|---|---|---|---|---|---|']
    for i, (tip, fej, fajl, alcim, kontextus, mit, szerzo) in enumerate(talalatok, 1):
        vag = lambda s, n: (s[:n] + '…') if s and len(s) > n else (s or '')
        sorok.append('| %d | %s | %s | `%s` | %s | %s | %s |' % (
            i, tip, vag(fej, 40), fajl or '?', vag(alcim, 30),
            vag(mit, 120).replace('|', '\\|'), vag(kontextus, 160).replace('|', '\\|')))

    global UTOLSO_TALALATOK
    UTOLSO_TALALATOK = talalatok

    jelentes = '\n'.join(sorok) + '\n'
    if kimenet:
        io.open(kimenet, 'w', encoding='utf-8').write(jelentes)
    print('visszaolvas: %d tétel (%d korrektúra, %d megjegyzés, %d kép)' % (
        len(talalatok),
        sum(1 for t in talalatok if t[0] in ('BESZÚRÁS', 'TÖRLÉS')),
        sum(1 for t in talalatok if t[0] == 'MEGJEGYZÉS'),
        sum(1 for t in talalatok if t[0] == 'KÉP')))
    hianyzo = sorted({t[1] for t in talalatok if not t[2]})
    if hianyzo:
        print('  Nem azonosított fejezet:', hianyzo)
    return jelentes


if __name__ == '__main__':
    ervek = sys.argv[1:]
    kepmappa = None
    if '--kepek' in ervek:
        i = ervek.index('--kepek')
        kepmappa = ervek[i + 1]
        del ervek[i:i + 2]
        if not os.path.isdir(kepmappa):
            os.makedirs(kepmappa)
    ki = ervek[1] if len(ervek) > 1 else None
    print(feldolgoz(ervek[0], ki, kepmappa)[:1500])
