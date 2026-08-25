// A könyv alakú HTML működési ellenőrzése: kvíz, fejezetek közti ugrás,
// lapozás nyílbillentyűvel, tartalomjegyzék-kereső.
// Futtatás:  node eszkozok/konyv_qa.mjs _site/index.html
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

// A vizsgálandó fájl az első argumentum; alapértelmezés a helyi előnézet.
const fajl = path.resolve(process.argv[2]
  || '_preview/digitalis-kutatasmodszertan-konyv.html');
if (!fs.existsSync(fajl)) {
  console.error('konyv_qa: nincs ilyen fájl: ' + fajl);
  process.exit(1);
}
// A böngésző helye: a CI a saját letöltését használja, a helyi
// konténerben viszont előre telepített Chromium van. A PW_CHROMIUM
// környezeti változóval bármikor felülírható.
const bongeszo = process.env.PW_CHROMIUM
  || (fs.existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined);
const b = await chromium.launch(bongeszo ? { executablePath: bongeszo } : {});
const p = await b.newPage({ viewport: { width: 1400, height: 950 } });
const hibak=[]; p.on('pageerror', e=>hibak.push(String(e)));
await p.goto(pathToFileURL(fajl).href, { waitUntil: 'load', timeout: 120000 });
await p.addStyleTag({content:'html{scroll-behavior:auto!important}*{animation:none!important}'});
await p.waitForTimeout(1200);
await p.screenshot({ path: '/tmp/kv-cimoldal.png' });

// 1) kvíz kattintás
await p.evaluate(()=>{[...document.querySelectorAll('#tj a.fej')].find(x=>x.textContent.includes('Oral history')).click();});
await p.waitForTimeout(400);
const gomb = p.locator('section.level1.mutat .gyakorlo-gomb').first();
await gomb.click();
await p.waitForTimeout(300);
const kviz = await p.evaluate(()=>{
  const g=document.querySelector('section.level1.mutat .gyakorlo');
  return { valaszLatszik: !g.querySelector('.gyakorlo-valasz').hidden,
           allapot: g.querySelector('.gyakorlo-allapot')?.textContent.trim().slice(0,40) };
});

// 2) fejezetek közti hivatkozás
await p.evaluate(()=>{[...document.querySelectorAll('#tj a.fej')].find(x=>x.textContent.includes('Mi az adatbázis')).click();});
await p.waitForTimeout(300);
const elotte = await p.evaluate(()=>document.querySelector('section.level1.mutat h1').textContent.trim());
await p.evaluate(()=>{const a=document.querySelector('section.level1.mutat a[href="#tablazattol-adatbazisig"]'); a.click();});
await p.waitForTimeout(500);
const utana = await p.evaluate(()=>document.querySelector('section.level1.mutat h1').textContent.trim());

// 3) lapozó + billentyű
await p.keyboard.press('ArrowRight');
await p.waitForTimeout(300);
const kovetkezo = await p.evaluate(()=>document.querySelector('section.level1.mutat h1').textContent.trim());
await p.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));
await p.waitForTimeout(300);
await p.screenshot({ path: '/tmp/kv-lapozo.png' });

// 4) kereső
await p.fill('#kereso','arcanum');
await p.waitForTimeout(300);
const talalat = await p.evaluate(()=>[...document.querySelectorAll('#tj a.fej')].filter(a=>a.style.display!=='none').map(a=>a.textContent));

console.log(JSON.stringify({kviz, ugras:{elotte,utana}, kovetkezo, keresoTalalat:talalat}, null, 1));
console.log('JS hibák:', hibak);

// A CI ebből tudja, sikerült-e: minden ellenőrzésnek eredményt kell adnia.
const bajok = [];
if (hibak.length) bajok.push('JS-hiba a lapon: ' + JSON.stringify(hibak));
if (!kviz.valaszLatszik) bajok.push('a kvíz válasza nem jelent meg');
if (!utana || utana === elotte) bajok.push('a fejezetek közti ugrás nem működik');
if (!kovetkezo) bajok.push('a lapozás nem működik');
if (!talalat.length) bajok.push('a tartalomjegyzék-kereső nem ad találatot');
await b.close();
if (bajok.length) { console.error('konyv_qa: ' + bajok.join('; ')); process.exit(1); }
console.log('konyv_qa: rendben – ' + path.basename(fajl));
