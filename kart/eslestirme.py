"""Tahmin ve etiket kutularını örtüşme oranına göre eşleştir."""


def iou(a, b):
    """İki kutunun kesişim alanını birleşim alanına böl."""
    en = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    boy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    kesisim = en * boy
    alan_a = (a[2] - a[0]) * (a[3] - a[1])
    alan_b = (b[2] - b[0]) * (b[3] - b[1])
    return kesisim / (alan_a + alan_b - kesisim)


def eslestir(tahminler, gercekler, esik=0.50):
    # En çok örtüşen kutudan başla. Her kutuyu en fazla bir kez say.
    adaylar = []
    for i, tahmin in enumerate(tahminler):
        for j, gercek in enumerate(gercekler):
            oran = iou(tahmin, gercek)
            if oran >= esik:
                adaylar.append((oran, i, j))

    eslesen = {}
    kullanilan = set()
    for oran, i, j in sorted(adaylar, reverse=True):
        if i not in eslesen and j not in kullanilan:
            eslesen[i] = j
            kullanilan.add(j)
    return eslesen
