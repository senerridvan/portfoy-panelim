#!/bin/bash
cd "$(dirname "$0")"
export PYTHONUTF8=1
echo "Portföy Panelim - veriler güncelleniyor..."
python3 veri_guncelle.py && open index.html || { echo "Hata: guncelle_log.txt dosyasına bak."; read -p "Kapatmak için Enter"; }
