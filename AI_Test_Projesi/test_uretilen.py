import unittest
from hedef import siparis_tutari_hesapla

class TestSiparisTutariHesapla(unittest.TestCase):

    def test_normal_durum(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=100.0, adet=5, indirim_orani=10.0)
        self.assertEqual(sonuc, 500.0)

    def test_sifir_indirim(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=50.0, adet=10, indirim_orani=0.0)
        self.assertEqual(sonuc, 550.0)

    def test_tam_indirim(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=100.0, adet=5, indirim_orani=100.0)
        self.assertEqual(sonuc, 50.0)

    def test_negatif_fiyat_hata(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=-10.0, adet=2)

    def test_sifir_adet_hata(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=0)

    def test_negatif_adet_hata(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=-5)

    def test_gecersiz_indirim_orani_dusuk(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=1, indirim_orani=-0.1)

    def test_gecersiz_indirim_orani_yuksek(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=1, indirim_orani=100.1)

    def test_ondalikli_deger(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=99.90, adet=3, indirim_orani=0.0)
        self.assertEqual(sonuc, 349.7)

    def test_kargo_siniri_alti(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=999.0, adet=1, indirim_orani=0.0)
        self.assertEqual(sonuc, 1049.0)

    def test_kargo_siniri_ustu(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=1000.0, adet=1, indirim_orani=0.0)
        self.assertEqual(sonuc, 1000.0)

    def test_buyuk_deger(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=50000.0, adet=10, indirim_orani=20.0)
        self.assertEqual(sonuc, 400000.0)

if __name__ == "__main__":
    unittest.main()
