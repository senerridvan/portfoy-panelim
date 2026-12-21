# -*- coding: utf-8 -*-
"""Anlık fiyat dosyası (anlik.json).
GitHub Actions bunu seans boyunca 15 dakikada bir çalıştırır, sonucu depoya kaydeder.
Claude da dosyayı raw.githubusercontent.com adresinden okuyarak güncel fiyatı görür.
Sadece Python standart kütüphanesi kullanılır.
"""
import json, os, time, datetime as dt, urllib.request, urllib.parse

import kanal

BASE = os.path.dirname(os.path.abspath(__file__))
CIKTI = os.path.join(BASE, "anlik.json")

# Seviye tablosuna ek olarak her zaman izlenenler
EK = [
    ("VOO", "VOO"), ("QQQ", "QQQ"), ("XLK", "XLK"), ("IBB", "IBB"),
    ("Nasdaq 100 vadeli", "NQ=F"), ("S&P 500 vadeli", "ES=F"),
    ("10 yıllık faiz", "^TNX"), ("VIX", "^VIX"), ("Dolar endeksi", "DX-Y.NYB"),
    ("Altın", "GC=F"), ("Gümüş", "SI=F"), ("TLT (uzun vadeli ABD tahvili)", "TLT"), ("Garanti BBVA", "GARAN.IS"), ("Türk Hava Yolları", "THYAO.IS"),
]


def fiyat_al(sembol):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(sembol) + "?range=5d&interval=5m&includePrePost=true")
    for deneme in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                j = json.load(r)
            res = j["chart"]["result"][0]
            m = res["meta"]
            ts = res.get("timestamp") or []
            kap = (res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
            son_t, son_f = None, None
            for t, c in zip(ts, kap):
                if c is not None:
                    son_t, son_f = t, c
            fiyat = son_f if son_f is not None else m.get("regularMarketPrice")
            onceki = m.get("chartPreviousClose") or m.get("previousClose")
            # Günlük değişim için önceki günün kapanışı
            gunluk = m.get("regularMarketPrice")
            return {
                "fiyat": round(fiyat, 6) if fiyat is not None else None,
                "zaman_utc": dt.datetime.utcfromtimestamp(son_t).strftime("%Y-%m-%d %H:%M") if son_t else None,
                "seans_fiyati": gunluk,
                "gun_yuksek": m.get("regularMarketDayHigh"),
                "gun_dusuk": m.get("regularMarketDayLow"),
                "onceki_kapanis": m.get("previousClose") or onceki,
            }
        except Exception as e:
            hata = str(e)
            time.sleep(3 + deneme * 5)
    return {"fiyat": None, "hata": hata}


def main():
    tablo = kanal.oku()
    sonuc = {
        "guncelleme_utc": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M"),
        "tablo_kaynak": tablo.get("kaynak"),
        "tablo_tarih": tablo.get("tarih"),
        "kurallar": tablo.get("kurallar_genel"),
        "seviyeler": [],
        "izlenen": [],
    }
    for v in tablo["varliklar"]:
        f = fiyat_al(v["yahoo"])
        p = f.get("fiyat")
        sonuc["seviyeler"].append({
            "ad": v["ad"], "yahoo": v["yahoo"], "tur": v["tur"], "seviye": v["seviye"],
            "destek": v.get("destek", []), "direnc": v.get("direnc", []),
            "durum": kanal.durum(v["tur"], p, v["seviye"]),
            "uzaklik_yuzde": round((p / v["seviye"] - 1) * 100, 2) if p else None,
            **f,
        })
        time.sleep(0.5)
    for ad, s in EK:
        sonuc["izlenen"].append({"ad": ad, "yahoo": s, **fiyat_al(s)})
        time.sleep(0.5)
    with open(CIKTI, "w", encoding="utf-8") as fp:
        json.dump(sonuc, fp, ensure_ascii=False, indent=1)
    eksik = [x["yahoo"] for x in sonuc["seviyeler"] + sonuc["izlenen"] if x.get("fiyat") is None]
    print("anlik.json yazildi.", "Eksik:", eksik or "yok")


if __name__ == "__main__":
    main()
