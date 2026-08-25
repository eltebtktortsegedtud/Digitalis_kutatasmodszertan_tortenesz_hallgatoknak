# -*- coding: utf-8 -*-
"""Markdown-szintaxis őrszem a fordítás előtt.

Két hibaosztályt fog meg, amelyek pandocban némán rossz kimenetet adnak:

1. LÁBJEGYZET-TAPADÁS. Ha egy `[^az]: szöveg` definíciót közvetlenül – üres sor
   nélkül – nem behúzott sor követ, azt a pandoc a lábjegyzet folytatásának
   veszi. Így egy egész bekezdés vagy egy `:::` doboznyitás beleolvad a
   lábjegyzetbe, és a doboz nyers szövegként jelenik meg.

2. PÁRATLAN `:::` KERÍTÉS. Fejezetenként a nyitó és a záró kerítéseknek ki kell
   egyenlíteniük egymást, különben a doboz a fejezet végéig terjed.

3. LÓGÓ HIVATKOZÁS A SZERKESZTŐI FÜGGELÉKRE. Az olvasói változatból kimaradnak a
   `merge.py` CSAK_SZERKESZTOI listáján szereplő fejezetek. Ha az olvasónak
   látszó szöveg (tehát nem `.szerkesztoi` dobozon belüli) ezekre hivatkozik, a
   hallgató olyasmit keresne a kötetben, ami nincs benne.

Hibánál nem nulla kilépési kóddal áll meg, hogy a build.sh megálljon.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GYOKER = os.path.dirname(HERE)

LABJEGYZET = re.compile(r'^\[\^[^\]]+\]:')
KERITES = re.compile(r'^:::')


def ellenoriz(ut):
    sorok = io.open(ut, encoding='utf-8').read().split('\n')
    gondok = []

    # 1) lábjegyzet-tapadás
    for i, sor in enumerate(sorok):
        if not LABJEGYZET.match(sor):
            continue
        if i + 1 >= len(sorok):
            continue
        kov = sorok[i + 1]
        if kov.strip() == '':
            continue
        if kov.startswith((' ', '\t')):
            continue           # szándékos, behúzott folytatás
        if LABJEGYZET.match(kov):
            continue           # következő lábjegyzet-definíció
        gondok.append(
            '%d. sor: lábjegyzet-definíció után üres sor nélkül jön '
            'a következő sor – a pandoc beolvasztja a lábjegyzetbe.\n'
            '        %s\n        %s' % (i + 1, sor[:70], kov[:70]))

    # 2) páratlan kerítés
    nyitva = 0
    elso_nyito = None
    for i, sor in enumerate(sorok):
        if not KERITES.match(sor):
            continue
        # a `::: {.box .tipp}` nyit, a magában álló `:::` zár
        if sor.strip() == ':::':
            nyitva -= 1
        else:
            if nyitva == 0:
                elso_nyito = i + 1
            nyitva += 1
    if nyitva != 0:
        gondok.append(
            'páratlan `:::` kerítés (egyenleg: %+d; az első lezáratlan '
            'nyitás a(z) %s. sor körül)' % (nyitva, elso_nyito))

    return gondok


def csak_szerkesztoi_fajlok():
    """A merge.py CSAK_SZERKESZTOI halmaza – egy helyen tartva a listát."""
    t = io.open(os.path.join(HERE, 'merge.py'), encoding='utf-8').read()
    m = re.search(r'CSAK_SZERKESZTOI\s*=\s*\{(.*?)\}', t, re.S)
    return set(re.findall(r"'([^']+\.Rmd)'", m.group(1))) if m else set()


def logo_hivatkozasok():
    """Olvasónak látszó hivatkozás olyan horgonyra, ami csak a szerkesztői
    változatban létezik."""
    csak_szerk = csak_szerkesztoi_fajlok()
    rejtett = set()
    for f in csak_szerk:
        ut = os.path.join(GYOKER, f)
        if not os.path.exists(ut):
            continue
        t = io.open(ut, encoding='utf-8').read()
        rejtett |= set(re.findall(r'\{#([\w-]+)', t))

    gondok = []
    for f in sorted(os.listdir(GYOKER)):
        if not f.endswith('.Rmd') or f in csak_szerk:
            continue
        benne = False
        for i, sor in enumerate(
                io.open(os.path.join(GYOKER, f), encoding='utf-8'), 1):
            if re.match(r'^::: *\{\.szerkesztoi\}', sor):
                benne = True
                continue
            if benne and sor.strip() == ':::':
                benne = False
                continue
            if benne:
                continue
            for h in re.findall(r'\]\(#([\w-]+)\)', sor):
                if h in rejtett:
                    gondok.append('%s:%d – az olvasói szövegben `#%s` '
                                  'hivatkozás, de ez a fejezet csak a '
                                  'szerkesztői változatban van benne'
                                  % (f, i, h))
    return gondok


def main():
    osszes = 0
    logo = logo_hivatkozasok()
    if logo:
        osszes += len(logo)
        sys.stderr.write('\nlógó hivatkozás a szerkesztői függelékre\n')
        for g in logo:
            sys.stderr.write('  - %s\n' % g)
    for f in sorted(os.listdir(GYOKER)):
        if not f.endswith('.Rmd'):
            continue
        gondok = ellenoriz(os.path.join(GYOKER, f))
        if gondok:
            osszes += len(gondok)
            sys.stderr.write('\n%s\n' % f)
            for g in gondok:
                sys.stderr.write('  - %s\n' % g)
    if osszes:
        sys.stderr.write('\nforras_ellenoriz: %d gond, a fordítás leáll.\n' % osszes)
        sys.exit(1)
    print('forras_ellenoriz: rendben')


if __name__ == '__main__':
    main()
