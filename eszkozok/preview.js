<script>
/* Előnézeti oldalsáv: fejezetenként összecsukható tartalomjegyzék,
   és az éppen olvasott fejezet automatikus kiemelése.
   Csak az egyfájlos HTML-előnézethez tartozik; a bookdown gitbook
   kimenete ezt saját maga megoldja. */
(function () {
  var toc = document.getElementById('TOC');
  if (!toc) return;

  // 1) Fejezetszintű elemek összecsukhatóvá tétele
  var tops = toc.querySelectorAll(':scope > ul > li');
  tops.forEach(function (li) {
    var sub = li.querySelector('ul');
    if (!sub) return;
    sub.style.display = 'none';
    var btn = document.createElement('span');
    btn.className = 'toc-toggle';
    btn.textContent = '▸';
    btn.setAttribute('role', 'button');
    btn.setAttribute('aria-label', 'Fejezet kinyitása');
    btn.onclick = function (e) {
      e.stopPropagation();
      var open = sub.style.display !== 'none';
      sub.style.display = open ? 'none' : 'block';
      btn.textContent = open ? '▸' : '▾';
    };
    li.insertBefore(btn, li.firstChild);
    li.classList.add('has-sub');
  });

  var topUl = toc.querySelector(':scope > ul');

  function topLiOf(a) {
    var li = a.parentElement;
    while (li && li.parentElement !== topUl) li = li.parentElement;
    return li;
  }

  function setOpen(li, open) {
    if (!li) return;
    var sub = li.querySelector('ul'), btn = li.querySelector('.toc-toggle');
    if (!sub) return;
    sub.style.display = open ? 'block' : 'none';
    if (btn) btn.textContent = open ? '▾' : '▸';
  }

  function openFor(a) { setOpen(topLiOf(a), true); }

  // A felhasználó által kézzel kinyitott fejezeteket nem csukjuk vissza.
  var pinned = new Set();

  // 2) Kattintáskor nyíljon ki az adott fejezet
  toc.addEventListener('click', function (e) {
    if (e.target.classList.contains('toc-toggle')) {
      pinned.add(topLiOf(e.target.nextElementSibling || e.target));
    } else if (e.target.tagName === 'A') {
      openFor(e.target);
    }
  });

  // 3) Görgetéskor emelje ki és nyissa ki az aktuális fejezetet
  var heads = Array.prototype.slice.call(document.querySelectorAll('h1[id]'));
  var links = {};
  toc.querySelectorAll('a[href^="#"]').forEach(function (a) {
    links[a.getAttribute('href').slice(1)] = a;
  });
  var active = null;
  function update() {
    // getBoundingClientRect: független az elrendezéstől és a margóktól
    var cur = null;
    for (var i = 0; i < heads.length; i++) {
      if (heads[i].getBoundingClientRect().top <= 140) cur = heads[i]; else break;
    }
    if (!cur) cur = heads[0];
    if (!cur) return;
    var a = links[cur.id];
    if (!a || a === active) return;

    // az előző fejezet visszacsukása, ha nem a felhasználó nyitotta ki
    if (active) {
      active.classList.remove('toc-active');
      var prev = topLiOf(active);
      if (prev && !pinned.has(prev) && prev !== topLiOf(a)) setOpen(prev, false);
    }

    a.classList.add('toc-active');
    openFor(a);
    active = a;

    // az oldalsáv görgetése az aktuális fejezethez
    var r = a.getBoundingClientRect();
    if (r.top < 60 || r.bottom > toc.clientHeight - 60) {
      toc.scrollTop += r.top - toc.clientHeight / 3;
    }
  }
  var t = null;
  function schedule() {
    if (t) return;
    t = setTimeout(function () { t = null; update(); }, 80);
  }
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('hashchange', function () { setTimeout(update, 60); });
  window.addEventListener('load', function () { setTimeout(update, 60); });
  update();
})();
</script>
