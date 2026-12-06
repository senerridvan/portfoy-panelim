# -*- coding: utf-8 -*-
"""
Portföy Panelim - Olasılıklar sayfasının veri motoru
----------------------------------------------------
Ek paket gerektirmez. veri_guncelle.py tarafından çağrılır.

Ne yapar?
 1) Son ~20 yılın HAFTALIK kapanışlarını çeker (Yahoo).
 2) Her varlık için bugünkü koşulları belirler (dolar yönü, 10 yıllık faiz yönü,
    VIX seviyesi, kredi koşulları, varlığın kendi trendi).
 3) Geçmişte AYNI koşulların oluştuğu haftaları bulur ve sonraki 4 ve 13 haftada
    ne olduğunu sayar  ->  "geçmişte bu koşullarda %X yükseldi".
 4) Bilinen piyasa ilişkilerinin (DXY-altın, faiz-Nasdaq ...) geçmişte ve son
    1 yılda gerçekten ne kadar geçerli olduğunu korelasyonla ölçer.
 5) Haber başlıklarını (RSS) ve haberler.txt dosyasına yapıştırılan haberleri toplar.
"""
import json, os, re, time, html, datetime as dt
import xml.etree.ElementTree as ET

BASE = os.path.dirname(os.path.abspath(__file__))
HABER_DOSYA = os.path.join(BASE, "haberler.txt")

# varlık anahtarı, Yahoo kodu, görünen ad
VARLIK = [
    ("voo", "^GSPC", "VOO (S&P 500)"),
    ("qqq", "QQQ", "QQQ (Nasdaq 100)"),
    ("smh", "SMH", "Yarı iletken (SMH)"),
    ("altin", "GC=F", "Ons altın"),
    ("gumus", "SI=F", "Ons gümüş"),
    ("btc", "BTC-USD", "Bitcoin"),
    ("tlt", "TLT", "Uzun vadeli ABD tahvili (TLT)"),
]
SURUCU = {"dxy": "DX-Y.NYB", "y10": "^TNX", "vix": "^VIX", "hyg": "HYG", "ief": "IEF", "petrol": "CL=F"}

# Her varlığı en çok etkileyen koşullar (önem sırasıyla). Örnek az kalırsa sondan düşürülür.
VARLIK_KOSUL = {
    "voo": ["kredi", "trend", "vix"],
    "qqq": ["y10", "trend", "vix"],
    "smh": ["y10", "trend", "kredi"],
    "altin": ["dxy", "y10", "trend"],
    "gumus": ["dxy", "y10", "trend"],
    "btc": ["dxy", "trend", "vix"],
    "tlt": ["y10", "trend"],
}
KOSUL_AD = {"dxy": "Dolar endeksi (4 hafta)", "y10": "10 yıllık faiz (4 hafta)", "vix": "VIX seviyesi",
            "kredi": "Kredi koşulları (HYG/IEF, 4 hafta)", "trend": "Kendi trendi (40 haftalık ortalama)"}

# İlişki kartları: (sürücü, hedef, başlık, açıklama, beklenen yön)
ILISKI = [
    ("dxy", "altin", "Dolar (DXY) ↑ → Altın ↓",
     "Altın dolarla fiyatlanır. Dolar güçlenince başka para birimiyle alan için altın pahalılaşır, talep düşer.", -1),
    ("y10", "altin", "10 yıllık faiz ↑ → Altın ↓",
     "Altın faiz getirmez. Tahvil 5% getiri verirken altın tutmanın fırsat maliyeti artar.", -1),
    ("dxy", "gumus", "Dolar (DXY) ↑ → Gümüş ↓",
     "Gümüş de dolarla fiyatlanır; ayrıca sanayi metali olduğu için büyüme beklentisine de duyarlıdır.", -1),
    ("altin", "gumus", "Altın ↑ → Gümüş daha sert ↑ (ve tersi)",
     "Gümüş altını takip eder ama daha oynaktır; düşüşlerde de daha çok düşer.", 1),
    ("y10", "qqq", "10 yıllık faiz ↑ → Nasdaq ↓",
     "Teknoloji şirketlerinin değeri uzak gelecekteki kârlara dayanır; yüksek faiz bu kârların bugünkü değerini düşürür.", -1),
    ("y10", "smh", "10 yıllık faiz ↑ → Yarı iletkenler ↓",
     "Çip hisseleri hem faize hem de yapay zekâ harcamalarının finansman maliyetine duyarlıdır.", -1),
    ("vix", "voo", "VIX (korku endeksi) ↑ → S&P 500 ↓",
     "VIX, yatırımcılar düşüşe karşı sigorta (opsiyon) aldıkça yükselir.", -1),
    ("kredi", "voo", "Kredi koşulları bozulursa → Hisseler ↓",
     "Şirket tahvili primleri açılınca borçlanma pahalılaşır; bu çoğu zaman hisse düşüşlerinden önce gelir.", 1),
    ("qqq", "btc", "Nasdaq ↑ → Bitcoin ↑",
     "Son yıllarda Bitcoin riskli teknoloji varlıkları gibi hareket ediyor.", 1),
    ("dxy", "btc", "Dolar (DXY) ↑ → Bitcoin ↓",
     "Güçlü dolar küresel likiditeyi daraltır; riskli varlıklar bundan etkilenir.", -1),
    ("petrol", "y10", "Petrol ↑ → 10 yıllık faiz ↑",
     "Petrol enflasyon beklentisini yükseltir; tahvil faizleri buna tepki verir.", 1),
    ("y10", "tlt", "10 yıllık faiz ↑ → TLT ↓",
     "Tahvil fiyatı ile faizi ters yönde hareket eder.", -1),
]
ISIM = {"dxy": "DXY", "y10": "10 yıllık faiz", "vix": "VIX", "kredi": "Kredi (HYG/IEF)", "petrol": "Petrol",
        "voo": "S&P 500", "qqq": "Nasdaq 100", "smh": "SMH", "altin": "Altın", "gumus": "Gümüş", "btc": "Bitcoin",
        "tlt": "TLT"}

RSS = [
    ("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html"),
    ("CNBC Piyasalar", "https://www.cnbc.com/id/15839069/device/rss/rss.html"),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
    ("Bloomberg HT", "https://www.bloomberght.com/rss"),
    ("AA Ekonomi", "https://www.aa.com.tr/tr/rss/default?cat=ekonomi"),
]
MIN_ORNEK = 30


# ---------------------------------------------------------------- yardımcılar
def hafta_anahtari(iso):
    y, w, _ = dt.date.fromisoformat(iso).isocalendar()
    return f"{y}-{w:02d}"


def haftalik_seri(yahoo_fn, t):
    rows = yahoo_fn(t, rng="20y", interval="1wk")
    s = {}
    for r in rows:
        c = r[4]
        if c is None:
            continue
        if t == "^TNX" and c > 20:
            c = c / 10
        s[hafta_anahtari(r[0])] = c
    return s


def korelasyon(a, b):
    n = len(a)
    if n < 10:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va == 0 or vb == 0:
        return None
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** 0.5, 2)


def medyan(v):
    v = sorted(v)
    n = len(v)
    if not n:
        return None
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


# ---------------------------------------------------------------- ana hesap
def hesapla(seriler):
    """seriler: {anahtar: {hafta: kapanış}} -> panel için sonuç sözlüğü"""
    haftalar = sorted(set().union(*[set(s) for s in seriler.values()]))
    if len(haftalar) < 120:
        raise RuntimeError("Yeterli haftalık veri yok")
    # 'kredi' sentetik serisi: HYG/IEF oranı (yükselirse kredi koşulları iyileşiyor)
    if "hyg" in seriler and "ief" in seriler:
        seriler["kredi"] = {w: seriler["hyg"][w] / seriler["ief"][w]
                            for w in haftalar if w in seriler["hyg"] and w in seriler["ief"] and seriler["ief"][w]}
    S = seriler
    N = len(haftalar)

    def deger(k, i):
        return S.get(k, {}).get(haftalar[i]) if 0 <= i < N else None

    def degisim4(k, i):
        a, b = deger(k, i), deger(k, i - 4)
        if a is None or b is None:
            return None
        return (a - b) if k == "y10" else (a / b - 1) * 100

    def sma40(k, i):
        v = [deger(k, j) for j in range(i - 39, i + 1)]
        if any(x is None for x in v):
            return None
        return sum(v) / 40

    def durum(kosul, varlik, i):
        if kosul == "trend":
            c, m = deger(varlik, i), sma40(varlik, i)
            if c is None or m is None:
                return None
            return "yukari" if c > m else "asagi"
        if kosul == "vix":
            v = deger("vix", i)
            if v is None:
                return None
            return "sakin" if v < 16 else ("normal" if v <= 25 else "korku")
        d = degisim4(kosul, i)
        if d is None:
            return None
        return "yukari" if d > 0 else "asagi"

    def ileri(k, i, h):
        a, b = deger(k, i), deger(k, i + h)
        if a is None or b is None or a == 0:
            return None
        return (b / a - 1) * 100

    ETIKET = {
        ("dxy", "yukari"): "Dolar güçleniyor", ("dxy", "asagi"): "Dolar zayıflıyor",
        ("y10", "yukari"): "Faiz yükseliyor", ("y10", "asagi"): "Faiz düşüyor",
        ("kredi", "yukari"): "İyileşiyor (spread daralıyor)", ("kredi", "asagi"): "Bozuluyor (spread açılıyor)",
        ("trend", "yukari"): "Ortalamanın üstünde", ("trend", "asagi"): "Ortalamanın altında",
        ("vix", "sakin"): "Sakin (<16)", ("vix", "normal"): "Normal (16-25)", ("vix", "korku"): "Korku (>25)",
    }

    son = N - 1
    varliklar = []
    for anahtar, t, ad in VARLIK:
        if anahtar not in S or len(S[anahtar]) < 120:
            varliklar.append({"k": anahtar, "t": t, "ad": ad, "hata": "Yeterli geçmiş veri yok"})
            continue
        kos = VARLIK_KOSUL[anahtar]
        simdi = {k: durum(k, anahtar, son) for k in kos}
        # son hafta eksikse (ör. tatil) bir önceki haftaya bak
        if any(v is None for v in simdi.values()):
            simdi = {k: durum(k, anahtar, son - 1) for k in kos}
        kullanilan = [k for k in kos if simdi[k] is not None]
        dusen = []

        def eslesen(kl):
            r4, r13 = [], []
            yillar = []
            for i in range(40, N - 13):
                if any(durum(k, anahtar, i) != simdi[k] for k in kl):
                    continue
                a, b = ileri(anahtar, i, 4), ileri(anahtar, i, 13)
                if a is None or b is None:
                    continue
                r4.append(a)
                r13.append(b)
                yillar.append(haftalar[i][:4])
            return r4, r13, yillar

        r4, r13, yillar = eslesen(kullanilan)
        while len(r13) < MIN_ORNEK and len(kullanilan) > 1:
            dusen.append(kullanilan.pop())
            r4, r13, yillar = eslesen(kullanilan)
        # koşulsuz temel oran
        b13 = [x for x in (ileri(anahtar, i, 13) for i in range(40, N - 13)) if x is not None]
        n = len(r13)
        oran = lambda v, f: round(sum(1 for x in v if f(x)) / len(v) * 100) if v else None
        ozet_yillar = sorted(set(yillar))
        varliklar.append({
            "k": anahtar, "t": t, "ad": ad,
            "fiyat": deger(anahtar, son),
            "kosullar": [{"k": k, "ad": KOSUL_AD[k], "durum": ETIKET.get((k, simdi[k]), "—"),
                          "kullanildi": k in kullanilan} for k in kos],
            "n": n,
            "bagimsiz": max(1, n // 13),
            "p4": oran(r4, lambda x: x > 0),
            "p13": oran(r13, lambda x: x > 0),
            "med4": round(medyan(r4), 1) if r4 else None,
            "med13": round(medyan(r13), 1) if r13 else None,
            "risk13": oran(r13, lambda x: x < -10),
            "firsat13": oran(r13, lambda x: x > 10),
            "taban13": oran(b13, lambda x: x > 0),
            "taban_med13": round(medyan(b13), 1) if b13 else None,
            "donem": f"{haftalar[40][:4]}–{haftalar[-1][:4]}",
            "yillar": ozet_yillar[-12:],
            "dusen": [KOSUL_AD[k] for k in dusen],
        })

    # ---------- ilişkiler
    def haftalik_deg(k, i):
        a, b = deger(k, i), deger(k, i - 1)
        if a is None or b is None or b == 0:
            return None
        return (a - b) if k == "y10" else (a / b - 1) * 100

    iliskiler = []
    for sur, hed, baslik, aciklama, yon in ILISKI:
        if sur not in S or hed not in S:
            continue
        cift = [(haftalik_deg(sur, i), haftalik_deg(hed, i)) for i in range(1, N)]
        cift = [(x, y) for x, y in cift if x is not None and y is not None]
        tum = korelasyon([x for x, _ in cift], [y for _, y in cift])
        son52 = korelasyon([x for x, _ in cift[-52:]], [y for _, y in cift[-52:]])
        d4 = degisim4(sur, son) if degisim4(sur, son) is not None else degisim4(sur, son - 1)
        etki = None
        if d4 is not None and son52 is not None and abs(son52) >= 0.1:
            etki = 1 if (d4 > 0) == (son52 > 0) else -1
        iliskiler.append({"surucu": sur, "hedef": hed, "baslik": baslik, "aciklama": aciklama, "beklenen": yon,
                          "kor_tum": tum, "kor_52": son52, "sur_ad": ISIM[sur], "hed_ad": ISIM[hed],
                          "sur_deg4": round(d4, 2) if d4 is not None else None,
                          "birim": "puan" if sur == "y10" else "%", "etki": etki})

    rejim = {}
    for k in ("dxy", "y10", "vix", "kredi", "petrol"):
        v = deger(k, son) if deger(k, son) is not None else deger(k, son - 1)
        d = degisim4(k, son) if degisim4(k, son) is not None else degisim4(k, son - 1)
        rejim[k] = {"ad": ISIM[k], "deger": round(v, 4) if v is not None else None,
                    "deg4": round(d, 2) if d is not None else None}
    return {"varliklar": varliklar, "iliskiler": iliskiler, "rejim": rejim,
            "son_hafta": haftalar[-1], "hafta_sayisi": N}


def olasilik_gercek(yahoo_fn, log, hatalar):
    seriler = {}
    for k, t, _ in VARLIK:
        try:
            seriler[k] = haftalik_seri(yahoo_fn, t)
        except Exception as e:
            log(f"Olasılık verisi {t}: {e}")
            hatalar.append(f"Olasılıklar: {t} geçmişi alınamadı")
        time.sleep(0.25)
    for k, t in SURUCU.items():
        try:
            seriler[k] = haftalik_seri(yahoo_fn, t)
        except Exception as e:
            log(f"Olasılık verisi {t}: {e}")
            hatalar.append(f"Olasılıklar: {t} geçmişi alınamadı")
        time.sleep(0.25)
    return hesapla(seriler)


# ---------------------------------------------------------------- haberler
def _temiz(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def haber_dosyasi():
    """haberler.txt: her haber boş bir satırla ya da --- ile ayrılır. İlk satır başlık sayılır."""
    if not os.path.exists(HABER_DOSYA):
        with open(HABER_DOSYA, "w", encoding="utf-8") as f:
            f.write("# Midas veya başka yerden okuduğun haberleri buraya yapıştır.\n"
                    "# Her haberin arasına --- yaz. # ile başlayan satırlar okunmaz.\n"
                    "# Panelde Olasılıklar sayfasındaki kutuya yapıştırmak da aynı işi görür.\n")
        return []
    try:
        mtime = dt.datetime.fromtimestamp(os.path.getmtime(HABER_DOSYA)).strftime("%Y-%m-%d %H:%M")
        with open(HABER_DOSYA, "r", encoding="utf-8") as f:
            metin = "\n".join(l for l in f.read().splitlines() if not l.lstrip().startswith("#"))
    except Exception:
        return []
    out = []
    for parca in re.split(r"\n\s*---+\s*\n", metin):
        parca = parca.strip()
        if len(parca) < 20:
            continue
        satirlar = parca.splitlines()
        out.append({"kaynak": "Senin notun (haberler.txt)", "baslik": satirlar[0][:160],
                    "metin": " ".join(satirlar[1:])[:3000], "tarih": mtime, "url": "", "agirlik": 1.0})
    return out


def rss_haberleri(http_get, log, hatalar):
    out, basarisiz = [], []
    sinir = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=72)
    for ad, url in RSS:
        try:
            xml = http_get(url, tries=1, timeout=8,
                           headers={"User-Agent": "Mozilla/5.0", "Accept": "application/rss+xml,application/xml,text/xml,*/*"})
            kok = ET.fromstring(xml.encode("utf-8") if isinstance(xml, str) else xml)
            say = 0
            for it in kok.iter("item"):
                baslik = _temiz(it.findtext("title"))
                if not baslik:
                    continue
                tarih = it.findtext("pubDate") or ""
                try:
                    from email.utils import parsedate_to_datetime
                    td = parsedate_to_datetime(tarih)
                    td_utc = td.astimezone(dt.timezone.utc).replace(tzinfo=None)
                    if td_utc < sinir:
                        continue
                    tarih = (td_utc + dt.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M")
                except Exception:
                    tarih = ""
                out.append({"kaynak": ad, "baslik": baslik[:200], "metin": _temiz(it.findtext("description"))[:500],
                            "tarih": tarih, "url": (it.findtext("link") or "").strip(), "agirlik": 0.5})
                say += 1
                if say >= 20:
                    break
        except Exception as e:
            basarisiz.append(ad)
            log(f"RSS {ad}: {e}")
    if basarisiz and len(basarisiz) == len(RSS):
        hatalar.append("Haber akışlarına (RSS) ulaşılamadı; Olasılıklar sayfasına haberi elle yapıştırabilirsin.")
    return out


# ---------------------------------------------------------------- demo
def olasilik_demo():
    import random, math
    random.seed(11)
    bas = dt.date.today() - dt.timedelta(weeks=1000)
    haftalar = [hafta_anahtari((bas + dt.timedelta(weeks=i)).isoformat()) for i in range(1000)]
    x = {"dxy": 95.0, "y10": 3.0, "vixs": 0.0, "hyg": 80.0, "ief": 100.0, "petrol": 70.0,
         "voo": 1500.0, "qqq": 50.0, "smh": 30.0, "altin": 900.0, "gumus": 15.0, "btc": 400.0, "tlt": 90.0}
    S = {k: {} for k in list(SURUCU) + [v[0] for v in VARLIK]}
    for w in haftalar:
        e_d, e_y, e_r = random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1)
        x["dxy"] *= 1 + 0.009 * e_d
        x["y10"] = max(0.5, x["y10"] + 0.09 * e_y)
        x["vixs"] = 0.85 * x["vixs"] - 0.6 * e_r + 0.3 * random.gauss(0, 1)
        x["hyg"] *= 1 + 0.008 * e_r + 0.0008
        x["ief"] *= 1 - 0.006 * e_y + 0.0003
        x["petrol"] *= 1 + 0.04 * random.gauss(0, 1) + 0.01 * e_y
        x["voo"] *= 1 + 0.0016 + 0.02 * e_r
        x["qqq"] *= 1 + 0.0022 + 0.024 * e_r - 0.008 * e_y
        x["smh"] *= 1 + 0.003 + 0.035 * e_r - 0.012 * e_y
        e_a = random.gauss(0, 1)
        x["altin"] *= 1 + 0.0015 + 0.018 * e_a - 0.009 * e_d - 0.006 * e_y
        x["gumus"] *= 1 + 0.001 + 0.03 * e_a - 0.012 * e_d - 0.008 * e_y
        x["btc"] *= 1 + 0.008 + 0.09 * random.gauss(0, 1) + 0.03 * e_r - 0.02 * e_d
        x["tlt"] *= 1 - 0.015 * e_y + 0.0002
        for k in S:
            if k == "vix":
                S[k][w] = max(10, 18 + 5 * x["vixs"])
            elif k in x:
                S[k][w] = x[k]
    sonuc = hesapla(S)
    sonuc["demo"] = True
    return sonuc


def haber_demo():
    simdi = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    return [
        {"kaynak": "Örnek", "baslik": "Tarım dışı istihdam beklentilerin altında kaldı, işsizlik oranı geriledi",
         "metin": "Zayıf veri sonrası iki yıllık tahvil faizi düştü, dolar endeksi geriledi.", "tarih": simdi, "url": "", "agirlik": 0.5},
        {"kaynak": "Örnek", "baslik": "OpenAI gelir hedeflerinin altında kaldı; çip hisseleri sert düştü",
         "metin": "", "tarih": simdi, "url": "", "agirlik": 0.5},
    ]
