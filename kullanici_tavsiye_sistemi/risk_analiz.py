from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class RiskAnalizSonucu:
    risk_seviyesi: str  # "düşük", "orta", "yüksek"
    volatilite_skoru: int  # 0-100
    cesitlendirme_skoru: int  # 0-100
    toplam_risk_skoru: int  # 0-100, 0 = çok güvenli, 100 = çok riskli
    mesaj: str


def _hesapla_cesitlendirme_skoru(portfoy: Dict[str, Any]) -> int:
    adet = len(portfoy)
    if adet == 0:
        return 0
    if adet == 1:
        return 20
    if adet == 2:
        return 40
    if adet <= 4:
        return 60
    if adet <= 8:
        return 80
    return 95


def _hesapla_volatilite_skoru(portfoy: Dict[str, Any]) -> int:
    """
    Portföydeki her enstrümanın "risk" alanına göre ağırlıklı volatilite hesaplar.

    Beklenen alan:
      portfoy = {
        "HISSE1": {"miktar": 100, "risk": 1},
        "HISSE2": {"miktar": 50, "risk": 3},
      }
    risk: 1=düşük, 2=orta, 3=yüksek volatilite
    """
    if not portfoy:
        return 0

    toplam_miktar = 0.0
    toplam_risk = 0.0
    for _, info in portfoy.items():
        miktar = float(info.get("miktar", 1.0))
        risk = int(info.get("risk", 2))  # default orta
        toplam_miktar += miktar
        toplam_risk += miktar * risk

    if toplam_miktar == 0:
        return 50

    ort_risk = toplam_risk / toplam_miktar  # 1-3 arası

    # 1 -> 20, 2 -> 60, 3 -> 90 gibi ölçekleyelim
    if ort_risk <= 1.3:
        return 20
    if ort_risk <= 2.0:
        return 60
    return 90


def risk_analiz_et(portfoy: Dict[str, Any]) -> RiskAnalizSonucu:
    if not portfoy:
        return RiskAnalizSonucu(
            risk_seviyesi="bilinmiyor",
            volatilite_skoru=0,
            cesitlendirme_skoru=0,
            toplam_risk_skoru=50,
            mesaj="Portföy bilgisi bulunamadı. Risk analizi sınırlı.",
        )

    cesitlendirme_skoru = _hesapla_cesitlendirme_skoru(portfoy)
    volatilite_skoru = _hesapla_volatilite_skoru(portfoy)

    # Toplam risk skoru: yüksek volatilite ve düşük çeşitlendirme = yüksek risk
    # Burada çeşitlendirme yüksek ise riski azaltıcı etki yapsın.
    # Formül kaba ama yorumlanabilir: risk = volatilite - (çeşitlendirme / 2)
    toplam_risk = volatilite_skoru - int(cesitlendirme_skoru / 2)
    toplam_risk = max(0, min(100, toplam_risk))

    if toplam_risk < 35:
        risk_seviyesi = "düşük"
        mesaj = "Portföyünüz genel olarak defansif ve dengeli görünüyor. Risk seviyeniz kontrollü."
    elif toplam_risk < 70:
        risk_seviyesi = "orta"
        mesaj = "Portföyünüzde hem defansif hem de riskli enstrümanlar var. Dağılımı takip etmeniz önemli."
    else:
        risk_seviyesi = "yüksek"
        mesaj = "Portföyünüz yüksek volatilite içeriyor. Özellikle kaldıraç ve yoğunlaşma risklerine dikkat edin."

    return RiskAnalizSonucu(
        risk_seviyesi=risk_seviyesi,
        volatilite_skoru=volatilite_skoru,
        cesitlendirme_skoru=cesitlendirme_skoru,
        toplam_risk_skoru=toplam_risk,
        mesaj=mesaj,
    )

