import unittest
from unittest.mock import patch

import numpy as np

from kart.aday_filtre import hata_bul_filtreli, ozellikler, yukleme_ayarlari, ikili_kesit
from kart.goruntu_isleme import hata_bul


class AdayTesti(unittest.TestCase):
    def setUp(self):
        self.ref = np.zeros((120, 120), dtype=np.uint8)

    def test_ayni_kartta_filtre_calismiyor(self):
        with patch("kart.aday_filtre.filtre_yukle") as yukle:
            self.assertEqual(hata_bul_filtreli(self.ref, self.ref)[0], [])
            yukle.assert_not_called()

    def test_esik_arka_plan_farkina_uyar(self):
        gri = np.full_like(self.ref, 80)
        self.assertEqual(yukleme_ayarlari(gri, self.ref), (16, "koyu"))
        self.assertEqual(yukleme_ayarlari(gri, self.ref + 7), (28, "koyu"))
        self.assertEqual(yukleme_ayarlari(gri, self.ref + 20), (170, None))
        self.assertEqual(yukleme_ayarlari(self.ref, self.ref), (170, None))

    def test_ters_tonlarda_ayni_kesit_elde_edilir(self):
        ilk = np.full_like(self.ref, 60)
        ilk[:, 50:60] = 115
        son = ilk.copy()
        son[40:50, 50:60] = 60
        a, b = ikili_kesit(ilk, son, "koyu")
        c, d = ikili_kesit(255 - ilk, 255 - son, "acik")
        np.testing.assert_array_equal(a, c)
        np.testing.assert_array_equal(b, d)
        self.assertEqual((a[45, 55], b[45, 55]), (0, 255))

    @patch("kart.aday_filtre.ORNEKLER")
    @patch("kart.aday_filtre.filtre_yukle")
    def test_zayif_kopuk_yol_filtreye_ulasir(self, yukle, dosya):
        ref = np.full((240, 240), 60, dtype=np.uint8)
        ref[:, 90:105] = 112
        son = ref.copy()
        son[90:105, 90:105] = 60
        yukle.return_value.predict_proba.return_value = np.array([[.1, .9]])
        bilgi = {}
        kutular, ara = hata_bul_filtreli(ref, son, bilgi)
        self.assertEqual(len(kutular), 1)
        self.assertEqual(ara["hassas"][96, 96], 255)
        self.assertEqual(bilgi["ikili"], "koyu")
        self.assertEqual(yukle.return_value.predict_proba.call_args.args[0][0][3], 255)
        self.assertEqual(hata_bul_filtreli(ref, ref, {})[0], [])

    def test_fark_yonu_tersine_donunce_ozellikler_ayni(self):
        son = self.ref.copy()
        son[45:52, 43:48] = 255
        kutu = (30, 30, 60, 60)
        x = ozellikler(self.ref, son, son, kutu)
        self.assertEqual(len(x), 22)
        self.assertEqual(x, ozellikler(son, self.ref, son, kutu))

    @patch("kart.aday_filtre.ORNEKLER")
    @patch("kart.aday_filtre.filtre_yukle")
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
