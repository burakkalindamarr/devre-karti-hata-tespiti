import unittest
from io import BytesIO
import cv2
import numpy as np
from fastapi import UploadFile
from uygulama import deney, karsilastir


class DeneyTesti(unittest.TestCase):
    def test_eslesme(self):
        tahmin = [{"kutu": (0, 0, 10, 10), "tur": 2}]
        sonuc = karsilastir(tahmin, [(0, 0, 10, 10, 1), (30, 30, 50, 50, 3)])
        self.assertEqual(sonuc[0]["indeks"], 0)
        self.assertEqual(sonuc[0]["oran"], 1)
        self.assertEqual(sonuc[0]["tur"], 1)
        self.assertIsNone(sonuc[1]["indeks"])

    def test_histogram_ve_esik(self):
        fark = np.zeros((480, 960), np.uint8)
        fark[40:70, 60:100] = 255
        for esik, adet in [(170, 1), (255, 0)]:
            dosya = UploadFile(BytesIO(cv2.imencode(".png", fark)[1].tobytes()))
            sonuc = deney(dosya, esik, 0, 6)
            self.assertEqual(sum(sonuc["histogram"]), fark.size)
            self.assertEqual(sonuc["adet"], adet)
