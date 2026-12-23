import unittest

import numpy as np
import pandas as pd

from testler.performans import bolgeleri_kaydet, matris, tur_ozeti


class PerformansTesti(unittest.TestCase):
    def test_ayni_kutu_iki_defa_sayilmaz(self):
        kutu = (10, 10, 30, 30)
        sonuc = list(bolgeleri_kaydet("01", [kutu, kutu], np.eye(6)[[0, 0]], [(*kutu, 1)], [1]))
        self.assertCountEqual([s["durum"] for s in sonuc], ["doğru", "yanlış alarm"])

    def test_yanlis_tur_ve_eslesmeyen_kutular(self):
        etiketler = [(0, 0, 10, 10, 1), (20, 20, 30, 30, 3)]
        tahminler = [(0, 0, 10, 10), (50, 50, 60, 60)]
        puan = np.eye(6)[[1, 4]]
        sonuc = pd.DataFrame(bolgeleri_kaydet("02", tahminler, puan, etiketler, [1, 3]))
        tablo = tur_ozeti(sonuc)
        self.assertEqual(tablo.loc["Kopuk yol", "FN"], 1)
        self.assertEqual(tablo.loc["Kısa devre", "FP"], 1)
        self.assertEqual(tablo.FP.sum(), 2)
        self.assertEqual(tablo.FN.sum(), 2)
        m = matris(sonuc.gercek, sonuc.tahmin)
        self.assertEqual(m.loc["Kopuk yol", "Kısa devre"], 1)
        self.assertEqual(m.loc["Yanlış alarm", "Fazladan bakır"], 1)
        self.assertEqual(m.loc["Kenar oyuğu", "Kaçan"], 1)
        self.assertEqual(m.values.sum(), 3)

    def test_tahmin_yoksa_etiket_kacar(self):
        sonuc = list(bolgeleri_kaydet("03", [], [], [(2, 4, 8, 10, 3)], [3]))
        self.assertEqual(sonuc[0]["durum"], "kaçan")
        self.assertEqual(sonuc[0]["tahmin"], 0)


if __name__ == "__main__":
    unittest.main()
