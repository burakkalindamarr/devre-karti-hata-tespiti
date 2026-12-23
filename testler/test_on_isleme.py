"""Veri seti ve eğitilmiş model olmadan yükleme kontrollerini sınar."""

import unittest

import cv2
import numpy as np

from kart.goruntu_isleme import hata_bul
from kart.on_isleme import referansi_olcekle, yuklemeyi_hazirla
from testler.dogrula import kaydir, soluk


class OnIslemeTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        desen = np.random.default_rng(42).integers(0, 2, (64, 64), dtype=np.uint8)
        cls.kart = cv2.resize(desen * 255, (640, 640), interpolation=cv2.INTER_NEAREST)

    def test_hizali_goruntu_korunur(self):
        kontrol = self.kart.copy()
        kontrol[121:139, 231:239] ^= 255
        a, b, bilgi = yuklemeyi_hazirla(self.kart, kontrol)
        np.testing.assert_array_equal(a, self.kart)
        np.testing.assert_array_equal(b, kontrol)
        self.assertIsNone(bilgi["kontrol_ton"])
        self.assertEqual(bilgi["aci"], 0)
        self.assertEqual(bilgi["alan"], [0, 0, 640, 640])

    def test_kayma_ve_ortusmeyen_kenarlar(self):
        for x, y in [(3, 0), (-5, 4), (12, -12), (0, -6)]:
            with self.subTest(x=x, y=y):
                kontrol = kaydir(self.kart, x, y)
                a, b, bilgi = yuklemeyi_hazirla(self.kart, kontrol)
                self.assertEqual((bilgi["dx"], bilgi["dy"]), (x, y))
                self.assertGreater(bilgi["sonra"], bilgi["once"])
                self.assertEqual(hata_bul(a, b)[0], [])
                self.assertEqual(bilgi["alan"], [max(0, x), max(0, y), min(640, 640+x), min(640, 640+y)])

    def test_soluk_kartta_hata_kontrol_koordinatinda_kalir(self):
        kontrol = kaydir(self.kart, -4, 5)
        kontrol[301:316, 155:170] ^= 255
        ham = soluk(kontrol)
        self.assertFalse(hata_bul(soluk(self.kart), ham)[0])
        a, b, bilgi = yuklemeyi_hazirla(soluk(self.kart), ham)
        self.assertIsNotNone(bilgi["kontrol_ton"])
        np.testing.assert_array_equal(b, kontrol)
        kutular, ara = hata_bul(a, b)
        self.assertEqual(len(kutular), 1)
        self.assertEqual(cv2.boundingRect(ara["fark"]), (155, 301, 15, 15))

    def test_tek_goruntude_kontrast_ve_aykiri_pikseller(self):
        soluk_kart = soluk(self.kart)
        soluk_kart[0, :2] = [0, 255]
        a, b, bilgi = yuklemeyi_hazirla(self.kart, soluk_kart)
        self.assertIsNone(bilgi["referans_ton"])
        self.assertIsNotNone(bilgi["kontrol_ton"])
        self.assertFalse(hata_bul(a, b)[0])

    def test_dikdortgen_kartta_kontrol_koordinatlari_korunur(self):
        for kart in (self.kart[:320], self.kart[:, :320]):
            with self.subTest(boyut=kart.shape):
                ref = cv2.resize(kart, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
                kontrol = kart.copy()
                kontrol[-45:-30, -60:-50] ^= 255
                a, b, bilgi = yuklemeyi_hazirla(referansi_olcekle(ref, kontrol), kontrol)
                h, w = kart.shape
                self.assertEqual(bilgi["alan"], [0, 0, w, h])
                np.testing.assert_array_equal(b, kontrol)
                self.assertEqual(cv2.boundingRect(cv2.absdiff(a, b)), (w-60, h-45, 10, 15))

    def test_olcekleme_sinirlari(self):
        self.assertIs(referansi_olcekle(self.kart, self.kart), self.kart)
        buyuk = referansi_olcekle(self.kart[::2, ::2], self.kart)
        self.assertEqual(buyuk.shape, self.kart.shape)
        with self.assertRaisesRegex(ValueError, "oran"):
            referansi_olcekle(self.kart, self.kart[:320])
        with self.assertRaisesRegex(ValueError, "64"):
            referansi_olcekle(self.kart[:30, :30], self.kart)

    def test_donus_kayma_ve_ortusmeyen_koseler(self):
        ref = self.kart[:400]
        for aci in [-5, 2.5, 5]:
            with self.subTest(aci=aci):
                matris = cv2.getRotationMatrix2D((319.5, 199.5), aci, 1)
                matris[:, 2] += (4, -6)
                kontrol = cv2.warpAffine(ref, matris, (640, 400))
                kontrol[150:162, 520:532] ^= 255
                a, b, bilgi = yuklemeyi_hazirla(ref, kontrol)
                self.assertAlmostEqual(bilgi["aci"], aci, delta=.03)
                self.assertEqual((bilgi["dx"], bilgi["dy"]), (4, -6))
                self.assertGreater(bilgi["sonra"], bilgi["once"])
                self.assertTrue(.85 < bilgi["kapsama"] < 1)
                np.testing.assert_array_equal(b, kontrol)
                fark = cv2.absdiff(a, b)
                self.assertEqual(cv2.boundingRect((fark > 170).astype(np.uint8)), (520, 150, 12, 12))

    def test_fazla_donus_reddedilir(self):
        matris = cv2.getRotationMatrix2D((319.5, 319.5), 6, 1)
        kontrol = cv2.warpAffine(self.kart, matris, (640, 640))
        with self.assertRaisesRegex(ValueError, "5°"):
            yuklemeyi_hazirla(self.kart, kontrol)

    def test_uygunsuz_goruntuler(self):
        for goruntu, mesaj in [
            (self.kart.T, "eşleşmiyor"), (255-self.kart, "eşleşmiyor"),
            (kaydir(self.kart, 13, 0), "çok büyük"), (self.kart[:300], "boyut"),
            (np.full_like(self.kart, 82), "ayrıntı"),
        ]:
            with self.subTest(mesaj=mesaj), self.assertRaisesRegex(ValueError, mesaj):
                yuklemeyi_hazirla(self.kart, goruntu)

    def test_tekrarlayan_desende_belirsiz_kayma(self):
        serit = np.tile(np.uint8([0]*5 + [255]*5), (640, 64))
        with self.assertRaisesRegex(ValueError, "belirsiz|çok büyük"):
            yuklemeyi_hazirla(serit, kaydir(serit, 3, 0))


if __name__ == "__main__":
    unittest.main()
