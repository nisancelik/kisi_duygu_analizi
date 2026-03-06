from dataclasses import dataclass

from .davranis_analiz import DavranisAnalizSonucu
from .duygu_analiz import DuyguAnalizSonucu


@dataclass
class PsikolojikTutarlilikSonucu:
    """
    Ruh hali ile işlem davranışı arasındaki uyumu özetler.

    - tutarlilik_skoru: 0-100, yüksek değer = daha tutarlı profil
    - mesaj: kısa yorum / açıklama
    """

    tutarlilik_skoru: int
    mesaj: str


def psikolojik_tutarlilik_hesapla(
    duygu: DuyguAnalizSonucu,
    davranis: DavranisAnalizSonucu,
) -> PsikolojikTutarlilikSonucu:
    """
    Basit kural tabanlı bir tutarlılık metriği.

    Örnek sezgiler:
      - Negatif duygu + sık / günlük işlem + panik satış  -> düşük tutarlılık
      - Pozitif / dengeli duygu + uzun vadeli / seyrek işlem -> yüksek tutarlılık
      - Aradaki bölgelerde 40-70 bandında kısmi tutarlılık
    """
    # Duygusal yön: pozitif_yuzde - negatif_yuzde  (-100 .. +100)
    duygu_dengesi = duygu.pozitif_yuzde - duygu.negatif_yuzde

    # Başlangıç: orta seviye
    skor = 70

    # Aşırı negatif duygu ve yüksek frekans + panik -> ciddi uyumsuzluk
    if duygu.negatif_yuzde > 60 and davranis.islem_sikligi == "günlük" and davranis.panik_satis_var:
        skor = 20
    else:
        # Duygu dengesine göre ince ayar
        if duygu_dengesi > 20:
            skor += 5
        elif duygu_dengesi < -20:
            skor -= 10

        # İşlem sıklığına göre ince ayar
        if davranis.islem_sikligi == "günlük":
            skor -= 15
        elif davranis.islem_sikligi == "haftalık":
            skor -= 5
        elif davranis.islem_sikligi in ("aylık", "seyrek"):
            skor += 5

        # Panik satışlar: duygusal dengesizliği artırır
        if davranis.panik_satis_var:
            skor -= 10

    skor = max(0, min(100, skor))

    if skor < 40:
        mesaj = (
            "Ruh haliniz ile işlem davranışınız arasında belirgin bir uyumsuzluk var. "
            "Özellikle stresli dönemlerde işlem sıklığını azaltmak ve kararları daha yapılandırılmış "
            "kurallara bağlamak faydalı olabilir."
        )
    elif skor < 70:
        mesaj = (
            "Psikolojik durumunuz ile yatırım davranışınız kısmen uyumlu. Ancak özellikle duygusal dalgalanmaların "
            "yoğun olduğu dönemlerde, işlem kararlarınıza ek filtreler eklemeniz yararlı olabilir."
        )
    else:
        mesaj = (
            "Ruh haliniz ile yatırım davranışınız genel olarak tutarlı görünüyor. "
            "Bu dengeyi korumak için, karar süreçlerinizi yazılı kurallar ve planlarla desteklemeniz olumludur."
        )

    return PsikolojikTutarlilikSonucu(tutarlilik_skoru=skor, mesaj=mesaj)

