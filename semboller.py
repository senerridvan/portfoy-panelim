# -*- coding: utf-8 -*-
"""Portföyüm sekmesinde seçilebilen varlıklar. Yeni sembol eklemek için uygun gruba (Yahoo kodu, görünen ad) yaz.
BIST şirketleri bist100.txt dosyasından kendiliğinden eklenir."""
import os, re

BASE = os.path.dirname(os.path.abspath(__file__))

GRUPLAR = {
    "Endeks ve fon": [
        ("VOO", "S&P 500 (Vanguard)"), ("SPY", "S&P 500 (SPDR)"), ("VTI", "Tüm ABD piyasası"), ("QQQ", "Nasdaq 100"),
        ("QQQM", "Nasdaq 100 (küçük pay)"), ("DIA", "Dow Jones"), ("IWM", "Russell 2000"), ("VT", "Tüm dünya"),
        ("VXUS", "ABD dışı dünya"), ("EEM", "Gelişen ülkeler"), ("EWZ", "Brezilya"), ("TUR", "Türkiye ETF"), ("INDA", "Hindistan"),
        ("SCHD", "Temettü (SCHD)"), ("VYM", "Yüksek temettü"), ("TLT", "Uzun vadeli ABD tahvili"), ("IEF", "7-10 yıl ABD tahvili"),
        ("SGOV", "Kısa vadeli hazine (nakit gibi)"), ("HYG", "Yüksek getirili tahvil")],
    "Sektör ve tema": [
        ("XLK", "Teknoloji"), ("XLF", "Finans"), ("XLV", "Sağlık"), ("XLE", "Enerji"), ("XLI", "Sanayi"), ("XLB", "Temel malzemeler"),
        ("XLU", "Kamu hizmetleri"), ("XLP", "Temel tüketim"), ("XLY", "İsteğe bağlı tüketim"), ("XLRE", "Gayrimenkul"), ("XLC", "İletişim"),
        ("SMH", "Yarı iletken (SMH)"), ("SOXX", "Yarı iletken (SOXX)"), ("DRAM", "Bellek çipleri"), ("IGV", "Yazılım"),
        ("CIBR", "Siber güvenlik"), ("IBB", "Biyoteknoloji"), ("NASA", "Uzay"), ("GRID", "Elektrik şebekesi"), ("ITB", "Konut inşaat"),
        ("TAN", "Güneş enerjisi"), ("URA", "Uranyum"), ("GDX", "Altın madencileri"), ("COPX", "Bakır madencileri")],
    "ABD hisseleri": [
        ("AAPL", "Apple"), ("MSFT", "Microsoft"), ("NVDA", "Nvidia"), ("GOOGL", "Alphabet"), ("AMZN", "Amazon"), ("META", "Meta"),
        ("TSLA", "Tesla"), ("AVGO", "Broadcom"), ("AMD", "AMD"), ("INTC", "Intel"), ("MU", "Micron"), ("MRVL", "Marvell"), ("KLAC", "KLA"),
        ("ASML", "ASML"), ("TSM", "TSMC"), ("QCOM", "Qualcomm"), ("ARM", "Arm"), ("ORCL", "Oracle"), ("CRM", "Salesforce"), ("ADBE", "Adobe"),
        ("NOW", "ServiceNow"), ("PLTR", "Palantir"), ("CRWD", "CrowdStrike"), ("PANW", "Palo Alto"), ("NFLX", "Netflix"), ("DIS", "Disney"),
        ("UBER", "Uber"), ("SHOP", "Shopify"), ("COIN", "Coinbase"), ("MSTR", "Strategy"), ("SPCX", "SpaceX"), ("RKLB", "Rocket Lab"),
        ("ASTS", "AST SpaceMobile"), ("JPM", "JPMorgan"), ("BAC", "Bank of America"), ("GS", "Goldman Sachs"), ("V", "Visa"),
        ("MA", "Mastercard"), ("PYPL", "PayPal"), ("BRK-B", "Berkshire Hathaway"), ("LLY", "Eli Lilly"), ("UNH", "UnitedHealth"),
        ("JNJ", "Johnson & Johnson"), ("PFE", "Pfizer"), ("NVO", "Novo Nordisk"), ("KO", "Coca-Cola"), ("PEP", "PepsiCo"), ("MCD", "McDonald's"),
        ("WMT", "Walmart"), ("COST", "Costco"), ("NKE", "Nike"), ("SBUX", "Starbucks"), ("XOM", "Exxon"), ("CVX", "Chevron"),
        ("CAT", "Caterpillar"), ("BA", "Boeing"), ("LMT", "Lockheed Martin"), ("GE", "GE Aerospace"), ("GEV", "GE Vernova"),
        ("O", "Realty Income"), ("F", "Ford")],
    "Altın ve emtia": [
        ("XAUT-USD", "Tether Gold (XAUT)"), ("GC=F", "Ons altın"), ("SI=F", "Ons gümüş"), ("GLD", "Altın (GLD)"), ("SLV", "Gümüş (SLV)"),
        ("HG=F", "Bakır"), ("CL=F", "Ham petrol (WTI)"), ("BZ=F", "Brent petrol")],
    "Kripto": [
        ("BTC-USD", "Bitcoin"), ("ETH-USD", "Ethereum"), ("SOL-USD", "Solana"), ("XRP-USD", "XRP"), ("BNB-USD", "BNB"),
        ("AVAX-USD", "Avalanche"), ("LINK-USD", "Chainlink"), ("IBIT", "Bitcoin (IBIT)")],
    "Gösterge": [
        ("^GSPC", "S&P 500"), ("^NDX", "Nasdaq 100"), ("NQ=F", "Nasdaq 100 vadeli"), ("ES=F", "S&P 500 vadeli"), ("^VIX", "VIX"),
        ("^TNX", "ABD 10 yıllık faiz"), ("DX-Y.NYB", "Dolar endeksi"), ("USDTRY=X", "Dolar/TL"), ("EURUSD=X", "Euro/Dolar"), ("XU100.IS", "BIST 100")],
}


def bist():
    try:
        with open(os.path.join(BASE, "bist100.txt"), encoding="utf-8") as f:
            satir = [s for s in f if not s.strip().startswith("#")]
        return [(k + ".IS", k) for k in re.findall(r"[A-Z0-9]{4,6}", " ".join(satir))]
    except Exception:
        return []


def hepsi():
    """[(sembol, ad, grup)]"""
    out, var = [], set()
    for g, l in list(GRUPLAR.items()) + [("BIST", bist())]:
        for s, ad in l:
            if s not in var:
                var.add(s)
                out.append((s, ad, g))
    return out
