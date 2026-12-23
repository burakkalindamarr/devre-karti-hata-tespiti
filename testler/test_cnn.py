import unittest

import numpy as np

from kart.siniflandir import BOYUT, bolge_hazirla, kisa_devre_kutulari, sonuc_tablosu, tahmin_et
from egitim.veri_hazirla import HATALAR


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

    def test_kisa_devre_kutusu_iki_yol_birlesince_genisler(self):
        ref = np.full((80, 100), 200, np.uint8)
        ref[:, 28:40] = ref[:, 60:72] = 50
        son = ref.copy()
        son[32:48, 40:60] = 50
        kutular = [(20, 15, 80, 65)]
        ayarlar = {"ikili": "acik", "pay": 15}
        for tur in range(1, 7):
            puanlar = np.eye(6)[[tur-1]]
            sonuc = kisa_devre_kutulari(kutular, puanlar, ref, son, ayarlar)
            self.assertEqual(sonuc, [(11, 6, 89, 74)] if tur == 2 else kutular)
        self.assertEqual(kutular, [(20, 15, 80, 65)])
        puan = np.eye(6)[[1]]
        self.assertEqual(kisa_devre_kutulari(kutular, puan, ref, son, {}), kutular)
        son[32:48, 55:60] = 200  # Çıkıntı karşı yola değmiyor.
        self.assertEqual(kisa_devre_kutulari(kutular, puan, ref, son, ayarlar), kutular)

    def test_kenar_ve_komsu_korunur(self):
        ref = np.full((60, 120), 50, np.uint8)
        ref[:, 5:20] = ref[:, 35:45] = 200
        son = ref.copy()
        son[20:30, 20:35] = 200
        ayarlar = {"ikili": "koyu", "pay": 15}
        tek = [(1, 1, 51, 51)]
        sonuc = kisa_devre_kutulari(tek, np.eye(6)[[1]], ref, son, ayarlar)
        self.assertEqual(sonuc, [(0, 0, 59, 59)])
        yakin = tek + [(54, 2, 95, 40)]
        self.assertEqual(kisa_devre_kutulari(yakin, np.eye(6)[[1, 0]], ref, son, ayarlar), yakin)
        self.assertEqual(kisa_devre_kutulari([], np.empty((0, 6)), ref, son, ayarlar), [])

    def test_alti_sinifin_numaralari(self):
        tablo = sonuc_tablosu([(0, 0, 20, 20)] * 6, np.eye(6))
        self.assertEqual(tablo.tur.tolist(), list(range(1, 7)))
        self.assertEqual(tablo.tahmin.tolist(), list(HATALAR.values()))


if __name__ == "__main__":
    unittest.main()
