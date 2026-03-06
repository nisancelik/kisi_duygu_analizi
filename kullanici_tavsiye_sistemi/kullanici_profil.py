from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class KullaniciProfil:
    """
    Bir kullanıcının borsa profilini temsil eder.

    - butce: Toplam yatırım yapılabilir nakit (TL)
    - yorumlar: Kullanıcının uygulama içi / sosyal medya yorumları
    - islemler: İşlem geçmişi listesi (al/sat)
      Önerilen şema:
        {
            "tarih": "2025-01-01",  # ISO formatı tercih edilir
            "hisse": "XU100",
            "islem": "AL" veya "SAT",
            "adet": 100,
            "fiyat": 10.5
        }
    - portfoy: Kullanıcının güncel portföyü
      Önerilen şema:
        {
            "XU100": {
                "miktar": 100,
                "ortalama_maliyet": 10.5,
                "risk": 1,  # 1=düşük, 2=orta, 3=yüksek volatilite
                "sektor": "Bankacılık"
            },
            ...
        }
    """

    butce: float
    yorumlar: List[str] = field(default_factory=list)
    islemler: List[Dict[str, Any]] = field(default_factory=list)
    portfoy: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KullaniciProfil":
        """
        Dış veri kaynaklarından (API, veritabanı, JSON) gelen sözlük yapısını
        KullaniciProfil nesnesine dönüştürmek için yardımcı metot.
        """
        return cls(
            butce=float(data.get("butce", 0.0)),
            yorumlar=list(data.get("yorumlar", [])),
            islemler=list(data.get("islemler", [])),
            portfoy=dict(data.get("portfoy", {})),
        )

