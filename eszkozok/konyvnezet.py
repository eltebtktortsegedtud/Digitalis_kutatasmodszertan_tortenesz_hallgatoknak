# -*- coding: utf-8 -*-
"""A pandoc-kimenetből könyv alakú HTML-t készít.

A bookdown gitbook-kimenetét közelíti R nélkül:
  * bal oldali, részekre tagolt tartalomjegyzék, kereséssel;
  * fejezetenkénti lapozás (egyszerre egy fejezet látszik);
  * olvasható szélességű, talpas betűs szedéstükör;
  * előző/következő navigáció és nyílbillentyűk.

Használat:
    python3 eszkozok/konyvnezet.py be.html ki.html
"""
import io
import re
import sys


def szakaszokra_bont(torzs):
    """A legfelső szintű <section class="level1"> elemek kigyűjtése."""
    darabok, i = [], 0
    # a pandoc a hosszú nyitótageket sortöréssel írja ki, ezért \s+ kell
    minta = re.compile(r'<section id="([^"]*)"\s+class="level1([^"]*)">')
    while True:
        m = minta.search(torzs, i)
        if not m:
            break
        # a záró párját mélységszámlálással keressük meg
        mely, j = 1, m.end()
        while mely:
            k = re.compile(r'<section\b|</section>').search(torzs, j)
            if not k:
                j = len(torzs)
                break
            mely += 1 if k.group(0) == '<section' else -1
            j = k.end()
        darabok.append({
            'id': m.group(1),
            'osztaly': m.group(2).strip(),
            'html': torzs[m.start():j],
        })
        i = j
    return darabok


def cim(darab):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', darab['html'], re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else '(cím nélkül)'


def alcimek(darab):
    """A fejezeten belüli másodszintű címek (horgony, szöveg) párban.

    A --section-divs kimenetben az azonosító a <section> elemen ül, nem a
    címsoron, ezért a szakaszdobozból olvassuk ki."""
    ki = []
    minta = re.compile(
        r'<section id="([^"]+)"\s+class="level2[^"]*">\s*<h2[^>]*>(.*?)</h2>', re.S)
    for m in minta.finditer(darab['html']):
        sz = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        if sz:
            ki.append((m.group(1), sz))
    return ki


def resz_e(darab):
    """Rész-elválasztó: h1-en kívül nincs benne érdemi tartalom."""
    maradek = re.sub(r'<h1[^>]*>.*?</h1>', '', darab['html'], flags=re.S)
    maradek = re.sub(r'</?section[^>]*>', '', maradek)
    return len(re.sub(r'<[^>]+>|\s', '', maradek)) < 40


CSS = """
:root{
  /* rem-ben, hogy a gyökér-betűmérettel együtt skálázódjon */
  --sav: 16.5rem;
  /* a szedéstükör: szélesebb hasáb, és a bal oldali üres sáv legfeljebb
     ekkora legyen – így a szöveg nem sodródik el az oldalsávtól */
  --hasab: 46rem;
  --bal-max: 3.5rem;
  --papir:#fffdfa; --tinta:#22282f; --halk:#6b7683;
  --vonal:#e4e0d8; --kiemel:#2b6cb0;
}
*{box-sizing:border-box}
/* A teljes elrendezés rem-ben van megadva, ezért a gyökér-betűméret egyetlen
   értékével arányosan nagyítható minden: a szöveg, a címek, az oldalsáv és a
   szedéstükör szélessége is. Szűkebb ablakon visszaveszünk belőle. */
html{scroll-behavior:smooth;font-size:19px}
@media (max-width:1250px){html{font-size:17.5px}}
@media (max-width:1000px){html{font-size:16px}}
/* a pandoc alapstílusa szűk hasábra állítja a <body>-t – ezt visszavesszük,
   mert az elrendezést itt az oldalsáv és a szedéstükör adja */
body{
  max-width:none!important; margin:0!important; padding:0!important;
  background:var(--papir); color:var(--tinta);
  font-family:Georgia,"Times New Roman",serif;
  -webkit-font-smoothing:antialiased;
}

/* ---------------- oldalsáv ---------------- */
#sav{
  position:fixed; inset:0 auto 0 0; width:var(--sav);
  background:#f6f4ef; border-right:1px solid var(--vonal);
  display:flex; flex-direction:column; z-index:30;
}
#sav .fejlec{padding:1.25rem 1.1rem .8rem;border-bottom:1px solid var(--vonal)}
#sav .fejlec .konyvcim{font-size:1.05rem;font-weight:700;line-height:1.3}
#sav .fejlec .alcim{font-size:.85rem;color:var(--halk);margin-top:.3rem;
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
#kereso{
  width:100%;margin-top:.7rem;padding:.45rem .6rem;font-size:.9rem;
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif;
  border:1px solid var(--vonal);border-radius:4px;background:#fff;color:var(--tinta);
}
#kereso:focus{outline:2px solid #c9d8ea;outline-offset:-1px}
#tj{
  flex:1;overflow-y:auto;overscroll-behavior:contain;
  padding:.7rem .6rem 3rem;font-size:.95rem;line-height:1.45;
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif;
}
#tj .resz{
  margin:1.1rem .5rem .35rem;font-size:.78rem;font-weight:700;
  letter-spacing:.09em;text-transform:uppercase;color:#9aa4b0;
}
#tj a.fej{
  display:block;padding:.32rem .55rem;border-radius:4px;
  color:#3d4753;text-decoration:none;border-left:2px solid transparent;
}
#tj a.fej:hover{background:#ece8e0;color:#1a365d}
#tj a.fej.aktiv{background:#e6eef8;color:#1a365d;font-weight:600;
  border-left-color:var(--kiemel)}
#tj .alszint{display:none;margin:.15rem 0 .5rem .55rem;
  border-left:1px solid var(--vonal);padding-left:.5rem}
#tj a.fej.aktiv + .alszint{display:block}
#tj .alszint a{display:block;padding:.2rem .4rem;color:#6b7683;
  text-decoration:none;font-size:.88rem;border-radius:3px}
#tj .alszint a:hover{background:#ece8e0;color:#1a365d}
#tj .lablec{margin:1.6rem .6rem 0;padding-top:.8rem;border-top:1px solid var(--vonal);
  font-size:.8rem;color:#9aa4b0}

/* ---------------- törzs ---------------- */
#torzs{margin-left:var(--sav);min-width:0;min-height:100vh;
  display:flex;flex-direction:column}
.lap{max-width:calc(var(--hasab) + var(--bal-max) + 2rem);
  margin:0 auto 0 0; padding:2.6rem 2rem 1rem var(--bal-max);
  width:100%;flex:1}
section.level1{display:none}
section.level1.mutat{display:block;animation:be .18s ease-out}
@keyframes be{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}

.lap{font-size:1.02rem;line-height:1.75}
.lap p{margin:0 0 1.05em}
.lap h1{font-size:1.9rem;line-height:1.2;margin:0 0 1.6rem;letter-spacing:-.01em}
.lap h2{font-size:1.32rem;margin:2.4rem 0 .8rem;line-height:1.3;
  padding-bottom:.3rem;border-bottom:1px solid var(--vonal)}
.lap h3{font-size:1.1rem;margin:1.9rem 0 .6rem}
.lap h4{font-size:1rem;margin:1.5rem 0 .5rem}
.lap a{color:#1a5fa8}
.lap img{max-width:100%;height:auto;display:block;margin:0 auto}
.lap figure{margin:1.8rem 0}
/* Az ábrák a szedéstükör szélességét követik – így a képernyőképek és a
   rajzok mérete arányban marad a törzsszöveggel. A felirataik olvashatóságáról
   a nagyobb gyökér-betűméret és az ábrákon megnövelt betűk gondoskodnak. */
.lap figure{width:100%}
/* a vektoros ábrák kitöltik a rendelkezésre álló szélességet – a raszteres
   képernyőképek nem, mert a natív méretük fölé nagyítva elmosódnának */
.lap figure img[src$=".svg"],
.lap figure img[src^="data:image/svg"]{width:100%;height:auto}
.lap figcaption{font-size:.86rem;color:var(--halk);line-height:1.5;
  margin-top:.6rem;padding:0 .2rem}
.lap table{border-collapse:collapse;width:100%;font-size:.9rem;
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.45}
.lap .tabla-gorgo{overflow-x:auto;margin:1.4rem 0}
.lap th,.lap td{border:1px solid var(--vonal);padding:.45rem .6rem;
  text-align:left;vertical-align:top}
.lap th{background:#f4f1ec;font-weight:600}
.lap blockquote{margin:1.4rem 0;padding:.2rem 0 .2rem 1.1rem;
  border-left:3px solid var(--vonal);color:#48525e}
.lap code{font-size:.9em;background:#f1efe9;padding:.1em .3em;border-radius:3px}
.lap pre{background:#f6f4ef;border:1px solid var(--vonal);border-radius:5px;
  padding:.9rem 1rem;overflow-x:auto;font-size:.85rem;line-height:1.5}
.lap pre code{background:none;padding:0}
.lap hr{border:0;border-top:1px solid var(--vonal);margin:2.4rem 0}
.lap ol,.lap ul{padding-left:1.35rem}
.lap li{margin:.3em 0}
.lap details{margin:.8rem 0}
.lap summary{cursor:pointer;color:#1a5fa8;font-size:.95rem}

/* címoldal */
#cimoldal{display:none;text-align:center;padding-top:7rem}
#cimoldal.mutat{display:block}
#cimoldal .fo{font-size:2.5rem;line-height:1.15;margin:0 0 1rem;letter-spacing:-.02em}
#cimoldal .al{font-size:1.15rem;color:var(--halk);margin:0 0 3rem;font-style:italic}
#cimoldal .szerzo{font-size:1rem;margin:0 0 .4rem}
#cimoldal .verzio{font-size:.9rem;color:var(--halk)}
#cimoldal .vonal{width:5rem;height:2px;background:var(--vonal);margin:2.5rem auto}

/* lapozó */
#lapozo{
  max-width:calc(var(--hasab) + var(--bal-max) + 2rem);
  margin:0 auto 0 0;width:100%;
  padding:2rem 2rem 4rem var(--bal-max);display:flex;gap:1rem;
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif;
}
#lapozo a{
  flex:1;text-decoration:none;color:#3d4753;border:1px solid var(--vonal);
  border-radius:6px;padding:.75rem .9rem;background:#fff;min-width:0;
}
#lapozo a:hover{border-color:#c3cbd4;background:#fbfaf7}
#lapozo .iranyt{display:block;font-size:.7rem;letter-spacing:.08em;
  text-transform:uppercase;color:#9aa4b0;margin-bottom:.2rem}
#lapozo .cim{display:block;font-size:.9rem;line-height:1.35;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#lapozo .kov{text-align:right}
#lapozo a.rejt{visibility:hidden}

#menugomb{display:none}
@media (max-width:900px){
  #sav{transform:translateX(-100%);transition:transform .2s}
  #sav.nyit{transform:none;box-shadow:0 0 40px rgba(0,0,0,.18)}
  #torzs{margin-left:0;padding-left:0;padding-right:0}
  .lap{padding:4.2rem 1.1rem 1rem;max-width:none}
  #lapozo{padding:1.5rem 1.1rem 3rem;flex-direction:column}
  #menugomb{
    display:block;position:fixed;top:.7rem;left:.7rem;z-index:40;
    background:#fff;border:1px solid var(--vonal);border-radius:6px;
    padding:.45rem .7rem;font-size:1rem;cursor:pointer;
  }
}
@media print{
  #sav,#lapozo,#menugomb{display:none}
  #torzs{margin-left:0;padding-left:0;padding-right:0}
  section.level1{display:block!important;page-break-before:always}
  .lap{max-width:none;padding:0}
}
"""

JS = """
(function(){
  var lapok = Array.prototype.slice.call(
      document.querySelectorAll('#torzs section.level1'));
  var cimoldal = document.getElementById('cimoldal');
  var mind = [cimoldal].concat(lapok);
  var tjLinkek = Array.prototype.slice.call(document.querySelectorAll('#tj a.fej'));
  var lapozo = document.getElementById('lapozo');
  var elozo = lapozo.children[0], kov = lapozo.children[1];
  var hol = 0;

  function nevSzerint(i){
    if(i === 0) return 'Címoldal';
    var h = lapok[i-1].querySelector('h1');
    return h ? h.textContent.trim() : '';
  }

  function mutat(i, horgony){
    if(i < 0 || i >= mind.length) return;
    mind.forEach(function(l){ l.classList.remove('mutat'); });
    mind[i].classList.add('mutat');
    hol = i;
    tjLinkek.forEach(function(a, n){ a.classList.toggle('aktiv', n === i); });
    var a = tjLinkek[i];
    if(a && a.scrollIntoView) a.scrollIntoView({block:'nearest'});

    elozo.classList.toggle('rejt', i === 0);
    kov.classList.toggle('rejt', i === mind.length - 1);
    if(i > 0) elozo.querySelector('.cim').textContent = nevSzerint(i-1);
    if(i < mind.length-1) kov.querySelector('.cim').textContent = nevSzerint(i+1);

    if(horgony){
      var cel = document.getElementById(horgony);
      if(cel){ cel.scrollIntoView(); return; }
    }
    window.scrollTo(0, 0);
  }

  // tartalomjegyzék
  tjLinkek.forEach(function(a, n){
    a.addEventListener('click', function(e){ e.preventDefault(); mutat(n); zar(); });
  });
  document.querySelectorAll('#tj .alszint a').forEach(function(a){
    a.addEventListener('click', function(e){
      e.preventDefault();
      var id = a.getAttribute('href').slice(1);
      var cel = document.getElementById(id);
      if(!cel) return;
      var lap = cel.closest('section.level1');
      mutat(lap ? mind.indexOf(lap) : hol, id);
      zar();
    });
  });

  // belső hivatkozások: előbb fejezetet váltunk, aztán ugrunk
  document.getElementById('torzs').addEventListener('click', function(e){
    var a = e.target.closest('a[href^="#"]');
    if(!a) return;
    var id = a.getAttribute('href').slice(1);
    if(!id) return;
    var cel = document.getElementById(id);
    if(!cel) return;
    var lap = cel.closest('section.level1');
    if(lap && !lap.classList.contains('mutat')){
      e.preventDefault();
      mutat(mind.indexOf(lap), id);
    }
  });

  elozo.addEventListener('click', function(e){ e.preventDefault(); mutat(hol-1); });
  kov.addEventListener('click', function(e){ e.preventDefault(); mutat(hol+1); });

  document.addEventListener('keydown', function(e){
    if(e.target.tagName === 'INPUT' || e.metaKey || e.ctrlKey || e.altKey) return;
    if(e.key === 'ArrowLeft')  mutat(hol-1);
    if(e.key === 'ArrowRight') mutat(hol+1);
  });

  // kereső: a tartalomjegyzék szűrése
  var kereso = document.getElementById('kereso');
  kereso.addEventListener('input', function(){
    var q = kereso.value.trim().toLowerCase();
    document.querySelectorAll('#tj .resz').forEach(function(r){
      r.style.display = q ? 'none' : '';
    });
    tjLinkek.forEach(function(a){
      var talal = !q || a.textContent.toLowerCase().indexOf(q) > -1;
      a.style.display = talal ? '' : 'none';
      var al = a.nextElementSibling;
      if(al && al.classList.contains('alszint')) al.style.display = '';
    });
  });

  // mobil menü
  var sav = document.getElementById('sav');
  var gomb = document.getElementById('menugomb');
  function zar(){ sav.classList.remove('nyit'); }
  gomb.addEventListener('click', function(){ sav.classList.toggle('nyit'); });

  // széles táblázatok görgethető keretbe
  document.querySelectorAll('#torzs table').forEach(function(t){
    if(t.closest('.tabla-gorgo')) return;
    var d = document.createElement('div');
    d.className = 'tabla-gorgo';
    t.parentNode.insertBefore(d, t);
    d.appendChild(t);
  });

  mutat(0);
})();
"""


def keszit(be, ki):
    doc = io.open(be, encoding='utf-8').read()

    m = re.search(r'<body[^>]*>(.*)</body>', doc, re.S)
    torzs = m.group(1)

    # a pandoc címblokkja külön oldal lesz
    fejlec = re.search(r'<header id="title-block-header">(.*?)</header>', torzs, re.S)
    fejadat = fejlec.group(1) if fejlec else ''
    def mezo(oszt):
        mm = re.search(r'<(h1|p)[^>]*class="[^"]*\b%s\b[^"]*"[^>]*>(.*?)</\1>'
                       % oszt, fejadat, re.S)
        return re.sub(r'<[^>]+>', '', mm.group(2)).strip() if mm else ''
    cim_fo, cim_al = mezo('title'), mezo('subtitle')
    szerzo, datum = mezo('author'), mezo('date')
    if fejlec:
        torzs = torzs.replace(fejlec.group(0), '')

    # a pandoc TOC-ját eldobjuk, sajátot építünk
    torzs = re.sub(r'<nav id="TOC".*?</nav>', '', torzs, flags=re.S)

    darabok = szakaszokra_bont(torzs)
    fejezetek = [d for d in darabok if not resz_e(d)]

    # tartalomjegyzék: a rész-elválasztók csoportcímkék lesznek
    tj = ['<a class="fej" href="#cimoldal">Címoldal</a>']
    for d in darabok:
        if resz_e(d):
            tj.append('<div class="resz">%s</div>' % cim(d))
            continue
        tj.append('<a class="fej" href="#%s">%s</a>' % (d['id'], cim(d)))
        al = alcimek(d)
        if al:
            tj.append('<div class="alszint">' + ''.join(
                '<a href="#%s">%s</a>' % (h, sz) for h, sz in al) + '</div>')

    lapok_html = '\n'.join(d['html'] for d in fejezetek)

    stilus = re.findall(r'<style[^>]*>.*?</style>', doc, re.S)
    # a tankönyv doboz- és widgetstílusai (a --css csak hivatkozás lenne)
    try:
        stilus.append('<style>' +
                      io.open('style.css', encoding='utf-8').read() + '</style>')
    except OSError:
        pass
    ki_html = f"""<!DOCTYPE html>
<html lang="hu">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{cim_fo}</title>
{''.join(stilus)}
<style>{CSS}</style>
</head>
<body>
<button id="menugomb" aria-label="Tartalomjegyzék">☰</button>

<nav id="sav">
  <div class="fejlec">
    <div class="konyvcim">{cim_fo}</div>
    <div class="alcim">{cim_al}</div>
    <input id="kereso" type="search" placeholder="Fejezet keresése…" aria-label="Fejezet keresése">
  </div>
  <div id="tj">
    {''.join(tj)}
    <div class="lablec">{szerzo}<br>{datum}</div>
  </div>
</nav>

<main id="torzs">
  <div class="lap">
    <div id="cimoldal">
      <h1 class="fo">{cim_fo}</h1>
      <p class="al">{cim_al}</p>
      <div class="vonal"></div>
      <p class="szerzo">{szerzo}</p>
      <p class="verzio">{datum}</p>
    </div>
{lapok_html}
  </div>
  <nav id="lapozo">
    <a href="#" class="elo"><span class="iranyt">← Előző</span><span class="cim"></span></a>
    <a href="#" class="kov"><span class="iranyt">Következő →</span><span class="cim"></span></a>
  </nav>
</main>

<script>{JS}</script>
</body>
</html>
"""
    io.open(ki, 'w', encoding='utf-8').write(ki_html)
    return len(fejezetek), len(darabok) - len(fejezetek)


if __name__ == '__main__':
    f, r = keszit(sys.argv[1], sys.argv[2])
    print(f'konyvnezet: {f} fejezet, {r} rész-elválasztó → {sys.argv[2]}')
