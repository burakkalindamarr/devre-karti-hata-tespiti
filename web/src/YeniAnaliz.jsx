import React, { useEffect, useState } from 'react'
import {
  ArrowLeftRight,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Images,
  LoaderCircle,
  Search,
  Upload,
  X,
} from 'lucide-react'
import { Modal, Sekmeler, Uyari, kaynak, sayi } from './ortak'

const oncelik = ['13000007', '00041061', '13000121', '20085253', '00041000', '00041020']

export function ornekler(kartlar) {
  const onde = oncelik.map((no) => kartlar.find((k) => k.no === no)).filter(Boolean)
  return [...onde, ...kartlar.filter((k) => !oncelik.includes(k.no))]
}

export function Ornek({ kart, sec, aktif = false }) {
  return (
    <button className="ornek" aria-pressed={aktif} onClick={() => sec(kart)}>
      <img src={'/api/onizleme/' + kart.no} alt="" />
      <div>
        <strong className="mono">#{kart.no}</strong>
        <span className="kucuk">{kaynak(kart)}</span>
      </div>
    </button>
  )
}

function Dosya({ ad, dosya, sec }) {
  const [url, goster] = useState(''),
    [ustu, uzerinde] = useState(false)
  useEffect(() => {
    if (!dosya) {
      goster('')
      return
    }
    const yol = URL.createObjectURL(dosya)
    goster(yol)
    return () => URL.revokeObjectURL(yol)
  }, [dosya])
  return (
    <div className="min-w-0">
      <div className="mb-2 flex items-center justify-between h-7">
        <b>{ad}</b>
        {dosya && (
          <button className="icon" title={ad + ' görselini kaldır'} onClick={() => sec(null)}>
            <X />
          </button>
        )}
      </div>
      <label
        className={'dosya ' + (ustu ? 'ustu' : '')}
        onDragOver={(e) => {
          e.preventDefault()
          uzerinde(true)
        }}
        onDragLeave={() => uzerinde(false)}
        onDrop={(e) => {
          e.preventDefault()
          uzerinde(false)
          sec(e.dataTransfer.files[0])
        }}
      >
        <input
          className="sr-only"
          type="file"
          accept="image/png,image/jpeg"
          aria-label={ad}
          onChange={(e) => {
            sec(e.target.files[0])
            e.target.value = ''
          }}
        />
        {url ? (
          <img src={url} alt={ad} />
        ) : (
          <>
            <Upload size={25} />
            <b>Görüntü seç</b>
            <span className="kucuk">veya buraya bırak</span>
          </>
        )}
      </label>
      {dosya && (
        <p className="truncate kucuk mt-2" title={dosya.name}>
          {dosya.name}
        </p>
      )}
    </div>
  )
}

export default function YeniAnaliz({ kartlar, mod, kapat, analiz, bekle, hata, bildir }) {
  const [tab, degistir] = useState(kartlar.length ? mod : 'yukle')
  const [ara, yaz] = useState(''),
    [sayfa, git] = useState(0),
    [secim, sec] = useState(null)
  const [dosyalar, ata] = useState([null, null])
  const liste = ornekler(kartlar).filter((k) => k.no.includes(ara.replace('#', '').trim()))
  const son = Math.ceil(liste.length / 6)
  const yukle = tab === 'yukle'
  const ekle = (i, d) => {
    bildir('')
    if (d && (!/\.(png|jpe?g)$/i.test(d.name) || d.size > 5 * 1024 * 1024)) {
      bildir('5 MB veya daha küçük bir PNG ya da JPEG seç.')
      d = null
    }
    ata(dosyalar.map((v, j) => (i === j ? d : v)))
  }
  const baslat = () => {
    if (!yukle) {
      analiz(secim)
      return
    }
    const body = new FormData()
    body.append('referans', dosyalar[0])
    body.append('kontrol', dosyalar[1])
    analiz(null, body)
  }
  return (
    <Modal baslik="Yeni analiz" kapat={() => !bekle && kapat()}>
      <fieldset disabled={bekle} className="min-w-0">
        <Sekmeler
          ad="Kart kaynağı"
          deger={tab}
          sec={(k) => {
            degistir(k)
            bildir('')
          }}
          liste={[
            ['ornek', 'Örnek kartlar', Images],
            ['yukle', 'Görüntü yükle', Upload],
          ]}
        />
        {yukle ? (
          <div>
            <p className="muted my-4">
              Aynı kartı aynı açı ve kadrajda gösteren iki görüntü seç. En-boy oranları aynı olmalı.
              Her kenar 64–4096 piksel olabilir. PNG veya JPEG, dosya başına en fazla 5 MB.
            </p>
            <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-2">
              <Dosya ad="Referans" dosya={dosyalar[0]} sec={(d) => ekle(0, d)} />
              <button
                className="icon"
                title="Görüntüleri değiştir"
                onClick={() => {
                  bildir('')
                  ata([...dosyalar].reverse())
                }}
              >
                <ArrowLeftRight />
              </button>
              <Dosya ad="Kontrol" dosya={dosyalar[1]} sec={(d) => ekle(1, d)} />
            </div>
            <p className="kucuk mt-4">
              Boyutlar farklıysa referans, kontrol görüntüsüne göre ölçeklenir. Her eksende 12 piksele kadar
              kayma ve düşük kontrast otomatik düzeltilir.
            </p>
          </div>
        ) : (
          <>
            <label className="arama">
              <Search size={17} />
              <input
                placeholder="Kart numarası ara"
                value={ara}
                onChange={(e) => {
                  yaz(e.target.value)
                  git(0)
                  sec(null)
                }}
              />
            </label>
            <div className="ornekler">
              {liste.slice(sayfa * 6, sayfa * 6 + 6).map((k) => (
                <Ornek
                  key={k.no}
                  kart={k}
                  sec={(k) => {
                    sec(k)
                    bildir('')
                  }}
                  aktif={secim?.no === k.no}
                />
              ))}
            </div>
            {!liste.length ? (
              <p className="bos">
                {kartlar.length
                  ? 'Bu numarayla eşleşen kart yok.'
                  : 'Örnekleri açmak için önce veri setini hazırla.'}
              </p>
            ) : (
              <div className="flex my-3 gap-2 items-center kucuk">
                <span className="mr-auto">{sayi(liste.length)} kart · DeepPCB</span>
                <button
                  className="icon"
                  disabled={!sayfa}
                  title="Önceki sayfa"
                  onClick={() => {
                    git(sayfa - 1)
                    sec(null)
                  }}
                >
                  <ChevronLeft />
                </button>
                {sayfa + 1} / {son}
                <button
                  className="icon"
                  disabled={sayfa + 1 >= son}
                  title="Sonraki sayfa"
                  onClick={() => {
                    git(sayfa + 1)
                    sec(null)
                  }}
                >
                  <ChevronRight />
                </button>
              </div>
            )}
          </>
        )}
        {hata && <Uyari>{hata}</Uyari>}
        <div className="modal-alt">
          <button className="btn" onClick={kapat}>
            Vazgeç
          </button>
          <button
            className="btn primary"
            onClick={baslat}
            disabled={yukle ? !dosyalar.every(Boolean) : !secim}
          >
            {bekle ? (
              <>
                <LoaderCircle className="animate-spin" />
                İnceleniyor
              </>
            ) : (
              <>
                Analizi başlat
                <ArrowRight />
              </>
            )}
          </button>
        </div>
      </fieldset>
    </Modal>
  )
}
