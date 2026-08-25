# -*- coding: utf-8 -*-
"""Képernyőkép tankönyvi ábrává alakítása.

A böngészőből mentett nyers képernyőképet vágja, kerettel látja el,
számozott jelölőket tesz rá, alá pedig jelmagyarázatot és forrássort ír.

Használat Pythonból:

    from kepernyokep import abra
    abra('nyers.jpg', 'images/matarka/01-kereso.png',
         vagas=(260, 20, 1310, 640),
         jelolok=[(50, 200, 'A gyors kereső – csak a cikkcímekben keres'),
                  (60, 265, 'A részletes kereső: mezőnkénti keresés')],
         forras='matarka.hu – a felület 2026. 08. 23-i állapota')

A jelölők koordinátái a MÁR MEGVÁGOTT képre vonatkoznak.
"""
import io
import os

from PIL import Image, ImageDraw, ImageFont

BETU = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
BETU_B = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
BETU_I = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf'

KERET = (74, 85, 104)        # #4a5568
JELOLO = (192, 86, 33)       # #c05621
SZOVEG = (31, 41, 51)        # #1f2933
HALVANY = (92, 107, 122)     # #5c6b7a
HATTER = (255, 255, 255)


def _sortor(rajz, szoveg, betu, szelesseg):
    """Szöveg tördelése adott pixelszélességre."""
    szavak, sorok, sor = szoveg.split(), [], ''
    for sz in szavak:
        proba = (sor + ' ' + sz).strip()
        if rajz.textlength(proba, font=betu) <= szelesseg:
            sor = proba
        else:
            if sor:
                sorok.append(sor)
            sor = sz
    if sor:
        sorok.append(sor)
    return sorok


def abra(be, ki, vagas=None, jelolok=(), forras='', cim='', meret=None,
         margo=54):
    """Egy képernyőképből tankönyvi ábrát készít.

    be       – a nyers képernyőkép útvonala
    ki       – a kimeneti PNG útvonala
    vagas    – (bal, fent, jobb, lent) a nyers képen, vagy None
    jelolok  – [(x, y, 'magyarázat'), …] a megvágott képen
    forras   – a forrássor szövege (felület + dátum)
    cim      – opcionális felirat a kép fölé
    meret    – a kimenet szélessége pixelben (arányos átméretezés)
    margo    – bal oldali sáv szélessége a jelölőknek (0 = a képre kerülnek)
    """
    kep = Image.open(be).convert('RGB')
    if vagas:
        kep = kep.crop(vagas)
    if meret and kep.width != meret:
        kep = kep.resize((meret, round(kep.height * meret / kep.width)),
                         Image.LANCZOS)

    # a jelölők a kép melletti sávba kerülnek, hogy ne takarjanak tartalmat
    if margo:
        sav = Image.new('RGB', (kep.width + margo, kep.height), HATTER)
        sav.paste(kep, (margo, 0))
        kep = sav

    r = ImageDraw.Draw(kep)
    fj = ImageFont.truetype(BETU_B, 22)

    # a körök ne fedjék egymást: legalább 38 pixel távolság
    korY, utolso = [], -1000
    for (_, y, _) in jelolok:
        uj = max(y, utolso + 38)
        korY.append(uj)
        utolso = uj

    for i, ((x, y, _), jy) in enumerate(zip(jelolok, korY), 1):
        if margo:
            jx = margo - 28
            r.line((jx + 17, jy, margo + x, y), fill=(224, 176, 136), width=2)
        else:
            jx, jy = x, y
        r.ellipse((jx - 16, jy - 16, jx + 16, jy + 16), fill=JELOLO,
                  outline=(255, 255, 255), width=3)
        w = r.textlength(str(i), font=fj)
        r.text((jx - w / 2, jy - 14), str(i), font=fj, fill=(255, 255, 255))

    # --- keret + alsó sáv ---
    fc = ImageFont.truetype(BETU_B, 19)
    fl = ImageFont.truetype(BETU, 17)
    fs = ImageFont.truetype(BETU_I, 15)
    parnа = 18
    seged = Image.new('RGB', (10, 10))
    rs = ImageDraw.Draw(seged)
    belso = kep.width - 2 * parnа

    sorok = []
    for i, (_, _, txt) in enumerate(jelolok, 1):
        elso = True
        for s in _sortor(rs, txt, fl, belso - 34):
            sorok.append((str(i) if elso else '', s))
            elso = False

    fejmagas = (parnа + 30) if cim else parnа
    labmagas = parnа + len(sorok) * 25 + (parnа + 22 if forras else 0)
    ki_kep = Image.new('RGB', (kep.width, fejmagas + kep.height + labmagas),
                       HATTER)
    ki_kep.paste(kep, (0, fejmagas))
    r = ImageDraw.Draw(ki_kep)
    r.rectangle((margo, fejmagas, kep.width - 1, fejmagas + kep.height - 1),
                outline=KERET, width=2)
    if cim:
        r.text((parnа, parnа - 6), cim, font=fc, fill=SZOVEG)

    y = fejmagas + kep.height + parnа
    for szam, s in sorok:
        if szam:
            r.text((parnа, y), szam + '.', font=fc, fill=JELOLO)
        r.text((parnа + 30, y), s, font=fl, fill=SZOVEG)
        y += 25
    if forras:
        y += parnа - 8
        r.text((parnа, y), 'Forrás: ' + forras, font=fs, fill=HALVANY)

    os.makedirs(os.path.dirname(ki) or '.', exist_ok=True)
    if ki.lower().endswith(('.jpg', '.jpeg')):
        # képernyőkép JPEG-ként töredéke a PNG méretének, láthatóan azonos
        ki_kep.save(ki, quality=88, optimize=True, subsampling=0)
    else:
        ki_kep.save(ki, optimize=True)
    return ki
