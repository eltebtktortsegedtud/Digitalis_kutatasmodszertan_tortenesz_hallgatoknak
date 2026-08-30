# -*- coding: utf-8 -*-
"""Álszámozott listák keresése a lefordított HTML-ben.

    python3 eszkozok/lista_ellenoriz.py _preview/valami.html

Miért kell. A markdown a sor elején álló „szám + pont” alakot listajelnek
veszi. Sortöréskor ez akaratlanul is előfordul – tipikusan évszámmal
(„…Budapest, Kronosz Kiadó,⏎2023. (Különösen…”), lapszámmal („…78.⏎(2007) 1.
sz. 173–176.”) vagy zárójeles rövidítéssel, amit a pandoc római számnak olvas
(„(DL)” = 550). Ilyenkor a bekezdés közepén megnyílik egy `<ol start="2023">`,
és a szöveg egy része listaelemmé csúszik – a forrásban viszont semmi sem
látszik belőle.

A forrásból ez nem dönthető el megbízhatóan (a valódi számozott listák is sor
elején kezdődnek), a kimenetből viszont igen: a kötetben minden valódi lista
1-től indul, tehát a 10-nél nagyobb kezdőértékű `<ol>` mind hibás.

Javítás a forrásban: a pontot vagy a nyitó zárójelet vissza kell perjelezni –
`2023\\.`, `\\(2007)`, `\\(DL)`. A `\\` a kimenetben nem látszik.
"""
import io
import re
import sys

# A valódi számozott listák 1-től indulnak; efölött biztosan sortörés okozta.
HATAR = 10


def ellenoriz(ut):
    t = io.open(ut, encoding='utf-8').read()
    gondok = []
    for m in re.finditer(r'<ol start="(\d+)"[^>]*>\s*<li>(.{0,80})', t, re.S):
        if int(m.group(1)) < HATAR:
            continue
        szoveg = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(2))).strip()
        gondok.append('<ol start="%s"> – a lista így kezdődik: „%s…"'
                      % (m.group(1), szoveg[:60]))
    return gondok


def main():
    if len(sys.argv) < 2:
        sys.stderr.write('lista_ellenoriz: adjon meg egy HTML-fájlt\n')
        sys.exit(2)
    osszes = 0
    for ut in sys.argv[1:]:
        gondok = ellenoriz(ut)
        if gondok:
            osszes += len(gondok)
            sys.stderr.write('\n%s\n' % ut)
            for g in gondok:
                sys.stderr.write('  - %s\n' % g)
    if osszes:
        sys.stderr.write(
            '\nlista_ellenoriz: %d álszámozott lista. A forrásban a sor elejére\n'
            'került számot vissza kell perjelezni (pl. `2023\\.`), majd újrafordítani.\n'
            % osszes)
        sys.exit(1)
    print('lista_ellenoriz: rendben')


if __name__ == '__main__':
    main()
