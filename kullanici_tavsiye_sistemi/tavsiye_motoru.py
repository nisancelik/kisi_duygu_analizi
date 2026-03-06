from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional

from .kullanici_profil import KullaniciProfil
from .duygu_analiz import BERTurkDuyguAnaliz, DuyguAnalizSonucu
from .butce_analiz import butce_analiz_et, ButceAnalizSonucu
from .davranis_analiz import davranis_analiz_et, DavranisAnalizSonucu
from .risk_analiz import risk_analiz_et, RiskAnalizSonucu
from .psikolojik_tutarlilik import (
    psikolojik_tutarlilik_hesapla,
    PsikolojikTutarlilikSonucu,
)
from .stabilite_analiz import stabilite_analiz_et, StabiliteAnalizSonucu
from .bilissel_sapma import bilissel_sapma_analiz_et, BilisselSapmaSonucu


@dataclass
class TavsiyeRaporu:
    """
    Davranışsal finans odaklı, API'ye uygun çıktı modeli.

    Metin kategorileri:
      - psikolojik_risk_uyarisi
      - davranissal_risk_uyarisi
      - portfoy_uyum_analizi
      - stratejik_gelisim_onerisi

    Skorlar:
      - toplam_skor: 0-100 (genel davranışsal sağlık)
      - psikolojik_tutarlilik_skoru: 0-100
      - stabilite_endeksi: 0-100
      - davranissal_risk_skoru: 0-100 (yüksek = daha riskli)
    """

    psikolojik_risk_uyarisi: str
    davranissal_risk_uyarisi: str
    portfoy_uyum_analizi: str
    stratejik_gelisim_onerisi: str
    toplam_skor: int
    psikolojik_tutarlilik_skoru: int
    stabilite_endeksi: int
    davranissal_risk_skoru: int

    # Detaylı analizler
    duygu_analizi: Dict[str, Any]
    butce_analizi: Dict[str, Any]
    davranis_analizi: Dict[str, Any]
    risk_analizi: Dict[str, Any]
    psikolojik_tutarlilik: Dict[str, Any]
    stabilite_analizi: Dict[str, Any]
    bilissel_sapma_analizi: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TavsiyeMotoru:
    """
    Tüm analiz modüllerini birleştirip davranışsal finans analitik raporu üretir.
    """

    def __init__(
        self,
        bert_model_path: str = "./berturk_final_model",
        duygu_analizor: Optional[BERTurkDuyguAnaliz] = None,
    ):
        self.duygu_analizor = duygu_analizor or BERTurkDuyguAnaliz(model_path=bert_model_path)
        self._profil: Optional[KullaniciProfil] = None
        self._duygu_sonuc: Optional[DuyguAnalizSonucu] = None
        self._butce_sonuc: Optional[ButceAnalizSonucu] = None
        self._davranis_sonuc: Optional[DavranisAnalizSonucu] = None
        self._risk_sonuc: Optional[RiskAnalizSonucu] = None
        self._psikolojik_tutarlilik: Optional[PsikolojikTutarlilikSonucu] = None
        self._stabilite_sonuc: Optional[StabiliteAnalizSonucu] = None
        self._bilissel_sapma_sonuc: Optional[BilisselSapmaSonucu] = None

    def girdi_al(self, profil: KullaniciProfil) -> None:
        self._profil = profil

    def analiz_yap(self) -> None:
        if self._profil is None:
            raise ValueError("Önce girdi_al() ile KullaniciProfil vermelisiniz.")

        self._duygu_sonuc = self.duygu_analizor.analiz_et(self._profil.yorumlar)
        self._butce_sonuc = butce_analiz_et(self._profil.butce)
        self._davranis_sonuc = davranis_analiz_et(self._profil.islemler)
        self._risk_sonuc = risk_analiz_et(self._profil.portfoy)

        # Davranışsal finans genişletilmiş analizler
        self._psikolojik_tutarlilik = psikolojik_tutarlilik_hesapla(
            self._duygu_sonuc,
            self._davranis_sonuc,
        )
        self._stabilite_sonuc = stabilite_analiz_et(
            self._duygu_sonuc,
            self._davranis_sonuc,
            self._profil,
        )
        self._bilissel_sapma_sonuc = bilissel_sapma_analiz_et(
            self._duygu_sonuc,
            self._davranis_sonuc,
            self._risk_sonuc,
            self._butce_sonuc,
        )

    # --- Yeni tavsiye kategorileri ---

    def _psikolojik_risk_uyarisi(self) -> str:
        ds = self._duygu_sonuc
        pt = self._psikolojik_tutarlilik
        if not (ds and pt):
            return "Psikolojik risk değerlendirmesi için veri yetersiz."

        if ds.negatif_yuzde > 60 and pt.tutarlilik_skoru < 40:
            return (
                "Yoğun negatif duygu ve tutarsız işlem davranışları gözleniyor. "
                "Karar almadan önce mola vermeniz ve duygusal baskı altında işlem kararı vermekten kaçınmanız önemli."
            )
        if ds.pozitif_yuzde > 65 and pt.tutarlilik_skoru < 50:
            return (
                "Genel ruh haliniz oldukça pozitif; bu durum zaman zaman aşırı özgüvene dönüşebilir. "
                "Özellikle hızlı karar verdiğiniz dönemlerde ek kontrol adımları eklemeniz faydalı olabilir."
            )
        if pt.tutarlilik_skoru >= 75:
            return (
                "Ruh haliniz ile yatırım davranışınız genel olarak uyumlu. "
                "Bu dengeyi korumak için, karar süreçlerinizi mümkün olduğunca planlı ve kurallı tutmaya devam edin."
            )
        return (
            "Psikolojik durumunuz ile yatırım davranışlarınız arasında zaman zaman dalgalanmalar olabiliyor. "
            "Özellikle stresli veya aşırı iyimser olduğunuz dönemlerde, işlem kararlarını ikinci kez gözden geçirmeniz yararlı olur."
        )

    def _davranissal_risk_uyarisi(self) -> str:
        dav = self._davranis_sonuc
        bs = self._bilissel_sapma_sonuc
        if not (dav and bs):
            return "Davranışsal risk analizi için veri yetersiz."

        if bs.davranissal_risk_skoru >= 70:
            return (
                "Davranışsal risk düzeyiniz yüksek. Sık işlem, panik satış veya aşırı risk alma eğilimleri; "
                "planlı stratejilerinizin önüne geçebilir. İşlem sayınızı ve karar hızınızı sınırlayan kurallar tanımlamanız faydalı olur."
            )
        if dav.islem_sikligi == "günlük" or dav.panik_satis_var:
            return (
                "Aktif ve zaman zaman duygusal tepkiler içeren bir işlem davranışı gözleniyor. "
                "İşlem öncesi kontrol listeleri ve zarar-kes/kar-al seviyelerini önceden tanımlamak, davranışsal riskinizi azaltabilir."
            )
        if bs.tespit_edilen_sapmalar:
            return (
                "Bazı bilişsel sapmalar ("
                + ", ".join(bs.tespit_edilen_sapmalar)
                + ") gözleniyor. Bu eğilimleri fark etmek ve sistematik kurallar kullanmak, "
                "uzun vadeli performansınızı destekleyecektir."
            )
        return (
            "Davranışsal risk düzeyiniz kontrollü görünüyor. Yine de piyasa koşulları değiştikçe karar süreçlerinizi "
            "düzenli aralıklarla gözden geçirmeniz faydalıdır."
        )

    def _portfoy_uyum_analizi(self) -> str:
        bs = self._butce_sonuc
        rs = self._risk_sonuc
        pt = self._psikolojik_tutarlilik
        stab = self._stabilite_sonuc

        if not (bs and rs and pt and stab):
            return "Portföy uyum analizi için veri yetersiz."

        if bs.seviye == "düşük" and rs.risk_seviyesi == "yüksek":
            return (
                "Mevcut risk düzeyi, bütçe büyüklüğünüzle karşılaştırıldığında yüksek görünüyor. "
                "Özellikle kısa vadeli ve yüksek oynaklığa sahip pozisyonların bütçeniz üzerindeki etkisini dikkatle izlemeniz önemli."
            )
        if bs.seviye == "yüksek" and rs.risk_seviyesi in ("düşük", "orta") and stab.stabilite_endeksi >= 70:
            return (
                "Bütçeniz, portföy risk profiliniz ve genel stabilite düzeyiniz birbiriyle uyumlu görünüyor. "
                "Bu uyumu koruyarak, dönemsel dengeleme (rebalancing) ile hedeflerinize odaklanabilirsiniz."
            )
        return (
            "Portföyünüzün risk seviyesi, bütçeniz ve davranışsal profilinizle birlikte değerlendirildiğinde orta düzeyde bir uyum gösteriyor. "
            "Risk yoğunluğunu ve pozisyon dağılımını periyodik olarak gözden geçirmeniz, olası dengesizlikleri erken fark etmenize yardımcı olur."
        )

    def _stratejik_gelisim_onerisi(self) -> str:
        dav = self._davranis_sonuc
        stab = self._stabilite_sonuc
        bs = self._bilissel_sapma_sonuc
        butce = self._butce_sonuc

        if not (dav and stab and bs and butce):
            return "Stratejik gelişim önerileri için veri yetersiz."

        parcalar = []

        if stab.stabilite_endeksi < 50:
            parcalar.append(
                "Karar süreçlerinizi daha öngörülebilir hale getirmek için, belirli zaman aralıklarında gözden geçirme "
                "ve sabit bir karar alma takvimi kullanmayı değerlendirebilirsiniz."
            )
        if dav.islem_sikligi == "günlük":
            parcalar.append(
                "İşlem sıklığınızı, belirlediğiniz strateji ile uyumlu olacak şekilde kademeli olarak azaltmak; "
                "daha uzun vadeli odaklanmanıza yardımcı olabilir."
            )
        if dav.panik_satis_var:
            parcalar.append(
                "Zarar-kes ve hedef kâr seviyelerini işlem öncesinde tanımlayıp, bu seviyelere ulaşıldığında duygusal "
                "tepkilerden bağımsız kalmaya çalışmak, panik etkisini azaltabilir."
            )
        if "Overconfidence" in bs.tespit_edilen_sapmalar:
            parcalar.append(
                "Karar öncesi alternatif senaryoları da değerlendiren kısa bir kontrol listesi kullanmak, "
                "aşırı özgüvenin etkisini sınırlamaya yardımcı olabilir."
            )
        if "Loss Aversion" in bs.tespit_edilen_sapmalar:
            parcalar.append(
                "Zarar yazmaktan kaçınmak yerine, önceden tanımlı risk limitlerine göre pozisyon kapatma pratiklerini "
                "geliştirmek; sermaye korunumu açısından daha sağlıklı olabilir."
            )
        if butce.seviye == "düşük":
            parcalar.append(
                "Bütçenizi korumak için, yatırım kararlarını günlük bütçe baskısından ayrı bir çerçevede ele almanız "
                "ve düzenli tasarruflarla yatırım kapasitenizi zaman içinde artırmayı hedeflemeniz yararlı olabilir."
            )
        if not parcalar:
            parcalar.append(
                "Mevcut yaklaşımınızı, yazılı bir yatırım planı ve belirgin hedeflerle destekleyerek; "
                "periyodik olarak sonuçlarınızı gözden geçirmeniz, davranışsal istikrarınızı güçlendirebilir."
            )

        return " ".join(parcalar)

    def _toplam_skor_hesapla(self) -> int:
        """
        0-100 arası genel davranışsal sağlık skoru.
        0 = çok riskli / sağlıksız, 100 = çok istikrarlı / sağlıklı yatırım profili.

        Formül:
          toplam_skor =
            (butce_skoru * 0.2) +
            (disiplin_skoru * 0.2) +
            ((100 - toplam_risk_skoru) * 0.2) +
            (tutarlilik_skoru * 0.2) +
            (stabilite_endeksi * 0.2)
        """
        bs = self._butce_sonuc
        dav = self._davranis_sonuc
        rs = self._risk_sonuc
        pt = self._psikolojik_tutarlilik
        stab = self._stabilite_sonuc

        if not (bs and dav and rs and pt and stab):
            return 50

        butce_skoru = bs.skor
        disiplin_skoru = dav.disiplin_skoru
        risk_ters_skoru = 100 - rs.toplam_risk_skoru
        tutarlilik_skoru = pt.tutarlilik_skoru
        stabilite_endeksi = stab.stabilite_endeksi

        toplam = (
            butce_skoru * 0.2
            + disiplin_skoru * 0.2
            + risk_ters_skoru * 0.2
            + tutarlilik_skoru * 0.2
            + stabilite_endeksi * 0.2
        )
        return int(round(toplam))

    def tavsiye_uret(self) -> TavsiyeRaporu:
        if any(
            x is None
            for x in (
                self._duygu_sonuc,
                self._butce_sonuc,
                self._davranis_sonuc,
                self._risk_sonuc,
                self._psikolojik_tutarlilik,
                self._stabilite_sonuc,
                self._bilissel_sapma_sonuc,
            )
        ):
            raise ValueError("Önce analiz_yap() çağrılmalı.")

        psikolojik_risk = self._psikolojik_risk_uyarisi()
        davranissal_risk = self._davranissal_risk_uyarisi()
        portfoy_uyum = self._portfoy_uyum_analizi()
        stratejik_gelisim = self._stratejik_gelisim_onerisi()
        toplam_skor = self._toplam_skor_hesapla()

        return TavsiyeRaporu(
            psikolojik_risk_uyarisi=psikolojik_risk,
            davranissal_risk_uyarisi=davranissal_risk,
            portfoy_uyum_analizi=portfoy_uyum,
            stratejik_gelisim_onerisi=stratejik_gelisim,
            toplam_skor=toplam_skor,
            psikolojik_tutarlilik_skoru=self._psikolojik_tutarlilik.tutarlilik_skoru,
            stabilite_endeksi=self._stabilite_sonuc.stabilite_endeksi,
            davranissal_risk_skoru=self._bilissel_sapma_sonuc.davranissal_risk_skoru,
            duygu_analizi={
                "pozitif_yuzde": self._duygu_sonuc.pozitif_yuzde,
                "negatif_yuzde": self._duygu_sonuc.negatif_yuzde,
                "notr_yuzde": self._duygu_sonuc.notr_yuzde,
                "ortalama_puan": self._duygu_sonuc.ortalama_puan,
            },
            butce_analizi={
                "seviye": self._butce_sonuc.seviye,
                "skor": self._butce_sonuc.skor,
                "mesaj": self._butce_sonuc.mesaj,
            },
            davranis_analizi={
                "islem_sikligi": self._davranis_sonuc.islem_sikligi,
                "ort_gunluk_islem": self._davranis_sonuc.ort_gunluk_islem,
                "panik_satis_var": self._davranis_sonuc.panik_satis_var,
                "disiplin_skoru": self._davranis_sonuc.disiplin_skoru,
                "mesaj": self._davranis_sonuc.mesaj,
            },
            risk_analizi={
                "risk_seviyesi": self._risk_sonuc.risk_seviyesi,
                "volatilite_skoru": self._risk_sonuc.volatilite_skoru,
                "cesitlendirme_skoru": self._risk_sonuc.cesitlendirme_skoru,
                "toplam_risk_skoru": self._risk_sonuc.toplam_risk_skoru,
                "mesaj": self._risk_sonuc.mesaj,
            },
            psikolojik_tutarlilik={
                "tutarlilik_skoru": self._psikolojik_tutarlilik.tutarlilik_skoru,
                "mesaj": self._psikolojik_tutarlilik.mesaj,
            },
            stabilite_analizi={
                "stabilite_endeksi": self._stabilite_sonuc.stabilite_endeksi,
                "duygu_dalgalanma_skoru": self._stabilite_sonuc.duygu_dalgalanma_skoru,
                "islem_frekans_skoru": self._stabilite_sonuc.islem_frekans_skoru,
                "panik_satis_etkisi": self._stabilite_sonuc.panik_satis_etkisi,
                "portfoy_degisim_skoru": self._stabilite_sonuc.portfoy_degisim_skoru,
                "mesaj": self._stabilite_sonuc.mesaj,
            },
            bilissel_sapma_analizi={
                "tespit_edilen_sapmalar": self._bilissel_sapma_sonuc.tespit_edilen_sapmalar,
                "davranissal_risk_skoru": self._bilissel_sapma_sonuc.davranissal_risk_skoru,
                "mesaj": self._bilissel_sapma_sonuc.mesaj,
            },
        )


