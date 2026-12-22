# Portföy Panelim

ABD borsası, altın, gümüş, kripto, tahvil faizleri ve sektör ETF'lerini tek sayfada gösteren,
kendini her gün güncelleyen basit bir takip paneli.

**Sürüm 16 · Aralık 2026**

**Sekmeler:** Bugün · Portföyüm · Isı haritası · Araçlar · Panel · Tetikleyiciler · Piyasa · Sektör ETF akışları · Seviyeler · Olasılıklar · BIST bilanço

- **Bugün:** Ana ekran. Elindekiler için tut/sat, diğer varlıklar için "Mantıklı / Bekle / Mantıksız" ve tek satır neden.
  Karar gerçek para akışı ile 50 ve 200 günlük ortalamalardan hesaplanır; "Mantıklı" için gerçek para girişi şarttır.
- **Portföyüm:** Varlıklarını bir kez gir; anlık değer, kâr/zarar, dağılım, S&P 500 ile karşılaştırma, günün özeti, ekonomik takvim
  ve fiyat alarmları. Girdiklerin yalnızca kendi tarayıcında saklanır. Yaklaşık 230 varlık: ABD hisse ve fonları, BIST 100, altın, kripto.
- **Isı haritası:** Sektörler, ABD hisseleri ve BIST 100; son seans, 1 hafta, 1 ay, 3 ay, yılbaşından beri.
- **Araçlar:** Sat-geri al hesabı, yeni parayı dağıtma, piyasa sarsılırsa ne olur, hedefe ulaşma süresi.
- **Arama:** Üstteki kutudan bir varlık seç; grafik, hesaplanan destek/direnç, bilanço ve haberler tek kartta açılır.
- **Telefonda:** Panel adresini aç, tarayıcı menüsünden "Ana ekrana ekle" de; uygulama gibi açılır.
- **Sektör ETF akışları:** 11 sektör ETF'inde gerçek para giriş-çıkışı (pay sayısı değişimi), son 5 işlem günü gün gün.
- **Seviyeler:** `seviyeler.json` dosyasındaki destek/direnç tablosunu güncel fiyatlarla karşılaştırır,
  her varlık için "Alınabilir / Sınırda / Geri çekilme bekle / Bekle" yazar. Tabloyu kendine göre değiştirebilirsin.
- **BIST bilanço:** BIST 100'de son 3 çeyrektir kârı artan, borcu azalan ve görece ucuz şirketleri listeler.

- **Olasılıklar:** Son ~20 yılın haftalık verisinde bugünkü koşulların (dolar, 10 yıllık faiz, VIX,
  kredi koşulları, trend) oluştuğu haftaları bulur ve sonraki 1 ve 3 ayda ne olduğunu sayar.
  Bilinen piyasa ilişkilerinin (ör. dolar ↑ → altın ↓) bugün hâlâ geçerli olup olmadığını gösterir.
  Haber yapıştırıp anahtar kelime tabanlı etki analizi yapabilirsin.

> **Yatırım tavsiyesi değildir.** Yüzdeler geçmişin sayımıdır, geleceğin tahmini değildir.
> Veriler Yahoo Finance, FRED ve açık RSS kaynaklarından alınır; gecikmeli veya eksik olabilir.
> Kişisel öğrenme ve takip amaçlıdır.

**Hüküm basamakları:** Çok güçlü alım · Güçlü alım · Alım uygulanabilir · Bekle (takip değeriyle) · Bulaşma

## Kullanım

**Web'den:** Bu deponun GitHub Pages bağlantısını aç. Veriler GitHub Actions ile her gün otomatik güncellenir.

**Kendi bilgisayarında:** Python 3 kur, `guncelle.bat` (Windows) veya `guncelle.command` (Mac) dosyasını çalıştır.
Ek paket gerekmez. Sorun olursa `teshis.bat` çalıştır, `teshis sonucu.txt` dosyası neyin bozuk olduğunu yazar.

**Anlık fiyatlar:** `fiyatlar.json` ve `anlik.json` dosyaları ABD seansında 15 dakikada bir, diğer saatlerde saatte bir otomatik yenilenir
(seviye tablosundaki varlıklar + VOO, QQQ, vadeliler, 10 yıllık faiz, VIX, dolar endeksi, altın, gümüş).

## Kendi kopyanı kurmak (bilgisayarın kapalıyken de güncellensin)

1. Sağ üstten **Fork** ile depoyu kendi hesabına kopyala.
2. Kendi kopyanda **Actions** sekmesine gir, "I understand my workflows, go ahead and enable them" butonuna bas.
   (GitHub, kopyalanan depolarda zamanlanmış işleri güvenlik için kapalı başlatır.)
3. **Settings > Pages** bölümünde Source olarak "Deploy from a branch", dal olarak `main` / `(root)` seç.
   Birkaç dakika sonra panelin `https://KULLANICIADIN.github.io/portfoy-panelim/` adresinde açılır.
4. İsteğe bağlı: FRED verileri (kredi spread'leri, reel faiz) için ücretsiz anahtar al
   (fredaccount.stlouisfed.org > API Keys) ve **Settings > Secrets and variables > Actions** bölümüne
   `FRED_API_KEY` adıyla ekle. Eklemezsen panel bu göstergeleri yaklaşık hesaplar.
5. Actions sekmesinden "Veri güncelle" ve "Anlık fiyat" işlerini bir kez **Run workflow** ile elle çalıştır.

Kendi bilgisayarında FRED açılmazsa anahtarı `ayarlar.json` dosyasındaki `fred_api_anahtari` alanına yaz.

## Kendi planını eklemek (isteğe bağlı, sadece kendi bilgisayarında)

Klasöre `kisisel.js` adında bir dosya koy. Bu dosya `.gitignore`'da olduğu için GitHub'a gitmez:

```js
window.KISISEL = {
  hold: { voo: "0", qqq: "0", btc: "0", cash: "0" },
  plan: [
    { id: "a1", day: "10 Ara", date: "2026-12-10", op: "VOO", amt: "100$", time: "18:15+", st: "Bekliyor", note: "Limit emir" }
  ]
};
```

Girilen tutarlar ve durumlar tarayıcının kendi hafızasında (localStorage) saklanır, kimseyle paylaşılmaz.

## Lisans

MIT

Portföyüm listesine yeni varlık eklemek için `semboller.py` dosyasına Yahoo Finance kodunu yaz.
