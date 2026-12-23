"""Kullanıcının yüklediği kart çiftini, kontrol kartının koordinatlarında hazırla."""

import cv2
import numpy as np

from kart.arayuz_veri import cift_kontrol

# Desteklenen aralığın dışını da ara. Örneğin 13 px kaymayı 12'ye yuvarlama.
ARAMA = 20
KAYMA_SINIRI = 12
ACI_SINIRI = 5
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


def dondur(resim, aci, dx=0, dy=0, kenar=cv2.BORDER_REPLICATE):
    h, w = resim.shape
    matris = cv2.getRotationMatrix2D(((w-1)/2, (h-1)/2), aci, 1)
    matris[:, 2] += (dx, dy)
    return cv2.warpAffine(resim, matris, (w, h), borderMode=kenar)


def eslesme(ref, kontrol, pay=ARAMA):
    merkez = ref[pay:-pay, pay:-pay]
    if cv2.meanStdDev(merkez)[1].item() < 5:
        raise ValueError("Referansın merkezinde yeterli desen yok. Kartı görüntünün ortasına getir.")
    return cv2.matchTemplate(kontrol, merkez, cv2.TM_CCOEFF_NORMED)


def aci_bul(ref, kontrol):
    """Önce küçük kopyada tam dereceleri, sonra en iyi açının çevresini dene."""
    aci = 0
    for boy, adim in [(320, 1), (640, .1), (1280, .01)]:
        oran = min(1, boy / max(ref.shape))
        a, b = [cv2.resize(g, None, fx=oran, fy=oran, interpolation=cv2.INTER_AREA)
                for g in (ref, kontrol)]
        pay = min(round(ARAMA * oran), min(a.shape) // 3)
        if pay < 1 or cv2.meanStdDev(a[pay:-pay, pay:-pay])[1].item() < 5:
            return 0
        acilar = [aci + i * adim for i in range(-6, 7)]
        aci = max(acilar, key=lambda t: eslesme(dondur(a, t), b, pay).max())
    # Sınırda küçük ölçüm sapmaları olabilir. Uygulanan dönüş 5°'yi geçmesin.
    if abs(aci) <= ACI_SINIRI + .25:
        aci = max(-ACI_SINIRI, min(ACI_SINIRI, aci))
    return round(aci, 2)


def kayma_bul(benzerlik):
    """En iyi eşleşmenin merkezden uzaklığını ve güvenilirliğini kontrol et."""
    r = ARAMA
    _, en_iyi, _, (x, y) = cv2.minMaxLoc(benzerlik)
    ilk = float(benzerlik[r, r])
    if en_iyi < EN_AZ_UYUM:
        raise ValueError("Görüntüler yeterince eşleşmiyor. Aynı kartı aynı kadrajda ve en fazla 5° açı farkıyla seç.")
    # Küçük ölçüm farklarıyla zaten hizalı kartı oynatma.
    if ilk >= EN_AZ_UYUM and en_iyi - ilk < .012:
        return 0, 0, ilk
    dx, dy = x - r, y - r
    if max(abs(dx), abs(dy)) > KAYMA_SINIRI:
        raise ValueError(f"Kayma çok büyük. İki görüntüyü her eksende en fazla {KAYMA_SINIRI} piksel farkla hizala.")
    # Tekrarlayan yollarda birden çok eşit derecede iyi konum olabilir.
    benzerlik[max(0, y-2):y+3, max(0, x-2):x+3] = -1
    if en_iyi - benzerlik.max() < .005:
        raise ValueError("Hizalama belirsiz. Görüntüleri aynı konumda yeniden çek veya kırp.")
    return dx, dy, en_iyi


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
    uyum = eslesme(ref, kontrol)
    once = float(uyum[ARAMA, ARAMA])
    aci = 0
    # Düz kartları gereksiz yere döndürme. Açı ancak uyumu belirgin artırırsa kullanılır.
    if uyum.max() < .96:
        aday = aci_bul(ref, kontrol)
        # Uzun kenarın ucunda bir pikselden az oynama varsa dönüşü atla.
        if abs(np.radians(aday)) * max(ref.shape) / 2 >= 1:
            yeni = eslesme(dondur(ref, aday), kontrol)
            if yeni.max() > uyum.max() + .012 and yeni.max() >= EN_AZ_UYUM:
                if abs(aday) > ACI_SINIRI:
                    raise ValueError("Açı farkı çok büyük. En fazla 5° farkla çekilmiş görüntüler seç.")
                aci, uyum = aday, yeni
    dx, dy, sonra = kayma_bul(uyum)
    h, w = ref.shape
    alan = [0, 0, w, h]
    kapsama = 1.0
    if aci or dx or dy:
        # Aynı dönüşümü beyaz bir maskeye uygula. Taşan köşeler hata sayılmasın.
        ortak = dondur(np.full_like(ref, 255), aci, dx, dy, cv2.BORDER_CONSTANT) == 255
        ref = dondur(ref, aci, dx, dy)
        ref[~ortak] = kontrol[~ortak]
        x, y, en, boy = cv2.boundingRect(ortak.astype(np.uint8))
        alan = [x, y, x + en, y + boy]
        kapsama = round(float(ortak.mean()), 5)
    bilgi = dict(dx=dx, dy=dy, aci=aci, once=round(once, 4), sonra=round(sonra, 4),
                 referans_ton=ref_ton, kontrol_ton=kontrol_ton, alan=alan, kapsama=kapsama)
    return ref, kontrol, bilgi
