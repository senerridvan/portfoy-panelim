# Portföy Panelim

ABD borsası, altın, gümüş, kripto, tahvil faizleri ve sektör ETF'lerini tek sayfada gösteren,
kendini her gün güncelleyen basit bir takip paneli.

**Sekmeler:** Panel · Tetikleyiciler · Piyasa · Sektör ETF akışları · Olasılıklar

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
Ek paket gerekmez.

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
