# -*- coding: utf-8 -*-
"""Word-sablon (reference.docx) generálása a tankönyvhöz.

Bemenet:  eszkozok/_alap-reference.docx  (pandoc --print-default-data-file reference.docx)
Kimenet:  eszkozok/sablon.docx

Beállítja:
  - a valódi, vázlatszintekkel ellátott címsorstílusokat (Címsor 1–4);
  - a kilenc doboztípus saját, szegélyezett és háttérszínes bekezdésstílusát;
  - a doboz-címke (Cimke) karakterstílust;
  - a törzsszöveg, idézet, kódblokk és táblázat stílusát.
A színek a style.css változóival egyeznek.
"""
import io, os, re, shutil, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ALAP = os.path.join(HERE, '_alap-reference.docx')
KI   = os.path.join(HERE, 'sablon.docx')

# doboztípus -> (stílusnév, fő szín, háttérszín)
DOBOZOK = [
    ('DobozDefinicio',     'Doboz Definíció',      '2B6CB0', 'EBF4FB'),
    ('DobozTipp',          'Doboz Tipp',           '2F855A', 'ECF7F0'),
    ('DobozFigyelem',      'Doboz Figyelem',       'B7791F', 'FDF6E7'),
    ('DobozMelyebben',     'Doboz Mélyebben',      '6B46C1', 'F3EEFC'),
    ('DobozPelda',         'Doboz Példa',          '4A5568', 'F2F4F7'),
    ('DobozEsettanulmany', 'Doboz Esettanulmány',  '2C7A7B', 'E9F5F5'),
    ('DobozFeladat',       'Doboz Feladat',        'C05621', 'FDF0E7'),
    ('DobozCelok',         'Doboz Tanulási célok', '2D3748', 'EEF1F5'),
    ('DobozSzerkesztoi',   'Doboz Szerkesztői',    'C53030', 'FFF5F5'),
    ('DobozValasz',        'Doboz Válasz',         '5C6B7A', 'F7F8FA'),
]

# címsorszint -> (méret félpontban, szín, térköz előtte, térköz utána)
CIMSOROK = {
    1: (36, '1F2933', 560, 200),
    2: (28, '2B6CB0', 380, 140),
    3: (23, '2D3748', 300, 110),
    4: (21, '4A5568', 240,  90),
}



SETTINGS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    ' xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
    ' xmlns:o="urn:schemas-microsoft-com:office:office"'
    ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    ' xmlns:v="urn:schemas-microsoft-com:vml"'
    ' xmlns:w10="urn:schemas-microsoft-com:office:word"'
    ' xmlns:sl="http://schemas.openxmlformats.org/schemaLibrary/2006/main">'
    '<w:zoom w:percent="100"/>'
    '<w:proofState w:spelling="clean" w:grammar="clean"/>'
    '<w:defaultTabStop w:val="720"/>'
    '<w:characterSpacingControl w:val="doNotCompress"/>'
    '<w:savePreviewPicture/>'
    '<w:footnotePr><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr>'
    # ez szünteti meg a Word „Kompatibilitási mód” feliratát
    '<w:compat>'
    '<w:compatSetting w:name="compatibilityMode"'
    ' w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
    '<w:compatSetting w:name="overrideTableStyleFontSizeAndJustification"'
    ' w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
    '<w:compatSetting w:name="enableOpenTypeFeatures"'
    ' w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
    '<w:compatSetting w:name="doNotFlipMirrorIndents"'
    ' w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
    '<w:compatSetting w:name="differentiateMultirowTableHeaders"'
    ' w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
    '</w:compat>'
    '<w:rsids/>'
    '<m:mathPr><m:mathFont m:val="Cambria Math"/><m:brkBin m:val="before"/>'
    '<m:brkBinSub m:val="--"/><m:smallFrac m:val="0"/><m:dispDef/>'
    '<m:lMargin m:val="0"/><m:rMargin m:val="0"/><m:wrapRight/>'
    '<m:intLim m:val="subSup"/><m:naryLim m:val="undOvr"/></m:mathPr>'
    # magyar nyelv alapértelmezésként (helyesírás-ellenőrzés, elválasztás)
    '<w:themeFontLang w:val="hu-HU"/>'
    '<w:clrSchemeMapping w:bg1="light1" w:t1="dark1" w:bg2="light2" w:t2="dark2"'
    ' w:accent1="accent1" w:accent2="accent2" w:accent3="accent3"'
    ' w:accent4="accent4" w:accent5="accent5" w:accent6="accent6"'
    ' w:hyperlink="hyperlink" w:followedHyperlink="followedHyperlink"/>'
    '<w:decimalSymbol w:val=","/><w:listSeparator w:val=";"/>'
    '</w:settings>'
)


def nyelv_hu(styles):
    """A Normal stílus nyelvét magyarra állítja."""
    if '<w:lang ' in styles:
        return re.sub(r'<w:lang [^/]*/>', '<w:lang w:val="hu-HU"/>', styles, count=1)
    return styles.replace(
        '<w:style w:styleId="Normal" w:type="paragraph"><w:name w:val="Normal"/>',
        '<w:style w:styleId="Normal" w:type="paragraph"><w:name w:val="Normal"/>', 1)


def doboz_stilus(sid, nev, fo, hatter, szerkesztoi=False):
    szegely_tipus = 'dashed' if szerkesztoi else 'single'
    bal_meret = '18' if not szerkesztoi else '8'
    return (
        f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="{sid}">'
        f'<w:name w:val="{nev}"/>'
        f'<w:basedOn w:val="BodyText"/><w:next w:val="{sid}"/><w:qFormat/>'
        f'<w:pPr>'
        f'<w:pBdr>'
        f'<w:top w:val="{szegely_tipus}" w:sz="6" w:space="6" w:color="{fo}"/>'
        f'<w:left w:val="{szegely_tipus}" w:sz="{bal_meret}" w:space="8" w:color="{fo}"/>'
        f'<w:bottom w:val="{szegely_tipus}" w:sz="6" w:space="6" w:color="{fo}"/>'
        f'<w:right w:val="{szegely_tipus}" w:sz="6" w:space="6" w:color="{fo}"/>'
        f'</w:pBdr>'
        f'<w:shd w:val="clear" w:color="auto" w:fill="{hatter}"/>'
        f'<w:spacing w:before="120" w:after="120"/>'
        f'<w:ind w:left="170" w:right="170"/>'
        f'</w:pPr>'
        f'<w:rPr><w:sz w:val="21"/></w:rPr>'
        f'</w:style>'
    )


def cimke_stilus():
    return (
        '<w:style w:type="character" w:customStyle="1" w:styleId="Cimke">'
        '<w:name w:val="Cimke"/><w:qFormat/>'
        '<w:rPr><w:b/><w:caps/><w:spacing w:val="24"/>'
        '<w:sz w:val="17"/><w:color w:val="404040"/></w:rPr>'
        '</w:style>'
    )


def cimsor_csere(styles):
    """A meglévő Heading1–4 stílusok kicserélése könyvszerű beállításokra."""
    for szint, (meret, szin, elotte, utana) in CIMSOROK.items():
        uj = (
            f'<w:style w:type="paragraph" w:styleId="Heading{szint}">'
            f'<w:name w:val="heading {szint}"/>'
            f'<w:basedOn w:val="Normal"/><w:next w:val="BodyText"/>'
            f'<w:link w:val="Heading{szint}Char"/>'
            f'<w:uiPriority w:val="9"/><w:qFormat/>'
            f'<w:pPr><w:keepNext/><w:keepLines/>'
            f'<w:spacing w:before="{elotte}" w:after="{utana}"/>'
            f'<w:outlineLvl w:val="{szint-1}"/></w:pPr>'
            f'<w:rPr><w:rFonts w:asciiTheme="majorHAnsi" w:hAnsiTheme="majorHAnsi" '
            f'w:eastAsiaTheme="majorEastAsia" w:cstheme="majorBidi"/>'
            f'<w:b/><w:color w:val="{szin}"/>'
            f'<w:sz w:val="{meret}"/><w:szCs w:val="{meret}"/></w:rPr>'
            f'</w:style>'
        )
        minta = re.compile(
            r'<w:style [^>]*w:styleId="Heading%d"[^>]*>.*?</w:style>' % szint, re.S)
        if minta.search(styles):
            styles = minta.sub(uj, styles, count=1)
        else:
            styles = styles.replace('</w:styles>', uj + '</w:styles>')
        # a hozzá tartozó karakterstílus (a Word navigációs ablakához nem kell,
        # de a w:link miatt léteznie kell)
        char_id = 'Heading%dChar' % szint
        if char_id not in styles:
            styles = styles.replace('</w:styles>',
                f'<w:style w:type="character" w:customStyle="1" w:styleId="{char_id}">'
                f'<w:name w:val="Heading {szint} Char"/>'
                f'<w:link w:val="Heading{szint}"/>'
                f'<w:rPr><w:b/><w:color w:val="{szin}"/><w:sz w:val="{meret}"/></w:rPr>'
                f'</w:style></w:styles>')
    return styles


def main():
    if not os.path.exists(ALAP):
        raise SystemExit('Hiányzik: %s\nFuttassa: pandoc --print-default-data-file '
                         'reference.docx > %s' % (ALAP, ALAP))

    zin = zipfile.ZipFile(ALAP)
    styles = zin.read('word/styles.xml').decode('utf-8')

    styles = cimsor_csere(styles)

    uj_stilusok = cimke_stilus()
    # vékony elválasztó két egymást követő doboz között (a Word egyébként
    # összeolvasztja az azonos szegélyű bekezdéseket egyetlen kerette)
    uj_stilusok += (
        '<w:style w:type="paragraph" w:customStyle="1" w:styleId="DobozKoz">'
        '<w:name w:val="DobozKoz"/><w:basedOn w:val="Normal"/>'
        '<w:pPr><w:spacing w:before="0" w:after="0" w:line="120" '
        'w:lineRule="exact"/></w:pPr>'
        '<w:rPr><w:sz w:val="8"/></w:rPr></w:style>')
    for sid, nev, fo, hatter in DOBOZOK:
        uj_stilusok += doboz_stilus(sid, nev, fo, hatter,
                                    szerkesztoi=(sid == 'DobozSzerkesztoi'))

    # törzsszöveg: sorköz és térköz
    styles = re.sub(
        r'(<w:style w:styleId="BodyText" w:type="paragraph">.*?<w:pPr>)(.*?)(</w:pPr>)',
        r'\1<w:spacing w:before="0" w:after="140" w:line="276" w:lineRule="auto"/>'
        r'<w:jc w:val="both"/>\3',
        styles, count=1, flags=re.S)

    styles = styles.replace('</w:styles>', uj_stilusok + '</w:styles>')

    with zipfile.ZipFile(KI, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            adat = zin.read(item.filename)
            if item.filename == 'word/styles.xml':
                adat = styles.encode('utf-8')
            elif item.filename == 'word/settings.xml':
                adat = SETTINGS.encode('utf-8')
            zout.writestr(item, adat)
    zin.close()
    print('sablon.docx kész – %d doboztípus + 4 címsorszint' % len(DOBOZOK))


if __name__ == '__main__':
    main()
