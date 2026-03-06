from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, datetime
from typing import List, Dict, Any, Optional, Union

from .panik_tahmin import PanikTahminSonucu
from .smart_alerts import SmartAlertsSonucu

try:
    from fpdf import FPDF  # type: ignore
except ImportError:  # fpdf opsiyonel, PDF üretimi olmayabilir
    FPDF = None


DateLike = Union[date, datetime, str]


@dataclass
class GunlukRaporGirdi:
    """
    Günlük rapor oluşturmak için gereken özet metrikler.

    Bu yapı; farklı veri kaynaklarından (DB, API vb.) gelen günlük özetlerin
    normalize edilerek rapor motoruna beslenmesini kolaylaştırır.
    """

    tarih: DateLike

    bugun_duygu_skoru: float  # 0-100
    dun_duygu_skoru: float  # 0-100

    bugun_islem_sayisi: int
    dun_islem_sayisi: int

    bugun_risk_skoru: int  # 0-100
    dun_risk_skoru: int  # 0-100

    son_7_gun_duygu_skorlari: List[float]  # eski -> yeni sırayla 7 değer
    son_7_gun_islem_sayilari: List[int]  # eski -> yeni sırayla 7 değer

    akilli_uyarilar: SmartAlertsSonucu
    panik_tahmin: Optional[PanikTahminSonucu] = None

    def tarih_str(self) -> str:
        if isinstance(self.tarih, datetime):
            return self.tarih.date().isoformat()
        if isinstance(self.tarih, date):
            return self.tarih.isoformat()
        return str(self.tarih)


def _degisim_yuzde(yeni: float, eski: float) -> Optional[float]:
    if eski == 0:
        return None
    return ((yeni - eski) / abs(eski)) * 100.0


def _trend_verisi(son_degerler: List[float]) -> Dict[str, Any]:
    if not son_degerler:
        return {"degerler": [], "min": None, "max": None, "son": None}
    return {
        "degerler": list(son_degerler),
        "min": min(son_degerler),
        "max": max(son_degerler),
        "son": son_degerler[-1],
    }


def gunluk_rapor_json(girdi: GunlukRaporGirdi) -> Dict[str, Any]:
    """
    Günlük raporu JSON/Dict formatında döndürür.
    API katmanı bu fonksiyonun çıktısını doğrudan kullanabilir.
    """
    duygu_degisim = _degisim_yuzde(girdi.bugun_duygu_skoru, girdi.dun_duygu_skoru)
    islem_degisim = _degisim_yuzde(girdi.bugun_islem_sayisi, girdi.dun_islem_sayisi)
    risk_degisim = _degisim_yuzde(girdi.bugun_risk_skoru, girdi.dun_risk_skoru)

    return {
        "tarih": girdi.tarih_str(),
        "genel_durum": {
            "bugun_duygu_skoru": girdi.bugun_duygu_skoru,
            "dun_duygu_skoru": girdi.dun_duygu_skoru,
            "duygu_degisim_yuzde": duygu_degisim,
            "bugun_islem_sayisi": girdi.bugun_islem_sayisi,
            "dun_islem_sayisi": girdi.dun_islem_sayisi,
            "islem_degisim_yuzde": islem_degisim,
            "bugun_risk_skoru": girdi.bugun_risk_skoru,
            "dun_risk_skoru": girdi.dun_risk_skoru,
            "risk_degisim_yuzde": risk_degisim,
        },
        "trendler": {
            "son_7_gun_duygu": _trend_verisi(girdi.son_7_gun_duygu_skorlari),
            "son_7_gun_islem": _trend_verisi([float(x) for x in girdi.son_7_gun_islem_sayilari]),
        },
        "uyarilar": girdi.akilli_uyarilar.to_dict(),
        "panik_tahmin": girdi.panik_tahmin.to_dict() if girdi.panik_tahmin else None,
        "tavsiyeler": _gunluk_tavsiye_olustur(girdi),
    }


def _gunluk_tavsiye_olustur(girdi: GunlukRaporGirdi) -> Dict[str, str]:
    """
    Günlük bağlamda kısa, davranışsal odaklı tavsiyeler üretir.
    """
    genel = []

    if girdi.bugun_duygu_skoru < 30:
        genel.append(
            "Bugün duygu skorunuz oldukça düşük. Karar süreçlerinizi yavaşlatmanız ve yeni işlem açmadan önce mola vermeniz faydalı olabilir."
        )
    elif girdi.bugun_duygu_skoru > 70:
        genel.append(
            "Bugün oldukça pozitif hissediyorsunuz. Aşırı özgüvenden kaçınmak için işlemlerinizde ek kontrol adımları kullanmanız yararlı olabilir."
        )

    if girdi.bugun_islem_sayisi > 10:
        genel.append(
            "Gün içindeki işlem sayınız yüksek. İşlem frekansınızı planladığınız strateji ile uyumlu seviyede tutmaya çalışın."
        )

    if girdi.bugun_risk_skoru > 80:
        genel.append(
            "Portföy risk seviyeniz bugün çok yüksek. Pozisyon boyutlarını ve yoğunlaşmayı gözden geçirmek için zaman ayırmanız önemli."
        )

    if not genel:
        genel.append(
            "Genel görünüm dengeli. Mevcut planınızı koruyup, sonuçlarınızı periyodik olarak gözden geçirmeniz yeterli görünüyor."
        )

    return {
        "genel": " ".join(genel),
    }


# --- Konsol Çıktısı ---


def yazdir_gunluk_rapor_konsol(girdi: GunlukRaporGirdi) -> None:
    """
    Günlük raporu renklendirilmiş konsol çıktısı olarak yazar.
    ANSI kodları destekleyen terminallerde renkli görünür.
    """
    rapor = gunluk_rapor_json(girdi)

    reset = "\033[0m"
    bold = "\033[1m"
    green = "\033[92m"
    yellow = "\033[93m"
    red = "\033[91m"

    print("=" * 80)
    print(f"{bold}GÜNLÜK DAVRANIŞSAL RAPOR - {rapor['tarih']}{reset}")
    print("-" * 80)

    gd = rapor["genel_durum"]
    print(f"{bold}Genel Durum:{reset}")
    print(
        f"  Duygu skoru (dün → bugün): {gd['dun_duygu_skoru']:.1f} → {gd['bugun_duygu_skoru']:.1f} "
        f"({gd['duygu_degisim_yuzde']:.1f}% değişim)" if gd["duygu_degisim_yuzde"] is not None else ""
    )
    print(
        f"  İşlem sayısı (dün → bugün): {gd['dun_islem_sayisi']} → {gd['bugun_islem_sayisi']} "
        f"({gd['islem_degisim_yuzde']:.1f}% değişim)" if gd["islem_degisim_yuzde"] is not None else ""
    )
    print(
        f"  Risk skoru (dün → bugün): {gd['dun_risk_skoru']} → {gd['bugun_risk_skoru']} "
        f"({gd['risk_degisim_yuzde']:.1f}% değişim)" if gd["risk_degisim_yuzde"] is not None else ""
    )

    print("\n" + f"{bold}Trendler (son 7 gün):{reset}")
    trend_duygu = rapor["trendler"]["son_7_gun_duygu"]
    trend_islem = rapor["trendler"]["son_7_gun_islem"]
    print(f"  Duygu skorları: {trend_duygu['degerler']}")
    print(f"  İşlem sayıları: {trend_islem['degerler']}")

    # Uyarılar
    print("\n" + f"{bold}Uyarılar:{reset}")
    uyarilar = rapor["uyarilar"]["uyarilar"]
    if not uyarilar:
        print(f"  {green}Aktif uyarı yok.{reset}")
    else:
        for u in uyarilar:
            renk = yellow if u["seviye"] in ("DIKKAT", "UYARI") else red
            print(f"  {renk}[{u['seviye']}] {u['tip']}: {u['mesaj']} (skor: {u['skor']}){reset}")

    # Panik tahmin
    if rapor["panik_tahmin"]:
        pt = rapor["panik_tahmin"]
        renk = red if pt["risk_seviyesi"] in ("yüksek", "kritik") else yellow
        print("\n" + f"{bold}Panik Satış Riski:{reset}")
        print(
            f"  {renk}Skor: {pt['panik_risk_skoru']} - Seviye: {pt['risk_seviyesi']}{reset}"
        )
        print(f"  Tetikleyiciler: {', '.join(pt['tetikleyiciler'])}")
        print(f"  Tavsiye: {pt['tavsiye']}")

    # Tavsiyeler
    print("\n" + f"{bold}Günlük Tavsiyeler:{reset}")
    print("  " + rapor["tavsiyeler"]["genel"])

    print("=" * 80)


# --- PDF Çıktısı ---

# fpdf latin-1 kullanır; Türkçe karakter ve emoji desteklemez.
# PDF'e yazmadan önce metni latin-1 uyumlu hale getiriyoruz.
_TR_TRANS = str.maketrans(
    "şğüöçıİŞĞÜÖÇ",
    "sgouciISGUOC",
)


def _pdf_safe_metin(metin: str) -> str:
    """Türkçe karakterleri ve emojileri latin-1 uyumlu hale getirir."""
    if not metin:
        return ""
    # Emojileri kaldır
    for emoji in ("🚨", "🔴", "⚠️", "🟡", "🟠"):
        metin = metin.replace(emoji, "")
    return metin.translate(_TR_TRANS).strip()


def gunluk_rapor_pdf_uret(girdi: GunlukRaporGirdi, dosya_yolu: str) -> None:
    """
    Günlük raporu basit bir PDF olarak üretir.
    fpdf yüklü değilse, açıklayıcı bir hata fırlatır.
    """
    if FPDF is None:
        raise RuntimeError(
            "PDF raporu oluşturmak için 'fpdf' paketinin kurulu olması gerekir. "
            "Lütfen `pip install fpdf` komutunu çalıştırın."
        )

    rapor = gunluk_rapor_json(girdi)
    gd = rapor["genel_durum"]
    trend_duygu = rapor["trendler"]["son_7_gun_duygu"]
    trend_islem = rapor["trendler"]["son_7_gun_islem"]
    uyarilar = rapor["uyarilar"]["uyarilar"]
    pt = rapor["panik_tahmin"]
    tavsiyeler = rapor["tavsiyeler"]

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, _pdf_safe_metin(f"Gunluk Davranissal Rapor - {rapor['tarih']}"), ln=True)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, _pdf_safe_metin("Genel Durum"), ln=True)
    pdf.set_font("Arial", "", 11)
    pdf.multi_cell(
        0,
        6,
        txt=_pdf_safe_metin(
            f"Duygu skoru (dun -> bugun): {gd['dun_duygu_skoru']:.1f} -> {gd['bugun_duygu_skoru']:.1f}\n"
            f"Islem sayisi (dun -> bugun): {gd['dun_islem_sayisi']} -> {gd['bugun_islem_sayisi']}\n"
            f"Risk skoru (dun -> bugun): {gd['dun_risk_skoru']} -> {gd['bugun_risk_skoru']}"
        ),
    )

    pdf.ln(2)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, _pdf_safe_metin("Trendler (Son 7 Gun)"), ln=True)
    pdf.set_font("Arial", "", 11)
    pdf.multi_cell(
        0,
        6,
        txt=_pdf_safe_metin(
            f"Duygu skorlari: {trend_duygu['degerler']}\n"
            f"Islem sayilari: {trend_islem['degerler']}"
        ),
    )

    pdf.ln(2)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, _pdf_safe_metin("Uyarilar"), ln=True)
    pdf.set_font("Arial", "", 11)
    if not uyarilar:
        pdf.cell(0, 6, _pdf_safe_metin("Aktif uyari yok."), ln=True)
    else:
        for u in uyarilar:
            pdf.multi_cell(
                0,
                6,
                txt=_pdf_safe_metin(f"[{u['seviye']}] {u['tip']}: {u['mesaj']} (skor: {u['skor']})"),
            )
            pdf.ln(1)

    if pt:
        pdf.ln(2)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 8, _pdf_safe_metin("Panik Satis Riski"), ln=True)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(
            0,
            6,
            txt=_pdf_safe_metin(
                f"Skor: {pt['panik_risk_skoru']} - Seviye: {pt['risk_seviyesi']}\n"
                f"Tetikleyiciler: {', '.join(pt['tetikleyiciler'])}\n"
                f"Tavsiye: {pt['tavsiye']}"
            ),
        )

    pdf.ln(2)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, _pdf_safe_metin("Gunluk Tavsiyeler"), ln=True)
    pdf.set_font("Arial", "", 11)
    pdf.multi_cell(0, 6, txt=_pdf_safe_metin(tavsiyeler["genel"]))

    pdf.output(dosya_yolu)

