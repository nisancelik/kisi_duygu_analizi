from dataclasses import dataclass
from typing import List

from .duygu_analiz import DuyguAnalizSonucu
from .davranis_analiz import DavranisAnalizSonucu
from .risk_analiz import RiskAnalizSonucu
from .butce_analiz import ButceAnalizSonucu


@dataclass
class BilisselSapmaSonucu:
    """
    Kullanıcının davranışlarında gözlenen temel bilişsel sapmalar.

    - tespit_edilen_sapmalar: ["Overconfidence", "Panic Selling", ...]
    - davranissal_risk_skoru: 0-100, yüksek değer = daha yüksek davranışsal risk
    - mesaj: genel yorum
    """

    tespit_edilen_sapmalar: List[str]
    davranissal_risk_skoru: int
    mesaj: str


def bilissel_sapma_analiz_et(
    duygu: DuyguAnalizSonucu,
    davranis: DavranisAnalizSonucu,
    risk: RiskAnalizSonucu,
    butce: ButceAnalizSonucu,
) -> BilisselSapmaSonucu:
    """
    Davranışsal finans literatüründeki bazı temel sapmaları kaba kurallarla işaretler:

      - Overconfidence (Aşırı özgüven)
      - Panic Selling
      - Loss Aversion
      - Aşırı Risk Alma
    """
    sapmalar: List[str] = []
    risk_skor = 20  # taban risk

    # Overconfidence: çok pozitif duygu + sık işlem + en az orta/yüksek risk profili
    if (
        duygu.pozitif_yuzde > 65
        and davranis.islem_sikligi in ("günlük", "haftalık")
        and risk.risk_seviyesi in ("orta", "yüksek")
    ):
        sapmalar.append("Overconfidence")
        risk_skor += 25

    # Panic Selling: panik satış davranışları veya yoğun negatif duygu + sık işlem
    if davranis.panik_satis_var or (
        duygu.negatif_yuzde > 60 and davranis.islem_sikligi in ("günlük", "haftalık")
    ):
        sapmalar.append("Panic Selling")
        risk_skor += 25

    # Loss Aversion: yüksek/orta riskli portföy + yüksek negatif duygu + düşük/orta frekans
    if (
        duygu.negatif_yuzde > 55
        and risk.risk_seviyesi in ("orta", "yüksek")
        and davranis.islem_sikligi in ("seyrek", "aylık")
    ):
        sapmalar.append("Loss Aversion")
        risk_skor += 20

    # Aşırı Risk Alma: toplam risk skoru yüksek + bütçe düşük/orta + sık işlem
    if (
        risk.toplam_risk_skoru > 70
        and butce.seviye in ("düşük", "orta")
        and davranis.islem_sikligi in ("günlük", "haftalık")
    ):
        sapmalar.append("Aşırı Risk Alma")
        risk_skor += 25

    if not sapmalar:
        risk_skor = 15

    risk_skor = max(0, min(100, risk_skor))

    if not sapmalar:
        mesaj = (
            "Belirgin bir bilişsel sapma paterni tespit edilmedi. Yine de dönemsel olarak karar süreçlerinizi "
            "gözden geçirmeniz ve yazılı yatırım kuralları kullanmanız faydalı olacaktır."
        )
    else:
        mesaj = (
            "Bazı davranışsal sapmalar gözleniyor: "
            + ", ".join(sapmalar)
            + ". Bu eğilimleri fark etmek ve karar süreçlerinizi daha sistematik hale getirmek, uzun vadeli sonuçlarınızı "
            "iyileştirebilir."
        )

    return BilisselSapmaSonucu(
        tespit_edilen_sapmalar=sapmalar,
        davranissal_risk_skoru=risk_skor,
        mesaj=mesaj,
    )

