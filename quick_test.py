from datetime import date

from kullanici_tavsiye_sistemi.panik_tahmin import (
    PanikTahminGirdi,
    panik_risk_tahmin_et,
)
from kullanici_tavsiye_sistemi.smart_alerts import (
    SmartAlertGirdi,
    akilli_uyarilar_uret,
)
from kullanici_tavsiye_sistemi.gunluk_rapor import (
    GunlukRaporGirdi,
    yazdir_gunluk_rapor_konsol,
    gunluk_rapor_pdf_uret,
)


def main() -> None:
    # 1) Panik riski hesapla
    panik_girdi = PanikTahminGirdi(
        son_3_gun_duygu_skorlari=[25.0, 30.0, 20.0],
        gunluk_islem_sayisi=12,
        son_7_gun_panik_satis_sayisi=2,
        portfoy_risk_skoru=85,
    )
    panik_sonuc = panik_risk_tahmin_et(panik_girdi)

    # 2) Akıllı uyarıları üret
    alerts_girdi = SmartAlertGirdi(
        son_3_gun_duygu_skorlari=[25.0, 30.0, 20.0],
        bugun_duygu_skoru=25.0,
        bugun_islem_sayisi=12,
        portfoy_risk_skoru=85,
        panik_risk_skoru=panik_sonuc.panik_risk_skoru,
    )
    alerts_sonuc = akilli_uyarilar_uret(alerts_girdi)

    # 3) Günlük raporu üret ve konsola yaz
    rapor_girdi = GunlukRaporGirdi(
        tarih=date.today(),
        bugun_duygu_skoru=25.0,
        dun_duygu_skoru=45.0,
        bugun_islem_sayisi=12,
        dun_islem_sayisi=5,
        bugun_risk_skoru=85,
        dun_risk_skoru=70,
        son_7_gun_duygu_skorlari=[60, 55, 50, 45, 40, 35, 25],
        son_7_gun_islem_sayilari=[3, 4, 5, 6, 8, 10, 12],
        akilli_uyarilar=alerts_sonuc,
        panik_tahmin=panik_sonuc,
    )

    yazdir_gunluk_rapor_konsol(rapor_girdi)

    # 4) İsteğe bağlı: aynı raporu PDF olarak da üret
    try:
        gunluk_rapor_pdf_uret(rapor_girdi, "gunluk_rapor_test.pdf")
        print("\nPDF rapor oluşturuldu: gunluk_rapor_test.pdf")
    except RuntimeError as exc:
        # fpdf kurulu değilse sadece bilgi ver
        print(f"\nPDF oluşturulamadı: {exc}")


if __name__ == "__main__":
    main()

