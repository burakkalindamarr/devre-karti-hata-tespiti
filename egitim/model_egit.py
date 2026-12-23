"""Eğitim kartlarından bir CNN eğit ve doğrulama kaybı en düşük modeli sakla."""

import numpy as np
import pandas as pd
from tensorflow import keras
from tensorflow.keras import layers

from kart.eslestirme import eslestir
from kart.goruntu_isleme import SONUCLAR, cift_oku, hata_bul
from kart.siniflandir import BOYUT, MODEL, bolge_hazirla
from egitim.veri_hazirla import HATALAR, VERI, etiketleri_oku


def veri_oku(bolum):
    if bolum not in ("egitim", "dogrulama"):
        raise ValueError("Eğitimde yalnızca eğitim ve doğrulama listeleri kullanılır.")
    kartlar = pd.read_csv(VERI / f"{bolum}.csv", dtype={"no": str})
    goruntuler, siniflar = [], []
    for kart in kartlar.itertuples():
        ref, kontrol = cift_oku(kart)
        etiketler = list(etiketleri_oku(kart.etiket))
        for *kutu, tur in etiketler:
            goruntuler.append(bolge_hazirla(ref, kontrol, kutu))
            siniflar.append(tur - 1)

        # Eğitimde otomatik bulunan kutulardaki küçük konum farklarını da göster.
        if bolum == "egitim":
            kutular, _ = hata_bul(ref, kontrol)
            for i, j in eslestir(kutular, etiketler).items():
                if kutular[i] != etiketler[j][:4]:
                    goruntuler.append(bolge_hazirla(ref, kontrol, kutular[i]))
                    siniflar.append(etiketler[j][4] - 1)

    return np.stack(goruntuler), np.array(siniflar, dtype=np.int32)


def model_kur():
    model = keras.Sequential([
        layers.Input((BOYUT, BOYUT, 3)),
        layers.Rescaling(1.0 / 255),
        layers.RandomFlip("horizontal_and_vertical"),
    ])
    for filtre in (16, 32, 64):
        model.add(layers.Conv2D(filtre, 3, padding="same", use_bias=False))
        model.add(layers.BatchNormalization(momentum=0.9))
        model.add(layers.ReLU())
        model.add(layers.MaxPooling2D(2))

    model.add(layers.Flatten())
    model.add(layers.Dense(64, activation="relu"))
    model.add(layers.Dropout(0.3))
    model.add(layers.Dense(len(HATALAR), activation="softmax"))
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model


def egit():
    keras.utils.set_random_seed(42)
    x, y = veri_oku("egitim")
    x_d, y_d = veri_oku("dogrulama")
    print(f"Eğitim örneği: {len(x)}, doğrulama örneği: {len(x_d)}")
    MODEL.parent.mkdir(exist_ok=True)
    SONUCLAR.mkdir(exist_ok=True)
    model = model_kur()
    model.summary()
    takip = [
        keras.callbacks.ModelCheckpoint(MODEL, monitor="val_loss", save_best_only=True),
        keras.callbacks.CSVLogger(SONUCLAR / "egitim.csv"),
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2),
        keras.callbacks.EarlyStopping(monitor="val_loss", patience=5),
    ]
    model.fit(x, y, validation_data=(x_d, y_d), batch_size=64, epochs=25,
              callbacks=takip, verbose=2)
    print(f"En iyi model kaydedildi: {MODEL.name}")


if __name__ == "__main__":
    egit()
