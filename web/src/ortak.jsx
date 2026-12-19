import React, { useEffect, useRef } from 'react'
import { X, CircleAlert } from 'lucide-react'

export const renk = ['#92a2ad', '#ff756d', '#ffbc55', '#b199ff', '#51b7ff', '#41ddba', '#fa89bc']
export const turler = [
  '',
  'Kopuk yol',
  'Kısa devre',
  'Kenar oyuğu',
  'Çıkıntı',
  'Fazladan bakır',
  'Küçük delik',
]
export const oran = (n, k = 1) =>
  n.toLocaleString('tr-TR', {
    style: 'percent',
    minimumFractionDigits: k,
    maximumFractionDigits: k,
    roundingMode: 'halfEven',
  })
export const puan = (n) => (n > 0.999 ? '> %99,9' : oran(n))
export const sayi = (n) => n.toLocaleString('tr-TR')
export const iki = (n) => String(n).padStart(2, '0')
export const kaynak = (k) =>
  k.no.startsWith('K-') ? 'Yüklenen kart' : k.bolum === 'egitim' ? 'Eğitim örneği' : 'Doğrulama örneği'

export async function getir(yol, ayarlar = {}) {
  let cevap
  try {
    cevap = await fetch('/api/' + yol, ayarlar)
  } catch {
    throw Error('Sunucuya ulaşılamadı. Python uygulamasının açık olduğundan emin ol.')
  }
  const sonuc = await cevap.json().catch(() => null)
  if (!cevap.ok || !sonuc)
    throw Error(
      typeof sonuc?.detail === 'string'
        ? sonuc.detail
        : 'İşlem tamamlanamadı. Dosyaları ve sunucuyu kontrol et.',
    )
  return sonuc
}
export function indir(ad, veri) {
  const link = document.createElement('a')
  link.href = veri instanceof Blob ? URL.createObjectURL(veri) : veri
  link.download = ad
  link.click()
  if (veri instanceof Blob) setTimeout(() => URL.revokeObjectURL(link.href), 2000)
}
export function Modal({ baslik, kapat, children, className = '' }) {
  const el = useRef()
  useEffect(() => {
    const dialog = el.current
    dialog.showModal()
    document.body.style.overflow = 'hidden'
    return () => {
      dialog.close()
      document.body.style.overflow = ''
    }
  }, [])
  return (
    <dialog
      ref={el}
      className={'modal ' + className}
      onCancel={(e) => {
        e.preventDefault()
        kapat()
      }}
      onClick={(e) => {
        if (e.target === el.current) kapat()
      }}
      aria-label={baslik}
    >
      <div className="modal-inner">
        <div className="flex items-center justify-between gap-3">
          <h2>{baslik}</h2>
          <button className="icon" title="Kapat" onClick={kapat}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
export function Uyari({ children }) {
  return (
    <div className="uyari flex items-start gap-2" role="alert">
      <CircleAlert size={17} className="shrink-0 mt-0.5" />
      {children}
    </div>
  )
}
export function Sekmeler({ liste, deger, sec, ad }) {
  return (
    <div role="group" aria-label={ad} className="sekme">
      {liste.map(([k, yazi, Ikon]) => (
        <button key={k} onClick={() => sec(k)} aria-pressed={deger === k}>
          {Ikon && <Ikon />}
          {yazi}
        </button>
      ))}
    </div>
  )
}

// Gri tonları yalnızca ekrandaki önizlemede kart ve bakır renklerine dönüştür.
export function kartRengi(kaynak) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => {
      const c = document.createElement('canvas')
      const w = (c.width = img.width),
        h = (c.height = img.height)
      const ctx = c.getContext('2d')
      ctx.drawImage(img, 0, 0)
      const veri = ctx.getImageData(0, 0, w, h)
      const ham = veri.data.slice(),
        piksel = veri.data
      let seed = 1837
      for (let i = 0; i < w * h; i++) {
        const j = i * 4,
          x = i % w,
          y = Math.floor(i / w),
          v = ham[j] / 255
        const kenar =
          ((ham[j - 4] ?? 0) + (ham[j - w * 4] ?? 0) - (ham[j + 4] ?? 0) - (ham[j + w * 4] ?? 0)) / 510
        seed = (1664525 * seed + 1013904223) >>> 0
        const doku = (seed / 4294967295 - 0.5) * 15 + 2 * Math.sin(y * 0.9)
        const isik = 0.83 + 0.12 * Math.cos((x + y) * 0.009) + 0.07 * Math.sin((x + 3 * y) * 0.012)
        const ek = kenar * 73 + doku
        piksel[j] = (1 - v) * 192 * isik + v * 10 + ek
        piksel[j + 1] = (1 - v) * 155 * isik + v * 62 * isik + ek
        piksel[j + 2] = (1 - v) * 93 * isik + v * 53 * isik + ek
      }
      ctx.putImageData(veri, 0, 0)
      resolve(c.toDataURL())
    }
    img.onerror = reject
    img.src = kaynak
  })
}
