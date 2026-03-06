from dataclasses import dataclass


@dataclass
class ButceAnalizSonucu:
    seviye: str  # "düşük", "orta", "yüksek"
    skor: int  # 0-100 arası bütçe sağlığı skoru
    mesaj: str


def butce_analiz_et(butce: float) -> ButceAnalizSonucu:
    """
    Kullanıcının toplam bütçesine göre basit bir seviye ve skor üretir.

    Eşik değerler proje ihtiyacına göre ayarlanabilir:
      - < 20.000 TL  -> düşük
      - 20.000-100.000 TL -> orta
      - > 100.000 TL -> yüksek
    """
    if butce < 20000:
        seviye = "düşük"
        skor = max(10, int(butce / 20000 * 40))  # 10-40 arası
        mesaj = "Bütçeniz nispeten düşük. Daha defansif ve uzun vadeli pozisyonlara odaklanmanız önerilir."
    elif butce < 100000:
        seviye = "orta"
        skor = 50 + int((butce - 20000) / 80000 * 30)  # 50-80 arası
        mesaj = "Bütçeniz orta seviyede. Dengeli ve kademeli alımlar ile çeşitlendirme yapabilirsiniz."
    else:
        seviye = "yüksek"
        skor = 80 + min(20, int((butce - 100000) / 200000 * 20))  # 80-100 arası
        mesaj = "Bütçeniz güçlü. Farklı varlık sınıflarına ve sektörlere yayılmış çeşitlendirilmiş portföyler oluşturabilirsiniz."

    return ButceAnalizSonucu(seviye=seviye, skor=skor, mesaj=mesaj)

