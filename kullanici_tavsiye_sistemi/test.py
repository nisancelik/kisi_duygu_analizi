from pprint import pprint

from kullanici_tavsiye_sistemi.kullanici_profil import KullaniciProfil
from kullanici_tavsiye_sistemi.tavsiye_motoru import TavsiyeMotoru


def senaryo_a() -> KullaniciProfil:
    """
    A) Stresli + Düşük Bütçe + Günlük İşlem + Yüksek Risk
    """
    yorumlar = [
        "Bu borsa beni mahvetti, hep zarar, çok stresliyim.",
        "Hisse yine düştü, panik oldum.",
        "Artık ne yapacağımı bilmiyorum, çok kötü gidiyor.",
    ]
    islemler = []
    # Basit günlük işlemler (tarihleri yakın)
    for gun in range(1, 6):
        islemler.append(
            {
                "tarih": f"2025-01-0{gun}",
                "hisse": "VOLATIL",
                "islem": "AL",
                "adet": 10 * gun,
                "fiyat": 10 + gun,
            }
        )
        islemler.append(
            {
                "tarih": f"2025-01-0{gun}",
                "hisse": "VOLATIL",
                "islem": "SAT",
                "adet": 10 * gun,
                "fiyat": 9 + gun,  # zararına satış -> panik
            }
        )

    portfoy = {
        "VOLATIL": {
            "miktar": 50,
            "ortalama_maliyet": 11.0,
            "risk": 3,  # yüksek volatilite
            "sektor": "Spekülatif",
        }
    }

    return KullaniciProfil(
        butce=10000,
        yorumlar=yorumlar,
        islemler=islemler,
        portfoy=portfoy,
    )


def senaryo_b() -> KullaniciProfil:
    """
    B) Pozitif + Yüksek Bütçe + Uzun Vadeli + Dengeli Risk
    """
    yorumlar = [
        "Uzun vadede borsanın büyüyeceğine inanıyorum.",
        "Portföyüm dengeli, hedeflerime sakin sakin yaklaşıyorum.",
        "Dalgalanmalar normal, panik yapmadan devam ediyorum.",
    ]

    # Seyrek işlemler
    islemler = [
        {
            "tarih": "2024-01-10",
            "hisse": "DEFANSIF",
            "islem": "AL",
            "adet": 500,
            "fiyat": 20.0,
        },
        {
            "tarih": "2024-06-15",
            "hisse": "TEKNO",
            "islem": "AL",
            "adet": 200,
            "fiyat": 50.0,
        },
        {
            "tarih": "2025-01-20",
            "hisse": "DEFANSIF",
            "islem": "AL",
            "adet": 300,
            "fiyat": 22.0,
        },
    ]

    portfoy = {
        "DEFANSIF": {
            "miktar": 800,
            "ortalama_maliyet": 21.0,
            "risk": 1,
            "sektor": "Gıda",
        },
        "TEKNO": {
            "miktar": 200,
            "ortalama_maliyet": 50.0,
            "risk": 2,
            "sektor": "Teknoloji",
        },
        "ENDEKS": {
            "miktar": 300,
            "ortalama_maliyet": 30.0,
            "risk": 1,
            "sektor": "Endeks",
        },
    }

    return KullaniciProfil(
        butce=100000,
        yorumlar=yorumlar,
        islemler=islemler,
        portfoy=portfoy,
    )


def senaryo_c() -> KullaniciProfil:
    """
    C) Dengeli + Orta Bütçe + Karışık Davranış
    """
    yorumlar = [
        "Bazen sabırsızlanıyorum ama genel olarak stratejime uymaya çalışıyorum.",
        "Hem uzun vadeli hem de kısa vadeli birkaç pozisyonum var.",
    ]

    islemler = [
        {
            "tarih": "2024-12-01",
            "hisse": "MAVI",
            "islem": "AL",
            "adet": 100,
            "fiyat": 40.0,
        },
        {
            "tarih": "2024-12-10",
            "hisse": "MAVI",
            "islem": "SAT",
            "adet": 50,
            "fiyat": 39.0,  # küçük zarar, kısa vadeli deneme
        },
        {
            "tarih": "2024-11-01",
            "hisse": "DEFANSIF",
            "islem": "AL",
            "adet": 200,
            "fiyat": 18.0,
        },
        {
            "tarih": "2025-01-15",
            "hisse": "BÜYÜME",
            "islem": "AL",
            "adet": 150,
            "fiyat": 30.0,
        },
    ]

    portfoy = {
        "DEFANSIF": {
            "miktar": 200,
            "ortalama_maliyet": 18.0,
            "risk": 1,
            "sektor": "Savunma",
        },
        "MAVI": {
            "miktar": 50,
            "ortalama_maliyet": 40.0,
            "risk": 2,
            "sektor": "Perakende",
        },
        "BÜYÜME": {
            "miktar": 150,
            "ortalama_maliyet": 30.0,
            "risk": 3,
            "sektor": "Büyüme",
        },
    }

    return KullaniciProfil(
        butce=50000,
        yorumlar=yorumlar,
        islemler=islemler,
        portfoy=portfoy,
    )


def calistir_senaryo(adi: str, profil: KullaniciProfil) -> None:
    print("=" * 80)
    print(f"SENARYO: {adi}")
    print("- Kullanıcı profili:")
    print(f"  Bütçe: {profil.butce:,.0f} TL")
    print(f"  Yorum sayısı: {len(profil.yorumlar)}")
    print(f"  İşlem sayısı: {len(profil.islemler)}")
    print(f"  Portföy enstrüman sayısı: {len(profil.portfoy)}")

    motor = TavsiyeMotoru()
    motor.girdi_al(profil)
    motor.analiz_yap()
    rapor = motor.tavsiye_uret()

    print("\n- ANALİZ SONUÇLARI (özet):")
    pprint(
        {
            "duygu_analizi": rapor.duygu_analizi,
            "butce_analizi": rapor.butce_analizi,
            "davranis_analizi": rapor.davranis_analizi,
            "risk_analizi": rapor.risk_analizi,
            "psikolojik_tutarlilik": rapor.psikolojik_tutarlilik,
            "stabilite_analizi": rapor.stabilite_analizi,
            "bilissel_sapma_analizi": rapor.bilissel_sapma_analizi,
            "toplam_skor": rapor.toplam_skor,
        }
    )

    print("\n- DAVRANIŞSAL FİNANS TAVSİYELERİ:")
    print("  Psikolojik Risk Uyarısı:", rapor.psikolojik_risk_uyarisi)
    print("  Davranışsal Risk Uyarısı:", rapor.davranissal_risk_uyarisi)
    print("  Portföy Uyum Analizi:", rapor.portfoy_uyum_analizi)
    print("  Stratejik Gelişim Önerisi:", rapor.stratejik_gelisim_onerisi)
    print(f"\n  Genel Davranışsal Skor: {rapor.toplam_skor}/100")
    print("=" * 80)
    print()


if __name__ == "__main__":
    calistir_senaryo("A) Stresli + Düşük Bütçe + Günlük İşlem", senaryo_a())
    calistir_senaryo("B) Pozitif + Yüksek Bütçe + Uzun Vadeli", senaryo_b())
    calistir_senaryo("C) Dengeli + Orta Bütçe + Karışık Davranış", senaryo_c())

