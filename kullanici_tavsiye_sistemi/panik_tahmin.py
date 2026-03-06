from dataclasses import dataclass
from typing import List, Dict, Any


@dataclass
class PanikTahminGirdi:
    """
    Panik satış riskini tahmin etmek için özet metrikler.

    Tüm skorlar 0-100 arası olacak şekilde normalize edilmelidir.

    - son_3_gun_duygu_skorlari: Son 3 güne ait günlük duygu skorları (0-100).
      Düşük değerler daha negatif / stresli duyguyu temsil eder.
    - gunluk_islem_sayisi: Bugünkü toplam işlem adedi.
    - son_7_gun_panik_satis_sayisi: Son 7 günde tespit edilen panik satış sayısı.
    - portfoy_risk_skoru: Portföy risk skoru (ör: RiskAnalizSonucu.toplam_risk_skoru).
    """

    son_3_gun_duygu_skorlari: List[float]
    gunluk_islem_sayisi: int
    son_7_gun_panik_satis_sayisi: int
    portfoy_risk_skoru: int


@dataclass
class PanikTahminSonucu:
    panik_risk_skoru: int
    risk_seviyesi: str  # "düşük", "orta", "yüksek", "kritik"
    tetikleyiciler: List[str]
    tavsiye: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "panik_risk_skoru": self.panik_risk_skoru,
            "risk_seviyesi": self.risk_seviyesi,
            "tetikleyiciler": self.tetikleyiciler,
            "tavsiye": self.tavsiye,
        }


def _ortalama_duygu_skoru(son_3_gun_duygu_skorlari: List[float]) -> float:
    if not son_3_gun_duygu_skorlari:
        return 50.0
    return sum(son_3_gun_duygu_skorlari) / len(son_3_gun_duygu_skorlari)


def _hesapla_panik_risk_skoru(girdi: PanikTahminGirdi) -> int:
    """
    Kullanıcının panik satış yapma eğilimi için 0-100 arası skor döndürür.

    Formül (isteğe göre ayarlanabilir):

        panik_risk = (
            (100 - duygu_skoru) * 0.3 +
            (islem_yogunlugu / 10 * 100) * 0.3 +
            (panik_satis_sayisi * 20) * 0.2 +
            portfoy_risk_skoru * 0.2
        )
    """
    duygu_skoru = _ortalama_duygu_skoru(girdi.son_3_gun_duygu_skorlari)

    # Duygu: düşük skor = daha yüksek panik riski
    duygu_bileseni = (100 - max(0.0, min(100.0, duygu_skoru))) * 0.3

    # İşlem yoğunluğu: 0-10 işlem aralığını 0-100 bandına ölçekle
    islem_yogunlugu_norm = min(girdi.gunluk_islem_sayisi / 10.0, 1.0) * 100
    islem_bileseni = islem_yogunlugu_norm * 0.3

    # Panik satış sayısı: her panik satış risk skoruna +20 katkı sağlasın, makul bir üst sınıra kıralım
    panik_bileseni = min(girdi.son_7_gun_panik_satis_sayisi * 20, 100) * 0.2

    # Portföy riski: doğrudan 0-100 bandında
    portfoy_bileseni = max(0, min(100, girdi.portfoy_risk_skoru)) * 0.2

    panik_risk = duygu_bileseni + islem_bileseni + panik_bileseni + portfoy_bileseni
    return int(round(max(0.0, min(100.0, panik_risk))))


def _risk_seviyesi_belirle(panik_risk_skoru: int) -> str:
    if panik_risk_skoru < 30:
        return "düşük"
    if panik_risk_skoru < 60:
        return "orta"
    if panik_risk_skoru < 80:
        return "yüksek"
    return "kritik"


def _tetikleyicileri_olustur(girdi: PanikTahminGirdi, duygu_skoru: float) -> List[str]:
    tetikleyiciler: List[str] = []

    if duygu_skoru < 30:
        tetikleyiciler.append("Son 3 günde ortalama duygu skoru çok düşük (yüksek stres).")
    if girdi.gunluk_islem_sayisi > 5:
        tetikleyiciler.append(f"Günlük işlem adedi çok yüksek ({girdi.gunluk_islem_sayisi}).")
    if girdi.son_7_gun_panik_satis_sayisi >= 2:
        tetikleyiciler.append(f"Son 7 günde {girdi.son_7_gun_panik_satis_sayisi} panik satış tespit edildi.")
    if girdi.portfoy_risk_skoru > 70:
        tetikleyiciler.append(f"Portföy risk skoru yüksek ({girdi.portfoy_risk_skoru}).")

    return tetikleyiciler


def _tavsiye_olustur(risk_seviyesi: str, tetikleyiciler: List[str]) -> str:
    if risk_seviyesi == "düşük":
        return (
            "Panik satış riski düşük seviyede görünüyor. Mevcut planınıza sadık kalıp, karar süreçlerinizi "
            "yazılı kurallarla desteklemeniz yeterli olacaktır."
        )
    if risk_seviyesi == "orta":
        return (
            "Panik satış riskiniz orta seviyede. Özellikle stresli dönemlerde işlem sayınızı sınırlamak ve "
            "zarar-kes/kar-al seviyelerini önceden belirlemek davranışsal riskinizi azaltabilir."
        )
    if risk_seviyesi == "yüksek":
        return (
            "Panik satış riskiniz yüksek. Bugün yeni işlem açmadan önce mevcut pozisyonlarınızı ve risk limitlerinizi "
            "gözden geçirmek için zaman ayırmanız faydalı olacaktır."
        )
    # kritik
    return (
        "Panik satış riskiniz kritik seviyede. 2-3 gün boyunca yeni işlem açmaktan kaçınmanız ve mevcut pozisyonlarınızı "
        "soğukkanlı bir şekilde, gerekirse bir plan eşliğinde yeniden değerlendirmeniz önerilir."
    )


def panik_risk_tahmin_et(girdi: PanikTahminGirdi) -> PanikTahminSonucu:
    """
    Girdi metriklerine göre panik satış riskini hesaplar ve açıklayıcı bir çıktı üretir.

    Örnek çıktı:

        {
            "panik_risk_skoru": 75,
            "risk_seviyesi": "yüksek",
            "tetikleyiciler": ["Çok negatif yorumlar", "Günlük 8 işlem"],
            "tavsiye": "Bugün işlem yapmayın. 2 gün dinlenin."
        }
    """
    duygu_skoru = _ortalama_duygu_skoru(girdi.son_3_gun_duygu_skorlari)
    panik_risk_skoru = _hesapla_panik_risk_skoru(girdi)
    risk_seviyesi = _risk_seviyesi_belirle(panik_risk_skoru)
    tetikleyiciler = _tetikleyicileri_olustur(girdi, duygu_skoru)
    tavsiye = _tavsiye_olustur(risk_seviyesi, tetikleyiciler)

    return PanikTahminSonucu(
        panik_risk_skoru=panik_risk_skoru,
        risk_seviyesi=risk_seviyesi,
        tetikleyiciler=tetikleyiciler,
        tavsiye=tavsiye,
    )

