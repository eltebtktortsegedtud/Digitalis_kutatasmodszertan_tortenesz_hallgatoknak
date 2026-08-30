# Digitális kutatásmódszertan történészeknek

Online tankönyv történelem alapszakos hallgatóknak.

**ELTE BTK, Történelem Segédtudományai Tanszék** · kurzuskód: **BBN-DIG-001/TÖR**
· verzió: **v0.1 (2026. augusztus)**

📖 **A könyv itt olvasható:** <https://eltebtktortsegedtud.github.io/Digitalis_kutatasmodszertan_tortenesz_hallgatoknak/>

_(Az oldal a Pages bekapcsolása után, az első feltöltést követően jelenik meg.)_

---

## Miről szól?

Gyakorlatorientált tankönyv arról, hogyan keres a történész szakirodalmat és
forrást digitális eszközökkel, mit jelent az adat a történettudományban, és hol
vannak ezeknek az eszközöknek a korlátai. Minden fejezet magyar történeti
példákon dolgozik, és olyan alkalmazásokkal, amelyek legalább próbaverzióban
ingyenesen elérhetők.

A kötet öt részre tagolódik – **Alapok**, **Szakirodalom**, **Források**, **Adat
a történettudományban**, **Kitekintés** –, ezt szószedet és linkgyűjtemény zárja.

## Szerzők

Szerkesztő, tárgyfelelős: **Ring Orsolya**.

Fejezetszerzők: Bakó Zsigmond, Gyulai Katalin, Havasi-Mészáros Dániel,
Kulcsár Anna, Ring Orsolya, Selmeczi Péter. Hogy melyik fejezetet ki írta, a
kötet **Kolofon** fejezete sorolja fel.

## Szerkezet

| Mappa / fájl | Mi van benne |
|---|---|
| `*.Rmd` | a fejezetek forrása, a `_bookdown.yml`-ben megadott sorrendben |
| `images/` | a magyarázó ábrák (SVG + a Word-kiadáshoz generált PNG) és a képernyőképek |
| `media/` | a beágyazott videó |
| `eszkozok/` | a fordítást és az ellenőrzést végző szkriptek |
| `style.css` | a kötet stíluslapja |

## Fordítás

A kötet **R nélkül**, csak pandokkal fordul. Szükséges: `pandoc` (3.x) és
`python3`; a Word-kimenethez `Pillow` is.

```bash
bash eszkozok/build.sh          # olvasói kiadás: HTML-változatok + Word
bash eszkozok/build.sh --web    # csak a HTML-változatok (ezt futtatja a CI is)
```

A részletek – a két kiadás különbsége, az ellenőrzések, a Word-sablon, az
ábrakonvenciók, a Wordben végzett javítások visszavezetése – a
[fejlesztői útmutatóban](CONTRIBUTING.md) állnak.

## Licenc

A kötet szövege és a hozzá készült ábrák:
**[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.hu)**
– nevezze meg a szerzőket, ne használja kereskedelmi célra, és a származékos
művet ugyanígy adja tovább.

**A mások felületeiről készült képernyőképekre ez nem terjed ki.** A kötet
számos szolgáltatásról (Arcanum, Hungaricana, Europeana, Zotero és mások)
tartalmaz képernyőképet; ezek a saját jogosultjaikat illetik, és oktatási célú
idézésként szerepelnek. Újrafelhasználásukhoz külön engedély kell. Részletek a
[LICENSE](LICENSE) fájlban.

## Hivatkozás

A hivatkozási adatokat a [`CITATION.cff`](CITATION.cff) tartalmazza – a GitHub
jobb oldali sávjában a „Cite this repository” gombbal kimásolható.

## Hibát talált?

Nyisson egy [issue-t](../../issues), vagy írjon a szerkesztőnek:
Ring Orsolya, <ring.orsolya@gmail.com>. A képernyőképek elavulása külön is
hasznos jelzés: a bemutatott felületek folyamatosan változnak.
