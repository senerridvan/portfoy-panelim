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
ANA_AKIS = [("VOO", "S&P 500 (VOO)"), ("QQQ", "Nasdaq 100 (QQQ)"), ("GLD", "Altın (GLD)"),
            ("SLV", "Gümüş (SLV)"), ("IBIT", "Bitcoin (IBIT)"), ("TLT", "Uzun vadeli tahvil (TLT)")]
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
                time.sleep((8 if e.code == 429 else 2) + i * 5)
                continue
            break
        except Exception as e:
            last = str(e)
            time.sleep(1 + i)
    try:
        return curl_get(url, timeout=timeout, headers=headers or UA)
    except Exception as e:
        last = f"{last} | curl: {e}"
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


# ---------------------------------------------------------------- ayarlar
AYAR_DOSYA = os.path.join(BASE, "ayarlar.json")
AYAR_VARSAYILAN = {
    "_aciklama": "FRED bilgisayarından açılmazsa: 1) fred_api_anahtari: fredaccount.stlouisfed.org adresinden ücretsiz alınan anahtar. 2) github_veri_adresi: GitHub'daki panelin veri.js adresi, ör. https://KULLANICI.github.io/portfoy-panelim/veri.js (FRED verisi oradan alınır).",
    "fred_api_anahtari": "",
    "github_veri_adresi": ""
}


def ayarlar():
    try:
        with open(AYAR_DOSYA, "r", encoding="utf-8") as f:
            a = json.load(f)
        return {**AYAR_VARSAYILAN, **a}
    except FileNotFoundError:
        try:
            with open(AYAR_DOSYA, "w", encoding="utf-8") as f:
                json.dump(AYAR_VARSAYILAN, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    except Exception as e:
        log(f"ayarlar.json okunamadı: {e}")
    return dict(AYAR_VARSAYILAN)


AYAR = ayarlar()
# GitHub Actions: anahtar depo sırrı (FRED_API_KEY) olarak verilirse onu kullan
if os.environ.get("FRED_API_KEY") and not AYAR.get("fred_api_anahtari"):
    AYAR["fred_api_anahtari"] = os.environ["FRED_API_KEY"].strip()
FRED_YOL = None  # hangi yöntem çalıştı: "urllib" | "curl" | "api"


def curl_get(url, timeout=25, headers=None, ikili=False):
    """Windows'un kendi curl.exe'si: Python'un SSL/ağ sorunlarında (sertifika zinciri, DPI) çoğu zaman çalışır."""
    import subprocess, shutil
    exe = shutil.which("curl.exe") or shutil.which("curl")
    if not exe:
        raise RuntimeError("curl yok")
    kom = [exe, "-sS", "-L", "--compressed", "--max-time", str(timeout), "-A", (headers or UA).get("User-Agent", UA["User-Agent"])]
    for k, v in (headers or {}).items():
        if k.lower() != "user-agent":
            kom += ["-H", f"{k}: {v}"]
    r = subprocess.run(kom + [url], capture_output=True, timeout=timeout + 5)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(f"curl hata {r.returncode}: {r.stderr.decode('utf-8', 'ignore')[:160]}")
    return r.stdout if ikili else r.stdout.decode("utf-8", "ignore")


def fred_csv(sid, start):
    """FRED serisini sırayla farklı yollarla dener; çalışan yolu hatırlar."""
    global FRED_YOL
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}"
    yollar = []
    if FRED_YOL in (None, "urllib"):
        yollar.append(("urllib", lambda: http_get(url, tries=1, timeout=12, headers={
            **UA, "Accept": "text/csv,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9",
            "Referer": f"https://fred.stlouisfed.org/series/{sid}"})))
    if FRED_YOL in (None, "curl"):
        yollar.append(("curl", lambda: curl_get(url)))
    if AYAR.get("fred_api_anahtari") and FRED_YOL in (None, "api"):
        def api():
            j = json.loads(http_get(
                f"https://api.stlouisfed.org/fred/series/observations?series_id={sid}&observation_start={start}"
                f"&api_key={AYAR['fred_api_anahtari']}&file_type=json", tries=1, timeout=15))
            return "DATE,V\n" + "\n".join(f"{o['date']},{o['value']}" for o in j["observations"])
        yollar.append(("api", api))
    son_hata = None
    for ad, f in yollar:
        try:
            txt = f()
            if "," not in txt[:200]:
                raise RuntimeError("beklenmeyen cevap")
            FRED_YOL = ad
            return txt
        except Exception as e:
            son_hata = f"{ad}: {e}"
    raise RuntimeError(son_hata or "FRED yolu yok")


def github_fred():
    """GitHub'daki panelin veri.js dosyasından FRED bölümünü alır."""
    adres = (AYAR.get("github_veri_adresi") or "").strip()
    if not adres:
        return None
    txt = http_get(adres + ("&" if "?" in adres else "?") + f"t={int(time.time())}", tries=2, timeout=20)
    j = json.loads(txt[txt.index("{"):txt.rstrip().rstrip(";").rindex("}") + 1])
    return j.get("fred"), j.get("guncellendi")


# ---------------------------------------------------------------- FRED
def fred_item(sid, name, start):
    txt = fred_csv(sid, start)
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


# ---------------------------------------------------------------- GERÇEK AKIŞ: State Street (SPDR) pay sayısı geçmişi
SSGA = {"XLK", "XLI", "XLB", "XLV", "XLF", "XLE", "XLRE", "XLU", "XLY", "XLP", "XLC"}
HAM = os.path.join(BASE, "ham")


def xlsx_satirlar(veri):
    """Ek paket olmadan .xlsx okur (zip + xml). Her satırı hücre listesi olarak döndürür."""
    import zipfile, xml.etree.ElementTree as ET
    z = zipfile.ZipFile(io.BytesIO(veri))
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    ortak = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            ortak.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
    sayfa = sorted(n for n in z.namelist() if n.startswith("xl/worksheets/sheet"))[0]
    out = []
    for row in ET.fromstring(z.read(sayfa)).iter("{%s}row" % ns["m"]):
        hucre = {}
        for c in row.findall("m:c", ns):
            ref = c.get("r", "")
            col = 0
            for ch in ref:
                if ch.isalpha():
                    col = col * 26 + (ord(ch.upper()) - 64)
            v = c.find("m:v", ns)
            isv = c.find("m:is", ns)
            if c.get("t") == "s" and v is not None:
                val = ortak[int(v.text)]
            elif c.get("t") == "inlineStr" and isv is not None:
                val = "".join(t.text or "" for t in isv.iter("{%s}t" % ns["m"]))
            else:
                val = v.text if v is not None else None
            hucre[col - 1] = val
        if hucre:
            out.append([hucre.get(i) for i in range(max(hucre) + 1)])
    return out


def tarih_coz(x):
    if x is None:
        return None
    x = str(x).strip()
    for f in ("%d-%b-%Y", "%m/%d/%Y", "%Y-%m-%d", "%d/%m/%Y", "%b %d %Y", "%d %b %Y"):
        try:
            return dt.datetime.strptime(x, f).date().isoformat()
        except ValueError:
            pass
    try:  # Excel seri tarih
        n = float(x)
        if 20000 < n < 80000:
            return (dt.date(1899, 12, 30) + dt.timedelta(days=int(n))).isoformat()
    except ValueError:
        pass
    return None


def sayi_coz(x):
    if x is None:
        return None
    try:
        return float(str(x).replace(",", "").replace("$", "").strip())
    except ValueError:
        return None


def ssga_pay_gecmisi(t):
    """State Street NAV geçmişi dosyasından {tarih: pay sayısı}."""
    url = f"https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-{t.lower()}.xlsx"
    bas_ = {**UA, "Accept": "*/*", "Referer": "https://www.ssga.com/"}
    veri, son_hata = None, None
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers=bas_)
            with urllib.request.urlopen(req, timeout=40) as r:
                veri = r.read()
            break
        except Exception as e:
            son_hata = e
            time.sleep(2 + i * 3)
    if veri is None or veri[:2] != b"PK":
        try:
            veri = curl_get(url, timeout=40, headers=bas_, ikili=True)
        except Exception as e:
            raise RuntimeError(f"indirilemedi ({son_hata}; curl: {e})")
    if veri[:2] != b"PK":
        raise RuntimeError("gelen dosya xlsx değil (site engelledi olabilir)")
    try:
        os.makedirs(HAM, exist_ok=True)
        with open(os.path.join(HAM, f"navhist-{t.lower()}.xlsx"), "wb") as f:
            f.write(veri)
    except Exception:
        pass
    satirlar = xlsx_satirlar(veri)
    bas = None
    for i, row in enumerate(satirlar):
        metin = [str(c or "").strip().lower() for c in row]
        if any("shares outstanding" in m for m in metin) and any(m == "date" or m.startswith("date") for m in metin):
            bas = (i, next(j for j, m in enumerate(metin) if m == "date" or m.startswith("date")),
                   next(j for j, m in enumerate(metin) if "shares outstanding" in m))
            break
    if not bas:
        raise RuntimeError("NAV geçmişinde 'Date' / 'Shares Outstanding' başlığı bulunamadı")
    i0, jd, js = bas
    out = {}
    for row in satirlar[i0 + 1:]:
        d = tarih_coz(row[jd] if jd < len(row) else None)
        n = sayi_coz(row[js] if js < len(row) else None)
        if d and n:
            out[d] = n
    if len(out) < 10:
        raise RuntimeError(f"NAV geçmişinde yeterli satır yok ({len(out)})")
    return out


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
        log(f"FRED bağlantısı: {FRED_YOL}")
    except Exception as e:
        fred_ok = False
        log(f"FRED doğrudan erişilemedi ({e}); GitHub yedeği deneniyor")
        try:
            g = github_fred()
        except Exception as ge:
            g = None
            log(f"GitHub yedeği alınamadı: {ge}")
        if g and g[0]:
            sonuc["fred"] = g[0]
            sonuc["fred_kaynak"] = f"GitHub kopyası ({g[1]})"
            log(f"FRED verisi GitHub'dan alındı ({g[1]})")
            # tahvil faizlerini yine taze Yahoo'dan yaz
            for i, (sid, ad) in enumerate(FRED["Tahvil faizleri"]):
                try:
                    sonuc["fred"]["Tahvil faizleri"][i] = yahoo_faiz(sid, ad)
                except Exception:
                    pass
            fred_ok = None
        else:
            HATALAR.append("FRED'e bağlanılamadı (kredi spread'leri, reel faiz, enflasyon beklentisi). Çözüm: ayarlar.json "
                           "dosyasına GitHub'daki veri.js adresini veya ücretsiz FRED API anahtarını yaz (BENIOKU'ya bak). "
                           "Kredi kapısı şimdilik HYG/IEF ile yaklaşık hesaplanıyor.")
    for grup, liste in (FRED.items() if fred_ok is not None else []):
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
    for t, ad in SEKTOR + TEMA + ANA_AKIS:
        try:
            rows = yahoo(t)
        except Exception as e:
            log(f"Yahoo {t} ilk deneme: {e} — 10 sn sonra tekrar")
            time.sleep(10)
            try:
                rows = yahoo(t)
            except Exception as e2:
                HATALAR.append(f"{t}: fiyat alınamadı ({e2})")
                log(f"HATA {t}: {e2}")
                continue
        kaynak = "tahmini"
        if t in SSGA:
            try:
                g = ssga_pay_gecmisi(t)
                sinir = (bugun - dt.timedelta(days=150)).isoformat()
                # Sadece State Street'in kendi kaydı: eski (ör. Yahoo) değerlerle karıştırma
                pay[t] = {d: n for d, n in g.items() if d >= sinir}
                kaynak = "State Street"
            except Exception as e:
                log(f"SSGA {t}: {e}")
                HATALAR.append(f"{t}: State Street pay verisi alınamadı, akış tahmini")
        else:
            adet = pay_sayisi(t)
            if adet:
                onceki = pay.get(t, {})
                son = onceki[max(onceki)] if onceki else None
                # Yahoo bazen haftalarca eski rakam verip bir anda sıçrar: %8'den büyük günlük değişimi alma
                if son and abs(adet / son - 1) < 0.08:
                    pay.setdefault(t, {})[rows[-1][0]] = adet
                    kaynak = "Yahoo"
                elif not son or abs(adet / son - 1) >= 0.08:
                    # ilk kayıt ya da şüpheli sıçrama: bugünü yeni başlangıç say, akış hesabına katma
                    pay[t] = {rows[-1][0]: adet}
        tp = pay.get(t, {})
        rows = rows[-(GUN_SAYISI + 1):]
        satirlar = []
        for i in range(1, len(rows)):
            g, o, h, l, c, v = rows[i]
            g0 = rows[i - 1][0]
            if g in tp and g0 in tp:
                akis, y = (tp[g] - tp[g0]) * c / 1e6, "pay"
            elif t in SSGA and kaynak != "tahmini":
                akis, y = 0.0, "bekliyor"  # fon bu günün pay sayısını henüz yayınlamadı
            else:
                akis, y = clv_flow(h, l, c, v), "tahmini"
            satirlar.append({"g": g, "a": round(akis, 1), "y": y, "p": pct(c, rows[i - 1][4])})
        gercek = sum(1 for r in satirlar[-20:] if r["y"] == "pay")
        sonuc["akis"][t] = {"ad": ad, "tema": (t, ad) in TEMA, "ana": (t, ad) in ANA_AKIS, "satirlar": satirlar,
                            "kaynak": kaynak if gercek >= 15 else "tahmini", "gercek_gun": gercek}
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
    sonuc["haberler"] = (olasilik.haber_dosyasi() + olasilik.rss_haberleri(http_get, log, HATALAR)
                         + olasilik.hisse_haberleri(http_get, log, HATALAR))
    # ---- Yorumcu seviye tablosu (seviyeler.json)
    try:
        import kanal
        log("Seviye tablosu kontrol ediliyor...")
        sonuc["kanal"] = kanal.calistir(yahoo, log, HATALAR)
    except Exception as e:
        HATALAR.append(f"Seviye tablosu yapılamadı: {e}")
    # ---- BIST 100 bilanço taraması (bilançolar 5 gün önbellekte; ilk çalıştırma 3-5 dk sürebilir)
    if "--bistsiz" not in sys.argv:
        try:
            import bist
            log("BIST 100: bilançolar ve fiyatlar işleniyor...")
            sonuc["bist"] = bist.calistir(yahoo, log, HATALAR)
        except Exception as e:
            HATALAR.append(f"BIST taraması yapılamadı: {e}")
            log("BIST HATA:\n" + traceback.format_exc())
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
    for t, ad in SEKTOR + TEMA + ANA_AKIS:
        e = random.uniform(-80, 80)
        sonuc["akis"][t] = {"ad": ad, "tema": (t, ad) in TEMA, "ana": (t, ad) in ANA_AKIS, "satirlar": [
            {"g": gg.isoformat(), "a": round(random.gauss(e, 250), 1), "y": "tahmini", "p": round(random.gauss(0, 1.1), 2)}
            for gg in gunler[-GUN_SAYISI:]]}
    sonuc["olasilik"] = olasilik.olasilik_demo()
    sonuc["haberler"] = olasilik.haber_dosyasi() + olasilik.haber_demo()
    import bist, kanal
    sonuc["bist"] = bist.demo()
    sonuc["kanal"] = kanal.demo()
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
        if not veri["demo"]:  # Portföyüm sekmesi: geçmiş fiyatlar ve ekonomik takvim
            for ad, is_ in (("Takvim", lambda: __import__("takvim").calistir(AYAR.get("fred_api_anahtari"), log)),
                            ("Geçmiş fiyatlar", lambda: __import__("fiyatlar").gecmis()),
                            ("Son fiyatlar", lambda: __import__("fiyatlar").fiyatlar())):
                try:
                    log(ad + " hazırlanıyor...")
                    is_()
                except Exception as e:
                    log(f"{ad} yapılamadı: {type(e).__name__}")
        log(f"Tamam: {dolu} fiyat, {len(HATALAR)} hata. Dosya: {OUT_JS}")
    except SystemExit:
        raise
    except Exception:
        log("BEKLENMEYEN HATA:\n" + traceback.format_exc())
        sys.exit(1)
