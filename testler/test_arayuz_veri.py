import re
import unittest
from base64 import b64decode
from io import BytesIO, StringIO
from unittest.mock import patch

import numpy as np
import pandas as pd
from PIL import Image

from kart.arayuz_veri import cift_kontrol, guvenli_oku, liste_oku, rapor_indir


def dosya(resim, bicim="PNG", **ayarlar):
    tampon = BytesIO()
    resim.save(tampon, bicim, **ayarlar)
    return tampon.getvalue()


class KartOkumaTesti(unittest.TestCase):
    def test_png_seffaflik_beyaz(self):
        resim = Image.new("RGBA", (2, 1))
        resim.putpixel((1, 0), (0, 0, 0, 255))
        sonuc = guvenli_oku(dosya(resim))
        self.assertEqual(sonuc.dtype, np.uint8)
        self.assertEqual(sonuc.tolist(), [[255, 0]])

    def test_jpeg_yonu(self):
        resim = Image.new("RGB", (24, 12), "red")
        yon = Image.Exif()
        yon[274] = 6
        sonuc = guvenli_oku(dosya(resim, "JPEG", exif=yon))
        self.assertEqual(sonuc.shape, (24, 12))

    def test_bozuk_ve_uygunsuz_dosyalar(self):
        resim = Image.new("L", (32, 32))
        for icerik in (b"", b"bozuk", dosya(resim)[:40], dosya(resim, "GIF")):
            with self.subTest(boyut=len(icerik)), self.assertRaises(ValueError):
                guvenli_oku(icerik)

    def test_buyuk_goruntu_acilmadan_reddedilir(self):
        png = dosya(Image.new("L", (4097, 1)))
        with patch("PIL.PngImagePlugin.PngImageFile.load", side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, "4096"):
                guvenli_oku(png)

    def test_kart_olculeri(self):
        kart = np.zeros((640, 640), np.uint8)
        cift_kontrol(kart, kart)
        for a, b in [(kart, kart[:3]), (kart[:5], kart[:5]),
                     (kart, kart.astype(float)), (kart, kart[:, :, None])]:
            with self.subTest(boyut=b.shape), self.assertRaises(ValueError):
                cift_kontrol(a, b)

    def test_ornek_listesi(self):
        csv_oku = pd.read_csv

        def oku(yol, **ayarlar):
            self.assertIn(yol.name, ("egitim.csv", "dogrulama.csv"))
            return csv_oku(StringIO(f"no,bolum\n00041000,{yol.stem}"), **ayarlar)

        with patch("kart.arayuz_veri.pd.read_csv", side_effect=oku):
            sonuc = liste_oku()
        self.assertEqual(sonuc.no.tolist(), ["00041000", "00041000"])
        self.assertEqual(sonuc.bolum.tolist(), ["egitim", "dogrulama"])


class RaporTesti(unittest.TestCase):
    def test_rapor_bagimsiz_ve_guvenli(self):
        tablo = pd.DataFrame([[5, 7, 12, 20, "<b>Çıkıntı</b>", 0.87]],
                             columns=["x1", "y1", "x2", "y2", "tahmin", "puan"], index=[1])
        bgr = np.array([[[0, 0, 255]]], dtype=np.uint8)
        belge = rapor_indir("<script>", tablo, bgr).decode("utf-8")
        self.assertNotIn("<script>", belge)
        self.assertNotIn("http", belge)
        self.assertIn("&lt;b&gt;Çıkıntı&lt;/b&gt;", belge)
        self.assertIn("%87,0", belge)
        icerik = re.search('data:image/png;base64,([^"]+)', belge).group(1)
        with Image.open(BytesIO(b64decode(icerik))) as resim:
            self.assertEqual(resim.getpixel((0, 0)), (255, 0, 0))
        bos = rapor_indir("01", tablo.iloc[:0], bgr).decode("utf-8")
        self.assertIn("Şüpheli bölge bulunmadı.", bos)


if __name__ == "__main__":
    unittest.main()
