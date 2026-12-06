# -*- coding: utf-8 -*-
"""
Portföy Panelim - veri güncelleyici (sürüm 4: Olasılıklar sayfası)
--------------------------------------------
Ek paket GEREKTİRMEZ: sadece Python'un kendi kütüphaneleriyle çalışır.
Fiyatlar: Yahoo Finance grafik servisi. Faiz/spread: FRED.
Sonuç 'veri.js' dosyasına yazılır; index.html bunu okur.
Her çalıştırmanın kaydı 'guncelle_log.txt' dosyasına yazılır.

    python veri_guncelle.py          -> gerçek veri
    python veri_guncelle.py --demo   -> örnek veri (internet gerekmez)
"""
import json, os, sys, io, csv, time, random, datetime as dt, urllib.request, urllib.error, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olasilik

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_JS = os.path.join(BASE, "veri.js")
SHARES_FILE = os.path.join(BASE, "pay_gecmisi.json")
LOG_FILE = os.path.join(BASE, "guncelle_log.txt")

PIYASA = {
    "Endeksler": [("^GSPC", "S&P 500"), ("^NDX", "Nasdaq 100"), ("^DJI", "Dow Jones"),
                  ("^RUT", "Russell 2000"), ("VOO", "VOO"), ("QQQ", "QQQ")],
    "Volatilite & Dolar": [("^VIX", "VIX"), ("^VXN", "VXN"), ("DX-Y.NYB", "DXY (dolar endeksi)"),
                           ("USDTRY=X", "Dolar/TL"), ("EURUSD=X", "EUR/USD")],
    "Emtia": [("GC=F", "Ons altın"), ("SI=F", "Ons gümüş"), ("HG=F", "Bakır"),
              ("PL=F", "Platin"), ("CL=F", "Ham petrol (WTI)"), ("BZ=F", "Brent petrol")],
    "Kripto": [("BTC-USD", "Bitcoin"), ("ETH-USD", "Ethereum"), ("SOL-USD", "Solana"), ("XRP-USD", "XRP")],
}
FRED = {
    "Tahvil faizleri": [("DGS2", "ABD 2 yıllık"), ("DGS5", "ABD 5 yıllık"), ("DGS10", "ABD 10 yıllık"),
                        ("DGS30", "ABD 30 yıllık")],
    "Enflasyon beklentisi": [("T5YIE", "5 yıllık başabaş"), ("T10YIE", "10 yıllık başabaş"),
                             ("T5YIFR", "5y5y ileri beklenti")],
    "Reel faiz": [("DFII5", "5 yıllık reel"), ("DFII10", "10 yıllık reel"), ("DFII30", "30 yıllık reel")],
    "Kredi spread'leri": [("BAMLC0A0CM", "Yatırım yapılabilir (IG)"), ("BAMLH0A1HYBB", "BB"),
                          ("BAMLH0A2HYB", "B"), ("BAMLH0A0HYM2", "Yüksek getirili (HY) - kredi kapısı"),
                          ("BAMLH0A3HYC", "CCC ve altı")],
}
SEKTOR = [("XLK", "Teknoloji"), ("XLI", "Sanayi"), ("XLB", "Temel malzemeler"), ("XLV", "Sağlık"),
          ("XLF", "Finans"), ("XLE", "Enerji"), ("XLRE", "Gayrimenkul"), ("XLU", "Kamu hizmetleri"),
          ("XLY", "İsteğe bağlı tüketim"), ("XLP", "Temel tüketim"), ("XLC", "İletişim")]
TEMA = [("SMH", "Yarı iletken (SMH)"), ("SOXX", "Yarı iletken (SOXX)"), ("DRAM", "Bellek çipleri"),
        ("IGV", "Yazılım"), ("CIBR", "Siber güvenlik"), ("ITB", "Konut inşaat"), ("GDX", "Altın madencileri"),
        ("TAN", "Güneş enerjisi")]
GUN_SAYISI = 60
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "application/json,text/csv,*/*"}
HATALAR = []


def log(msg):
    line = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    try:
        print(line)
    except Exception:
        pass
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def http_get(url, tries=3, timeout=30, headers=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (429, 500, 502, 503):
                time.sleep(2 + i * 3)
                continue
            break
        except Exception as e:
            last = str(e)
            time.sleep(1 + i)
    raise RuntimeError(f"{url} -> {last}")


def pct(a, b):
    if a is None or b in (None, 0):
        return None
    return round((a / b - 1) * 100, 2)


# ---------------------------------------------------------------- Yahoo
def yahoo(t, rng="6mo", interval="1d"):
    """[(tarih, open, high, low, close, volume), ...] döner."""
    from urllib.parse import quote
    for host in ("query1", "query2"):
        try:
            txt = http_get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{quote(t)}?range={rng}&interval={interval}&includePrePost=false")
            j = json.loads(txt)["chart"]["result"][0]
            ts = j.get("timestamp") or []
            q = j["indicators"]["quote"][0]
            off = j.get("meta", {}).get("gmtoffset", 0) or 0
            rows = []
            for k, s in enumerate(ts):
                c = q["close"][k]
                if c is None:
                    continue
                d = (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=s + off)).date().isoformat()
                rows.append((d, q["open"][k], q["high"][k], q["low"][k], c, q["volume"][k] or 0))
            # aynı günden iki kayıt varsa sonuncuyu tut
            ded = {}
            for r in rows:
                ded[r[0]] = r
            return [ded[k] for k in sorted(ded)]
        except Exception as e:
            err = e
    raise RuntimeError(f"Yahoo {t}: {err}")


# ---------------------------------------------------------------- FRED
def fred_item(sid, name, start):
    txt = http_get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}", tries=1, timeout=12,
                   headers={**UA, "Accept": "text/csv,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9",
                            "Referer": f"https://fred.stlouisfed.org/series/{sid}"})
    s = []
    for row in csv.reader(io.StringIO(txt)):
        if len(row) < 2:
            continue
        try:
            s.append((row[0], float(row[1])))
        except ValueError:
            continue
    if not s:
        raise RuntimeError(f"FRED {sid}: boş veri")
    v = [x for _, x in s]
    last = v[-1]
    bp = lambda n: round((last - v[-1 - n]) * 100, 1) if len(v) > n else None
    return {"id": sid, "ad": name, "deger": last, "tarih": s[-1][0], "d1": bp(1), "h1": bp(5), "a1": bp(21),
            "seri": [[d, x] for d, x in s[-90:]]}


YAHOO_FAIZ = {"DGS2": "2YY=F", "DGS5": "^FVX", "DGS10": "^TNX", "DGS30": "^TYX"}


def yahoo_faiz(sid, ad):
    rows = yahoo(YAHOO_FAIZ[sid])
    v = [r[4] / 10 if r[4] > 20 else r[4] for r in rows]
    last = v[-1]
    bp = lambda n: round((last - v[-1 - n]) * 100, 1) if len(v) > n else None
    return {"id": sid, "ad": ad, "deger": round(last, 3), "tarih": rows[-1][0], "d1": bp(1), "h1": bp(5), "a1": bp(21),
            "seri": [[r[0], round(x, 3)] for r, x in zip(rows[-90:], v[-90:])]}


def clv_flow(h, l, c, v):
    if h is None or l is None or h == l or c is None:
        return 0.0
    return ((c - l) - (h - c)) / (h - l) * v * c / 1e6


def pay_sayisi(t):
    """İsteğe bağlı: yfinance yüklüyse ETF pay sayısını dener. Yoksa None."""
    try:
        import yfinance as yf
        return yf.Ticker(t).get_info().get("sharesOutstanding")
    except Exception:
        return None


# ---------------------------------------------------------------- gerçek veri
def gercek():
    bugun = dt.date.today()
    sonuc = {"guncellendi": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "demo": False,
             "piyasa": {}, "fred": {}, "akis": {}, "hatalar": HATALAR}
    for grup, liste in PIYASA.items():
        sonuc["piyasa"][grup] = []
        for t, ad in liste:
            try:
                rows = yahoo(t)
                c = [r[4] for r in rows]
                sonuc["piyasa"][grup].append({
                    "t": t, "ad": ad, "fiyat": round(c[-1], 4), "tarih": rows[-1][0],
                    "d1": pct(c[-1], c[-2]) if len(c) > 1 else None,
                    "h1": pct(c[-1], c[-6]) if len(c) > 5 else None,
                    "a1": pct(c[-1], c[-22]) if len(c) > 21 else None,
                    "seri": [[r[0], round(r[4], 4)] for r in rows[-90:]]})
            except Exception as e:
                HATALAR.append(f"{ad}: {e}")
                log(f"HATA {t}: {e}")
                sonuc["piyasa"][grup].append({"t": t, "ad": ad, "fiyat": None})
            time.sleep(0.25)
    fstart = (bugun - dt.timedelta(days=200)).isoformat()
    # FRED erişimi: önce tek seriyle dene; olmazsa hepsini hızlıca atla
    fred_ok = True
    try:
        fred_item("DGS10", "test", fstart)
    except Exception as e:
        fred_ok = False
        HATALAR.append("FRED'e bağlanılamadı (enflasyon beklentisi, reel faiz, kredi spread'leri). Faizler Yahoo'dan alındı.")
        log(f"FRED erişilemedi, atlanıyor: {e}")
    for grup, liste in FRED.items():
        sonuc["fred"][grup] = []
        for sid, ad in liste:
            if grup == "Tahvil faizleri" and sid in YAHOO_FAIZ:
                try:
                    sonuc["fred"][grup].append(yahoo_faiz(sid, ad))
                    continue
                except Exception as e:
                    log(f"Yahoo faiz {sid}: {e}")
            if not fred_ok:
                sonuc["fred"][grup].append({"id": sid, "ad": ad, "deger": None})
                continue
            try:
                sonuc["fred"][grup].append(fred_item(sid, ad, fstart))
            except Exception as e:
                HATALAR.append(f"{ad}: {e}")
                log(f"HATA {sid}: {e}")
                sonuc["fred"][grup].append({"id": sid, "ad": ad, "deger": None})
    try:
        with open(SHARES_FILE, "r", encoding="utf-8") as f:
            pay = json.load(f)
    except Exception:
        pay = {}
    for t, ad in SEKTOR + TEMA:
        try:
            rows = yahoo(t)
        except Exception as e:
            HATALAR.append(f"{t}: {e}")
            log(f"HATA {t}: {e}")
            continue
        adet = pay_sayisi(t)
        if adet:
            pay.setdefault(t, {})[rows[-1][0]] = adet
        tp = pay.get(t, {})
        rows = rows[-(GUN_SAYISI + 1):]
        satirlar = []
        for i in range(1, len(rows)):
            g, o, h, l, c, v = rows[i]
            g0 = rows[i - 1][0]
            if g in tp and g0 in tp:
                akis, y = (tp[g] - tp[g0]) * c / 1e6, "pay"
            else:
                akis, y = clv_flow(h, l, c, v), "tahmini"
            satirlar.append({"g": g, "a": round(akis, 1), "y": y, "p": pct(c, rows[i - 1][4])})
        sonuc["akis"][t] = {"ad": ad, "tema": (t, ad) in TEMA, "satirlar": satirlar}
        time.sleep(0.25)
    try:
        with open(SHARES_FILE, "w", encoding="utf-8") as f:
            json.dump(pay, f, ensure_ascii=False)
    except Exception as e:
        log(f"pay_gecmisi yazılamadı: {e}")
    # ---- Olasılıklar sayfası: 20 yıllık haftalık geçmiş + haberler
    try:
        log("Olasılıklar: 20 yıllık haftalık veri işleniyor...")
        sonuc["olasilik"] = olasilik.olasilik_gercek(yahoo, log, HATALAR)
    except Exception as e:
        HATALAR.append(f"Olasılıklar hesaplanamadı: {e}")
        log("Olasılık HATA:\n" + traceback.format_exc())
    sonuc["haberler"] = olasilik.haber_dosyasi() + olasilik.rss_haberleri(http_get, log, HATALAR)
    return sonuc


# ---------------------------------------------------------------- demo veri
def demo():
    random.seed(7)
    gunler, g = [], dt.date.today()
    while len(gunler) < 95:
        if g.weekday() < 5:
            gunler.append(g)
        g -= dt.timedelta(days=1)
    gunler.reverse()
    sonuc = {"guncellendi": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "demo": True,
             "piyasa": {}, "fred": {}, "akis": {}, "hatalar": []}
    for grup, liste in PIYASA.items():
        sonuc["piyasa"][grup] = []
        for t, ad in liste:
            x, s = 100.0, []
            for gg in gunler:
                x *= 1 + random.gauss(0, 0.012)
                s.append([gg.isoformat(), round(x, 2)])
            c = [v for _, v in s]
            sonuc["piyasa"][grup].append({"t": t, "ad": ad, "fiyat": c[-1], "tarih": s[-1][0], "d1": pct(c[-1], c[-2]),
                                          "h1": pct(c[-1], c[-6]), "a1": pct(c[-1], c[-22]), "seri": s[-90:]})
    for grup, liste in FRED.items():
        sonuc["fred"][grup] = []
        for sid, ad in liste:
            x, s = 4.0, []
            for gg in gunler:
                x += random.gauss(0, 0.02)
                s.append([gg.isoformat(), round(x, 2)])
            v = [b for _, b in s]
            sonuc["fred"][grup].append({"id": sid, "ad": ad, "deger": v[-1], "tarih": s[-1][0],
                                        "d1": round((v[-1] - v[-2]) * 100, 1), "h1": round((v[-1] - v[-6]) * 100, 1),
                                        "a1": round((v[-1] - v[-22]) * 100, 1), "seri": s[-90:]})
    for t, ad in SEKTOR + TEMA:
        e = random.uniform(-80, 80)
        sonuc["akis"][t] = {"ad": ad, "tema": (t, ad) in TEMA, "satirlar": [
            {"g": gg.isoformat(), "a": round(random.gauss(e, 250), 1), "y": "tahmini", "p": round(random.gauss(0, 1.1), 2)}
            for gg in gunler[-GUN_SAYISI:]]}
    sonuc["olasilik"] = olasilik.olasilik_demo()
    sonuc["haberler"] = olasilik.haber_dosyasi() + olasilik.haber_demo()
    return sonuc


if __name__ == "__main__":
    try:
        log("Güncelleme başladı")
        veri = demo() if "--demo" in sys.argv else gercek()
        dolu = sum(1 for g in veri["piyasa"].values() for r in g if r.get("fiyat") is not None)
        if not veri["demo"] and dolu == 0:
            log("HİÇ fiyat alınamadı. İnternet bağlantısını / güvenlik duvarını kontrol et. veri.js değiştirilmedi.")
            sys.exit(2)
        with open(OUT_JS, "w", encoding="utf-8") as f:
            f.write("window.PANEL_VERI = ")
            json.dump(veri, f, ensure_ascii=False)
            f.write(";\n")
        log(f"Tamam: {dolu} fiyat, {len(HATALAR)} hata. Dosya: {OUT_JS}")
    except SystemExit:
        raise
    except Exception:
        log("BEKLENMEYEN HATA:\n" + traceback.format_exc())
        sys.exit(1)
