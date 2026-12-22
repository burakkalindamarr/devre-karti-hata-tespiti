"""Kullanıcının yüklediği kart çiftini, kontrol kartının koordinatlarında hazırla."""

import cv2
import numpy as np

from arayuz_veri import cift_kontrol

# Desteklenen aralığın dışını da ara. Örneğin 13 px kaymayı 12'ye yuvarlama.
ARAMA = 20
KAYMA_SINIRI = 12
EN_AZ_UYUM = 0.80


def kontrast_duzelt(goruntu, ad):
    """Tek tük siyah/beyaz piksellerden etkilenmeden kullanılan ton aralığını bul."""
    histogram = cv2.calcHist([goruntu], [0], None, [256], [0, 256]).cumsum()
    alt, ust = np.searchsorted(histogram, [goruntu.size * .005, goruntu.size * .995])
    aralik = int(ust - alt)
    if aralik < 32:
        raise ValueError(f"{ad} görüntüsünde yeterli ayrıntı yok. Daha net ve kontrastlı bir görüntü seç.")
    if aralik >= 240:
        return goruntu, None
    tablo = np.rint((np.arange(256) - alt) * (255 / aralik)).clip(0, 255).astype(np.uint8)
    return cv2.LUT(goruntu, tablo), [int(alt), int(ust)]


def kayma_bul(ref, kontrol):
    """Merkezdeki desenin kontrol görüntüsünde en iyi eşleştiği noktayı ara."""
    r = ARAMA
    merkez = ref[r:-r, r:-r]
    # Sabit şablonla normalize korelasyon anlamlı bir ölçüm vermez.
    if cv2.meanStdDev(merkez)[1].item() < 5:
        raise ValueError("Referansın merkezinde yeterli desen yok. Kartı görüntünün ortasına getir.")
    benzerlik = cv2.matchTemplate(kontrol, merkez, cv2.TM_CCOEFF_NORMED)
    _, en_iyi, _, (x, y) = cv2.minMaxLoc(benzerlik)
    ilk = float(benzerlik[r, r])
    if en_iyi < EN_AZ_UYUM:
        raise ValueError("Görüntüler yeterince eşleşmiyor. Aynı kartın aynı yön ve ölçekteki iki görüntüsünü seç.")
    # Küçük ölçüm farklarıyla zaten hizalı kartı oynatma.
    if ilk >= EN_AZ_UYUM and en_iyi - ilk < .012:
        return 0, 0, ilk, ilk
    dx, dy = x - r, y - r
    if max(abs(dx), abs(dy)) > KAYMA_SINIRI:
        raise ValueError(f"Kayma çok büyük. İki görüntüyü her eksende en fazla {KAYMA_SINIRI} piksel farkla hizala.")
    # Tekrarlayan yollarda birden çok eşit derecede iyi konum olabilir.
    benzerlik[max(0, y-2):y+3, max(0, x-2):x+3] = -1
    if en_iyi - benzerlik.max() < .005:
        raise ValueError("Hizalama belirsiz. Görüntüleri aynı konumda yeniden çek veya kırp.")
    return dx, dy, ilk, en_iyi


def referansi_olcekle(ref, kontrol):
    """Kontrol kartının özgün piksellerini ve koordinatlarını koru."""
    h, w = kontrol.shape
    rh, rw = ref.shape
    if min(h, w, rh, rw) < 64:
        raise ValueError("Görüntünün her kenarı en az 64 piksel olmalı.")
    if ref.shape == kontrol.shape:
        return ref
    # Yeniden boyutlandırmada kısa kenarda en fazla bir piksel yuvarlama farkı.
    if abs(w * rh - h * rw) > max(w, h, rw, rh):
        raise ValueError("En-boy oranları farklı. Aynı alanı gösteren, aynı oranda iki görüntü seç.")
    yontem = cv2.INTER_AREA if w < rw else cv2.INTER_LINEAR
    return cv2.resize(ref, (w, h), interpolation=yontem)


def yuklemeyi_hazirla(ref, kontrol):
    cift_kontrol(ref, kontrol)
    ref, ref_ton = kontrast_duzelt(ref, "Referans")
    kontrol, kontrol_ton = kontrast_duzelt(kontrol, "Kontrol")
    dx, dy, once, sonra = kayma_bul(ref, kontrol)
    h, w = ref.shape
    x1, y1 = max(0, dx), max(0, dy)
    x2, y2 = min(w, w + dx), min(h, h + dy)
    if dx or dy:
        # Ortak alan dışında fark sıfır kalır. Kaydırmada taşan pikseli karşı uca sarma.
        hizali = kontrol.copy()
        hizali[y1:y2, x1:x2] = ref[y1-dy:y2-dy, x1-dx:x2-dx]
        ref = hizali
    bilgi = dict(dx=dx, dy=dy, once=round(once, 4), sonra=round(sonra, 4),
                 referans_ton=ref_ton, kontrol_ton=kontrol_ton, alan=[x1, y1, x2, y2])
    return ref, kontrol, bilgi
