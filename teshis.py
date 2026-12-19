# -*- coding: utf-8 -*-
"""Bağlantı teşhisi: hangi kaynağa ulaşılıyor, hangisine ulaşılamıyor. Sonuç: teshis sonucu.txt"""
import os, sys, time, json, traceback
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
CIKTI = os.path.join(BASE, "teshis sonucu.txt")
satir = []
def yaz(m):
    print(m); satir.append(m)

import veri_guncelle as vg
import bist

yaz(f"Python {sys.version.split()[0]} | {time.strftime('%Y-%m-%d %H:%M')}")
yaz("\n--- Yahoo: 11 sektör ETF (günlük ve 20 yıllık haftalık)")
for t, _ in vg.SEKTOR:
    for rng, iv in (("6mo", "1d"), ("20y", "1wk")):
        try:
            r = vg.yahoo(t, rng=rng, interval=iv)
            yaz(f"{t:5} {rng:4}: OK {len(r)} satır, son {r[-1][0]}")
        except Exception as e:
            yaz(f"{t:5} {rng:4}: HATA {e}")
        time.sleep(0.5)

yaz("\n--- State Street pay verisi")
for t, _ in vg.SEKTOR:
    try:
        g = vg.ssga_pay_gecmisi(t)
        yaz(f"{t:5}: OK {len(g)} gün, son {max(g)}")
    except Exception as e:
        yaz(f"{t:5}: HATA {e}")

yaz("\n--- İş Yatırım mali tablo (THYAO, AKBNK)")
d = bist.son_donemler()
for kod, grup in (("THYAO", "XI_29"), ("AKBNK", "UFRS")):
    try:
        tab = bist.tablo_cek(kod, grup, d[:4])
        yaz(f"{kod} {grup}: OK {len(tab)} kalem, yol: {bist.YOL['ad']}")
        for ad in list(tab)[:60]:
            yaz(f"    {ad} -> {dict(list(tab[ad].items())[:2])}")
    except Exception as e:
        yaz(f"{kod} {grup}: HATA {e}")

with open(CIKTI, "w", encoding="utf-8") as f:
    f.write("\n".join(satir))
print(f"\nBitti. '{CIKTI}' dosyasını Claude'a gönder.")
