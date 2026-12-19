# -*- coding: utf-8 -*-
"""Yorumcu seviye tablosu (seviyeler.json) -> güncel fiyatlarla karşılaştırma.
Her varlık için: son fiyat, önceki kapanış, son 2 günün kapanışı, 60 günlük seri ve durum.
Durumlar:
  alinabilir  : son kapanış seviyenin üstünde (altinda türünde altında)
  sinirda     : seviyeye %1'den yakın
  geri_bekle  : seviye üstünde ama yorumcu geri çekilme bekliyor
  bekle       : şart sağlanmıyor
'teyit': son 2 kapanışın ikisi de şartı sağlıyorsa True.
"""
import json, os, datetime as dt

BASE = os.path.dirname(os.path.abspath(__file__))
DOSYA = os.path.join(BASE, "seviyeler.json")


def oku():
    with open(DOSYA, encoding="utf-8") as f:
        return json.load(f)


def durum(tur, fiyat, seviye):
    if fiyat is None:
        return "veri_yok"
    if tur == "yok":
        return "yeni_alim_yok"
    yakin = abs(fiyat / seviye - 1) < 0.01
    if tur == "altinda":
        ok = fiyat < seviye
    else:
        ok = fiyat > seviye
    if tur == "geri_cekilme":
        return "geri_bekle" if ok else ("sinirda" if yakin else "bekle")
    if ok:
        return "alinabilir"
    return "sinirda" if yakin else "bekle"


def calistir(yahoo_fn, log, hatalar):
    t = oku()
    out = []
    for v in t["varliklar"]:
        r = {k: v.get(k) for k in ("ad", "yahoo", "tur", "seviye", "destek", "direnc", "not")}
        try:
            rows = yahoo_fn(v["yahoo"], rng="3mo", interval="1d")
            kap = [x[4] for x in rows]
            r["fiyat"] = round(kap[-1], 4)
            r["tarih"] = rows[-1][0]
            r["onceki"] = round(kap[-2], 4) if len(kap) > 1 else None
            r["degisim"] = round((kap[-1] / kap[-2] - 1) * 100, 2) if len(kap) > 1 else None
            r["gun_yuksek"] = rows[-1][2]
            r["gun_dusuk"] = rows[-1][3]
            r["seri"] = [[x[0], round(x[4], 4)] for x in rows[-60:]]
            r["durum"] = durum(v["tur"], r["fiyat"], v["seviye"])
            d2 = [durum(v["tur"], c, v["seviye"]) for c in kap[-2:]]
            r["teyit"] = all(d in ("alinabilir",) for d in d2)
            r["uzaklik"] = round((r["fiyat"] / v["seviye"] - 1) * 100, 2)
            r["gun_ici_gecti"] = (r["gun_yuksek"] or 0) > v["seviye"] if v["tur"] != "altinda" else (r["gun_dusuk"] or 1e9) < v["seviye"]
        except Exception as e:
            r["durum"] = "veri_yok"
            hatalar.append(f"Seviye tablosu {v['yahoo']}: {e}")
            log(f"Kanal {v['yahoo']}: {e}")
        out.append(r)
    return {"kaynak": t.get("kaynak"), "tarih": t.get("tarih"), "kurallar_genel": t.get("kurallar_genel"),
            "guncelleme": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "varliklar": out}


def demo():
    import random
    random.seed(3)
    t = oku()
    out = []
    for v in t["varliklar"]:
        s = v["seviye"]
        p = s * random.uniform(0.95, 1.06)
        seri = []
        d = dt.date.today() - dt.timedelta(days=60)
        x = p * 0.97
        for i in range(60):
            x *= 1 + random.gauss(0, 0.012)
            seri.append([(d + dt.timedelta(days=i)).isoformat(), round(x, 4)])
        seri[-1][1] = round(p, 4)
        r = {k: v.get(k) for k in ("ad", "yahoo", "tur", "seviye", "destek", "direnc", "not")}
        r.update({"fiyat": round(p, 4), "tarih": seri[-1][0], "onceki": seri[-2][1],
                  "degisim": round((p / seri[-2][1] - 1) * 100, 2), "seri": seri,
                  "durum": durum(v["tur"], p, s), "teyit": durum(v["tur"], seri[-2][1], s) == "alinabilir" and durum(v["tur"], p, s) == "alinabilir",
                  "uzaklik": round((p / s - 1) * 100, 2), "gun_ici_gecti": p * 1.01 > s})
        out.append(r)
    return {"kaynak": t.get("kaynak"), "tarih": t.get("tarih"), "kurallar_genel": t.get("kurallar_genel"),
            "guncelleme": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "varliklar": out, "demo": True}
