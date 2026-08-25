import {chromium} from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const fajl = path.resolve(process.argv[2] || '_preview/digitalis-kutatasmodszertan.html');
if (!fs.existsSync(fajl)) { console.error('qa: nincs ilyen fájl: ' + fajl); process.exit(1); }
// A böngésző helye: a CI a saját letöltését használja, a helyi
// konténerben viszont előre telepített Chromium van. A PW_CHROMIUM
// környezeti változóval bármikor felülírható.
const bongeszo = process.env.PW_CHROMIUM
  || (fs.existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined);
const b = await chromium.launch(bongeszo ? { executablePath: bongeszo } : {});
const p=await b.newPage();
const errs=[]; p.on('pageerror',e=>errs.push(String(e)));
await p.goto(pathToFileURL(fajl).href,{waitUntil:'load',timeout:120000});
await p.waitForTimeout(2500);
const r=await p.evaluate(()=>{
 const ids=new Set([...document.querySelectorAll('[id]')].map(e=>e.id));
 const bad=[...document.querySelectorAll('a[href^="#"]')].map(a=>decodeURIComponent(a.getAttribute('href').slice(1))).filter(h=>h&&!ids.has(h));
 const imgs=[...document.querySelectorAll('img')];
 const broken=imgs.filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.getAttribute('src').slice(0,60));
 const widgets=[...document.querySelectorAll('.gyakorlo')].map(w=>({
   id:w.id,
   gombok:w.querySelectorAll('.gyakorlo-gomb').length,
   magassag:Math.round(w.getBoundingClientRect().height)
 }));
 // beragadt tartalom: media-elem (video/audio) tartalmi gyerekei nem jelennek meg
 const media=[...document.querySelectorAll('video,audio')].map(v=>({
   tag:v.tagName, gyerek:v.children.length,
   // 2-3 gyerek normalis (source + fallback bekezdes); tobb azt jelenti, hogy elnyelte a dokumentumot
   gyanus:v.children.length>4
 }));
 // rejtett fejezetcimek: minden h1-nek latszania kell
 const h1=[...document.querySelectorAll('h1')];
 const rejtettH1=h1.filter(h=>h.getBoundingClientRect().height===0).map(h=>h.textContent.trim().slice(0,50));
 return {bad:[...new Set(bad)], imgs:imgs.length, broken, widgets, media, h1:h1.length, rejtettH1};
});
const nemLathatoWidget=r.widgets.filter(w=>w.magassag===0).map(w=>w.id);
const gyanusMedia=r.media.filter(m=>m.gyanus);
console.log('Fájl:',fajl.split('/').pop());
console.log('JS hibák:',errs.length, errs.slice(0,5));
console.log('Törött belső link:',r.bad.length, r.bad.slice(0,20));
const konnyu = fajl.includes('-konnyu');
if (konnyu) {
  console.log('Képek:',r.imgs,'– a könnyű változatnál nem ellenőrizhető innen (a képek a konyv/images/ mappában vannak)');
} else {
  console.log('Képek:',r.imgs,'törött:',r.broken.length, r.broken);
}
console.log('Widgetek:',r.widgets.length,'| nem jelenik meg:',nemLathatoWidget.length, nemLathatoWidget);
console.log('Fejezetcímek (h1):',r.h1,'| nem jelenik meg:',r.rejtettH1.length, r.rejtettH1.slice(0,10));
console.log('Média-elemek:',JSON.stringify(r.media),gyanusMedia.length?'  *** GYANÚS: elnyelte a dokumentumot ***':'');
const hiba = errs.length || r.bad.length || (konnyu?0:r.broken.length) || nemLathatoWidget.length || r.rejtettH1.length || gyanusMedia.length;
console.log(hiba ? '\nEREDMÉNY: HIBA' : '\nEREDMÉNY: rendben');
await b.close();
process.exit(hiba ? 1 : 0);
