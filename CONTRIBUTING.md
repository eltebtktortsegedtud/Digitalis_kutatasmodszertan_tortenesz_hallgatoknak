# Fejlesztői útmutató

Ez a fájl a kötet **technikai** dokumentációja: hogyan fordul, milyen
konvenciókat használ, és hogyan kell javítani. A kötetről magáról a
[README](README.md), a szerkesztési szabályokról a `90-04-szerzoknek.Rmd`
(Szerzőknek: szerkesztési útmutató) szól.

## A projekt szerkezete

```
konyv/
├── index.Rmd                  # címoldal + előszó (YAML fejléc itt van)
├── _bookdown.yml              # fejezetsorrend, magyar feliratok
├── _output.yml                # kimeneti formátumok (gitbook, docx, pdf)
├── style.css                  # a callout-dobozok és a tipográfia
├── 00-…, 01-…, 02-… .Rmd      # fejezetek (a sorrendet a _bookdown.yml adja)
├── 90-… .Rmd                  # függelék (glosszárium, linkek, forrásjegyzék)
├── images/                    # fejezetenkénti almappákban a képek
├── media/                     # videó (OCR-fejezet)
├── oktatoi-segedlet.md        # megoldókulcsok – NEM része a tankönyvnek
└── eszkozok/                  # segédszkriptek
```

## Fordítás

A kötet **R nélkül, csak pandokkal** fordul – a `_bookdown.yml` és az
`_output.yml` megmarad, hogy a projekt bookdownnal is fordítható legyen, de a
napi munka és a publikálás az `eszkozok/build.sh`-n keresztül megy.

Szükséges: `pandoc` (3.x), `python3`; a Word-kimenethez `Pillow`; az ábrák
PNG-változatához `cairosvg`.

```bash
bash eszkozok/build.sh              # olvasói kiadás: HTML-változatok + Word
bash eszkozok/build.sh --web        # csak a HTML (ezt futtatja a CI is)
bash eszkozok/build.sh --szerkesztoi  # munkapéldány a szerkesztői megjegyzésekkel
```

A kimenet a `_preview/` mappába kerül:

| Fájl | Mire jó? |
|---|---|
| `…-konyv.html` | **Könyv alakú nézet**, oldalsó tartalomjegyzékkel, fejezetenkénti lapozással; minden kép beágyazva, egyetlen fájlban megnyitható. |
| `…-konyv-konnyu.html` | Ugyanaz, de a képeket a lemezről tölti – **ez megy a GitHub Pages-re**. |
| `…-konnyu.html` | Egybefüggő, egyhasábos változat: kereséshez, nyomtatáshoz. |
| `….docx` | Szerkeszthető Word-változat saját sablonnal: valódi címsorstílusok és színes dobozok. |

### Két kiadás

Az **olvasói** (alapértelmezett) kiadásból kimaradnak a `::: {.szerkesztoi}`
dobozok és a csak belső használatra szánt függelékek (forrásjegyzék,
Szerzőkalauz, A kötet állapota). A **szerkesztői** kiadás ezeket is tartalmazza:
ez a munkapéldány, és szándékosan **nem** kerül fel a nyilvános oldalra.

### Ellenőrzések

A fordítás megáll, ha valami elromlott:

- `eszkozok/js_ellenoriz.py` – a beágyazott widgetek JS-szintaxisa;
- `eszkozok/forras_ellenoriz.py` – tapadó lábjegyzet-definíció, páratlan `:::`
  kerítés, és olvasói szövegből a szerkesztői függelékre mutató hivatkozás.

Böngészős füstteszt (Playwright kell hozzá):

```bash
node eszkozok/qa.mjs       _preview/digitalis-kutatasmodszertan.html
node eszkozok/konyv_qa.mjs _preview/digitalis-kutatasmodszertan-konyv.html
```

### A Word-változat sablonja

A `.docx` nem a pandoc alapértelmezett kinézetével készül, hanem az
`eszkozok/sablon.docx` referenciadokumentummal. Ezt az `eszkozok/sablon.py`
állítja elő – ha módosítani kell (más szín, más betűméret), a Python-fájlt
szerkessze, ne a `.docx`-et, mert az újragenerálásnál felülíródik:

```bash
pandoc --print-default-data-file reference.docx > eszkozok/_alap-reference.docx
python3 eszkozok/sablon.py
```

A sablon a következőket állítja be:

- **Címsor 1–4** – valódi, vázlatszinttel (`outlineLvl`) ellátott Word-stílusok,
  ezért működik a navigációs ablak és a mezőként beszúrt tartalomjegyzék.
- **Tíz dobozstílus** (`Doboz – Definíció`, `Doboz – Tipp` stb.) – a HTML-lel
  azonos színekkel, szegéllyel és háttérrel; ezek a Word Stílusok panelján
  névvel megjelennek, tehát utólag egy helyen átszínezhetők.
- **`Doboz címke`** karakterstílus a doboz fejlécére.

Két segédszkript fut a pandoc előtt, illetve után:

- `eszkozok/docx_prep.py` – a `.box` osztályokat `custom-style` attribútummá
  írja át (a pandoc docx-írója csak ezt ismeri), a dobozon belüli
  felsorolásokat bekezdéssé alakítja, hogy ne lógjanak ki a keretből, és az
  önellenőrző kérdések összecsukható válaszait keretes bekezdéssé teszi.
- `eszkozok/docx_dobozok.py` – a dobozba ágyazott táblázatoknak megadja a doboz
  háttérszínét és keretét, mert a pandoc a bekezdésstílust táblázatra nem teszi rá.

> **A tartalomjegyzék üresen nyílik meg.** A pandoc mezőként szúrja be, a Word
> pedig nem tölti ki automatikusan. Megoldás: a tartalomjegyzékre jobb
> egérgomb → *Mező frissítése*, vagy `Ctrl+A`, majd `F9`.

### Ábrák és interaktív elemek

**Ábrák.** A könyv saját ábrái SVG-ben készülnek (`images/<fejezet>/*.svg`),
és minden ábrához tartozik egy azonos nevű PNG is. A HTML az SVG-t használja,
a Word a PNG-t – a cserét a `docx_prep.py` végzi automatikusan. Ha egy ábrát
módosít, a PNG-t is újra kell generálni:

```bash
python3 -c "
import glob, io, cairosvg
from PIL import Image
for f in glob.glob('images/*/*.svg'):
    buf = io.BytesIO()
    cairosvg.svg2png(url=f, write_to=buf, scale=1.6)
    buf.seek(0)
    im = Image.open(buf).convert('RGB').quantize(colors=256, method=Image.MEDIANCUT)
    im.save(f[:-4] + '.png', optimize=True)
"
```

**Az ábrák betűmérete.** A feliratoknak olvasható méretűnek kell lenniük a
törzsszöveg mellett. A vektoros ábrák a megjelenítéskor kilóghatnak a
szedéstükörből, és a betűméretük fájlonként a lehető legnagyobbra van állítva –
addig, amíg még egyetlen felirat sem lóg ki a dobozából, semmi nem csúszik ki a
rajzterületről, és két sor sem fedi egymást. Új ábránál ugyanezt érdemes
szemre ellenőrizni: nyissa meg az ábrát ~1050 képpont szélességben, és nézze
meg, olvasható-e.

**Interaktív elemek.** A HTML-változat tartalmazhat kattintható gyakorlót
(lásd a [Mi a forrás?](#mi-a-forras) fejezetet). A konvenció:

1. a widget HTML-je és JavaScriptje `<!-- INTERAKTIV KEZDET -->` és
   `<!-- INTERAKTIV VEG -->` közé kerül;
2. közvetlenül utána egy `::: {.statikus}` blokk tartalmazza ugyanazt a
   feladatot **statikus formában** (rendszerint doboz + táblázat);
3. a `style.css` a weben elrejti a `.statikus` blokkot, a `docx_prep.py` pedig
   a Word-változatból kihagyja az interaktív blokkot.

Így mindkét kimenet teljes, és nem kell két helyen karbantartani a tartalmat.

> **A widget HTML-jét behúzás és üres sor nélkül kell írni.** A markdown a
> négy szóközzel behúzott sort kódblokknak veszi, az üres sor pedig lezárja a
> nyers HTML-blokkot – mindkettő szétesett kimenetet ad.

A megoldókulcsok az `oktatoi-segedlet.md` fájlba kerülnek, soha nem a
fejezetbe.

### Javítás Wordben, visszavezetés a forrásba

A Word-változat **nem** a könyv forrása – a forrás mindig a `.Rmd` fájl. A
Wordben végzett javítások ezért nem „mentődnek vissza” maguktól; át kell őket
vezetni. Ehhez a következő munkamenet működik:

1. A Wordben kapcsolja be a **Változások követését** (*Véleményezés →
   Változások követése*), és úgy javítson. Ami átfogalmazást vagy szerkezeti
   változtatást igényel, azt inkább **Megjegyzésként** írja oda.
2. Küldje vissza a fájlt.
3. A javítások kiolvasása:

   ```bash
   python3 eszkozok/visszaolvas.py javitott.docx javitasok.md
   ```

   A szkript táblázatot készít, amelyben minden javítás mellett ott áll, hogy
   **melyik `.Rmd` fájlban, melyik alcím alatt** van – a fejezetazonosítást a
   Word-könyvjelzőkből végzi, ezért akkor is eltalálja, ha közben a fejezetcím
   megváltozott.
4. A javítások átvezetése a `.Rmd` fájlokba, majd `bash eszkozok/build.sh`.

> **Amit ne a Wordben javítson.** A `90-01-glosszarium.Rmd`,
> `90-02-linkgyujtemeny.Rmd` és `90-05-allapot.Rmd` **generált** fájl: a
> fejezetek „Kulcsfogalmak”, illetve „Linkek és eszközök” szakaszaiból épül
> újra minden fordításnál. Az itt végzett javítás a következő build során
> elveszik – a fogalmat vagy a linket a **fejezetben** kell javítani.
>
> Ugyanígy: doboz hozzáadását vagy törlését, fejezetek átrendezését elég
> megjegyzésben jelezni – ezeket a forrásban egyszerűbb elvégezni, mint a
> Wordben.

Az előnézeti HTML gitbook-szerű, rögzített oldalsó tartalomjegyzéket kap
(`eszkozok/preview.css` + `eszkozok/preview.js`): fejezetenként összecsukható, és
görgetéskor kiemeli az éppen olvasott fejezetet. Ez **csak az előnézethez**
tartozik – a valódi `bookdown::gitbook` kimenet ezt saját maga megoldja, ott ez a
két fájl nem játszik szerepet.

Az OCR-fejezet videója (`media/portable_scanner_ocr.webm`, 15 MB) a beágyazott
HTML-ből mérethatékonysági okból kimarad; ott a Wikimedia Commons-link a
tartalék. A könnyű HTML-ben és a bookdown-kimenetben lejátszható.

## Közzététel: GitHub Pages és DOI

### 1. A repó otthona és az első feltöltés

A kötet hivatalos otthona a tanszéki fiók:
<https://github.com/eltebtktortsegedtud/Digitalis_kutatasmodszertan_tortenesz_hallgatoknak>

A `eltebtktortsegedtud` **egyéni GitHub-fiók**, nem szervezet. Ebből következik,
hogy egy repót nem lehet oda „átdobni": a másik fióknak előbb írási jogot kell
adnia. A menet:

1. **Belépve a tanszéki fiókkal** hozzon létre egy **üres** repót
   `Digitalis_kutatasmodszertan_tortenesz_hallgatoknak` néven – README,
   `.gitignore` és licenc **nélkül**, mert ezek a projektben már megvannak.
2. Ugyanott: **Settings → Collaborators → Add people**, és vegye fel a saját
   fiókját (`ringorsolya`) írási joggal. E nélkül a GitHub Desktop nem tud
   feltölteni, mert az a személyes fiókjával van bejelentkezve.
3. A meghívót fogadja el a személyes fiókjából (e-mailben vagy a GitHubon).
4. A GitHub Desktopban, a helyi repónál: **Repository → Repository settings… →
   Remote**, és írja át a címet a fenti újra. Utána **Push origin**.

Ezzel a teljes előzmény átkerül. A személyes repó ettől még megmarad; ha
elavultként ott hagyja, érdemes a README-jét egy soros átirányítássá alakítani,
mert a GitHub Pages **nem** irányít át automatikusan az új címre.

> **Ha a tanszéki fiókból később szervezet lesz.** Intézményi tananyagnál a
> GitHub *Organization* tartósabb megoldás, mint egy egyéni fiók: több
> tulajdonosa lehet, és nem egyetlen ember jelszavához kötődik. A GitHub egyéni
> fiókot szervezetté tud alakítani, de ez a fiókot megszünteti mint
> bejelentkezési lehetőséget – ezért a döntést a DOI kiadása **előtt** érdemes
> meghozni.

**A további körökben** ugyanez a menet, csak rövidebb: a Desktop magától
észreveszi a módosított fájlokat → összefoglaló → **Commit to main** → **Push
origin**. A `.gitignore` gondoskodik róla, hogy a fordítási melléktermékek
(`_preview/`, `_site/`, `_publikalas/`) és a megoldókulcs ne kerüljenek fel –
ezek meg sem jelennek a Desktop listájában.

### 2. A Pages bekapcsolása

A repó **Settings → Pages** oldalán a *Source* legyen **GitHub Actions**. Ezután
minden `main`-ági változtatás automatikusan újrafordul és kikerül; a munkát a
`.github/workflows/pages.yml` végzi:

1. pandoc telepítése,
2. `bash eszkozok/build.sh --web` – olvasói kiadás, csak HTML,
3. `python3 eszkozok/oldal.py _site` – az oldal összeállítása,
4. böngészős füstteszt (`eszkozok/konyv_qa.mjs`) – ha ez elbukik, nem publikál,
5. közzététel.

A kész cím – <https://eltebtktortsegedtud.github.io/Digitalis_kutatasmodszertan_tortenesz_hallgatoknak/> –
már be van írva a [README](README.md) tetejére, a `CITATION.cff` `url` mezőjébe
és a kötet kolofonjába.

> **Csak az olvasói kiadás publikus.** Az `oldal.py` leáll, ha a publikálandó
> HTML-ben szerkesztői doboz maradt. A megoldókulcs (`oktatoi-segedlet.md`)
> nincs a repóban – a `.gitignore` kizárja, mert a fájl maga írja elő, hogy nem
> osztható meg a hallgatókkal.

### 3. DOI a Zenodóról

1. Belépés a [Zenodóra](https://zenodo.org/) GitHub-fiókkal, az alkalmazás
   engedélyezése.
2. A Zenodo GitHub-beállításainál a repót **On** állásba kapcsolni.
   (A Zenodo csak nyilvános repót lát.)
3. A GitHubon **új kiadást (release)** létrehozni, például `v0.1` néven.
   (Kiadást a GitHub Desktopból nem lehet készíteni – ez a `github.com`-on
   megy: a repó jobb oldali sávjában *Releases → Create a new release*.)

Ettől kezdve minden kiadás automatikusan kap egy **verzió-DOI**-t, és a rekord
kap egy **concept DOI**-t is, amely mindig a legfrissebb változatra mutat. A
tantárgyleírásba és a kolofonba a concept DOI való; egy konkrét változatra
hivatkozó olvasó a verzió-DOI-t használja.

A Zenodo-rekord metaadatait a `.zenodo.json` adja (típus: könyv, nyelv: magyar,
licenc, szerzők, kulcsszavak) – ezt a kiadás előtt érdemes átnézni. A DOI
megérkezése után:

- a `CITATION.cff`-ben feloldani a `doi:`, `repository-code:` és `url:` sorokat,
- a kolofonban (`00-kolofon.Rmd`) kitölteni a DOI-t,
- és újra kiadni.

### 4. Verziószámozás

A kötet verziószáma három helyen szerepel, és együtt kell mozogniuk: a
fejezetek fejlécében (`Verzió / dátum`), a `CITATION.cff`-ben (`version`,
`date-released`) és a kolofonban. Kiadás előtt érdemes végigellenőrizni.

## A callout-dobozok

A Szerzőkalauz hétféle dobozát fenced div-ek valósítják meg:

```markdown
::: {.box .definicio}
[Definíció]{.cimke}
**Fogalom: forrás**

A definíció szövege.
:::
```

Elérhető osztályok: `definicio`, `tipp`, `figyelem`, `melyebben`, `pelda`,
`esettanulmany`, `feladat`, `celok`, valamint a `szerkesztoi` (ez utóbbi
**nem tankönyvi tartalom**, a végleges verzióból ki kell kerülnie).

Önellenőrző kérdéseknél a válasz összecsukható:

```html
<details class="valasz"><summary>Válasz megjelenítése</summary>
<p>A válasz szövege.</p>
</details>
```

## Fontos tudnivalók a v0.1-ről

- A kötet **nem tartalmaz kitalált tartalmat.** Ahol nem állt rendelkezésre
  kidolgozott anyag, ott a fejezet vázlata és a felhasználható, ellenőrzött
  források listája szerepel.
- Minden szerkesztői beavatkozás jelölve van `::: {.szerkesztoi}` dobozban.
  Ezek listája a *Mi honnan származik?* függelékben található.
- A `glosszarium` és a `linkgyujtemeny` fejezet **generált**: az
  `eszkozok/glosszarium.py` és `eszkozok/linkek.py` szkriptek állítják elő a
  fejezetek „Kulcsfogalmak”, illetve „Linkek és eszközök” szakaszaiból. Ha egy
  fejezetben módosul a kulcsfogalom-lista, futtassa újra a szkriptet.
