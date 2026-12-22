// İnternet yokken son görülen sürümü açar. İnternet varken her zaman yenisini alır.
const AD="panelim-v16";
self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==AD).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin) return;
  e.respondWith(fetch(e.request).then(r=>{ if(r.ok){const k=r.clone();caches.open(AD).then(c=>c.put(u.pathname,k));} return r; })
    .catch(()=>caches.match(u.pathname).then(r=>r||Response.error())));
});
self.addEventListener("notificationclick",e=>{e.notification.close();e.waitUntil(self.clients.matchAll({type:"window"}).then(l=>l.length?l[0].focus():self.clients.openWindow("./index.html")));});
