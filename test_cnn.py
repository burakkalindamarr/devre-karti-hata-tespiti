import unittest

import numpy as np

from siniflandir import BOYUT, bolge_hazirla, sonuc_tablosu, tahmin_et
from veri_hazirla import HATALAR


class SinifTesti(unittest.TestCase):
    def setUp(self):
        self.kart = np.zeros((64, 64), dtype=np.uint8)

    def test_kanal_sirasi_ve_kutu_siniri(self):
        kontrol = self.kart.copy()
        kontrol[10:30, 15:45] = 255
        kutu = (15, 10, 45, 30)
        bolge = bolge_hazirla(self.kart, kontrol, kutu)
        self.assertEqual(bolge.shape, (BOYUT, BOYUT, 3))
        self.assertTrue(np.all(bolge == [0, 255, 255]))
        ters = bolge_hazirla(kontrol, self.kart, kutu)
        self.assertTrue(np.all(ters == [255, 0, 255]))

    def test_gecersiz_kutu(self):
        with self.assertRaises(ValueError):
            bolge_hazirla(self.kart, self.kart, (-3, 10, 8, 30))

    def test_ayni_kart_icin_tahmin_yok(self):
        kutular, puanlar = tahmin_et(None, self.kart, self.kart)
        self.assertEqual(puanlar.shape, (0, 6))
        self.assertTrue(sonuc_tablosu(kutular, puanlar).empty)

    def test_alti_sinifin_numaralari(self):
        tablo = sonuc_tablosu([(0, 0, 20, 20)] * 6, np.eye(6))
        self.assertEqual(tablo.tur.tolist(), list(range(1, 7)))
        self.assertEqual(tablo.tahmin.tolist(), list(HATALAR.values()))


if __name__ == "__main__":
    unittest.main()
