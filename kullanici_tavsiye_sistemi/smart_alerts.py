from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional


@dataclass
class SmartAlertGirdi:
    """
    Akıllı uyarı sistemi için özet günlük metrikler.

    Tüm skorlar 0-100 bandına normalize edilmelidir.
    """

    son_3_gun_duygu_skorlari: List[float]  # her gün için 0-100 duygu skoru
    bugun_duygu_skoru: float               # 0-100 (düşük = daha negatif / stresli)
    bugun_islem_sayisi: int                # bugün yapılan toplam işlem adedi
    portfoy_risk_skoru: int                # 0-100 (ör: toplam_risk_skoru)
    panik_risk_skoru: Optional[int] = None  # 0-100 (panik_tahmin.panik_risk_tahmin_et çıktısı)


@dataclass
class SmartAlert:
    seviye: str  # "DIKKAT", "UYARI", "ACIL"
    tip: str     # "duygusal_kriz", "asiri_islem", "risk_patlamasi", "panik_modu"
    mesaj: str
    skor: int    # 0-100

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SmartAlertsSonucu:
    uyarilar: List[SmartAlert]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "uyarilar": [u.to_dict() for u in self.uyarilar],
            "toplam_uyari_sayisi": len(self.uyarilar),
        }


def _ortalama_deger(degerler: List[float], varsayilan: float) -> float:
    if not degerler:
        return varsayilan
    return sum(degerler) / len(degerler)


def _seviye_belirle(skor: int) -> Optional[str]:
    """
    0-100 skoruna göre uyarı seviyesi.

    < 40  -> uyarı üretme
    40-60 -> "DIKKAT"
    60-80 -> "UYARI"
    80-100 -> "ACIL"
    """
    if skor < 40:
        return None
    if skor < 60:
        return "DIKKAT"
    if skor < 80:
        return "UYARI"
    return "ACIL"


def _duygusal_kriz_uyarisi(girdi: SmartAlertGirdi) -> Optional[SmartAlert]:
    # 3 gün üst üste duygu skoru < 30 ise tetikle
    if len(girdi.son_3_gun_duygu_skorlari) < 3:
        return None

    if not all(skor < 30 for skor in girdi.son_3_gun_duygu_skorlari[-3:]):
        return None

    ort_skor = _ortalama_deger(girdi.son_3_gun_duygu_skorlari[-3:], varsayilan=50.0)
    # Daha düşük ortalama -> daha yüksek skor
    if ort_skor <= 15:
        baz_skor = 85
    else:
        baz_skor = 70

    seviye = _seviye_belirle(baz_skor)
    if seviye is None:
        return None

    if seviye == "ACIL":
        mesaj = "⚠️ DİKKAT: 3 gündür çok streslisiniz, karar süreçlerinizi yavaşlatın ve yeni işlem açmadan önce mola verin."
    else:
        mesaj = "⚠️ DİKKAT: Son günlerde duygu skorlarınız düşük. Karar alırken ek kontrol adımları kullanmanız faydalı olabilir."

    return SmartAlert(
        seviye=seviye,
        tip="duygusal_kriz",
        mesaj=mesaj,
        skor=baz_skor,
    )


def _asiri_islem_uyarisi(girdi: SmartAlertGirdi) -> Optional[SmartAlert]:
    if girdi.bugun_islem_sayisi <= 10:
        return None

    if girdi.bugun_islem_sayisi >= 20:
        baz_skor = 85
    else:
        baz_skor = 70

    seviye = _seviye_belirle(baz_skor)
    if seviye is None:
        return None

    mesaj = f"🚨 UYARI: Bugün {girdi.bugun_islem_sayisi} işlem yaptınız. Günde 10'dan fazla işlem davranışsal riskinizi artırabilir."

    return SmartAlert(
        seviye=seviye,
        tip="asiri_islem",
        mesaj=mesaj,
        skor=baz_skor,
    )


def _risk_patlamasi_uyarisi(girdi: SmartAlertGirdi) -> Optional[SmartAlert]:
    if girdi.portfoy_risk_skoru <= 80:
        return None

    baz_skor = max(70, min(100, girdi.portfoy_risk_skoru))
    seviye = _seviye_belirle(baz_skor)
    if seviye is None:
        return None

    mesaj = (
        f"🔴 ACİL: Portföy risk seviyeniz çok yüksek (skor: {girdi.portfoy_risk_skoru}). "
        "Pozisyon boyutlarınızı ve yoğunlaşmaları gözden geçirmeniz önemli."
    )

    return SmartAlert(
        seviye=seviye,
        tip="risk_patlamasi",
        mesaj=mesaj,
        skor=baz_skor,
    )


def _panik_modu_uyarisi(girdi: SmartAlertGirdi) -> Optional[SmartAlert]:
    if girdi.panik_risk_skoru is None:
        return None

    if girdi.panik_risk_skoru <= 80:
        return None

    baz_skor = max(80, min(100, girdi.panik_risk_skoru))
    seviye = _seviye_belirle(baz_skor)
    if seviye is None:
        return None

    mesaj = (
        f"🚨 ACİL: Panik satış riski çok yüksek (skor: {girdi.panik_risk_skoru}). "
        "Bugün ve önümüzdeki birkaç gün yeni işlem açmaktan kaçınmanız önerilir."
    )

    return SmartAlert(
        seviye=seviye,
        tip="panik_modu",
        mesaj=mesaj,
        skor=baz_skor,
    )


def akilli_uyarilar_uret(girdi: SmartAlertGirdi) -> SmartAlertsSonucu:
    """
    Güncel duygu, işlem ve risk metriklerine göre akıllı uyarılar üretir.

    Dönen JSON örneği:

        {
            "uyarilar": [
                {
                    "seviye": "ACIL",
                    "tip": "panik_modu",
                    "mesaj": "Panik satış riski çok yüksek! 2 gün işlem yapmayın.",
                    "skor": 85
                }
            ],
            "toplam_uyari_sayisi": 3
        }
    """
    uyarilar: List[SmartAlert] = []

    for olusturucu in (
        _duygusal_kriz_uyarisi,
        _asiri_islem_uyarisi,
        _risk_patlamasi_uyarisi,
        _panik_modu_uyarisi,
    ):
        alert = olusturucu(girdi)
        if alert is not None:
            uyarilar.append(alert)

    return SmartAlertsSonucu(uyarilar=uyarilar)

