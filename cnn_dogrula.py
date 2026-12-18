"""CNN'i önce etiket kutularında, sonra OpenCV'nin bulduğu kutularda ölç."""

import numpy as np
import pandas as pd

from dogrula import eslestir
from goruntu_isleme import SONUCLAR, cift_oku
from model_egit import veri_oku
from siniflandir import model_yukle, tahmin_et
from veri_hazirla import VERI, etiketleri_oku


def dogrula():
    model = model_yukle()
    bolgeler, turler = veri_oku("dogrulama")
    siniflar = model.predict(bolgeler, batch_size=64, verbose=0).argmax(axis=1)
    dogru = np.count_nonzero(siniflar == turler)
    print(f"Etiket kutularında doğru sınıf: {dogru}/{len(turler)} (%{100 * dogru / len(turler):.2f})")

    kartlar = pd.read_csv(VERI / "dogrulama.csv", dtype={"no": str})
    satirlar = []
    for kart in kartlar.itertuples():
        ref, kontrol = cift_oku(kart)
        kutular, puanlar = tahmin_et(model, ref, kontrol)
        gercekler = list(etiketleri_oku(kart.etiket))
        eslesen = eslestir(kutular, gercekler)
        dogru_sayi = sum(int(puanlar[i].argmax()) + 1 == gercekler[j][4]
                          for i, j in eslesen.items())
        satirlar.append({
            "kart": kart.no, "etiket": len(gercekler), "aday": len(kutular),
            "eslesen": len(eslesen), "dogru_tur_ve_konum": dogru_sayi,
        })

    sonuc = pd.DataFrame(satirlar)
    SONUCLAR.mkdir(exist_ok=True)
    sonuc.to_csv(SONUCLAR / "cnn_dogrulama.csv", index=False)
    bulunan = sonuc.eslesen.sum()
    tam = sonuc.dogru_tur_ve_konum.sum()
    print(f"OpenCV ile eşleşen kutularda doğru sınıf: {tam}/{bulunan}")
    print(f"Konumu ve türü doğru bulunan hata: {tam}/{sonuc.etiket.sum()}")
    print(f"Eşleşmeyen tahmin: {sonuc.aday.sum() - bulunan}")
    print(f"Kaçan hata: {sonuc.etiket.sum() - bulunan}")


if __name__ == "__main__":
    dogrula()
