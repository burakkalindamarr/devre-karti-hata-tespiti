import unittest
from unittest.mock import patch

import numpy as np

from aday_filtre import hata_bul_filtreli, ozellikler
from goruntu_isleme import hata_bul


class AdayTesti(unittest.TestCase):
    def setUp(self):
        self.ref = np.zeros((120, 120), dtype=np.uint8)

    def test_ayni_kartta_filtre_calismiyor(self):
        with patch("aday_filtre.filtre_yukle") as yukle:
            self.assertEqual(hata_bul_filtreli(self.ref, self.ref)[0], [])
            yukle.assert_not_called()

    def test_fark_yonu_tersine_donunce_ozellikler_ayni(self):
        son = self.ref.copy()
        son[45:52, 43:48] = 255
        kutu = (30, 30, 60, 60)
        x = ozellikler(self.ref, son, son, kutu)
        self.assertEqual(len(x), 22)
        self.assertEqual(x, ozellikler(son, self.ref, son, kutu))

    @patch("aday_filtre.ORNEKLER")
    @patch("aday_filtre.filtre_yukle")
    def test_kucuk_iz_korunur_zayif_aday_elenir(self, yukle, dosya):
        son = self.ref.copy()
        son[30:34, 30:35] = 255
        son[70:74, 70:75] = 255
        self.assertEqual(hata_bul(self.ref, son)[0], [])
        yukle.return_value.predict_proba.return_value = np.array([[.5, .5], [.51, .49]])
        kutular, ara = hata_bul_filtreli(self.ref, son)
        self.assertEqual(len(kutular), 1)
        self.assertTrue(kutular[0][1] < 32 < kutular[0][3])
        self.assertTrue(ara["hassas"][72, 72])


if __name__ == "__main__":
    unittest.main()
