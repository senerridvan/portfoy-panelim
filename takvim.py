# -*- coding: utf-8 -*-
"""Ekonomik takvim -> takvim.js
Sabit tarihler takvim_sabit.json'dan; ABD veri açıklama günleri FRED yayın takviminden (anahtar varsa) alınır."""
import datetime as dt, json, os, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
# FRED yayın no -> (ad, New York saati, önem, neden önemli)
YAYIN = {
    10: ("ABD enflasyonu (TÜFE)", "08:30", 3, "Yüksek gelirse faiz beklentisi artar; teknoloji ve altın baskı görür"),
    50: ("ABD tarım dışı istihdam", "08:30", 3, "Güçlü istihdam Fed'in faizi yüksek tutmasını kolaylaştırır"),
    54: ("ABD PCE enflasyonu", "08:30", 3, "Fed'in esas aldığı enflasyon ölçüsü"),
    53: ("ABD büyümesi (GSYH)", "08:30", 2, ""),
    46: ("ABD üretici enflasyonu (ÜFE)", "08:30", 2, ""),
    9: ("ABD perakende satışlar", "08:30", 2, ""),
    192: ("ABD açık iş sayısı (JOLTS)", "10:00", 1, ""),
}


def ny_tsi(gun, saat):
    """New York saatini Türkiye saatine çevirir (ABD yaz saati: martın 2. pazarı - kasımın 1. pazarı)."""
    y = gun.year
    mart = dt.date(y, 3, 8); mart += dt.timedelta(days=(6 - mart.weekday()) % 7)
    kasim = dt.date(y, 11, 1); kasim += dt.timedelta(days=(6 - kasim.weekday()) % 7)
    fark = 7 if mart <= gun < kasim else 8
    s, d = map(int, saat.split(":"))
    t = dt.datetime.combine(gun, dt.time(s, d)) + dt.timedelta(hours=fark)
    return t.strftime("%H:%M")


def calistir(anahtar=None, log=print):
    bugun = dt.date.today()
    with open(os.path.join(BASE, "takvim_sabit.json"), encoding="utf-8") as f:
        olay = json.load(f)["olaylar"]
    alinan = 0
    for no, (ad, saat, onem, neden) in (YAYIN.items() if anahtar else []):
        try:
            u = ("https://api.stlouisfed.org/fred/release/dates?release_id=%d&api_key=%s&file_type=json"
                 "&include_release_dates_with_no_data=true&sort_order=desc&limit=20" % (no, anahtar))
            with urllib.request.urlopen(u, timeout=20) as r:
                for x in json.loads(r.read())["release_dates"]:
                    if x["date"] >= bugun.isoformat():
                        olay.append({"g": x["date"], "ad": ad, "ny": saat, "tur": "veri", "onem": onem, "not": neden})
                        alinan += 1
        except Exception as e:
            # Hata metni adres (ve anahtar) içerebilir; yalnızca türünü yaz
            log(f"Takvim: {ad} tarihi alınamadı ({type(e).__name__})")
    cikti, var = [], set()
    for o in olay:
        g = dt.date.fromisoformat(o["g"])
        if (o["g"], o["ad"]) in var:
            continue
        var.add((o["g"], o["ad"]))
        if bugun - dt.timedelta(days=1) <= g <= bugun + dt.timedelta(days=370):
            cikti.append({"g": o["g"], "s": o.get("saat") or (ny_tsi(g, o["ny"]) if o.get("ny") else ""), "ad": o["ad"],
                          "tur": o["tur"], "onem": o.get("onem", 1), "not": o.get("not", "")})
    cikti.sort(key=lambda o: (o["g"], o["s"]))
    with open(os.path.join(BASE, "takvim.js"), "w", encoding="utf-8") as f:
        f.write("window.PANEL_TAKVIM=" + json.dumps({"olaylar": cikti, "fred": alinan > 0}, ensure_ascii=False, separators=(",", ":")) + ";\n")
    log(f"takvim.js: {len(cikti)} olay ({alinan} tanesi FRED'den)")


if __name__ == "__main__":
    calistir(os.environ.get("FRED_API_KEY"))
