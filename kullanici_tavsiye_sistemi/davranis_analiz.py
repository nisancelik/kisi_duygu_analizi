from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Any


@dataclass
class DavranisAnalizSonucu:
    islem_sikligi: str  # "günlük", "haftalık", "aylık", "seyrek"
    ort_gunluk_islem: float
    panik_satis_var: bool
    disiplin_skoru: int  # 0-100
    mesaj: str


def _parse_tarih(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d.%m.%Y"):
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
    return None


def davranis_analiz_et(islemler: List[Dict[str, Any]]) -> DavranisAnalizSonucu:
    """
    Kullanıcının işlem geçmişine göre davranışsal metrikler üretir.

    Beklenen işlem sözlüğü alanları (esnek):
      {
        "tarih": "2025-01-01",
        "hisse": "XU100",
        "islem": "AL" veya "SAT",
        "adet": 100,
        "fiyat": 10.5
      }
    """
    if not islemler:
        return DavranisAnalizSonucu(
            islem_sikligi="bilinmiyor",
            ort_gunluk_islem=0.0,
            panik_satis_var=False,
            disiplin_skoru=50,
            mesaj="İşlem geçmişi bulunamadı, davranış analizi sınırlı.",
        )

    # Tarihleri çıkar
    tarihler = [_parse_tarih(tx.get("tarih")) for tx in islemler]
    tarihler = [t for t in tarihler if t is not None]
    if len(tarihler) < 2:
        gun_sayisi = 1
    else:
        gun_sayisi = max(1, (max(tarihler) - min(tarihler)).days)

    toplam_islem = len(islemler)
    ort_gunluk_islem = toplam_islem / gun_sayisi if gun_sayisi > 0 else toplam_islem

    # İşlem sıklığı kategorisi
    if ort_gunluk_islem >= 1.0:
        islem_sikligi = "günlük"
    elif ort_gunluk_islem >= 0.2:
        islem_sikligi = "haftalık"
    elif ort_gunluk_islem >= 0.05:
        islem_sikligi = "aylık"
    else:
        islem_sikligi = "seyrek"

    # Panik satış tespiti:
    # Kısa süre içinde AL -> zararına SAT
    panik_satis_var = False
    alislar: Dict[str, List[Dict[str, Any]]] = {}
    for tx in islemler:
        hisse = str(tx.get("hisse", "")).upper()
        islem = str(tx.get("islem", "")).upper()
        tarih = _parse_tarih(tx.get("tarih"))
        fiyat = float(tx.get("fiyat", 0.0))
        if islem == "AL":
            alislar.setdefault(hisse, []).append({"tarih": tarih, "fiyat": fiyat})
        elif islem == "SAT" and hisse in alislar:
            for alis in alislar[hisse]:
                if not alis["tarih"] or not tarih:
                    continue
                gun_farki = (tarih - alis["tarih"]).days
                if gun_farki <= 5 and fiyat < alis["fiyat"] * 0.97:
                    panik_satis_var = True
                    break
        if panik_satis_var:
            break

    # Disiplin skoru: Daha az panik, daha düşük frekans, daha uzun vade = yüksek skor
    disiplin_skoru = 70

    if islem_sikligi == "günlük":
        disiplin_skoru -= 20
    elif islem_sikligi == "haftalık":
        disiplin_skoru -= 10
    elif islem_sikligi == "seyrek":
        disiplin_skoru += 5

    if panik_satis_var:
        disiplin_skoru -= 20

    disiplin_skoru = max(0, min(100, disiplin_skoru))

    if panik_satis_var and islem_sikligi == "günlük":
        mesaj = "Yoğun ve duygusal işlemler gözleniyor. Daha planlı ve kurallı bir strateji belirlemeniz faydalı olur."
    elif panik_satis_var:
        mesaj = "Bazı panik satış davranışları tespit edildi. Zarar-kes ve hedef kâr seviyelerini önceden belirlemeniz önerilir."
    elif islem_sikligi in ("günlük", "haftalık"):
        mesaj = "Aktif bir işlemcisin. Net strateji ve risk yönetimi kurallarıyla devam etmen önemli."
    else:
        mesaj = "Sakin ve daha az frekanslı işlemler yapıyorsunuz. Bu, uzun vadeli bakış açısını destekler."

    return DavranisAnalizSonucu(
        islem_sikligi=islem_sikligi,
        ort_gunluk_islem=round(ort_gunluk_islem, 2),
        panik_satis_var=panik_satis_var,
        disiplin_skoru=disiplin_skoru,
        mesaj=mesaj,
    )

