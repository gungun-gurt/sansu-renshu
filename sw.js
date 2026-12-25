// トップ（アプリをえらぶ画面）だけを とっておく。各アプリは それぞれの sw.js が受けもつ
// ここで けすのは この アプリの 古い キャッシュだけ。学習の きろく（localStorage）や ほかの アプリの ものには さわらない
const C='top-c3f278d0';
const FILES=['./','index.html','manifest.webmanifest','icon-180.png'];
const old=()=>caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('top-')&&k!==C).map(k=>caches.delete(k))));
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(old());self.clients.claim()});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;
 const u=new URL(e.request.url),base=new URL(self.registration.scope);
 if(u.origin!==base.origin||!u.pathname.startsWith(base.pathname)||u.pathname.slice(base.pathname.length).includes('/'))return;
 if(e.request.mode==='navigate')e.waitUntil(old());
 e.respondWith(fetch(e.request).then(r=>{if(r.ok&&r.type==='basic'){const cp=r.clone();e.waitUntil(caches.open(C).then(c=>c.put(e.request,cp)))}return r})
  .catch(()=>caches.open(C).then(c=>c.match(e.request,{ignoreSearch:true}).then(r=>r||(e.request.mode==='navigate'?c.match('index.html'):undefined))).then(r=>r||Response.error())))});
