# -*- coding: utf-8 -*-
"""Portföyüm sekmesinin fiyatları. Sadece Python standart kütüphanesi.
    python fiyatlar.py            -> fiyatlar.json  (son fiyatlar; GitHub Actions 15 dakikada bir)
    python fiyatlar.py --gecmis   -> gecmis.js      (1 yıllık günlük kapanışlar; günde iki kez)
"""
import datetime as dt, json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

import semboller

BASE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}


def indir(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def yuvarla(x):
    return float(f"{x:.6g}")


def tek(sembol, aralik, adim):
    """Tek sembol: Yahoo grafik servisi. Dönüş: (zamanlar, kapanışlar, meta)"""
    q = urllib.parse.quote(sembol)
    for i in range(3):
        try:
            j = indir(f"https://query{1 + i % 2}.finance.yahoo.com/v8/finance/chart/{q}?range={aralik}&interval={adim}"
                      + ("&includePrePost=true" if adim != "1d" else ""))
            r = j["chart"]["result"][0]
            kap = (r.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
            return r.get("timestamp") or [], kap, r["meta"]
        except Exception:
            time.sleep(1.5 + 3 * i)
    return None


def topla(aralik, adim):
    liste = [s for s, _, _ in semboller.hepsi()]
    with ThreadPoolExecutor(6) as ex:
        return dict(zip(liste, ex.map(lambda s: tek(s, aralik, adim), liste)))


def simdi():
    return dt.datetime.now(dt.timezone.utc)


def fiyatlar():
    f, eksik = {}, []
    for s, v in topla("1d", "5m").items():
        if not v:
            eksik.append(s)
            continue
        zaman, kap, m = v
        dolu = [(t, c) for t, c in zip(zaman, kap) if c is not None]
        t, c = dolu[-1] if dolu else (m.get("regularMarketTime"), m.get("regularMarketPrice"))
        onceki = m.get("chartPreviousClose") or m.get("previousClose")
        if c is None:
            eksik.append(s)
            continue
        f[s] = [yuvarla(c), yuvarla(onceki) if onceki else None, int(t or 0)]
    if len(f) < 20:
        print("Çok az fiyat alındı, dosya değiştirilmedi:", len(f))
        return
    with open(os.path.join(BASE, "fiyatlar.json"), "w", encoding="utf-8") as fp:
        json.dump({"guncelleme_utc": simdi().strftime("%Y-%m-%d %H:%M"), "f": f}, fp, separators=(",", ":"))
    print(f"fiyatlar.json: {len(f)} sembol. Eksik: {eksik or 'yok'}")


def gecmis():
    seriler, eksik = {}, []
    for s, v in topla("1y", "1d").items():
        if not v:
            eksik.append(s)
            continue
        zaman, kap, m = v
        ofs = m.get("gmtoffset") or 0
        seri = {}
        for t, c in zip(zaman, kap):
            if c is not None:
                g = dt.datetime.fromtimestamp(t + ofs, dt.timezone.utc).date()
                if g.weekday() < 5:
                    seri[g.isoformat()] = yuvarla(c)
        if len(seri) > 5:
            seriler[s] = seri
        else:
            eksik.append(s)
    if len(seriler) < 20:
        print("Çok az geçmiş alındı, dosya değiştirilmedi:", len(seriler))
        return
    gunler = sorted({g for x in seriler.values() for g in x})
    bilgi = {s: [ad, g] for s, ad, g in semboller.hepsi() if s in seriler}
    veri = {"guncelleme_utc": simdi().strftime("%Y-%m-%d %H:%M"), "gunler": gunler, "bilgi": bilgi,
            "s": {s: [x.get(g) for g in gunler] for s, x in seriler.items()}}
    with open(os.path.join(BASE, "gecmis.js"), "w", encoding="utf-8") as fp:
        fp.write("window.PANEL_GECMIS=")
        json.dump(veri, fp, ensure_ascii=False, separators=(",", ":"))
        fp.write(";\n")
    print(f"gecmis.js: {len(seriler)} sembol, {len(gunler)} gün. Eksik: {eksik or 'yok'}")


if __name__ == "__main__":
    gecmis() if "--gecmis" in sys.argv else fiyatlar()
