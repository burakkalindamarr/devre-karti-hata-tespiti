import unittest

import numpy as np

from kart.eslestirme import eslestir, iou
from kart.goruntu_isleme import hata_bul, isaretle


class GoruntuTesti(unittest.TestCase):
    def setUp(self):
        self.bos = np.zeros((100, 160), dtype=np.uint8)

    def test_ayni_kart_ve_tek_piksel_gurultusu(self):
        kontrol = self.bos.copy()
        self.assertEqual(hata_bul(self.bos, kontrol)[0], [])
        kontrol[40, 90] = 255
        self.assertEqual(hata_bul(self.bos, kontrol)[0], [])

    def test_eklenen_ve_silinen_bolgeler(self):
        referans, kontrol = self.bos.copy(), self.bos.copy()
        referans[20:35, 25:50] = 255
        kontrol[60:82, 110:125] = 255
        kutular, _ = hata_bul(referans, kontrol)
        self.assertEqual(len(kutular), 2)
        for (x, y), (x1, y1, x2, y2) in zip([(35, 27), (115, 71)], kutular):
            self.assertTrue(x1 <= x < x2 and y1 <= y < y2)
        self.assertEqual(isaretle(kontrol, kutular).shape, (100, 160, 3))

    def test_kenardaki_kutu_tasmiyor(self):
        kontrol = self.bos.copy()
        kontrol[:15, 145:] = 255
        kutular, _ = hata_bul(self.bos, kontrol)
        self.assertEqual(len(kutular), 1)
        self.assertEqual(kutular[0][1:3], (0, 160))

    def test_boyut_uyusmazligi(self):
        with self.assertRaises(ValueError):
            hata_bul(self.bos, self.bos[:20])

    def test_bir_etikete_iki_tahmin(self):
        kutu = (0, 0, 10, 10)
        yarim = (0, 0, 5, 10)
        self.assertEqual(iou(kutu, yarim), 0.5)
        self.assertEqual(eslestir([yarim], [kutu]), {0: 0})
        self.assertEqual(eslestir([yarim, kutu], [kutu]), {1: 0})
        self.assertEqual(eslestir([kutu], [kutu, yarim]), {0: 0})
        self.assertEqual(eslestir([], [kutu]), {})


if __name__ == "__main__":
    unittest.main()
