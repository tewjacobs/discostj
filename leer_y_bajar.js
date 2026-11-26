// Lector de publicaciones de Marketplace. Pegar UNA VEZ con javascript_tool
// en cualquier publicación (facebook.com/marketplace/item/<id>/): guarda el
// lector en la memoria de la pestaña (sessionStorage) y lee esa publicación.
// En las siguientes, después de navegar, alcanza con esta línea:
//   await (new (Object.getPrototypeOf(async function(){}).constructor)(sessionStorage.__lector))()
// Cada lectura DESCARGA disco_<id>.json a la carpeta Descargas y devuelve
// "ok <id> desc:N fotos:N estado:si". Las fotos van con su link completo
// (vence: correr bajar_fotos.py pronto).
sessionStorage.__lector = String.raw`const w = ms => new Promise(r => setTimeout(r, ms)); await w(3500);
if (!location.pathname.includes('/marketplace/item/') || /log in|checkpoint/i.test(document.title)) return 'FRENAR: ' + document.title;
for (const b of [...document.querySelectorAll('[role="button"]')].filter(b => /^(See more|Ver más|Show more)$/.test(b.innerText.trim()))) { b.click(); await w(600); }
const titulo = document.title.replace(/^\(\d+\) /, '').replace(/^Marketplace - /, '').replace(/ \| Facebook$/, '');
const t = document.body.innerText; let txt = t.slice(t.indexOf(titulo)); const fin = txt.search(/\n(Ads|Seller information|Today's picks|Sponsored)\n?/); if (fin > 0) txt = txt.slice(0, fin);
const L = txt.split('\n'); const publicado = L.find(l => /^Listed /.test(l)) || '';
const iC = L.indexOf('Condition'), iT = L.indexOf('Tags'), iL = L.findIndex(l => /Location is approximate/.test(l));
const id = location.pathname.match(/item\/(\d+)/)[1];
const r = {id, link: 'https://www.facebook.com/marketplace/item/' + id + '/', leido_el: new Date().toISOString().slice(0, 10), titulo, precio: L[1], publicado, ubicacion: publicado.replace(/^Listed .*? in /, ''), estado: iC >= 0 ? L[iC+1] : '', descripcion: L.slice(iC >= 0 ? iC+2 : 2, iT >= 0 ? iT : iL).join('\n').replace(/\n?\s*See (less|translation)\s*$/, '').trim(), tags: iT >= 0 ? L.slice(iT+1, iL).filter(x => !/^Show (more|less)$/.test(x)) : [], fotos: [...new Set([...document.querySelectorAll('img')].filter(i => /^Product photo of/.test(i.alt)).map(i => i.src))]};
const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(r, null, 1)], {type: 'application/json'})); a.download = 'disco_' + id + '.json'; document.body.appendChild(a); a.click(); a.remove();
return 'ok ' + id + ' desc:' + r.descripcion.length + ' fotos:' + r.fotos.length + ' estado:' + (r.estado ? 'si' : 'NO');`;
await (new (Object.getPrototypeOf(async function(){}).constructor)(sessionStorage.__lector))()
