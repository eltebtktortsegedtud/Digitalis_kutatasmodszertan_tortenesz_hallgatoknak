# -*- coding: utf-8 -*-
"""A közös Markdown átalakítása Word-kimenethez.

A pandoc docx-írója nem az osztályneveket, hanem a `custom-style` attribútumot
használja, és a `custom-style` bekezdésstílust CSAK a sima bekezdésekre teszi rá
– a listaelemekre nem. Ezért a dobozokban a lista kilógna a keretből.

A szkript ezért:
  1. a `::: {.box .tipp}` blokkokat `::: {custom-style="DobozTipp"}`-ra írja át;
  2. a `[Tipp]{.cimke}` címkét külön bekezdésbe teszi (a Wordben nincs
     `display:block`), és `custom-style="Cimke"`-re állítja;
  3. a dobozokon BELÜLI felsorolásokat és számozott listákat sima bekezdéssé
     alakítja gondolatjeles, illetve számozott előtaggal, hogy a doboz
     háttere és kerete rájuk is kiterjedjen;
  4. az önellenőrző kérdések összecsukható HTML-válaszait (`<details>`)
     keretezett bekezdéssé alakítja – a Wordben nincs értelme a
     „Válasz megjelenítése” gombnak;
  5. eltávolítja a videóelemet (a Word nem tudja lejátszani).
"""
import io, re, sys

TIPUSOK = {
    'definicio': 'Doboz Definíció', 'tipp': 'Doboz Tipp',
    'figyelem': 'Doboz Figyelem', 'melyebben': 'Doboz Mélyebben',
    'pelda': 'Doboz Példa', 'esettanulmany': 'Doboz Esettanulmány',
    'feladat': 'Doboz Feladat', 'celok': 'Doboz Tanulási célok',
}

NYITO = re.compile(r'^::: \{([^}]*)\}\s*$')
ZARO = re.compile(r'^:::\s*$')
# felsorolás, számozott lista és betűjeles (a), b)…) lista
LISTA = re.compile(r'^(\s*)(?:([-*+])|(\d+|[a-z]|[ivx]+)[.)])\s+(.*)$')
FOLYT = re.compile(r'^\s{2,}\S')


def doboz_nev(attr):
    osztalyok = re.findall(r'\.([\w-]+)', attr)
    for o in osztalyok:
        if o in TIPUSOK:
            return TIPUSOK[o]
    if 'szerkesztoi' in osztalyok:
        return 'Doboz Szerkesztői'
    return None


def doboz_torzs(sorok):
    """Doboz belsejének átalakítása: listák -> bekezdések, címke külön sorba."""
    ki, i, n = [], 0, len(sorok)
    while i < n:
        s = sorok[i]

        # címke önálló bekezdésbe
        m = re.match(r'^(\[[^\]]+\]\{\.cimke\})\s*(.*)$', s)
        if m:
            ki.append(m.group(1))
            ki.append('')
            if m.group(2).strip():
                sorok[i] = m.group(2)
                continue
            i += 1
            continue

        # táblázatot és kódblokkot érintetlenül hagyjuk
        if s.lstrip().startswith('|') or s.lstrip().startswith('```'):
            ki.append(s)
            i += 1
            continue

        m = LISTA.match(s)
        if m:
            behuzas, jel, szam, szoveg = m.groups()
            darabok = [szoveg.rstrip()]
            i += 1
            while i < n and FOLYT.match(sorok[i]) and not LISTA.match(sorok[i]):
                darabok.append(sorok[i].strip())
                i += 1
            egesz = ' '.join(darabok)
            melyseg = len(behuzas) // 2
            elotag = ' ' * (4 * melyseg)
            if szam:
                # a pont/zárójel elé escape kell, különben újra listát csinál belőle
                ki.append('%s%s\\) %s' % (elotag, szam, egesz)
                          if not szam.isdigit() else
                          '%s%s\\. %s' % (elotag, szam, egesz))
            else:
                ki.append('%s– %s' % (elotag, egesz))
            ki.append('')
            # a lista utáni üres sort ne duplázzuk
            if i < n and not sorok[i].strip():
                i += 1
            continue

        ki.append(s)
        i += 1

    # felesleges üres sorok összevonása
    tiszta = []
    for s in ki:
        if not s.strip() and tiszta and not tiszta[-1].strip():
            continue
        tiszta.append(s)
    while tiszta and not tiszta[-1].strip():
        tiszta.pop()
    return tiszta


def alakit(sz):
    # összecsukható válaszok -> keretezett bekezdés
    def valasz_csere(m):
        torzs = re.sub(r'</?p>', '', m.group(1))
        torzs = ' '.join(torzs.split())
        return '\n::: {custom-style="Doboz Válasz"}\n**Válasz.** %s\n:::\n' % torzs

    sz = re.sub(
        r'<details class="valasz"><summary>[^<]*</summary>\s*(.*?)\s*</details>',
        valasz_csere, sz, flags=re.S)

    # interaktív blokkok: a Wordben nem működnek, helyettük a `.statikus`
    # változat marad (a weben azt CSS rejti el)
    sz = re.sub(r'<!-- INTERAKTIV KEZDET -->.*?<!-- INTERAKTIV VEG -->', '',
                sz, flags=re.S)
    # a `.statikus` div maradhat: a pandoc docx-írója az ismeretlen osztályú
    # div tartalmát változatlanul átengedi

    # videó
    sz = re.sub(r'<video[^>]*>.*?</video>', '', sz, flags=re.S)
    sz = re.sub(r'<source [^>]*>', '', sz)

    # dobozok
    sorok = sz.split('\n')
    ki, i, n = [], 0, len(sorok)
    while i < n:
        m = NYITO.match(sorok[i])
        nev = doboz_nev(m.group(1)) if m else None
        if not nev:
            ki.append(sorok[i])
            i += 1
            continue
        j = i + 1
        while j < n and not ZARO.match(sorok[j]):
            j += 1
        ki.append('::: {custom-style="%s"}' % nev)
        ki.extend(doboz_torzs(sorok[i + 1:j]))
        ki.append(':::')
        ki.append('')
        ki.append('::: {custom-style="DobozKoz"}')
        ki.append('\u00a0')
        ki.append(':::')
        ki.append('')
        i = j + 1

    sz = '\n'.join(ki)
    sz = sz.replace(']{.cimke}', ']{custom-style="Cimke"}')
    # a Word nem tud SVG-t megjeleníteni: a PNG-változatra cserélünk
    sz = re.sub(r'(images/[^)\s]+)\.svg', r'\1.png', sz)
    return sz


if __name__ == '__main__':
    be = io.open(sys.argv[1], encoding='utf-8').read()
    ki = alakit(be)
    io.open(sys.argv[2], 'w', encoding='utf-8').write(ki)
    print('docx_prep: %d doboz, ebből %d válasz' % (
        ki.count('custom-style="Doboz'), ki.count('custom-style="Doboz Válasz"')))
