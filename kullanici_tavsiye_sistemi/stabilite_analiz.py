from dataclasses import dataclass
from typing import List, Dict

import numpy as np

from .duygu_analiz import DuyguAnalizSonucu
from .davranis_analiz import DavranisAnalizSonucu
from .kullanici_profil import KullaniciProfil


@dataclass
class StabiliteAnalizSonucu:
    """
    Duygu, davranış ve portföy dinamiklerinden türetilmiş stabilite endeksi.

    - stabilite_endeksi: 0-100, yüksek değer = daha istikrarlı profil
    - duygu_dalgalanma_skoru: 0-100, yüksek değer = daha az dalgalı duygu
    - islem_frekans_skoru: 0-100, düşük frekans = yüksek skor
    - panik_satis_etkisi: 0-100, panik yoksa yüksek skor
    - portfoy_degisim_skoru: 0-100, düşük devir / değişim = yüksek skor
    """

    stabilite_endeksi: int
    duygu_dalgalanma_skoru: int
    islem_frekans_skoru: int
    panik_satis_etkisi: int
    portfoy_degisim_skoru: int
    mesaj: str


def _hesapla_duygu_dalgalanma_skoru(duygu: DuyguAnalizSonucu) -> int:
    ham: List[Dict[str, float]] = duygu.ham_skorlar
    if len(ham) <= 1:
        # Veri az ise varsayılan olarak nispeten stabil kabul edilir
        return 80

    # Her yorum için pozitif - negatif farkını al, bunun standart sapmasına bak
    seri = np.array([s["pozitif"] - s["negatif"] for s in ham], dtype=float)
    std = float(np.std(seri))

    # std 0'a yakınsa çok stabil, 0.5+ ise oldukça dalgalı kabul edelim
    # 0 -> 100, 0.5 -> ~50, 1 -> 0 civarı
    skor = int(round(100 * max(0.0, 1.0 - std)))
    return max(0, min(100, skor))


def _hesapla_islem_frekans_skoru(davranis: DavranisAnalizSonucu) -> int:
    if davranis.islem_sikligi == "günlük":
        return 30
    if davranis.islem_sikligi == "haftalık":
        return 50
    if davranis.islem_sikligi == "aylık":
        return 75
    if davranis.islem_sikligi == "seyrek":
        return 90
    return 60  # bilinmiyor vb.


def _hesapla_panik_satis_etkisi(davranis: DavranisAnalizSonucu) -> int:
    # Panik yoksa stabiliteye pozitif katkı
    return 85 if not davranis.panik_satis_var else 40


def _hesapla_portfoy_degisim_skoru(profil: KullaniciProfil) -> int:
    """
    Geçmiş işlem sayısı ve elde tutulan enstrüman sayısına göre kaba bir "devir oranı" tahmini.
    Yüksek oran = daha sık portföy değişimi = daha düşük stabilite skoru.
    """
    islem_sayisi = len(profil.islemler)
    enstruman_sayisi = len(profil.portfoy) or 1
    oran = islem_sayisi / enstruman_sayisi

    if oran <= 2:
        return 90
    if oran <= 5:
        return 75
    if oran <= 10:
        return 55
    return 35


def stabilite_analiz_et(
    duygu: DuyguAnalizSonucu,
    davranis: DavranisAnalizSonucu,
    profil: KullaniciProfil,
) -> StabiliteAnalizSonucu:
    """
    Duygu dalgalanması, işlem sıklığı, panik satış ve portföy devir oranına göre
    0-100 arası bir stabilite endeksi üretir.
    """
    duygu_skoru = _hesapla_duygu_dalgalanma_skoru(duygu)
    frekans_skoru = _hesapla_islem_frekans_skoru(davranis)
    panik_skoru = _hesapla_panik_satis_etkisi(davranis)
    portfoy_skoru = _hesapla_portfoy_degisim_skoru(profil)

    stabilite = int(round((duygu_skoru + frekans_skoru + panik_skoru + portfoy_skoru) / 4))

    if stabilite < 40:
        mesaj = (
            "Duygusal dalgalanmalar, işlem sıklığı ve portföydeki değişim oranı birlikte değerlendirildiğinde, "
            "profiliniz oldukça oynak görünüyor. Daha net kurallar ve daha düşük işlem frekansı ile stabiliteyi artırabilirsiniz."
        )
    elif stabilite < 70:
        mesaj = (
            "Orta düzeyde bir stabiliteye sahipsiniz. Bazı dönemlerde artan işlem aktivitesi veya duygusal baskı "
            "görülebilir. Bu dönemlerde karar süreçlerinizi yavaşlatmak faydalı olabilir."
        )
    else:
        mesaj = (
            "Genel olarak istikrarlı bir profil sergiliyorsunuz. Duygu, işlem sıklığı ve portföy yönetimi arasında "
            "makul bir denge bulunuyor."
        )

    return StabiliteAnalizSonucu(
        stabilite_endeksi=stabilite,
        duygu_dalgalanma_skoru=duygu_skoru,
        islem_frekans_skoru=frekans_skoru,
        panik_satis_etkisi=panik_skoru,
        portfoy_degisim_skoru=portfoy_skoru,
        mesaj=mesaj,
    )

