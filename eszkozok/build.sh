#!/usr/bin/env bash
# Előnézet és Word-változat előállítása R nélkül, csak pandokkal.
#   _preview/digitalis-kutatasmodszertan.html            – önmagában megnyitható (beágyazott képek)
#   _preview/digitalis-kutatasmodszertan$SUF-konnyu.html     – külső képekkel (images/ + media/ mellé kell)
#   _preview/digitalis-kutatasmodszertan.docx            – szerkeszthető Word
set -e
export LANG=C.UTF-8 LC_ALL=C.UTF-8
cd "$(dirname "$0")/.."
mkdir -p _preview

# --szerkesztoi: munkapéldány a szerkesztői megjegyzésekkel és a belső
# fejezetekkel együtt. Alapértelmezés: olvasói (hallgatói) változat.
MODE=""
SUF=""
CSAK_WEB=""
for kapcs in "$@"; do
  case "$kapcs" in
    --szerkesztoi) MODE="--szerkesztoi"; SUF="-szerkesztoi" ;;
    # --web: csak a HTML-változatok készülnek el (a Pages-hez); a Word-kimenet
    # kimarad, mert ahhoz Pillow és a sablon.docx is kell
    --web) CSAK_WEB="igen" ;;
  esac
done

# 0) a beagyazott interaktiv szkriptek szintaxisa: hibas JS eseten a widget
#    némán uresen jelenne meg a bongeszoben, ezert itt megallunk
python3 eszkozok/js_ellenoriz.py

# 0b) markdown-szintaxis: tapadó lábjegyzet-definíció és páratlan `:::` kerítés.
#     Mindkettő némán rossz kimenetet ad (a doboz nyers szövegként jelenne meg).
python3 eszkozok/forras_ellenoriz.py

python3 eszkozok/merge.py $MODE > _preview/konyv.md

FMT='markdown+fenced_divs+bracketed_spans+footnotes+pipe_tables+raw_html'

# 1) könnyű HTML – a képeket a lemezről tölti (a _preview mappából kell nyitni)
pandoc _preview/konyv.md --from="$FMT" --to=html5 --standalone --toc --toc-depth=4 \
  --css=../style.css --css=../eszkozok/preview.css \
  --include-after-body=eszkozok/preview.js \
  --output=_preview/digitalis-kutatasmodszertan$SUF-konnyu.html

# 1b) álszámozott listák: a sortöréskor sor elejére került évszám/lapszám a
#     bekezdés közepén listát nyitna. A forrásból nem látszik, a kimenetből igen.
python3 eszkozok/lista_ellenoriz.py _preview/digitalis-kutatasmodszertan$SUF-konnyu.html

# 2) önmagában megnyitható HTML – minden kép base64-ben beágyazva.
#    A videó NEM kerül bele (15 MB), helyette a Wikimedia Commons-link marad.
sed 's|<source src="media/portable_scanner_ocr.webm" type="video/webm" />||' \
  _preview/konyv.md > _preview/konyv-embed.md
pandoc _preview/konyv-embed.md --from="$FMT" --to=html5 --standalone --toc --toc-depth=4 \
  --css=style.css --css=eszkozok/preview.css \
  --include-after-body=eszkozok/preview.js \
  --embed-resources --resource-path=. \
  --output=_preview/digitalis-kutatasmodszertan$SUF.html

# 2b) könyv alakú HTML – oldalsó tartalomjegyzék, fejezetenkénti lapozás
#     A --section-divs kell hozzá: ebből tudjuk a fejezeteket kivágni.
pandoc _preview/konyv.md --from="$FMT" --to=html5 --standalone --section-divs \
  --output=_preview/_konyv-nyers$SUF.html
python3 eszkozok/konyvnezet.py _preview/_konyv-nyers$SUF.html \
  _preview/digitalis-kutatasmodszertan$SUF-konyv-konnyu.html

pandoc _preview/konyv-embed.md --from="$FMT" --to=html5 --standalone --section-divs \
  --embed-resources --resource-path=. \
  --output=_preview/_konyv-nyers-embed$SUF.html
python3 eszkozok/konyvnezet.py _preview/_konyv-nyers-embed$SUF.html \
  _preview/digitalis-kutatasmodszertan$SUF-konyv.html
rm -f _preview/_konyv-nyers$SUF.html _preview/_konyv-nyers-embed$SUF.html _preview/konyv-embed.md

if [ -n "$CSAK_WEB" ]; then
  echo "Kész (csak web):"
  ls -la _preview/digitalis-kutatasmodszertan$SUF*.html
  exit 0
fi

# 3) Word – saját sablonnal (címsorstílusok + színes dobozok)
if [ ! -f eszkozok/sablon.docx ]; then
  pandoc --print-default-data-file reference.docx > eszkozok/_alap-reference.docx
  python3 eszkozok/sablon.py
fi
python3 eszkozok/docx_prep.py _preview/konyv.md _preview/konyv-docx.md
pandoc _preview/konyv-docx.md --from="$FMT" --to=docx --toc --toc-depth=4 \
  --reference-doc=eszkozok/sablon.docx \
  --resource-path=. \
  --output=_preview/digitalis-kutatasmodszertan$SUF.docx
python3 eszkozok/docx_dobozok.py _preview/digitalis-kutatasmodszertan$SUF.docx
rm -f _preview/konyv-docx.md

echo "Kész:"
ls -la _preview/digitalis-kutatasmodszertan$SUF*.html _preview/digitalis-kutatasmodszertan$SUF.docx
