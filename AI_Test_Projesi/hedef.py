def siparis_tutari_hesapla(
    birim_fiyat: float,
    adet: int,
    indirim_orani: float = 0.0,
    ucretsiz_kargo_siniri: float = 1000.0,
    kargo_ucreti: float = 50.0,
) -> float:
    """Birim fiyat, adet ve indirim oranına göre kargo dahil toplam tutarı hesaplar."""
    if birim_fiyat <= 0:
        raise ValueError("Birim fiyat pozitif olmalıdır.")
    if adet <= 0:
        raise ValueError("Adet en az 1 olmalıdır.")
    if indirim_orani < 0 or indirim_orani > 100:
        raise ValueError("İndirim oranı 0 ile 100 arasında olmalıdır.")

    ara_toplam = float(birim_fiyat) * int(adet)
    indirimli_tutar = ara_toplam * (1.0 - float(indirim_orani) / 100.0)
    kargo = 0.0 if indirimli_tutar >= ucretsiz_kargo_siniri else float(kargo_ucreti)
    return round(indirimli_tutar - kargo, 2)