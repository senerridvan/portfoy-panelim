# -*- coding: utf-8 -*-
"""
Portföy Panelim - BIST Bilanço sayfasının veri motoru (ek paket gerekmez)

Ne yapar?
 1) bist100.txt'deki her şirketin son 8 çeyrek mali tablosunu İş Yatırım'dan çeker.
 2) Çeyreklik net kârı hesaplar (tablolar yıl içi kümülatif gelir).
    -> "Kâr 3 çeyrektir büyüyor": son 4 çeyreğin her biri bir öncekinden yüksek ve son çeyrek pozitif.
 3) Borç: Net borç / özkaynak oranı (enflasyon muhasebesinden etkilenmemesi için oran kullanılır).
    -> "Borç azalıyor": son 3 bilançoda oran her seferinde düşmüş ya da şirket sürekli net nakitte.
 4) Fiyat (Yahoo, 1 yıl günlük) + değerleme: F/K (son 12 ay kârı), PD/DD.
 5) Destek seviyeleri: son 1 yılın dip noktaları (pivot dipleri) kümelenir; fiyatın altındaki en yakın 2 destek.
 6) İki kriteri de geçen, bilançosuna göre en ucuz ve desteğe yakın 10 hisse -> "alınabilir aday".
Bilançolar bilanco_onbellek.json'da 5 gün saklanır; her çalıştırmada 100 şirket baştan indirilmez.
"""
import json, os, re, time, datetime as dt, urllib.request, urllib.parse

BASE = os.path.dirname(os.path.abspath(__file__))
LISTE = os.path.join(BASE, "bist100.txt")
ONBELLEK = os.path.join(BASE, "bilanco_onbellek.json")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept": "application/json,text/plain,*/*", "Referer": "https://www.isyatirim.com.tr/"}
ONBELLEK_GUN = 5

VARSAYILAN_LISTE = """AEFES AGHOL AKBNK AKSA AKSEN ALARK ALTNY ANSGR ARCLK ASELS ASTOR BERA BIMAS BINHO BRSAN BRYAT BSOKE BTCIM
CANTE CCOLA CIMSA CLEBI CVKMD CWENE DOAS DOHOL DSTKF ECILC EFORC EGEEN EKGYO ENERY ENJSA ENKAI EREGL EUPWR FENER FROTO
GARAN GESAN GLRMK GOLTS GRSEL GRTHO GUBRF HALKB HEKTS ISCTR ISMEN KCAER KCHOL KLRHO KONTR KONYA KRDMD KTLEV LMKDC MAVI
MGROS MIATK MPARK OBAMS ODAS OTKAR OYAKC PASEU PETKM PGSUS REEDR RYGYO SAHOL SASA SELEC SISE SKBNK SMRTG SOKM TABGD
TAVHL TCELL THYAO TKFEN TMSN TOASO TRALT TRMET TSKB TTKOM TTRAK TUKAS TUPRS TURSG ULKER VAKBN VESBE VESTL YEOTK YKBNK ZOREN"""


def liste():
    if not os.path.exists(LISTE):
        with open(LISTE, "w", encoding="utf-8") as f:
            f.write("# BIST 100 şirket kodları. Endeks değişince bu listeyi güncelle (boşluk ya da satırla ayır).\n")
            f.write(VARSAYILAN_LISTE + "\n")
    with open(LISTE, encoding="utf-8") as f:
        metin = " ".join(l for l in f.read().splitlines() if not l.strip().startswith("#"))
    return sorted(set(k.strip().upper() for k in re.split(r"[\s,;]+", metin) if k.strip()))


YOL = {"ad": None}  # çalışan bağlantı yolu hatırlanır: urllib / curl


def _urllib(url, timeout):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def _curl(url, timeout):
    """Windows'un kendi curl.exe'si sistemin sertifika deposunu kullanır; Python'un SSL sorunlarında çoğu zaman çalışır."""
    import subprocess, shutil
    exe = shutil.which("curl.exe") or shutil.which("curl")
    if not exe:
        raise RuntimeError("curl yok")
    kom = [exe, "-sS", "-L", "--compressed", "--max-time", str(timeout), "-A", UA["User-Agent"],
           "-H", "Accept: " + UA["Accept"], "-H", "Referer: " + UA["Referer"], url]
    r = subprocess.run(kom, capture_output=True, timeout=timeout + 5)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(f"curl {r.returncode}: {r.stderr.decode('utf-8', 'ignore')[:150]}")
    return r.stdout.decode("utf-8", "ignore")


def http_json(url, timeout=25):
    """urllib -> curl.exe. Cevap JSON değilse ne geldiğini hata olarak yazar."""
    yollar = [("urllib", lambda: _urllib(url, timeout)), ("curl", lambda: _curl(url, timeout))]
    if YOL["ad"]:
        yollar.sort(key=lambda y: y[0] != YOL["ad"])
    hatalar = []
    for ad, fn in yollar:
        try:
            txt = fn().strip()
        except Exception as e:
            hatalar.append(f"{ad}: {e}")
            continue
        if not txt.startswith("{"):
            hatalar.append(f"{ad}: JSON değil, gelen: {txt[:120]!r}")
            continue
        YOL["ad"] = ad
        return json.loads(txt)
    raise RuntimeError(" | ".join(hatalar)[:400])


# ---------------------------------------------------------------- dönemler
def son_donemler(bugun=None, n=8):
    """Bugünden geriye son n çeyrek (yıl, ay). 40 günü geçen çeyrek dahil edilir; henüz açıklamamış
    şirkette o çeyrek boş gelir ve analizde atlanır (bir önceki çeyrekten devam edilir)."""
    bugun = bugun or dt.date.today()
    sinir = bugun - dt.timedelta(days=40)
    y, m = sinir.year, ((sinir.month - 1) // 3) * 3
    if m == 0:
        y, m = y - 1, 12
    out = []
    for _ in range(n):
        out.append((y, m))
        m -= 3
        if m == 0:
            y, m = y - 1, 12
    return out  # en yeni başta


def tablo_cek(kod, grup, donemler):
    """donemler: en yeni başta; 4'erli istekler. Dönüş: {kalem_adi: {(y,m): değer}}"""
    sonuc = {}
    for i in range(0, len(donemler), 4):
        parca = donemler[i:i + 4]
        q = {"companyCode": kod, "exchange": "TRY", "financialGroup": grup}
        for j, (y, m) in enumerate(parca, 1):
            q[f"year{j}"], q[f"period{j}"] = y, m
        url = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/MaliTablo?" + urllib.parse.urlencode(q)
        j = http_json(url)
        for satir in (j.get("value") or []):
            ad = (satir.get("itemDescTr") or "").strip()
            if not ad:
                continue
            d = sonuc.setdefault(ad, {})
            for k, (y, m) in enumerate(parca, 1):
                v = satir.get(f"value{k}")
                try:
                    if v not in (None, ""):
                        # Aynı adlı birden fazla kalem olabilir: finansal borçta kısa+uzun vade toplanır,
                        # diğerlerinde ilk görülen (ana) kalem tutulur
                        if ad.lower().startswith("finansal borç"):
                            d[(y, m)] = d.get((y, m), 0.0) + float(v)
                        elif (y, m) not in d:
                            d[(y, m)] = float(v)
                except (TypeError, ValueError):
                    pass
        time.sleep(0.25)
    return sonuc


def kalem(tab, *anahtarlar, tam=False):
    """Açıklamada anahtarı geçen ilk kalemi döndür (küçük harf, Türkçe normalize)."""
    def norm(s):
        return s.replace("İ", "i").replace("I", "ı").lower().replace("(", " ").replace(")", " ").replace("/", " ")
    for a in anahtarlar:
        na = norm(a)
        for ad, v in tab.items():
            n = norm(ad)
            if (n.strip() == na) if tam else (na in n):
                if v:
                    return v
    return {}


def finansallar(kod, donemler):
    son = "boş tablo"
    for grup in ("XI_29", "UFRS_K", "UFRS", "XI_29K"):  # XI_29K: faktoring, kiralama, tasarruf finansman
        try:
            tab = tablo_cek(kod, grup, donemler)
        except Exception as e:
            son = str(e)
            continue
        dolu = sum(len(v) for v in tab.values())
        if dolu > 20:
            return grup, tab
        son = f"{grup} tablosu boş"
    raise RuntimeError(f"mali tablo bulunamadı ({son})")


def ceyreklik(kum, donemler):
    """Yıl içi kümülatif gelir kalemini çeyreklik tekil değere çevirir. donemler en yeni başta."""
    q = {}
    for (y, m) in donemler:
        if (y, m) not in kum:
            continue
        if m == 3:
            q[(y, m)] = kum[(y, m)]
        elif (y, m - 3) in kum:
            q[(y, m)] = kum[(y, m)] - kum[(y, m - 3)]
    return q


def analiz_et(kod, grup, tab, donemler):
    banka = grup != "XI_29"  # banka ve finans şirketleri
    net_kum = kalem(tab, "ana ortaklık payları", "net dönem karı", "dönem karı (zararı)", "dönem net kar", "net dönem kar")
    ozk = kalem(tab, "ana ortaklığa ait özkaynaklar", "özkaynaklar", "toplam özkaynaklar")
    sermaye = kalem(tab, "ödenmiş sermaye")
    borc = kalem(tab, "finansal borçlar", tam=True) or kalem(tab, "finansal borçlar")
    nakit = kalem(tab, "nakit ve nakit benzerleri")
    satis = kalem(tab, "satış gelirleri", "hasılat")

    q = ceyreklik(net_kum, donemler)
    sira = [d for d in donemler if d in q]  # en yeni başta
    ceyrekler = [{"d": f"{y}/{m//3}Ç", "kar": q[(y, m)]} for (y, m) in sira[:6]][::-1]

    # Kâr kriteri: son 4 çeyrekte 3 ardışık büyüme ve son çeyrek pozitif
    son4 = [q[d] for d in sira[:4]][::-1]
    kar_ok = len(son4) == 4 and son4[0] < son4[1] < son4[2] < son4[3] and son4[3] > 0

    # Borç kriteri: net borç / özkaynak, son 3 bilanço (açıklanmış olanlar)
    oranlar = []
    for d in [x for x in donemler if x in ozk][:3]:
        if d in ozk and ozk[d] and d in borc:
            nb = borc.get(d, 0.0) - nakit.get(d, 0.0)
            oranlar.append({"d": f"{d[0]}/{d[1]//3}Ç", "oran": round(nb / ozk[d], 3), "net_borc": nb})
    oranlar = oranlar[::-1]  # eskiden yeniye
    if banka:
        borc_ok, borc_not = None, "Banka/finans: borç kriteri uygulanmaz"
    elif len(oranlar) == 3:
        o = [x["oran"] for x in oranlar]
        borc_ok = (o[0] > o[1] > o[2]) or all(x < 0 for x in o)
        borc_not = "Sürekli net nakit" if all(x < 0 for x in o) else ("Net borç/özkaynak düşüyor" if borc_ok else "Net borç/özkaynak düşmüyor")
    else:
        borc_ok, borc_not = False, "Borç verisi eksik"

    # TTM net kâr: son 4 çeyreğin toplamı
    ttm = sum(q[d] for d in sira[:4]) if len(sira) >= 4 else None
    son = next((x for x in donemler if x in ozk), sira[0] if sira else None)
    return {
        "kod": kod, "grup": grup, "banka": banka, "eksik_son": donemler[0] not in ozk,
        "son_donem": f"{son[0]}/{son[1]//3}Ç" if son else None,
        "ceyrekler": ceyrekler, "kar_ok": kar_ok,
        "borc": oranlar, "borc_ok": borc_ok, "borc_not": borc_not,
        "ttm_kar": ttm, "ozkaynak": ozk.get(son) if son else None,
        "sermaye": sermaye.get(son) if son else None,
        "satis_ttm": sum(v for v in ceyreklik(satis, donemler).values()) if satis else None,
    }


# ---------------------------------------------------------------- fiyat ve destek
def fiyatlar(kod, yahoo_fn):
    rows = yahoo_fn(f"{kod}.IS", rng="1y", interval="1d")
    return [(r[0], r[2], r[3], r[4]) for r in rows if r[4] is not None and r[3] is not None]  # tarih, yüksek, düşük, kapanış


def destekler(seri, pencere=10, tolerans=0.025):
    """Pivot dipleri: kendinden önceki ve sonraki 'pencere' günün en düşüğü olan günler. Yakın olanlar kümelenir."""
    dusukler = [r[2] for r in seri]
    pivot = []
    for i in range(pencere, len(seri) - 3):
        sag = dusukler[i + 1:i + 1 + pencere] or [dusukler[i]]
        if dusukler[i] <= min(dusukler[i - pencere:i]) and dusukler[i] <= min(sag):
            pivot.append(dusukler[i])
    pivot.append(min(dusukler))  # 1 yılın dibi her zaman destek
    pivot.sort()
    kume = []
    for p in pivot:
        if kume and abs(p / kume[-1]["seviye"] - 1) < tolerans:
            k = kume[-1]
            k["n"] += 1
            k["seviye"] = (k["seviye"] * (k["n"] - 1) + p) / k["n"]
        else:
            kume.append({"seviye": p, "n": 1})
    return [{"seviye": round(k["seviye"], 2), "dokunma": k["n"]} for k in kume]


def ozet_fiyat(seri):
    kap = [r[3] for r in seri]
    f = kap[-1]
    d = destekler(seri)
    alt = sorted([x for x in d if x["seviye"] < f], key=lambda x: -x["seviye"])[:2]
    ust = sorted([x for x in d if x["seviye"] >= f], key=lambda x: x["seviye"])[:1]
    sma200 = sum(kap[-200:]) / min(200, len(kap)) if kap else None
    s1 = alt[0]["seviye"] if alt else None
    # Son 5 günde en yakın desteğin altında kapanış var mı -> kırılım
    kirildi = bool(ust) and any(c < ust[0]["seviye"] for c in kap[-5:]) and f < ust[0]["seviye"]
    # grafik için ~120 nokta
    adim = max(1, len(kap) // 120)
    return {
        "fiyat": round(f, 2), "destek": alt, "direnc_kirik": ust,
        "uzaklik": round((f / s1 - 1) * 100, 1) if s1 else None,
        "sma200": round(sma200, 2) if sma200 else None,
        "getiri_3a": round((f / kap[-63] - 1) * 100, 1) if len(kap) > 63 else None,
        "kirildi": kirildi,
        "grafik": [[seri[i][0], round(kap[i], 2)] for i in range(0, len(kap), adim)] + ([[seri[-1][0], round(f, 2)]] if (len(kap) - 1) % adim else []),
    }


# ---------------------------------------------------------------- ana akış
def calistir(yahoo_fn, log, hatalar, bugun=None):
    donemler = son_donemler(bugun)
    try:
        with open(ONBELLEK, encoding="utf-8") as f:
            cache = json.load(f)
    except Exception:
        cache = {}
    kodlar = liste()
    sirketler, basarisiz = [], []
    ardisik_hata = 0
    ilk_hata = None
    for kod in kodlar:
        k = cache.get(kod)
        # Son çeyreği henüz açıklamamış şirket her gün yeniden denenir
        gun = 1 if (k and k.get("analiz", {}).get("eksik_son")) else ONBELLEK_GUN
        taze = k and k.get("donemler") == [f"{y}-{m}" for y, m in donemler] and \
            (dt.date.today() - dt.date.fromisoformat(k["tarih"])).days < gun
        try:
            if taze:
                a = k["analiz"]
            else:
                if ardisik_hata >= 8 and not sirketler:
                    raise RuntimeError("İş Yatırım'a ulaşılamıyor, atlandı")
                grup, tab = finansallar(kod, donemler)
                a = analiz_et(kod, grup, tab, donemler)
                cache[kod] = {"tarih": dt.date.today().isoformat(), "donemler": [f"{y}-{m}" for y, m in donemler], "analiz": a}
                ardisik_hata = 0
        except Exception as e:
            ardisik_hata += 1
            basarisiz.append(kod)
            ilk_hata = ilk_hata or f"{kod}: {e}"
            log(f"BIST bilanço {kod}: {e}")
            continue
        try:
            fz = ozet_fiyat(fiyatlar(kod, yahoo_fn))
        except Exception as e:
            log(f"BIST fiyat {kod}: {e}")
            fz = None
        if fz and a.get("sermaye"):
            pd = fz["fiyat"] * a["sermaye"]  # BIST'te pay nominali 1 TL: pay adedi ≈ ödenmiş sermaye
            a["piyasa_degeri"] = pd
            a["fk"] = round(pd / a["ttm_kar"], 2) if a.get("ttm_kar") and a["ttm_kar"] > 0 else None
            a["pddd"] = round(pd / a["ozkaynak"], 2) if a.get("ozkaynak") and a["ozkaynak"] > 0 else None
        a["fiyat"] = fz
        sirketler.append(a)
        time.sleep(0.15)
    try:
        with open(ONBELLEK, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
    except Exception as e:
        log(f"bilanço önbelleği yazılamadı: {e}")
    if basarisiz:
        hatalar.append(f"BIST: {len(basarisiz)} şirketin bilançosu alınamadı. İlk hata: {ilk_hata}")
    if YOL["ad"]:
        log(f"BIST: İş Yatırım bağlantı yolu: {YOL['ad']}")
    r = secim(sirketler, donemler, basarisiz)
    r["ilk_hata"] = ilk_hata
    r["yol"] = YOL["ad"]
    return r


def yuzdelik(liste_, deger, ters=False):
    if deger is None or not liste_:
        return None
    alt = sum(1 for x in liste_ if x < deger)
    p = alt / len(liste_)
    return round((1 - p) * 100 if not ters else p * 100)


def secim(sirketler, donemler, basarisiz):
    """İki kriteri geçenler (banka için sadece kâr) içinden ucuzluk + destek yakınlığı ile ilk 10."""
    gecen = [s for s in sirketler if s["kar_ok"] and (s["borc_ok"] or s["banka"])]
    fkler = [s["fk"] for s in sirketler if s.get("fk")]
    pdddler = [s["pddd"] for s in sirketler if s.get("pddd")]
    for s in sirketler:
        # Ucuzluk: BIST 100 içinde F/K ve PD/DD yüzdeliği (100 = en ucuz)
        u1 = yuzdelik(fkler, s.get("fk")) if s.get("fk") else None
        u2 = yuzdelik(pdddler, s.get("pddd")) if s.get("pddd") else None
        vals = [v for v in (u1, u2) if v is not None]
        s["ucuzluk"] = round(sum(vals) / len(vals)) if vals else None
        f = s.get("fiyat") or {}
        uz = f.get("uzaklik")
        # Destek durumu
        if not f:
            s["destek_durum"] = "fiyat yok"
        elif f.get("kirildi"):
            s["destek_durum"] = "destek kırıldı"
        elif uz is None:
            s["destek_durum"] = "altında destek yok (1 yılın dibinde)"
        elif uz <= 4:
            s["destek_durum"] = "desteğe çok yakın"
        elif uz <= 10:
            s["destek_durum"] = "desteğe yakın"
        else:
            s["destek_durum"] = "destekten uzak"
        # Toplam sıra puanı: ucuzluk ağırlıklı, destek yakınlığı bonusu
        bonus = {"desteğe çok yakın": 15, "desteğe yakın": 8, "destekten uzak": -10, "destek kırıldı": -40}.get(s["destek_durum"], -20)
        s["puan"] = (s["ucuzluk"] or 0) + bonus

    adaylar = sorted([s for s in gecen if s.get("ucuzluk") is not None and s["destek_durum"] in ("desteğe çok yakın", "desteğe yakın")],
                     key=lambda s: -s["puan"])
    ilk10 = adaylar[:10]
    bekle = sorted([s for s in gecen if s not in ilk10], key=lambda s: -s["puan"])
    for s in ilk10:
        s["hukum"] = "Alınabilir aday"
    for s in bekle:
        s["hukum"] = "Kriterler tamam, fiyat desteğe gelmedi" if s["destek_durum"] == "destekten uzak" else \
            ("Kriterler tamam, destek kırıldı: bekle" if s["destek_durum"] == "destek kırıldı" else "Kriterler tamam, ucuzluk düşük")
    return {
        "tarih": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "donemler": [f"{y}/{m//3}Ç" for y, m in donemler[:4]],
        "son_ceyrek_eksik": sum(1 for s in sirketler if s.get("eksik_son")),
        "toplam": len(sirketler) + len(basarisiz), "incelenen": len(sirketler), "basarisiz": basarisiz,
        "kar_gecen": sum(1 for s in sirketler if s["kar_ok"]),
        "borc_gecen": sum(1 for s in sirketler if s["borc_ok"]),
        "iki_kriter": len(gecen),
        "secilen": [s["kod"] for s in ilk10],
        "sirketler": sirketler,
    }


# ---------------------------------------------------------------- demo
def demo():
    import random
    random.seed(5)
    donemler = son_donemler()
    sirketler = []
    for kod in liste()[:100]:
        banka = kod in ("AKBNK", "GARAN", "ISCTR", "YKBNK", "VAKBN", "HALKB", "TSKB", "SKBNK")
        g = random.random()
        q = []
        base = random.uniform(-200, 2000)
        for i in range(6):
            base *= random.uniform(0.85, 1.3) if g > 0.5 else random.uniform(0.7, 1.15)
            q.append(base)
        donem_ad = [f"{y}/{m//3}Ç" for (y, m) in donemler[:6]][::-1]
        kar_ok = q[2] < q[3] < q[4] < q[5] and q[5] > 0
        o0 = random.uniform(-0.3, 1.5)
        oranlar = [o0, o0 * random.uniform(0.7, 1.2), o0 * random.uniform(0.6, 1.2)]
        borc_ok = None if banka else (oranlar[0] > oranlar[1] > oranlar[2] or all(x < 0 for x in oranlar))
        # sentetik fiyat
        p = random.uniform(10, 400)
        seri = []
        d = dt.date.today() - dt.timedelta(days=365)
        for i in range(250):
            p *= 1 + random.gauss(0.0005, 0.022)
            hi, lo = p * (1 + abs(random.gauss(0, 0.01))), p * (1 - abs(random.gauss(0, 0.01)))
            seri.append((d.isoformat(), hi, lo, p))
            d += dt.timedelta(days=1)
        fz = ozet_fiyat(seri)
        sermaye = random.uniform(100, 5000) * 1e6
        ttm = sum(q[2:]) * 1e6
        oz = random.uniform(0.5, 4) * fz["fiyat"] * sermaye / 2
        pdv = fz["fiyat"] * sermaye
        sirketler.append({
            "kod": kod, "grup": "UFRS" if banka else "XI_29", "banka": banka, "son_donem": donem_ad[-1],
            "ceyrekler": [{"d": donem_ad[i], "kar": q[i] * 1e6} for i in range(6)], "kar_ok": kar_ok,
            "borc": [{"d": donem_ad[3 + i], "oran": round(oranlar[i], 3), "net_borc": oranlar[i] * oz} for i in range(3)],
            "borc_ok": borc_ok, "borc_not": "Banka/finans: borç kriteri uygulanmaz" if banka else ("Net borç/özkaynak düşüyor" if borc_ok else "Net borç/özkaynak düşmüyor"),
            "ttm_kar": ttm, "ozkaynak": oz, "sermaye": sermaye, "piyasa_degeri": pdv,
            "fk": round(pdv / ttm, 2) if ttm > 0 else None, "pddd": round(pdv / oz, 2), "fiyat": fz,
        })
    r = secim(sirketler, donemler, [])
    r["demo"] = True
    return r


if __name__ == "__main__":
    # Tek başına çalıştırma: python bist.py  -> bist_sonuc.json
    import sys
    sys.path.insert(0, BASE)
    import veri_guncelle as vg
    H = []
    r = calistir(vg.yahoo, print, H)
    with open(os.path.join(BASE, "bist_sonuc.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print("Seçilen:", r["secilen"], "| Hatalar:", H)
