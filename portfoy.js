/* Portföyüm · Isı haritası · Araçlar · varlık kartı · alarmlar
   Girilen her şey yalnızca tarayıcıda (localStorage) saklanır. index.html'deki store/fmt/sign/cls/V yardımcılarını kullanır. */
(()=>{
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const G=window.PANEL_GECMIS||{gunler:[],bilgi:{},s:{}};
const RENK=["#1f7a5c","#c98a2b","#a8483a","#7d5f93","#7f9440","#8a6d4b","#3f8a86","#b86f86","#5c5b55"];
let F={}, Fzaman=null;                       // sembol -> [fiyat, önceki kapanış, zaman]
const oku=v=>{ v=String(v??"").trim().replace(/\s|\$|₺/g,""); if(v.includes(",")) v=v.replace(/\./g,"").replace(",","."); const x=parseFloat(v); return isFinite(x)?x:null; };
const trSayi=(x,d=6)=>x==null?"":Number(x).toLocaleString("tr-TR",{maximumFractionDigits:d,useGrouping:false});

/* ---------- varlık bilgisi ---------- */
const NAKIT={"USD":"Nakit (dolar)","TRY":"Nakit (TL)"};
const adi=s=>NAKIT[s]||(G.bilgi[s]&&G.bilgi[s][0])||s;
const kisa=s=>s==="XAUT-USD"?"XAUT":NAKIT[s]?adi(s):s.replace(/\.IS$|-USD$|=F$|=X$/,"").replace("^","");
const pb=s=>s==="TRY"||/\.IS$/.test(s)?"TRY":"USD";
const seriOn={};
function seri(s){                            // boş günler önceki kapanışla doldurulmuş seri
  if(seriOn[s]) return seriOn[s];
  const h=G.s[s]; if(!h) return null;
  let son=null; const o=h.map(x=>x==null?son:(son=x));
  return seriOn[s]=o;
}
function fiyat(s){
  if(NAKIT[s]) return {p:1,o:1};
  if(F[s]) return {p:F[s][0],o:F[s][1],z:F[s][2]};
  const h=(G.s[s]||[]).filter(x=>x!=null); if(h.length) return {p:h[h.length-1],o:h[h.length-2]};
  const e=pf().find(x=>x.s===s); if(e&&e.elle) return {p:e.elle,o:e.elle,elle:true};
  return {p:null,o:null};
}
const gunD=s=>{ const f=fiyat(s); return f.p&&f.o?(f.p/f.o-1)*100:null; };
const usdtry=()=>fiyat("USDTRY=X").p||null;
const usd=(x,b)=>b==="TRY"?(usdtry()?x/usdtry():null):x;
const PBS=()=>store.get("pf_pb","USD");
const para=(x,d=0)=>{ if(x==null||!isFinite(x)) return "—"; const t=PBS()==="TRY"&&usdtry(); return fmt(t?x*usdtry():x,d)+(t?" ₺":" $"); };
const parai=(x,d=0)=>x==null||!isFinite(x)?"—":(x>0?"+":"")+para(x,d);
const fy=(s,x)=>x==null?"—":fmt(x,x>=10000?0:x<10?4:2)+(s[0]==="^"||s==="XU100.IS"||s==="DX-Y.NYB"||/=X$/.test(s)?"":pb(s)==="TRY"?" ₺":" $");
function getiri(s,gun){ const h=seri(s); if(!h) return null; const p=fiyat(s).p, i=Math.max(0,h.length-1-gun), b=h[i]; return p&&b?(p/b-1)*100:null; }
function yilbasi(s){ const h=seri(s); if(!h||!G.gunler.length) return null; const y=G.gunler[G.gunler.length-1].slice(0,4); let i=G.gunler.findIndex(g=>g.slice(0,4)===y)-1; if(i<0||h[i]==null) return null; return (fiyat(s).p/h[i]-1)*100; }

/* ---------- portföy ---------- */
const pf=()=>store.get("pf",[]);
const pfYaz=l=>{ store.set("pf",l); hepsi(); };
function durum(){
  const r=pf().map(e=>{ const f=fiyat(e.s), b=pb(e.s), d=f.p!=null?usd(e.a*f.p,b):null, g=f.p!=null&&f.o?usd(e.a*(f.p-f.o),b):0;
    const kz=e.m&&f.p!=null?usd(e.a*(f.p-e.m),b):null, mal=e.m?usd(e.a*e.m,b):null; return {...e,f,b,d,g,kz,mal}; });
  const T=r.reduce((t,x)=>t+(x.d||0),0), Gn=r.reduce((t,x)=>t+(x.g||0),0), ml=r.filter(x=>x.kz!=null);
  r.forEach(x=>x.pay=T?x.d/T*100:0); r.sort((a,b)=>(b.d||0)-(a.d||0));
  return {r,T,G:Gn,kz:ml.length?ml.reduce((t,x)=>t+x.kz,0):null,mal:ml.reduce((t,x)=>t+x.mal,0),eksikMal:r.filter(x=>x.kz==null&&!NAKIT[x.s]).length};
}
function pfSeri(){                           // bugünkü adetlerle geçmiş değer ($)
  const l=pf().filter(e=>NAKIT[e.s]||seri(e.s)), kur=seri("USDTRY=X"); if(!l.length) return null;
  return G.gunler.map((_,i)=>{ let t=0; for(const e of l){ const p=NAKIT[e.s]?1:seri(e.s)[i]; if(p==null) return null; const k=pb(e.s)==="TRY"?(kur&&kur[i]?1/kur[i]:null):1; if(k==null) return null; t+=e.a*p*k; } return t; });
}

/* ---------- istatistik ---------- */
function getiriler(h,adim=5){ const o=[]; for(let i=adim;i<h.length;i++) o.push(h[i]!=null&&h[i-adim]?h[i]/h[i-adim]-1:null); return o; }
function iliski(a,b){                        // haftalık getiriler: duyarlılık (beta) ve korelasyon
  const x=getiriler(a),y=getiriler(b),c=[]; for(let i=0;i<Math.min(x.length,y.length);i++) if(x[i]!=null&&y[i]!=null) c.push([x[i],y[i]]);
  if(c.length<40) return null; const mx=c.reduce((t,v)=>t+v[0],0)/c.length,my=c.reduce((t,v)=>t+v[1],0)/c.length; let sxy=0,sxx=0,syy=0;
  c.forEach(([p,q])=>{sxy+=(p-mx)*(q-my);sxx+=(p-mx)**2;syy+=(q-my)**2;}); return {beta:sxx?sxy/sxx:0,kor:sxx&&syy?sxy/Math.sqrt(sxx*syy):0};
}
function dusus(h){ let z=-1e9,d=0; h.forEach(v=>{ if(v==null) return; z=Math.max(z,v); d=Math.min(d,v/z-1); }); return d*100; }
const ort=(h,n,i=h.length-1)=>{ const k=h.slice(Math.max(0,i-n+1),i+1).filter(x=>x!=null); return k.length>=n*.8?k.reduce((a,b)=>a+b,0)/k.length:null; };
function seviyeler(s){                       // dönüş noktalarından otomatik destek/direnç
  const h=seri(s); if(!h) return {d:[],r:[]}; const v=h.filter(x=>x!=null), p=fiyat(s).p, n=5, piv=[];
  for(let i=n;i<v.length-n;i++){ const k=v.slice(i-n,i+n+1); if(v[i]===Math.min(...k)||v[i]===Math.max(...k)) piv.push(v[i]); }
  piv.sort((a,b)=>a-b); const kume=[]; piv.forEach(x=>{ const son=kume[kume.length-1]; if(son&&x/son.o-1<.018){ son.l.push(x); son.o=son.l.reduce((a,b)=>a+b,0)/son.l.length; } else kume.push({o:x,l:[x]}); });
  const sec=l=>l.map(k=>({v:k.o,n:k.l.length}));
  return {d:sec(kume.filter(k=>k.o<p*.997).reverse()).slice(0,2), r:sec(kume.filter(k=>k.o>p*1.003)).slice(0,2)};
}

/* ---------- çizgi grafik ---------- */
function grafik(el,S,o={}){                  // S: [{ad,renk,v:[..],kesik}]  o:{gun,h,bic,yatay:[{v,ad,renk}],bant}
  const W=Math.max(280,el.clientWidth||600), H=o.h||240, sag=o.sag||58, alt=20, n=S[0].v.length;
  let hep=S.flatMap(s=>s.v).filter(x=>x!=null); (o.yatay||[]).forEach(y=>hep.push(y.v)); if(o.bant) hep=hep.concat(o.bant.alt,o.bant.ust);
  if(hep.length<2){ el.innerHTML=`<div class="note">Bu süre için yeterli geçmiş yok.</div>`; return; }
  let mn=Math.min(...hep), mx=Math.max(...hep); const pay=(mx-mn||1)*.06; mn-=pay; mx+=pay; if(o.sifir) mn=0;
  const X=i=>i/(n-1)*(W-sag), Y=v=>8+(mx-v)/(mx-mn)*(H-alt-8), bic=o.bic||(v=>fmt(v,0));
  const ham=(mx-mn)/4, us=10**Math.floor(Math.log10(ham)), adim=[1,2,2.5,5,10].map(k=>k*us).find(k=>k>=ham), izg=[]; for(let v=Math.ceil(mn/adim)*adim;v<mx;v+=adim) izg.push(v);
  const yol=v=>{ let d="",ac=false; v.forEach((y,i)=>{ if(y==null){ac=false;return;} d+=(ac?"L":"M")+X(i).toFixed(1)+" "+Y(y).toFixed(1); ac=true; }); return d; };
  const gb=o.gun?[0,.33,.66].map(k=>Math.round(k*(n-1))):[];
  el.className="gr"; el.innerHTML=`<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(S.map(s=>s.ad).join(", "))}">
    ${izg.map(v=>`<line x1="0" x2="${W-sag}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${W-sag+6}" y="${Y(v)+4}">${bic(v)}</text>`).join("")}
    ${o.bant?`<path d="${yol(o.bant.ust)}L${o.bant.alt.map((y,i)=>[X(i).toFixed(1),Y(y).toFixed(1)]).reverse().map(p=>p.join(" ")).join("L")}Z" fill="var(--accent)" opacity=".14"/>`:""}
    ${(o.yatay||[]).map(y=>`<line x1="0" x2="${W-sag}" y1="${Y(y.v)}" y2="${Y(y.v)}" stroke="${y.renk}" stroke-dasharray="5 4"/><text x="2" y="${Y(y.v)-4}" style="fill:${y.renk}">${esc(y.ad)}</text>`).join("")}
    ${S.map(s=>`<path d="${yol(s.v)}" fill="none" stroke="${s.renk}" stroke-width="${s.kal||2}" stroke-linejoin="round" ${s.kesik?'stroke-dasharray="4 3"':""}/>`).join("")}
    ${gb.map(i=>`<text x="${X(i)}" y="${H-4}">${o.gunBic?o.gunBic(o.gun[i]):trDate2(o.gun[i])}</text>`).join("")}
    <line class="im" y1="4" y2="${H-alt}" stroke="var(--muted)" visibility="hidden"/></svg><div class="ipucu" hidden></div>`;
  const im=el.querySelector(".im"), ip=el.querySelector(".ipucu");
  const git=e=>{ const k=el.getBoundingClientRect(), i=Math.max(0,Math.min(n-1,Math.round((e.clientX-k.left)/k.width*W/(W-sag)*(n-1))));
    im.setAttribute("x1",X(i)); im.setAttribute("x2",X(i)); im.setAttribute("visibility","visible"); ip.hidden=false;
    ip.innerHTML=(o.gun?`<b>${o.gunBic?o.gunBic(o.gun[i]):trDate2(o.gun[i],1)}</b><br>`:"")+S.filter(s=>s.v[i]!=null).map(s=>`${esc(s.ad)}: ${bic(s.v[i],1)}`).join("<br>");
    const px=X(i)/W*k.width; ip.style.left=Math.max(0,Math.min(k.width-ip.offsetWidth,px>k.width/2?px-ip.offsetWidth-10:px+10))+"px"; };
  el.onpointermove=git; el.onpointerdown=git; el.onpointerleave=()=>{ im.setAttribute("visibility","hidden"); ip.hidden=true; };
}
function trDate2(g,yil){ const [y,m,d]=g.split("-").map(Number); return new Date(y,m-1,d).toLocaleDateString("tr-TR",yil?{day:"numeric",month:"short",year:"numeric"}:{day:"numeric",month:"short"}); }

/* ---------- piyasa saatleri ---------- */
const TK=(window.PANEL_TAKVIM&&window.PANEL_TAKVIM.olaylar)||[];
function yerel(tz){ const p={}; new Intl.DateTimeFormat("en-CA",{timeZone:tz,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short",hour12:false}).formatToParts(new Date()).forEach(x=>p[x.type]=x.value);
  return {g:`${p.year}-${p.month}-${p.day}`,dk:(+p.hour%24)*60+ +p.minute,hs:p.weekday==="Sat"||p.weekday==="Sun"}; }
const sure=dk=>dk>=60?`${Math.floor(dk/60)} sa ${dk%60} dk`:`${dk} dk`;
function borsa(ad,tz,ac,kap,ref,tatilAd){
  const n=yerel(tz), t=TK.find(o=>o.g===n.g&&o.tur==="tatil"&&tatilAd.test(o.ad)); if(t&&/yarım/.test(t.ad)) kap=13*60;
  if(n.hs||(t&&!/yarım/.test(t.ad))) return [0,`${ad} kapalı`];
  if(n.dk<ac) return [0,`${ad} kapalı, açılışa ${sure(ac-n.dk)}`];
  if(n.dk>=kap) return [0,`${ad} kapandı`];
  const f=F[ref]; if(f&&Fzaman&&Date.now()-Fzaman<45*6e4&&n.dk>ac+75&&Date.now()/1000-f[2]>5*3600) return [0,`${ad} bugün kapalı görünüyor`];
  return [1,`${ad} açık, kapanışa ${sure(kap-n.dk)}`];
}

/* ---------- piyasa havası ---------- */
function hava(){
  const L=[], sin=(x,a,b)=>Math.max(0,Math.min(100,(x-a)/(b-a)*100));
  const v=seri("^VIX"), sp=seri("^GSPC"), tl=seri("TLT");
  if(v){ const k=v.filter(x=>x!=null), p=fiyat("^VIX").p; L.push(["Korku endeksi (VIX)",100-k.filter(x=>x<p).length/k.length*100,fmt(p,1)]); }
  if(sp){ const o=ort(sp,125), p=fiyat("^GSPC").p; if(o) L.push(["S&P 500, 6 aylık ortalamaya göre",sin((p/o-1)*100,-8,8),sign((p/o-1)*100,1)]); }
  const hs=Object.keys(G.bilgi).filter(s=>G.bilgi[s][1]==="ABD hisseleri"); if(hs.length>20){ let u=0,t=0; hs.forEach(s=>{ const o=ort(seri(s),50); if(o){t++; if(fiyat(s).p>o) u++;} }); if(t) L.push(["50 günlük ortalaması üstündeki hisseler",u/t*100,"%"+fmt(u/t*100,0)]); }
  if(sp&&tl){ const a=getiri("^GSPC",20)-getiri("TLT",20); L.push(["Hisse mi tahvil mi (20 gün farkı)",sin(a,-8,8),sign(a,1)]); }
  const hy=typeof findF==="function"&&findF("BAMLH0A0HYM2"); if(hy&&hy.seri&&hy.seri.length>30){ const k=hy.seri.map(x=>x[1]); L.push(["Riskli şirket borçlanma farkı",100-k.filter(x=>x<hy.deger).length/k.length*100,fmt(hy.deger)+" puan"]); }
  if(L.length<3) return null; const p=L.reduce((t,x)=>t+x[1],0)/L.length;
  return {p,L,ad:p<20?"Aşırı korku":p<40?"Korku":p<60?"Kararsız":p<80?"İştahlı":"Aşırı iştah"};
}

/* ---------- PORTFÖYÜM ekranı ---------- */
let sureG=store.get("pf_sure",63);
const siradaki=()=>{ const n=istanbulNow(); return TK.filter(o=>o.g>n.iso||(o.g===n.iso&&(!o.s||o.s>=n.time))); };
function rPortfoy(){
  const D=durum(), bos=!D.r.length, k=PBS();
  const us=borsa("ABD","America/New_York",570,960,"^GSPC",/ABD/), tr=borsa("BIST","Europe/Istanbul",600,1080,"XU100.IS",/Türkiye/), yas=Fzaman?Math.round((Date.now()-Fzaman)/6e4):null;
  const canli=`<div class="canli"><span><i class="${us[0]?"acik":""}"></i>${us[1]}</span><span><i class="${tr[0]?"acik":""}"></i>${tr[1]}</span><span>${yas==null?"Fiyatlar: son kapanış":yas<1?"Fiyatlar az önce yenilendi":`Fiyatlar ${yas>=60?sure(yas):yas+" dk"} önce`}</span></div>`;
  $("pfHero").innerHTML=bos?`<div class="bos"><p style="font-size:22px;font-weight:700;letter-spacing:-.4px">Portföyünü bir kez gir, gerisini panel takip etsin.</p><p>Anlık değer, kâr zarar, dağılım ve S&P 500 ile karşılaştırma burada görünür. Girdiklerin yalnızca bu cihazda saklanır.</p><button class="btn ana" data-is="ekle">İlk varlığını ekle</button> <button class="btn" data-is="ornek">Örnek portföyle dene</button></div>${canli}`
   :`<div><div class="bas"><span class="note">Toplam değer</span><div class="seg"><button data-pb="USD" class="${k==="USD"?"on":""}">$</button><button data-pb="TRY" class="${k==="TRY"?"on":""}">₺</button></div></div><div class="toplam">${para(D.T,2)}</div></div>
    <div class="satir"><div><span>Son seans</span><b class="${cls(D.G)}">${parai(D.G,2)} (${sign(D.T-D.G?D.G/(D.T-D.G)*100:0,2)})</b></div>
    <div><span>Kâr / zarar</span>${D.kz!=null?`<b class="${cls(D.kz)}">${parai(D.kz,2)} (${sign(D.kz/D.mal*100,1)})</b>`:`<b>—</b>`}${D.eksikMal?`<span>${D.eksikMal} varlığın alış fiyatı girilmemiş</span>`:""}</div></div>${canli}`;
  $("pfDolu").hidden=bos; $("panelElle").hidden=!bos;
  if(!bos){ rPerf(); rDag(D); }
  $("pfTablo").innerHTML=bos?`<div class="note">Henüz varlık yok.</div>`:`<table class="vt"><thead><tr><th>Varlık</th><th class="num">Fiyat</th><th class="num">Son seans</th><th class="gizle">3 ay</th><th class="num">Değer</th><th class="num gizle">Kâr / zarar</th><th class="gizle"></th></tr></thead><tbody>${D.r.map(x=>{ const n=NAKIT[x.s], g=gunD(x.s), se=seri(x.s);
    return `<tr data-s="${esc(x.s)}"><td class="ad"><b>${esc(kisa(x.s))}</b><span>${n||adi(x.s)===kisa(x.s)?"":esc(adi(x.s))+" · "}${trSayi(x.a,4)}${n?"":" adet"}</span></td><td class="num">${n?"":fy(x.s,x.f.p)}</td><td class="num ${cls(g)}">${n?"":sign(g,2)}</td><td class="gizle">${se&&!n?spark(se.slice(-63).map(v=>[0,v]).filter(v=>v[1]!=null),80,26):""}</td><td class="num"><b>${para(x.d,2)}</b><div class="note">%${fmt(x.pay,1)}</div>${x.kz!=null?`<small class="mob ${cls(x.kz)}">${parai(x.kz,2)}</small>`:""}</td><td class="num gizle">${n?"":x.kz!=null?`<span class="${cls(x.kz)}">${parai(x.kz,2)}<br><small>${sign((x.f.p/x.m-1)*100,1)}</small></span>`:`<span class="note">alış fiyatı yok</span>`}</td><td class="num gizle"><button class="duz" data-duz="${esc(x.s)}">Düzenle</button></td></tr>`; }).join("")}</tbody></table>`;
  $("pfTakvim").innerHTML=takvimH(siradaki().slice(0,6));
  rAlarm();
}
function rPerf(){
  const sec={21:"1 ay",63:"3 ay",126:"6 ay",999:"1 yıl"}; $("pfSure").innerHTML=Object.entries(sec).map(([k,a])=>`<button data-sure="${k}" class="${+k===sureG?"on":""}">${a}</button>`).join("");
  const p=pfSeri(), sp=seri("^GSPC"), el=$("pfGrafik"); if(!p||!sp){ el.innerHTML=`<div class="note">Bu varlıkların geçmiş fiyatı yok.</div>`; return; }
  let i=Math.max(0,p.length-1-sureG); while(i<p.length&&(p[i]==null||sp[i]==null)) i++;
  if(p.length-i<5){ el.innerHTML=`<div class="note">Yeterli geçmiş yok.</div>`; return; }
  const y=(h)=>h.slice(i).map(v=>v==null?null:(v/h[i]-1)*100), A=y(p), B=y(sp), sn=a=>a[a.length-1];
  el.innerHTML=`<div class="lej"><span><i style="background:var(--accent)"></i>Portföyün <b class="${cls(sn(A))}">${sign(sn(A),1)}</b></span><span><i style="background:var(--muted)"></i>S&P 500 <b class="${cls(sn(B))}">${sign(sn(B),1)}</b></span></div><div id="pfG2"></div>`;
  grafik($("pfG2"),[{ad:"S&P 500",renk:"var(--muted)",v:B,kal:1.6},{ad:"Portföyün",renk:"var(--accent)",v:A,kal:2.4}],{gun:G.gunler.slice(i),bic:(v,t)=>sign(v,t?1:0),h:230});
  $("pfGrafikNot").textContent=`Bugünkü adetler bütün bu süre elinde olsaydı nasıl giderdi (dolar bazında). Bu sürede en derin düşüş: %${fmt(-dusus(p.slice(i)),1)}, S&P 500'de %${fmt(-dusus(sp.slice(i)),1)}.`;
}
function rDag(D){
  const r=D.r.filter(x=>x.d>0), ilk=r.slice(0,7), kal=r.slice(7).reduce((t,x)=>t+x.d,0), L=ilk.map(x=>[kisa(x.s),x.d]); if(kal) L.push(["Diğer",kal]);
  let a=0; const R=42,C=2*Math.PI*R, dil=L.map(([,d],i)=>{ const o=d/D.T, s=`<circle cx="60" cy="60" r="${R}" fill="none" stroke="${RENK[i]}" stroke-width="18" stroke-dasharray="${Math.max(0,o*C-1.5)} ${C}" stroke-dashoffset="${-a*C}" transform="rotate(-90 60 60)"/>`; a+=o; return s; }).join("");
  const hs=r.filter(x=>!NAKIT[x.s]&&seri(x.s)), ek=[]; const enb=r.filter(x=>!NAKIT[x.s])[0];
  for(let i=0;i<hs.length;i++) for(let j=i+1;j<hs.length;j++){ const k=iliski(seri(hs[i].s),seri(hs[j].s)); if(k&&k.kor>.85&&hs[i].pay>3&&hs[j].pay>3) ek.push(`${kisa(hs[i].s)} ile ${kisa(hs[j].s)} neredeyse aynı hareket ediyor (benzerlik %${fmt(k.kor*100,0)}); ikisini tutmak riski pek dağıtmıyor.`); }
  if(enb&&enb.pay>60) ek.unshift(`Paranın %${fmt(enb.pay,0)}'i ${kisa(enb.s)} içinde.${["VOO","SPY","VTI","VT"].includes(enb.s)?" Geniş bir fon olduğu için tek hisse kadar riskli değil.":""}`);
  $("pfDagilim").innerHTML=`<div class="dag"><svg viewBox="0 0 120 120" role="img" aria-label="Dağılım">${dil}</svg><ul>${L.map(([ad,d],i)=>`<li><span><i style="background:${RENK[i]}"></i>${esc(ad)}</span><b>%${fmt(d/D.T*100,1)}</b></li>`).join("")}</ul></div>${ek.length?`<div class="uyum">${ek.slice(0,3).map(esc).join("<br>")}</div>`:""}`;
}

/* ---------- BUGÜN ekranı ---------- */
let Y=null;                                  // günlük yorum (şifreli dosyadan; anahtar yalnızca bu cihazda)
const b64=t=>Uint8Array.from(atob(t.replace(/-/g,"+").replace(/_/g,"/")),c=>c.charCodeAt(0));
async function yorumAc(sesli){
  const k=store.get("anahtar",null); if(!k||!window.crypto||!crypto.subtle){ return false; }
  try{ const y=await getir("yorum.sifreli.json"), en=[]; const an=await crypto.subtle.importKey("raw",b64(k),"AES-GCM",false,["decrypt"]);
    for(const x of y){ try{ en.push(JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:"AES-GCM",iv:b64(x.iv)},an,b64(x.d))))); }catch(e){} }
    en.sort((a,b)=>a.tarih<b.tarih?1:-1); if(!en.length){ if(sesli) tost("Anahtar bu yorumları açmadı. Linki yeniden kopyala."); return false; } Y=en[0]; if(acikMi("bugun")) rBugun(); return true;
  }catch(e){ if(sesli) tost("Anahtar geçerli değil. Linki yeniden kopyala."); return false; }
}
const yorumGun=()=>Y?Math.round((Date.parse(istanbulNow().iso)-Date.parse(Y.tarih))/864e5):99;
const yorum=s=>Y&&yorumGun()<=3?Y.v[s]:null;
const AKF={"XAUT-USD":"GLD","GC=F":"GLD","SI=F":"SLV","BTC-USD":"IBIT","^NDX":"QQQ","QQQM":"QQQ","^GSPC":"VOO","SPY":"VOO","VTI":"VOO","NVDA":"SMH","AMD":"SMH","AVGO":"SMH","MU":"DRAM","TSM":"SMH","MSFT":"XLK","AAPL":"XLK","GOOGL":"XLC","META":"XLC","AMZN":"XLY","TSLA":"XLY"};
const SEKTOR=["XLK","XLF","XLV","XLY","XLP","XLE","XLI","XLB","XLRE","XLU","XLC"];
function karar(s){                           // 2 mantıklı, 1 bekle, 0 mantıksız
  const t=AKF[s]||s, a=typeof akisOzet==="function"&&V&&V.akis&&V.akis[t]?akisOzet(t):null, h=seri(s), p=fiyat(s).p, o5=h&&ort(h,50), o2=h&&ort(h,200), y=yorum(s), n=[];
  let u=0; if(a) u+=a.skor*(a.gercek?2:1); if(o5) u+=p>o5?.7:-.7; if(o2) u+=p>o2?.5:-.5;
  let k=u>=1.4&&a&&a.gercek&&a.skor>.1?2:u<=-.9?0:1;
  const am=!a?"":a.skor>.3?"para girişi güçlü":a.skor>.1?"para giriyor":a.skor<-.3?"para çıkışı güçlü":a.skor<-.1?"para çıkıyor":"para akışı kararsız";
  if(am) n.push(am+(a.gercek?"":" (tahmini)")); if(o5&&o2) n.push(p>o5&&p>o2?"yükseliş eğiliminde":p<o5&&p<o2?"düşüş eğiliminde":p>o5?"toparlanıyor":"zayıflıyor");
  let neden=n.join(", "); neden=neden.charAt(0).toLocaleUpperCase("tr")+neden.slice(1); let kir=false;
  const kendi=k; if(y){ if(y.k===0||(k===0&&y.k<2)) k=0; else k=Math.min(k,y.k); if(y.k===2&&u>-.9) k=2; const zp=fiyat(y.zs||s).p; if(y.z&&zp&&zp<y.z){ kir=true; k=0; } }
  else if(Y&&Y.abd&&yorumGun()<=1&&k===2&&pb(s)==="USD") { k=1; neden+=`. ${Y.abd}`; }
  return {s,k,u,a,neden,y,kir,ek:y&&kendi<y.k,yakin:kendi===2,el:kir?"Sat sinyali":y?y.e:k===0?"Yeni ekleme yapma":"Tut"};
}
const KAD=["Mantıksız","Bekle","Mantıklı"], KRENK=["no","mid","ok"];
const akYon=a=>!a?`<span class="ak"></span>`:`<span class="ak ${!a.gercek?"tah":a.skor>.1?"up":a.skor<-.1?"dn":""}" title="${a.gercek?"Gerçek para akışı":"Fiyat ve hacimden tahmin"}">${a.skor>.1?"▲":a.skor<-.1?"▼":"●"}<span class="gizle"> ${a.skor>.1?"giriş":a.skor<-.1?"çıkış":"kararsız"}${a.gercek?"":", tahmini"}</span></span>`;
const okunur=s=>{ const a=adi(s).replace(/ \(.*/,""), k=kisa(s); return a===k||/^\^|=F$/.test(s)||s==="XU100.IS"?esc(a):`${esc(a)} <i>${esc(k)}</i>`; };
const bgSatir=(x,rozet,rk)=>`<button class="bgs" data-s="${esc(x.s)}"><span class="ad"><b>${okunur(x.s)}</b><small>${x.y?esc(x.y.n)+(x.kir?" · <b>kırıldı</b>":x.ek&&!rozet&&x.neden?". "+esc(x.neden):""):esc(x.neden||"Yeterli geçmiş yok")}</small></span>${akYon(x.a)}<span class="fy">${fy(x.s,fiyat(x.s).p)}<small class="${cls(gunD(x.s))}">${sign(gunD(x.s),1)}</small></span>${rozet?`<span class="pill ${rk}">${rozet}</span>`:""}</button>`;
let bgAc={};
function rBugun(){
  const D=durum(), n=istanbulNow(), eld=D.r.filter(x=>!NAKIT[x.s]&&(G.s[x.s]||F[x.s]));
  const L=[...new Set(["VOO","QQQ",...SEKTOR,"SMH","DRAM","IGV","CIBR","IBB","NASA","NVDA","SPCX","GC=F","SI=F","BTC-USD","TLT",...(Y?Object.keys(Y.v):[])])].filter(s=>fiyat(s).p&&s!=="XAUT-USD").map(karar);
  const gr=[2,1,0].map(k=>L.filter(x=>x.k===k).sort((a,b)=>k===0?(!!b.y-!!a.y)||a.u-b.u:(b.yakin-a.yakin)||b.u-a.u)), yz=yorumGun(), h=hava();
  const eskiY=Y&&yz>0?` · yorum ${trDate2(Y.tarih)} tarihli`:"";
  const bas=Y&&yz<=1?Y.baslik:gr[0].length?`Bugün ${gr[0].length} varlık alım için mantıklı görünüyor.`:"Bugün alım için öne çıkan bir varlık yok.";
  $("bgBas").innerHTML=`<h2>${esc(bas)}</h2>${Y&&yz<=1?`<ul>${Y.ozet.map(x=>`<li>${esc(x)}</li>`).join("")}</ul><div class="note">Kaynak: ${esc(Y.kaynak)} yorumu ve para akışı verisi${eskiY}. Yalnızca sende görünür.</div>`:`<div class="note">Para akışı ve fiyat eğiliminden otomatik hesaplanır${eskiY}.</div>`}`;
  const c=(ad,s,x)=>`<button data-s="${s}"><span>${ad}</span><b>${x||fy(s,fiyat(s).p).replace(" $","")}</b><small class="${cls(gunD(s))}">${sign(gunD(s),1)}</small></button>`;
  $("bgSerit").innerHTML=c("Nasdaq 100","^NDX")+c("Nasdaq vadeli","NQ=F")+c("S&P 500","^GSPC")+c("BIST 100","XU100.IS")+c("Ons altın","GC=F")+c("10 yıllık faiz","^TNX","%"+fmt(fiyat("^TNX").p))+(h?`<div title="${esc(h.L.map(x=>x[0]+": "+x[2]).join(" · "))}"><span>Piyasa havası</span><b>${h.ad}</b><small>${fmt(h.p,0)} / 100</small></div>`:"");
  $("bgElde").innerHTML=`<div class="bas"><h2>Elindekiler</h2>${eld.length?`<b>${para(D.T,0)} <small class="${cls(D.G)}">${parai(D.G,0)}</small></b>`:""}</div>${eld.length?eld.map(x=>{ const q=karar(x.s); return bgSatir(q,q.el,q.kir?"no":/sat|ekleme/i.test(q.el)?"mid":"ok"); }).join(""):`<div class="note" style="margin-bottom:10px">Varlıklarını eklersen her biri için tut ya da sat yorumu burada çıkar.</div><button class="btn ana" data-is="ekle">Varlık ekle</button>`}`;
  $("bgNot").textContent="▲ para giriyor · ▼ para çıkıyor · gri olanlar tahmini";
  $("bgListe").innerHTML=[2,1,0].map((k,i)=>{ const l=gr[i], hep=bgAc[k], g=hep?l:l.slice(0,k===0?4:5); return `<div class="bgg"><div class="bgb"><span class="pill ${KRENK[k]}">${KAD[k]}</span><span class="note">${l.length?l.length+" varlık":""}</span></div>${g.map(x=>bgSatir(x)).join("")||`<div class="note" style="padding:6px 0 10px">${k===2?`Bugün yok.${gr[1][0]&&gr[1][0].yakin?` En yakın aday: <b>${okunur(gr[1][0].s)}</b>. Yorumcu yeni alıma yeşil ışık yakarsa ilk bakılacak yer.`:""}`:"Yok."}</div>`}${l.length>g.length||hep?`<button class="duz2" data-bga="${k}">${hep?"Kısalt":`${l.length-g.length} tane daha`}</button>`:""}</div>`; }).join("");
  const sk=SEKTOR.map(s=>({s,a:V&&V.akis&&V.akis[s]?akisOzet(s):null})).filter(x=>x.a&&x.a.gercek).sort((a,b)=>b.a.s5-a.a.s5), mx=Math.max(1,...sk.map(x=>Math.abs(x.a.s5))), top5=sk.reduce((t,x)=>t+x.a.s5,0), sn=sk[0]&&V.akis[sk[0].s].satirlar.slice(-1)[0].g;
  $("bgAkis").innerHTML=`<h2>Para nereye gidiyor?</h2>${sk.length?`<div class="note" style="margin-bottom:8px">ABD sektör fonları, son 5 işlem günü, gerçek akış (${trDate2(sn)} kapanışına kadar). Toplam <b class="${cls(top5)}">${top5>0?"+":""}${fmt(top5,0)} M$</b></div>${sk.filter((x,i)=>i<3||i>=sk.length-3).map(x=>`<div class="sokt" data-s="${x.s}" style="cursor:pointer"><span>${esc(adi(x.s))}</span><span class="cub"><i style="background:rgb(var(--${x.a.s5<0?"neg":"pos"}));${x.a.s5<0?"right":"left"}:50%;width:${Math.abs(x.a.s5)/mx*50}%"></i></span><span class="num ${cls(x.a.s5)}">${x.a.s5>0?"+":""}${fmt(x.a.s5,0)} M$</span></div>`).join("")}<button class="duz2" data-git="akis">Tüm sektörler, gün gün</button>`:`<div class="note">Gerçek akış verisi henüz yok.</div>`}`;
  $("bgTakvim").innerHTML=takvimH(siradaki().filter(o=>o.onem>=2||o.tur==="tatil").slice(0,4));
}
const takvimH=l=>l.map(o=>{ const g=Math.round((Date.parse(o.g)-Date.parse(istanbulNow().iso))/864e5); return `<div class="tk o${o.onem}"><span class="g">${trDate2(o.g)}</span><span class="ad">${esc(o.ad)}${o.not?`<div class="note">${esc(o.not)}</div>`:""}</span><span class="kalan">${g===0?"bugün":g===1?"yarın":g+" gün"}${o.s?" · "+o.s:""}</span></div>`; }).join("")||`<div class="note">Takvim dosyası henüz oluşmadı.</div>`;
function kilitForm(){ pencere(`<div class="bas"><h2>Yorum anahtarı</h2>${kapBtn}</div><p class="note">Günlük yorum özeti şifrelidir. Anahtarı girersen yalnızca bu cihazda açılır.</p><label class="alan">Anahtar<input id="yA" type="password" autocomplete="off"></label><div class="bas" style="margin-top:12px"><button class="btn ana" id="yK">Aç</button>${store.get("anahtar",null)?`<button class="btn sil" id="yS">Bu cihazdan sil</button>`:""}</div>`,1);
  $("yK").onclick=async()=>{ store.set("anahtar",$("yA").value.trim()); if(await yorumAc(true)){ kapat(); tost("Yorumlar açıldı"); } }; if($("yS")) $("yS").onclick=()=>{ store.set("anahtar",null); Y=null; kapat(); hepsi(); tost("Anahtar silindi"); }; }

/* ---------- alarmlar ---------- */
const alarmlar=()=>store.get("alarm",[]);
function rAlarm(){
  $("pfAlarm").innerHTML=alarmlar().map((a,i)=>{ const p=fiyat(a.s).p; return `<div class="al"><div><b>${esc(kisa(a.s))}</b> ${fy(a.s,a.f)} ${a.y==="ust"?"üstüne çıkarsa":"altına inerse"}<div class="note">${a.vurdu?`<b style="color:var(--accent)">Gerçekleşti</b> · ${esc(a.vurdu)}`:`şu an ${fy(a.s,p)}, %${fmt(Math.abs(p/a.f-1)*100,1)} uzakta`}${a.n?" · "+esc(a.n):""}</div></div><button class="btn sil" data-asil="${i}">Sil</button></div>`; }).join("")||`<div class="note">Bir varlık istediğin fiyata gelince haber verir. Alarm yalnızca panel açıkken (arka planda bir sekmede de olur) çalışır.</div>`;
}
function alarmBak(){
  const l=alarmlar(); let d=false; l.forEach(a=>{ const p=F[a.s]&&F[a.s][0]; if(a.vurdu||p==null) return; if(a.y==="ust"?p>=a.f:p<=a.f){ a.vurdu=`${istanbulNow().time}, ${fy(a.s,p)}`; d=true; const m=`${kisa(a.s)} ${fy(a.s,p)}: ${fy(a.s,a.f)} ${a.y==="ust"?"üstüne çıktı":"altına indi"}`; tost(m+(a.n?" · "+a.n:""),12000); bildir(m,a.n); } });
  if(d) store.set("alarm",l);
}
function bildir(b,g){ try{ if(!("Notification" in window)||Notification.permission!=="granted") return; const o={body:g||"Portföy Panelim",icon:"ikon-192.png"}; if(navigator.serviceWorker&&navigator.serviceWorker.controller) navigator.serviceWorker.ready.then(r=>r.showNotification(b,o)); else new Notification(b,o); }catch(e){} }
function tost(m,ms=3500){ const d=document.createElement("div"); d.textContent=m; $("tost").appendChild(d); setTimeout(()=>d.remove(),ms); }

/* ---------- pencereler ---------- */
let oncekiOdak=null;
function pencere(html,kucuk){ if($("kart").hidden) oncekiOdak=document.activeElement; $("kart").innerHTML=`<div class="ic ${kucuk?"kucuk":""}" role="dialog" aria-modal="true" tabindex="-1">${html}</div>`; $("kart").hidden=false; document.body.style.overflow="hidden"; $("kart").firstChild.focus(); }
function kapat(){ $("kart").hidden=true; $("kart").innerHTML=""; document.body.style.overflow=""; if(oncekiOdak&&oncekiOdak.focus) oncekiOdak.focus(); }
$("kart").addEventListener("pointerdown",e=>{ if(e.target===$("kart")) kapat(); });
const kapBtn=`<button class="btn" data-is="kapat">Kapat</button>`;
function ara(q,hep){ q=q.trim().toLocaleLowerCase("tr"); if(!q) return []; const d=x=>x.toLocaleLowerCase("tr");
  const l=Object.entries(G.bilgi).map(([s,[ad,g]])=>({s,ad,g})).concat(hep?[{s:"USD",ad:"Nakit (dolar)",g:"Nakit"},{s:"TRY",ad:"Nakit (TL)",g:"Nakit"}]:[]);
  return l.map(x=>{ const k=d(kisa(x.s)),a=d(x.ad); return {...x,p:k===q?0:k.startsWith(q)?1:a.startsWith(q)?2:a.includes(q)||k.includes(q)?3:9}; }).filter(x=>x.p<9).sort((a,b)=>a.p-b.p).slice(0,9); }
const satirH=x=>`<button type="button" data-sec="${esc(x.s)}"><span><b>${esc(NAKIT[x.s]?x.ad:kisa(x.s))}</b> ${NAKIT[x.s]?"":esc(x.ad)}</span><span class="note">${NAKIT[x.s]?"":fy(x.s,fiyat(x.s).p)}</span></button>`;

function ekleForm(s,yeni){
  const e=pf().find(x=>x.s===s), n=NAKIT[s];
  pencere(`<div class="bas"><h2>${e?"Varlığı düzenle":"Varlık ekle"}</h2>${kapBtn}</div>
   ${s?`<b>${esc(n||kisa(s))}</b> <span class="note">${n?"":esc(adi(s))+" · "+fy(s,fiyat(s).p)}</span>`:`<div class="alan">Hisse, fon, altın, kripto ya da nakit<input id="eAra" placeholder="örnek: VOO, Garanti, altın, nakit" autocomplete="off"><div class="oneri" id="eOner" hidden></div></div><div class="note" style="margin-top:6px">Listede yoksa kodunu yazıp Enter'a bas; fiyatını elle girersin.</div>`}
   ${s?`<div class="alanlar">${n?`<label class="alan">Tutar<input id="eA" inputmode="decimal" value="${trSayi(e&&e.a,2)}"></label>`:`<label class="alan">Adet<input id="eA" inputmode="decimal" value="${trSayi(e&&e.a)}"></label><label class="alan">ya da bugünkü değeri (${pb(s)==="TRY"?"₺":"$"})<input id="eD" inputmode="decimal"></label><label class="alan">Ortalama alış fiyatın (isteğe bağlı)<input id="eM" inputmode="decimal" value="${trSayi(e&&e.m,4)}"></label>${!G.s[s]&&!F[s]?`<label class="alan">Güncel fiyat (elle)<input id="eE" inputmode="decimal" value="${trSayi(e&&e.elle,4)}"></label>`:""}`}</div>
   <div class="bas"><button class="btn ana" id="eKay">Kaydet</button>${e?`<button class="btn sil" id="eSil">Portföyden çıkar</button>`:""}</div><div class="note" id="eHata" role="alert"></div>`:""}`,1);
  if(!s){ const k=$("eAra"),o=$("eOner"); k.focus(); k.oninput=()=>{ const l=ara(k.value,1); o.hidden=!l.length; o.innerHTML=l.map(satirH).join(""); };
    o.onclick=v=>{ const b=v.target.closest("[data-sec]"); if(b) ekleForm(b.dataset.sec); }; k.onkeydown=v=>{ if(v.key==="Enter"&&k.value.trim()){ const l=ara(k.value,1); ekleForm(l.length&&l[0].p<2?l[0].s:k.value.trim().toUpperCase()); } }; return; }
  $("eA").focus(); if($("eD")) $("eD").oninput=()=>{ const d=oku($("eD").value),p=fiyat(s).p||($("eE")&&oku($("eE").value)); if(d&&p) $("eA").value=trSayi(d/p); };
  $("eKay").onclick=()=>{ const a=oku($("eA").value), m=$("eM")?oku($("eM").value):null, el=$("eE")?oku($("eE").value):null; if(!(a>0)){ $("eHata").textContent=n?"Tutarı yaz.":"Adedi ya da bugünkü değerini yaz."; return; } if($("eE")&&!(el>0)){ $("eHata").textContent="Bu varlığın fiyatı otomatik gelmiyor; güncel fiyatını yaz."; return; }
    const l=pf().filter(x=>x.s!==s); l.push({s,a,...(m>0?{m}:{}),...(el?{elle:el}:{})}); kapat(); pfYaz(l); tost(`${kisa(s)} kaydedildi`); };
  if($("eSil")) $("eSil").onclick=()=>{ const eski=pf(); kapat(); pfYaz(eski.filter(x=>x.s!==s)); tost(`${kisa(s)} portföyden çıkarıldı`); };
}
function alarmForm(s,f){
  pencere(`<div class="bas"><h2>Alarm kur</h2>${kapBtn}</div><div class="alanlar"><label class="alan">Varlık<select id="aS">${Object.keys(G.bilgi).map(x=>`<option value="${esc(x)}" ${x===(s||(pf()[0]||{}).s||"VOO")?"selected":""}>${esc(kisa(x))} · ${esc(adi(x))}</option>`).join("")}</select></label><label class="alan">Fiyat<input id="aF" inputmode="decimal" value="${trSayi(f,2)}"></label></div><label class="alan">Not (isteğe bağlı)<input id="aN" maxlength="80" placeholder="örnek: burada yarısını sat"></label><div class="note" id="aB" style="margin:10px 0"></div><button class="btn ana" id="aK">Alarmı kur</button>`,1);
  const g=()=>{ const p=fiyat($("aS").value).p,h=oku($("aF").value); $("aB").textContent=`Şu an ${fy($("aS").value,p)}.`+(h?` Fiyat ${h>p?"bu seviyenin üstüne çıkınca":"bu seviyenin altına inince"} haber verir.`:""); }; $("aS").onchange=g; $("aF").oninput=g; g(); $("aF").focus();
  $("aK").onclick=()=>{ const x=$("aS").value,h=oku($("aF").value),p=fiyat(x).p; if(!(h>0)||!p){ $("aB").textContent="Bir fiyat yaz."; return; } const l=alarmlar(); l.push({s:x,f:h,y:h>p?"ust":"alt",n:$("aN").value.trim()}); store.set("alarm",l); kapat(); rAlarm(); tost("Alarm kuruldu"); try{ if("Notification" in window&&Notification.permission==="default") Notification.requestPermission(); }catch(e){} };
}
let kSure=126, kS=null;
function varlik(s){
  kS=s; const h=seri(s), f=fiyat(s), g=gunD(s), sv=seviyeler(s), e=durum().r.find(x=>x.s===s);
  const kn=V&&V.kanal&&(V.kanal.varliklar||[]).find(x=>x.yahoo===s), ol=V&&V.olasilik&&(V.olasilik.varliklar||[]).find(x=>x.t===s||(s==="VOO"&&x.k==="voo")), b=V&&V.bist&&(V.bist.sirketler||[]).find(x=>x.kod+".IS"===s);
  const v=h&&h.filter(x=>x!=null), zi=v&&Math.max(...v,f.p), di=v&&Math.min(...v,f.p), be=h&&s!=="^GSPC"&&seri("^GSPC")&&iliski(seri("^GSPC"),h);
  const rx=new RegExp("(^|[^a-zçğıöşü0-9])("+[adi(s).replace(/ \(.*/,""),...(kisa(s).length>2?[kisa(s)]:[])].map(x=>x.toLowerCase().replace(/[.*+?^${}()|[\]\\]/g,"\\$&")).join("|")+")([^a-zçğıöşü0-9]|$)"), hb=(V&&V.haberler||[]).filter(x=>rx.test((x.baslik+" "+(x.metin||"")).toLowerCase())).slice(0,4);
  const O=(a,x)=>x==null?"":`<div>${a}<b>${x}</b></div>`, yz=x=>x==null?null:`<span class="${cls(x)}">${sign(x,1)}</span>`;
  pencere(`<div class="bas"><div><h2 style="font-size:20px">${esc(kisa(s))}</h2><span class="note">${adi(s)===kisa(s)?"Borsa İstanbul":esc(adi(s))}</span></div>${kapBtn}</div>
   <div><span class="fiyat">${fy(s,f.p)}</span> <b class="${cls(g)}">${sign(g,2)}</b></div>
   <div class="bas" style="margin-top:12px"><div class="seg">${[[21,"1 ay"],[63,"3 ay"],[126,"6 ay"],[999,"1 yıl"]].map(([k,a])=>`<button data-ks="${k}" class="${k===kSure?"on":""}">${a}</button>`).join("")}</div></div><div id="kG"></div>
   <div class="olc">${O("1 hafta",yz(getiri(s,5)))}${O("1 ay",yz(getiri(s,21)))}${O("3 ay",yz(getiri(s,63)))}${O("Yılbaşından beri",yz(yilbasi(s)))}${v?O("1 yılın zirvesine",yz((f.p/zi-1)*100))+O("1 yılın dibine",yz((f.p/di-1)*100)):""}${be?O("S&P %1 oynarsa","~%"+fmt(be.beta,1)):""}${v?O("1 yılda en derin düşüş","%"+fmt(-dusus(v),0)):""}</div>
   ${sv.d.length||sv.r.length?`<div class="card"><b>Hesaplanan seviyeler</b><div class="note">Son 1 yılın dönüş noktalarından otomatik çıkarıldı.</div><div class="olc" style="margin-bottom:0">${sv.r.slice().reverse().map(x=>O(`Direnç · ${x.n} dönüş`,`${fy(s,x.v)} <small class="up">${sign((x.v/f.p-1)*100,1)}</small>`)).join("")}${sv.d.map(x=>O(`Destek · ${x.n} dönüş`,`${fy(s,x.v)} <small class="dn">${sign((x.v/f.p-1)*100,1)}</small>`)).join("")}</div></div>`:""}
   ${(k=>`<div class="card"><span class="pill ${KRENK[k.k]}">Alım için: ${KAD[k.k]}</span><div style="margin-top:8px">${k.y?`${esc(Y.kaynak)} (${trDate2(Y.tarih)}): ${esc(k.y.n)}.${k.kir?" <b>Bu seviye kırıldı.</b>":""}<br>`:""}<span class="note">${esc(k.neden)}</span></div></div>`)(karar(s))}
   ${e?`<div class="card"><b>Sende</b> · ${trSayi(e.a,4)} adet · ${para(e.d,2)} · portföyün %${fmt(e.pay,1)}'i${e.kz!=null?` · <span class="${cls(e.kz)}">${parai(e.kz,2)}</span>`:""}</div>`:""}
   ${kn&&KANAL_DURUM[kn.durum]?`<div class="card"><b>Seviyeler sekmesi:</b> <span class="pill ${KANAL_DURUM[kn.durum][0]}">${KANAL_DURUM[kn.durum][1]}</span></div>`:""}
   ${ol?`<div class="card"><b>Olasılıklar sekmesi:</b> bugünküne benzer ${ol.n} haftadan sonra 4 haftada yükselme oranı %${ol.p4}, 13 haftada %${ol.p13}${ol.taban13!=null?` (normalde %${ol.taban13})`:""}.${ol.bagimsiz<5?" Bağımsız örnek az; zayıf kanıt.":""}</div>`:""}
   ${b?`<div class="card"><b>Bilanço (${esc(b.son_donem)})</b><div class="olc" style="margin-bottom:0">${O("F/K",b.fk!=null?fmt(b.fk,1):"zararda")}${O("PD/DD",b.pddd!=null?fmt(b.pddd,2):null)}${O("Kâr 3 çeyrektir artıyor",b.kar_ok?"Evet":"Hayır")}${O("Borç",esc(b.borc_not))}</div></div>`:""}
   ${hb.length?`<div class="card haberl"><b>Haberler</b>${hb.map(x=>`<div style="padding:6px 0"><a href="${/^https?:/.test(x.url)?esc(x.url):"#"}" target="_blank" rel="noopener">${esc(x.baslik)}</a><div class="note">${esc(x.kaynak)} · ${esc(x.tarih)}</div></div>`).join("")}</div>`:""}
   <div class="bas" style="margin-top:14px"><button class="btn ana" data-is="kekle">${e?"Adedi düzenle":"Portföye ekle"}</button><button class="btn" data-is="kalarm">Alarm kur</button></div>`);
  kGrafik(sv);
}
function kGrafik(sv){ const h=seri(kS), el=$("kG"); if(!h||!el) return; const i=Math.max(0,h.length-1-kSure), k=h.slice(i), p=fiyat(kS).p; if(p) k[k.length-1]=p; const gz=k.filter(x=>x!=null), mn=Math.min(...gz)*.97,mx=Math.max(...gz)*1.03;
  sv=sv||seviyeler(kS); const y=[...sv.d.map(x=>({v:x.v,ad:"destek "+fmt(x.v,x.v<10?3:x.v<1000?1:0),renk:"rgb(var(--pos))"})),...sv.r.map(x=>({v:x.v,ad:"direnç "+fmt(x.v,x.v<10?3:x.v<1000?1:0),renk:"rgb(var(--neg))"}))].filter(x=>x.v>mn&&x.v<mx);
  grafik(el,[{ad:"50 gün ort.",renk:"#c98a2b",v:k.map((_,j)=>ort(h,50,i+j)),kal:1.2},{ad:kisa(kS),renk:"var(--ink)",v:k,kal:2}],{gun:G.gunler.slice(i),yatay:y,h:250,bic:v=>fmt(v,v<10?3:v<1000?1:0)}); }

/* ---------- ISI HARİTASI ---------- */
let isiG=store.get("isi_g","Sektör ve tema"), isiS=store.get("isi_s","1");
function rIsi(){
  const gr=["Sektör ve tema","ABD hisseleri","BIST","Endeks ve fon","Kripto","Altın ve emtia"], su={"1":"Son seans","5":"1 hafta","21":"1 ay","63":"3 ay","y":"Yılbaşından beri"};
  $("isiGrup").innerHTML=gr.map(x=>`<button data-ig="${x}" class="${x===isiG?"on":""}">${x}</button>`).join(""); $("isiSure").innerHTML=Object.entries(su).map(([k,a])=>`<button data-is2="${k}" class="${k===isiS?"on":""}">${a}</button>`).join("");
  const d=s=>isiS==="1"?gunD(s):isiS==="y"?yilbasi(s):getiri(s,+isiS), l=Object.keys(G.bilgi).filter(s=>G.bilgi[s][1]===isiG).map(s=>[s,d(s)]).filter(x=>x[1]!=null).sort((a,b)=>b[1]-a[1]);
  if(!l.length){ $("isiHarita").innerHTML=""; $("isiNot").textContent="Geçmiş fiyat dosyası (gecmis.js) yok. Güncellemeyi çalıştır."; return; }
  const ol={"1":3,"5":7,"21":14,"63":28,"y":45}[isiS]*(isiG==="Kripto"?2:1), ar=l.filter(x=>x[1]>0).length;
  $("isiNot").textContent=`${l.length} varlığın ${ar} tanesi artıda, ${l.length-ar} tanesi ekside ya da yatay. ${isiG==="BIST"?"TL":"Dolar"} bazında. Ayrıntı için kutuya dokun.`;
  $("isiHarita").innerHTML=l.map(([s,x])=>{ const a=Math.min(1,Math.abs(x)/ol)*.86+.06; return `<button data-s="${esc(s)}" class="${a>.55?"koyu":""}" style="background:${a>.55?`linear-gradient(rgba(0,0,0,.22),rgba(0,0,0,.22)),`:""}linear-gradient(rgba(var(--${x>=0?"pos":"neg"}),${a}),rgba(var(--${x>=0?"pos":"neg"}),${a})),var(--card)"><b title="${esc(adi(s))}">${esc(isiG==="Sektör ve tema"?adi(s).replace(/^(.*) \((.*)\)$/,"$2 $1"):kisa(s))}</b><span>${sign(x,1)}</span></button>`; }).join("");
}

/* ---------- ARAÇLAR ---------- */
const at=(k,d)=>store.get("ar_"+k,d);
const alan=(id,ad,v,ek="")=>`<label class="alan">${ad}<input id="${id}" inputmode="decimal" value="${v}" ${ek}></label>`;
const bagla=(ids,fn)=>{ ids.forEach(i=>$(i).addEventListener("input",()=>{ store.set("ar_"+i,$(i).value); fn(); })); fn(); };
function rArac(){
  const D=durum(), ilk=D.r.find(x=>!NAKIT[x.s]&&x.s!=="VOO")||D.r[0];
  /* 1 al-sat */
  $("aAlsat").innerHTML=`<h2>Satıp aşağıdan almak değer mi?</h2><div class="note">Düşüş bekleyip satmanın komisyondan sonra ne bıraktığını ve yanılırsan ne kaybettirdiğini gösterir.</div><div class="alanlar">${alan("sT","Tutar ($)",at("sT",ilk?trSayi(Math.round(ilk.d)):"500"))}${alan("sD","Beklediğin düşüş (%)",at("sD","2"))}${alan("sY","Yanılırsan yükseliş (%)",at("sY","2"))}${alan("sK","İşlem başı komisyon ($)",at("sK","1,5"))}</div><div id="sS"></div>`;
  bagla(["sT","sD","sY","sK"],()=>{ const T=oku($("sT").value),d=oku($("sD").value)/100,y=oku($("sY").value)/100,k=oku($("sK").value); if(!(T>0)||!(d>=0)||d>=1||k==null||y==null){ $("sS").innerHTML=""; return; }
    // satış sonrası para (T-k), alışta komisyon k; aynı adet için gereken T(1-d)
    const net=T*d-2*k, kac=T*y+2*k, bas=2*k/T*100, ol=net>0?kac/(net+kac)*100:null;
    $("sS").innerHTML=`<div class="sonuc ${net>0?"":"kotu"}"><b class="buyuk ${cls(net)}">${net>0?"+":""}${fmt(net,2)} $</b>Düşüş gelir ve tam dipten alırsan elinde kalan.</div><div class="sonuc"><b class="buyuk dn">−${fmt(kac,2)} $</b>Fiyat yükselir ve pahalıdan geri alırsan kaybın.</div><p style="margin:10px 0 0">${net<=0?`Komisyon kazancı yiyor: düşüş %${fmt(bas,1)}'den büyük olmadıkça bu işlem para kazandırmaz.`:`Kârlı olması için düşüş ihtimalinin <b>%${fmt(ol,0)}</b>'den yüksek olduğuna inanman gerekir. Komisyonu çıkarmak için gereken en küçük düşüş %${fmt(bas,1)}.`}</p>`; });
  /* 2 yeni para */
  const v=D.r.filter(x=>!NAKIT[x.s]).slice(0,8), he=store.get("ar_hedefpay",{});
  $("aDagit").innerHTML=`<h2>Yeni parayı nereye koymalıyım?</h2><div class="note">Hedef yüzdelerini yaz; satış yapmadan hedefe yaklaştıran alımı hesaplar. Komisyona değmeyecek küçük alımları birleştirir.</div>${v.length?`<div class="alanlar">${alan("dT","Yeni para ($)",at("dT","300"))}${v.map((x,i)=>alan("dH"+i,`${esc(kisa(x.s))} hedefi (şu an %${fmt(x.pay,0)})`,trSayi(he[x.s]??Math.round(x.pay)))).join("")}</div><div id="dS"></div>`:`<p class="note">Önce Portföyüm sekmesinde varlıklarını ekle.</p>`}`;
  if(v.length) bagla(["dT",...v.map((_,i)=>"dH"+i)],()=>{ const T=oku($("dT").value)||0,h=v.map((_,i)=>Math.max(0,oku($("dH"+i).value)||0)),t=h.reduce((a,b)=>a+b,0); const o={...he}; v.forEach((x,i)=>o[x.s]=h[i]); store.set("ar_hedefpay",o);
    if(!t||!(T>0)){ $("dS").innerHTML=`<div class="note">Para ve hedef yüzdeleri gir.</div>`; return; }
    const top=v.reduce((a,x)=>a+x.d,0)+T; let ac=v.map((x,i)=>Math.max(0,top*h[i]/t-x.d)), sm=()=>ac.reduce((a,b)=>a+b,0), al=ac.map(x=>sm()?x/sm()*T:0);
    const es=Math.min(T*.99,Math.max(40,T*.12)); let kucuk=0; al=al.map(x=>x<es?(kucuk+=x,0):x); const b=al.reduce((a,x)=>a+x,0); al=b?al.map(x=>x+x/b*kucuk):ac.map((x,i)=>i===ac.indexOf(Math.max(...ac))?T:0);
    $("dS").innerHTML=`<table class="vt"><thead><tr><th>Varlık</th><th class="num">Al</th><th class="num">Şimdi</th><th class="num">Sonra</th><th class="num">Hedef</th></tr></thead><tbody>${v.map((x,i)=>`<tr data-s="${esc(x.s)}"><td><b>${esc(kisa(x.s))}</b></td><td class="num"><b>${al[i]>=1?fmt(al[i],0)+" $":"—"}</b></td><td class="num">%${fmt(x.d/(top-T)*100,1)}</td><td class="num">%${fmt((x.d+al[i])/top*100,1)}</td><td class="num">%${fmt(h[i]/t*100,0)}</td></tr>`).join("")}</tbody></table>${Math.abs(t-100)>.5?`<div class="note">Hedeflerin toplamı %${fmt(t,0)}; oranları koruyarak 100'e tamamladım.</div>`:""}`; });
  /* 3 şok */
  const sur={"^NDX":"Nasdaq 100","^GSPC":"S&P 500","GC=F":"Altın","BTC-USD":"Bitcoin","XU100.IS":"BIST 100","DX-Y.NYB":"Dolar endeksi"};
  $("aSok").innerHTML=`<h2>Piyasa sert oynarsa bana ne olur?</h2><div class="note">Son 1 yılda varlıklarının bu göstergeyle nasıl birlikte hareket ettiğine bakar.</div>${D.r.length?`<div class="alanlar"><label class="alan">Ne oynasın<select id="kS2">${Object.entries(sur).map(([k,a])=>`<option value="${k}" ${k===at("kS2","^NDX")?"selected":""}>${a}</option>`).join("")}</select></label><label class="alan"><span id="kY"></span><input id="kO" type="range" min="-30" max="30" step="1" value="${at("kO",-10)}"></label></div><div id="kR"></div>`:`<p class="note">Önce Portföyüm sekmesinde varlıklarını ekle.</p>`}`;
  if(D.r.length) bagla(["kS2","kO"],()=>{ const s=$("kS2").value,o=+$("kO").value, dr=seri(s); $("kY").textContent=`${sur[s]} ${sign(o,0)}`; if(!dr){ $("kR").innerHTML=`<div class="note">Geçmiş fiyat yok.</div>`; return; }
    const r=D.r.map(x=>{ if(NAKIT[x.s]) return {...x,e:0,k:1}; const h=seri(x.s); if(!h) return {...x,e:null}; const i=x.s===s?{beta:1,kor:1}:iliski(dr,h); return {...x,e:i?Math.max(-x.d,x.d*i.beta*o/100):null,k:i&&i.kor}; }), t=r.reduce((a,x)=>a+(x.e||0),0), m=Math.max(1,...r.map(x=>Math.abs(x.e||0)));
    $("kR").innerHTML=`<div class="sonuc ${t<0?"kotu":t>0?"iyi":""}"><b class="buyuk">${parai(t,0)} (${sign(D.T?t/D.T*100:0,1)})</b>Portföyün tahminen ${para(D.T+t,0)} olur.</div>${r.map(x=>`<div class="sokt"><span>${esc(kisa(x.s))}</span><span class="cub">${x.e==null?"":`<i style="background:rgb(var(--${x.e<0?"neg":"pos"}));${x.e<0?"right":"left"}:50%;width:${Math.abs(x.e)/m*50}%"></i>`}</span><span class="num ${cls(x.e)}">${x.e==null?"veri yok":parai(x.e,0)}</span></div>`).join("")}${r.some(x=>x.k!=null&&Math.abs(x.k)<.3&&!NAKIT[x.s])?`<div class="note">${r.filter(x=>x.k!=null&&Math.abs(x.k)<.3&&!NAKIT[x.s]).map(x=>esc(kisa(x.s))).join(", ")}: bu göstergeyle ilişkisi zayıf, tahmini kaba say.</div>`:""}<div class="note">Gerçek krizlerde varlıklar genelde birbirine daha çok benzer; kayıp bundan büyük olabilir.</div>`; });
  /* 4 hedef */
  $("aHedef").innerHTML=`<h2>Hedefime ne zaman ulaşırım?</h2><div class="note">Aylık ekleme ve ortalama getiriyle 600 farklı gelecek canlandırır. Koyu çizgi ortadaki sonuç, renkli alan 10 sonuçtan 8'i.</div><div class="alanlar">${alan("hB","Bugün ($)",at("hB",trSayi(Math.round(D.T)||1000)))}${alan("hA","Aylık ekleme ($)",at("hA","300"))}${alan("hH","Hedef ($)",at("hH","100000"))}${alan("hG","Yıllık getiri (%)",at("hG","8"))}${alan("hZ","Eklemeyi yılda artır (%)",at("hZ","0"))}</div><div id="hS"></div><div id="hGr"></div>`;
  if(D.T&&at("hB",null)==null) $("hB").value=trSayi(Math.round(D.T));
  bagla(["hB","hA","hH","hG","hZ"],()=>{ const B=oku($("hB").value)||0,A=oku($("hA").value)||0,H=oku($("hH").value),g=(oku($("hG").value)||0)/100,z=(oku($("hZ").value)||0)/100; if(!(H>0)||B+A<=0||g>.5||g<-.5||z>1){ $("hS").innerHTML=`<div class="note">Rakamları kontrol et.</div>`; $("hGr").innerHTML=""; return; }
    const ay0=mc(B,A,H,g,z); const Y=x=>x==null?null:x/12, yaz=x=>x==null?"50 yıldan uzun":x<12?`${x} ay`:`${Math.floor(x/12)} yıl${x%12?` ${x%12} ay`:""}`;
    const ek=mc(B,A+100,H,g,z), kaz=ay0.orta!=null&&ek.orta!=null?ay0.orta-ek.orta:null;
    $("hS").innerHTML=`<div class="sonuc iyi"><b class="buyuk">${B>=H?"Hedeftesin":yaz(ay0.orta)}</b>${B>=H?"":`Ortadaki senaryo${ay0.orta!=null?` (${new Date(new Date().getFullYear(),new Date().getMonth()+ay0.orta,1).toLocaleDateString("tr-TR",{month:"long",year:"numeric"})})`:""}. İyi giderse ${yaz(ay0.iyi)}, kötü giderse ${yaz(ay0.kotu)}.${kaz>0?` Ayda 100 $ fazla eklersen ${yaz(kaz)} erken.`:""}`}</div>`;
    const n=Math.min(600,Math.max(24,Math.ceil((ay0.orta||360)*1.15))), ad=Math.max(1,Math.floor(n/120)), I=[]; for(let i=0;i<=n;i+=ad) I.push(i); const y0=new Date().getFullYear(), m0=new Date().getMonth();
    grafik($("hGr"),[{ad:"Ortadaki sonuç",renk:"var(--accent)",v:I.map(i=>ay0.p50[i]),kal:2.4},{ad:"Eklediğin para",renk:"var(--muted)",v:I.map(i=>ay0.yat[i]),kesik:1,kal:1.4}],{bant:{alt:I.map(i=>ay0.p10[i]),ust:I.map(i=>ay0.p90[i])},gun:I,gunBic:i=>String(y0+Math.floor((m0+i)/12)),yatay:[{v:H,ad:"hedef "+fmt(H,0)+" $",renk:"#c98a2b"}],h:240,sag:66,sifir:1,bic:v=>!v?"0":v>=1e6?fmt(v/1e6,1)+" mn":fmt(v/1e3,v<1e4?1:0)+" bin"}); });
}
function mc(B,A,H,g,z,N=600,S=600){          // aylık adım, yıllık oynaklık %16; sabit tohumla aynı girdi aynı sonucu verir
  let t=12345; const rnd=()=>{ t|=0; t=t+0x6D2B79F5|0; let x=Math.imul(t^t>>>15,1|t); x=x+Math.imul(x^x>>>7,61|x)^x; return((x^x>>>14)>>>0)/4294967296; };
  const vo=.16/Math.sqrt(12), mu=Math.log(1+g)/12, D=Array.from({length:N+1},()=>new Float64Array(S)), ul=new Array(S).fill(null), yat=[B];
  for(let i=1;i<=N;i++) yat.push(yat[i-1]+A*(1+z)**Math.floor((i-1)/12));
  for(let k=0;k<S;k++){ let v=B; D[0][k]=v; for(let i=1;i<=N;i++){ const e=Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(6.283185307*rnd()); v=v*Math.exp(mu+vo*e)+(yat[i]-yat[i-1]); D[i][k]=v; if(ul[k]==null&&v>=H) ul[k]=i; } }
  const q=p=>D.map(a=>Float64Array.from(a).sort()[Math.floor(p*(S-1))]), u=ul.map(x=>x??1e9).sort((a,b)=>a-b), qq=p=>{ const x=u[Math.floor(p*(S-1))]; return x>=1e9?null:x; };
  return {p10:q(.1),p50:q(.5),p90:q(.9),yat,orta:qq(.5),iyi:qq(.1),kotu:qq(.9)};
}
window.__panelTest={karar,mc,iliski,seviyeler,durum};

/* ---------- yedek ---------- */
const YEDEK=["pf","alarm","pf_pb","takip","haberlerim","kuantum","fedCut"];
function yedekIndir(){ const d={panel:"Portföy Panelim",surum:16,tarih:istanbulNow().iso,veri:{}}; for(let i=0;i<localStorage.length;i++){ const k=localStorage.key(i); if(YEDEK.includes(k)||/^(st_|h_|ar_)/.test(k)) d.veri[k]=store.get(k,null); }
  const a=document.createElement("a"); a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,1)],{type:"application/json"})); a.download=`Panel yedek ${d.tarih}.json`; a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),5000); }
async function yedekYukle(f){ try{ const d=JSON.parse(await f.text()); if(!d.veri||!Array.isArray(d.veri.pf)) throw 0; const pfT=d.veri.pf.filter(x=>x&&typeof x.s==="string"&&x.a>0).map(x=>({s:x.s.slice(0,20),a:+x.a,...(x.m>0?{m:+x.m}:{}),...(x.elle>0?{elle:+x.elle}:{})}));
    const uygula=()=>{ Object.entries(d.veri).forEach(([k,v])=>{ if(k!=="pf"&&(YEDEK.includes(k)||/^(st_|h_|ar_)/.test(k))) store.set(k,v); }); kapat(); pfYaz(pfT); tost("Yedek yüklendi"); };
    if(!pf().length) return uygula(); pencere(`<div class="bas"><h2>Yedek yüklensin mi?</h2>${kapBtn}</div><p>Bu cihazdaki ${pf().length} varlık, yedekteki ${pfT.length} varlıkla değiştirilecek.</p><button class="btn ana" id="yOn">Yedeği yükle</button>`,1); $("yOn").onclick=uygula;
  }catch(e){ tost("Bu dosya panel yedeği değil. \"Yedeği indir\" ile oluşan .json dosyasını seç."); } }

/* ---------- canlı fiyat ---------- */
const m=/^([^.]+)\.github\.io$/.exec(location.hostname), DEPO=m?`${m[1]}/${location.pathname.split("/")[1]||"portfoy-panelim"}`:"senerridvan/portfoy-panelim";
async function getir(ad){
  const al=async u=>{ try{ const r=await fetch(u,{cache:"no-store"}); return r.ok?await r.json():null; }catch(e){ return null; } }, q="?t="+Math.floor(Date.now()/6e4);
  return (await Promise.all([location.protocol==="file:"?null:al(ad+q),al(`https://raw.githubusercontent.com/${DEPO}/main/${ad}${q}`)])).filter(Boolean);
}
async function canli(){
  const y=(await getir("fiyatlar.json")).filter(x=>x.f).sort((a,b)=>a.guncelleme_utc<b.guncelleme_utc?1:-1)[0]; if(!y) return;
  const z=Date.parse(y.guncelleme_utc.replace(" ","T")+":00Z"); if(Fzaman&&z<=Fzaman) return; F=y.f; Fzaman=z; alarmBak(); hepsi();
}
/* ---------- bağlantılar ---------- */
const acikMi=t=>$("t-"+t).classList.contains("on");
function hepsi(){ if(acikMi("bugun")) rBugun(); if(acikMi("portfoy")||!$("pfHero").innerHTML) rPortfoy(); else { $("panelElle").hidden=!!pf().length; } if(acikMi("isi")) rIsi(); if(acikMi("arac")&&!$("t-arac").contains(document.activeElement)) rArac(); }
document.querySelectorAll("#nav button").forEach(b=>b.addEventListener("click",()=>{ ({bugun:rBugun,portfoy:rPortfoy,isi:rIsi,arac:rArac}[b.dataset.t]||(()=>{}))(); menuAd(); $("daha").open=false; scrollTo(0,0); }));
function menuAd(){ const b=document.querySelector("#daha button.on"); $("daha").firstElementChild.textContent=b?b.textContent:"Daha fazla"; $("daha").classList.toggle("sec",!!b); const bn=$("banner"); if(bn) bn.hidden=!!(V&&!V.demo&&(V.hatalar||[]).length&&V.hatalar.every(x=>/^BIST/.test(x))&&!acikMi("bist")&&Date.now()-new Date(V.guncellendi.replace(" ","T")).getTime()<24*36e5); }
document.addEventListener("click",e=>{
  const q=x=>e.target.closest(x); let b;
  if(b=q("[data-is]")){ const i=b.dataset.is; if(i==="kapat") kapat(); if(i==="ekle") ekleForm(); if(i==="kekle") ekleForm(kS); if(i==="kalarm") alarmForm(kS); if(i==="ornek"){ pfYaz([{s:"VOO",a:3},{s:"QQQ",a:1},{s:"GLD",a:1},{s:"USD",a:500}]); tost("Örnek portföy yüklendi; satırlardan düzenleyip çıkarabilirsin",5000); } return; }
  if(b=q("[data-duz]")) return ekleForm(b.dataset.duz);
  if(b=q("[data-asil]")){ const l=alarmlar(); l.splice(+b.dataset.asil,1); store.set("alarm",l); return rAlarm(); }
  if(b=q("[data-pb]")){ store.set("pf_pb",b.dataset.pb); return rPortfoy(); }
  if(b=q("[data-sure]")){ sureG=+b.dataset.sure; store.set("pf_sure",sureG); return rPerf(); }
  if(b=q("[data-ks]")){ kSure=+b.dataset.ks; b.parentNode.querySelectorAll("button").forEach(x=>x.classList.toggle("on",x===b)); return kGrafik(); }
  if(b=q("[data-ig]")){ isiG=b.dataset.ig; store.set("isi_g",isiG); return rIsi(); }
  if(b=q("[data-is2]")){ isiS=b.dataset.is2; store.set("isi_s",isiS); return rIsi(); }
  if(!q("#daha")) $("daha").open=false;
  if(b=q("[data-git]")) return document.querySelector(`#nav [data-t="${b.dataset.git}"]`).click();
  if(b=q("[data-bga]")){ bgAc[b.dataset.bga]=!bgAc[b.dataset.bga]; return rBugun(); }
  if((b=q("[data-s]"))){ if(NAKIT[b.dataset.s]||!G.s[b.dataset.s]) ekleForm(b.dataset.s); else varlik(b.dataset.s); }
});
$("pfEkleBtn").onclick=()=>ekleForm(); $("alarmBtn").onclick=()=>alarmForm(); $("kilitBtn").onclick=kilitForm; $("yedekIndir").onclick=yedekIndir; $("yedekYukle").onclick=()=>$("yedekDosya").click(); $("yedekDosya").onchange=e=>{ if(e.target.files[0]) yedekYukle(e.target.files[0]); e.target.value=""; };
const ak=$("araKutu"), as=$("araSonuc"); let ai=0;
const ac2=()=>{ const l=ara(ak.value); as.hidden=!l.length; as.innerHTML=l.map(satirH).join(""); ai=0; const f=as.firstChild; if(f) f.className="sec"; };
ak.oninput=ac2; ak.onfocus=ac2; ak.onblur=()=>setTimeout(()=>as.hidden=true,180);
const sec=s=>{ ak.value=""; as.hidden=true; ak.blur(); varlik(s); };
as.onpointerdown=e=>{ const b=e.target.closest("[data-sec]"); if(b){ e.preventDefault(); sec(b.dataset.sec); } };
ak.onkeydown=e=>{ const l=[...as.children]; if(e.key==="ArrowDown"||e.key==="ArrowUp"){ e.preventDefault(); ai=Math.max(0,Math.min(l.length-1,ai+(e.key==="ArrowDown"?1:-1))); l.forEach((x,i)=>x.className=i===ai?"sec":""); } if(e.key==="Enter"&&l[ai]) sec(l[ai].dataset.sec); };
document.addEventListener("keydown",e=>{ if(e.key==="Escape"&&!$("kart").hidden) kapat(); if((e.key==="k"&&(e.ctrlKey||e.metaKey))||(e.key==="/"&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))){ e.preventDefault(); ak.focus(); } });
const koyu=()=>document.documentElement.dataset.tema?document.documentElement.dataset.tema==="koyu":matchMedia("(prefers-color-scheme: dark)").matches;
const tb=()=>$("temaBtn").textContent=koyu()?"Açık":"Koyu"; $("temaBtn").onclick=()=>{ const t=koyu()?"acik":"koyu"; document.documentElement.dataset.tema=t; store.set("tema",t); tb(); }; tb();
let rz; addEventListener("resize",()=>{ clearTimeout(rz); rz=setTimeout(()=>{ if(acikMi("portfoy")&&pf().length) rPerf(); if(acikMi("arac")&&!$("t-arac").contains(document.activeElement)) rArac(); },150); });
/* kişisel link: ...#anahtar=XXXX (bir kez açmak yeter; # sonrası sunucuya gönderilmez) */
const hm=/[#&]anahtar=([\w-]{40,50})/.exec(location.hash); if(hm){ store.set("anahtar",hm[1]); history.replaceState(null,"",location.pathname+location.search); }
document.querySelector('#nav [data-t="bugun"]').click();   // her açılışta ana ekran
yorumAc(!!hm).then(o=>{ if(o&&hm) tost("Günlük yorumlar bu cihazda açıldı"); if(Y&&V&&V.kanal&&Y.tarih>V.kanal.tarih) $("kanalEski").innerHTML=`<div class="banner warn">Bu tablo ${trDate2(V.kanal.tarih)} tarihli. Güncel yorum Bugün ekranında.</div>`; });
hepsi(); if(acikMi("isi")) rIsi(); if(acikMi("arac")) rArac();
canli(); setInterval(()=>{ if(!document.hidden||alarmlar().some(a=>!a.vurdu)) canli(); },60000); setInterval(()=>{ if($("kart").hidden&&!document.hidden){ if(acikMi("portfoy")) rPortfoy(); if(acikMi("bugun")) rBugun(); } },60000); setInterval(()=>{ if(!document.hidden) yorumAc(); },6e5);
document.addEventListener("visibilitychange",()=>{ if(!document.hidden) canli(); });
if("serviceWorker" in navigator&&location.protocol==="https:") navigator.serviceWorker.register("sw.js").catch(()=>{});
})();
