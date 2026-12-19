import React, { useState } from 'react'
import { ArrowRight, ChevronLeft, ChevronRight, Download } from 'lucide-react'
import { Uyari, Sekmeler, sayi, oran, renk, iki, indir, kaynak } from './ortak'
import { Ornek, ornekler } from './YeniAnaliz'

export function Genel({ gecmis, goster, analiz, perf, kartlar }) {
  return (
    <div className="sayfa">
      {perf && <Istatistik perf={perf} />}
      <section className="panel icerik">
        <div className="flex items-center justify-between">
          <h3>Son analizler</h3>
          <span className="kucuk">Bu oturum</span>
        </div>
        {gecmis.map((k) => (
          <button key={k.no} className="satir" onClick={() => goster(k)}>
            <img className="w-11 rounded-md" src={k.renkler.kontrol} alt="" />
            <strong className="mono">#{k.no}</strong>
            <span className="muted hidden sm:block">{kaynak(k)}</span>
            <span className="ml-auto">{k.bulgular.length} bölge</span>
            <ChevronRight size={17} />
          </button>
        ))}
        {!gecmis.length && <div className="bos">Henüz kayıt yok.</div>}
      </section>
      {!!kartlar.length && (
        <section className="panel icerik">
          <h3>Örnek kartlar</h3>
          <p className="muted mt-1 mb-5">İncelemek için bir DeepPCB kartı seç.</p>
          <div className="ornekler">
            {ornekler(kartlar)
              .slice(0, 6)
              .map((k) => (
                <Ornek kart={k} key={k.no} sec={analiz} />
              ))}
          </div>
        </section>
      )}
      <a className="btn self-end" href="#performans">
        Test sonuçlarını incele
        <ArrowRight />
      </a>
    </div>
  )
}

const adimlar = [
  ['referans', 'Referans kart', 'Sağlam kartın gri tonlamalı görüntüsü karşılaştırma için temel alınır.'],
  ['kontrol', 'Kontrol kartı', 'Aynı ölçekte ve aynı hizada olması gereken ikinci görüntüde hata aranır.'],
  [
    'fark',
    'Mutlak fark',
    'İki görüntünün karşılıklı piksel değerleri arasındaki farkın mutlak değeri alınır. Farklı alanlar açık renkte görünür.',
  ],
  [
    'ortalama',
    'Ortalama filtresi',
    'Her pikselin çevresindeki 5 × 5 alanın ortalaması alınır. Böylece yol kenarlarındaki ince izlerin etkisi azalır.',
  ],
  [
    'esik',
    'Klasik eşikleme',
    'Değeri 190’ın üzerindeki pikseller beyaz, diğerleri siyah yapılır. Beyaz bölgeler olası hataları gösterir.',
  ],
  ['asinma', 'Aşındırma', '3 × 3 elips biçimli çekirdek beyaz alanları daraltır. Çok küçük izler kaybolur.'],
  [
    'acilma',
    'Açılma',
    'Aşındırmadan sonra kalan bölgeler aynı çekirdekle genişletilir. Bu iki işlem birlikte açılmayı oluşturur.',
  ],
  [
    'kapanma',
    'Kapanma',
    '21 × 21 elips biçimli çekirdekle önce genişletme, ardından aşındırma yapılır. Aynı hataya ait yakın parçalar birleşebilir.',
  ],
  ['eski', 'Klasik yöntem', 'Açılma ve kapanmadan sonra bulunan bölgeler. Bu görüntü karşılaştırma içindir.'],
  [
    'hassas',
    'Küçük izler',
    'Yeni yöntem ortalama filtresine geri döner. Eşik 170’e düşürülür. Küçük izleri korumak için aşındırma uygulanmaz.',
  ],
  [
    'birlesik',
    'Aday bölgeler',
    '13 × 13 çekirdekle kapanma uygulanır. Her dış kontura kart sınırları içinde 13 piksel pay eklenir.',
  ],
  [
    'sonuc',
    'Filtre sonucu',
    'Rastgele orman, değişimin yönüne, yoğunluğuna ve kutu boyutuna göre adayları eler. CNN kalan bölgelerin türünü tahmin eder.',
  ],
]
export function Adimlar({ data }) {
  const [i, git] = useState(adimlar.length - 1)
  const [ad, baslik, aciklama] = adimlar[i]
  const src = data.goruntuler[ad]
  return (
    <div className="adim-grid">
      <section className="panel adim-resmi">
        <div className="flex gap-3 items-center justify-between">
          <h3>{baslik}</h3>
          <button className="btn" onClick={() => indir(data.no + '-' + ad + '.png', src)}>
            <Download />
            PNG indir
          </button>
        </div>
        <div className="kutu-kiyas">
          <button aria-pressed={ad === 'eski'} onClick={() => git(adimlar.findIndex((d) => d[0] === 'eski'))}>
            Klasik · {data.sayilar.eski}
          </button>
          <button aria-pressed={ad === 'birlesik'} onClick={() => git(adimlar.length - 2)}>
            Aday · {data.sayilar.aday}
          </button>
          <button aria-pressed={ad === 'sonuc'} onClick={() => git(adimlar.length - 1)}>
            Filtre sonrası · {data.sayilar.kalan}
          </button>
        </div>
        <div className="zemin">
          <img src={src} alt={baslik} />
        </div>
        <div className="flex gap-2 items-center justify-between">
          <button className="btn" onClick={() => git(i - 1)} disabled={!i}>
            <ChevronLeft />
            Önceki
          </button>
          <span className="muted mono text-xs">
            {iki(i + 1)} / {iki(adimlar.length)}
          </span>
          {i === adimlar.length - 1 ? (
            <a href="#analiz" className="btn primary">
              Bulgular
              <ArrowRight />
            </a>
          ) : (
            <button className="btn" onClick={() => git(i + 1)}>
              Sonraki
              <ChevronRight />
            </button>
          )}
        </div>
      </section>
      <div className="panel icerik adim-listesi">
        <h3>Görüntü işleme</h3>
        {adimlar.map(([k, t], j) => (
          <div key={k}>
            <button aria-pressed={i === j} onClick={() => git(j)}>
              <span className="mono">{iki(j + 1)}</span>
              {t}
              <ChevronRight className="ml-auto" size={16} />
            </button>
            {i === j && <p>{aciklama}</p>}
          </div>
        ))}
      </div>
    </div>
  )
}

function Istatistik({ perf }) {
  const g = perf.genel.at(-1)
  return (
    <div className="istatistik">
      {[
        ['Test kartı', sayi(perf.sayi), sayi(g.etiket) + ' etiketli hata'],
        ['Kesinlik', oran(g.kesinlik, 2), sayi(g.tahmin) + ' tahminde ' + sayi(g.dogru) + ' doğru'],
        ['Duyarlılık', oran(g.duyarlilik, 2), sayi(g.FN) + ' kaçan veya yanlış tür'],
        ['F1 skoru', oran(g.F1, 2), 'Konum ve tür birlikte'],
      ].map(([k, v, t]) => (
        <div className="panel" key={k}>
          <span>{k}</span>
          <b>{v}</b>
          <span className="kucuk">{t}</span>
        </div>
      ))}
    </div>
  )
}

function Egitim({ veri }) {
  const [metrik, sec] = useState('accuracy'),
    [sira, goster] = useState(veri.length - 1)
  const dogru = metrik === 'accuracy'
  const deger = (v) => (dogru ? oran(v, 2) : v.toFixed(4).replace('.', ','))
  const tum = veri.flatMap((r) => [r[metrik], r['val_' + metrik]])
  const min = dogru ? Math.floor(Math.min(...tum) * 10) / 10 : 0
  const max = dogru ? 1 : Math.ceil(Math.max(...tum) * 10) / 10
  const x = (i) => 60 + (810 * i) / Math.max(1, veri.length - 1)
  const y = (v) => 240 - (210 * (v - min)) / (max - min || 1)
  const seriler = [
    [metrik, 'Eğitim', renk[5]],
    ['val_' + metrik, 'Doğrulama', renk[3]],
  ]
  const satir = veri[sira]
  return (
    <>
      <div className="flex gap-4 items-center flex-wrap justify-between">
        <h3>CNN eğitimi</h3>
        <Sekmeler
          ad="Eğitim ölçütü"
          deger={metrik}
          sec={sec}
          liste={[
            ['accuracy', 'Doğruluk'],
            ['loss', 'Kayıp'],
          ]}
        />
      </div>
      <p className="muted mt-3">
        Etiketli bölgelerin sınıflandırma başarısı. Bu grafik kart üzerinde konum bulmayı ölçmez.
      </p>
      <div className="flex gap-4 mt-6 flex-wrap items-center">
        <b>Tur {satir.epoch + 1}</b>
        {seriler.map(([k, t, r]) => (
          <span style={{ color: r }} key={k}>
            {t} · {deger(satir[k])}
          </span>
        ))}
      </div>
      <div className="grafik">
        <svg viewBox="0 0 900 280" aria-label="Eğitim ve doğrulama eğrileri">
          {[0, 1, 2, 3, 4].map((i) => {
            const v = min + ((max - min) * i) / 4
            return (
              <g key={i}>
                <text x="47" y={y(v) + 4} textAnchor="end">
                  {dogru ? oran(v, 0) : v.toFixed(2).replace('.', ',')}
                </text>
                <line x1="60" x2="870" y1={y(v)} y2={y(v)} stroke="var(--line)" />
              </g>
            )
          })}
          <line y1="20" y2="245" x1={x(sira)} x2={x(sira)} stroke="#88939f" strokeDasharray="4 6" />
          {seriler.map(([k, t, r]) => (
            <g key={k}>
              <polyline
                points={veri.map((s, i) => x(i) + ',' + y(s[k])).join(' ')}
                stroke={r}
                strokeWidth="2.5"
                fill="none"
              />
              <circle cx={x(sira)} cy={y(satir[k])} r="4" fill={r} />
            </g>
          ))}
          {veri.map((s, i) => (
            <g key={i}>
              <text textAnchor="middle" x={x(i)} y="264">
                {s.epoch + 1}
              </text>
              <rect
                x={x(i) - 400 / veri.length}
                width={810 / Math.max(1, veri.length - 1)}
                height="280"
                fill="transparent"
                onPointerEnter={() => goster(i)}
                onClick={() => goster(i)}
              />
            </g>
          ))}
        </svg>
      </div>
      <input
        className="w-full"
        aria-label="Eğitim turu"
        type="range"
        min="0"
        max={veri.length - 1}
        value={sira}
        onChange={(e) => goster(Number(e.target.value))}
      />
    </>
  )
}

function Matris({ satirlar }) {
  const sutun = Object.keys(satirlar[0]).filter((s) => s !== 'gercek')
  return (
    <>
      <h3>Karışıklık matrisi</h3>
      <p className="muted mt-2">
        Satırlar gerçek türü, sütunlar modelin tahminini gösterir. Yeşil hücreler doğru eşleşmelerdir.
      </p>
      <div className="tablo">
        <table className="matris">
          <thead>
            <tr>
              <th>Gerçek / Tahmin</th>
              {sutun.map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {satirlar.map((s, i) => (
              <tr key={s.gercek}>
                <th>{s.gercek}</th>
                {sutun.map((k, j) => (
                  <td
                    key={k}
                    style={{
                      backgroundColor: s[k]
                        ? 'rgba(' +
                          (i === j ? '46,220,176' : '255,116,95') +
                          ',' +
                          (0.09 + Math.min(0.42, Math.sqrt(s[k]) * 0.017)) +
                          ')'
                        : '#ffffff04',
                    }}
                  >
                    {i === 6 && j === 6 ? '–' : s[k]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

function Puanlar({ veri }) {
  const tur = !!veri[0].tur
  return (
    <>
      <h3>{tur ? 'Hata türüne göre sonuçlar' : 'İşlemlerin sonuca etkisi'}</h3>
      <p className="muted mt-2">
        {tur
          ? 'Doğru tahmin için konum ve tür birlikte değerlendirilir.'
          : 'İlk üç satır klasik yöntemi gösterir. Hassas adaylar ve filtre sonrası satırları yeni yönteme aittir. Son satır hata türünü de hesaba katar.'}{' '}
        Kutular en az 0,50 IoU ile eşleştirilir.
      </p>
      <div className="tablo">
        <table>
          <thead>
            <tr>
              <th>{tur ? 'Hata türü' : 'Yöntem'}</th>
              <th>Etiket</th>
              <th>Tahmin</th>
              <th>Doğru</th>
              <th>Kesinlik</th>
              <th>Duyarlılık</th>
              <th>F1 skoru</th>
            </tr>
          </thead>
          <tbody>
            {veri.map((s, i) => (
              <tr key={i}>
                <td>
                  {tur ? (
                    <>
                      <i className="nokta mr-2" style={{ background: renk[i + 1] }} />
                      {s.tur}
                    </>
                  ) : (
                    s.yontem
                  )}
                </td>
                <td>{sayi(s.etiket)}</td>
                <td>{sayi(s.tahmin)}</td>
                <td>{sayi(s.dogru)}</td>
                <td>{oran(s.kesinlik, 2)}</td>
                <td>{oran(s.duyarlilik, 2)}</td>
                <td>
                  <div className="flex items-center gap-3 justify-end">
                    <div className="cubuk">
                      <i style={{ background: tur ? renk[i + 1] : renk[5], width: 100 * s.F1 + '%' }} />
                    </div>
                    {oran(s.F1, 2)}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
export function Performans({ perf, hata }) {
  const [tab, sec] = useState('turler')
  if (!perf) return hata ? <Uyari>{hata}</Uyari> : <div className="panel bos">Sonuçlar yükleniyor…</div>
  return (
    <div className="sayfa">
      {!perf.ayni && (
        <Uyari>Bu sonuçlar önceki modele ait. Güncellemek için python performans.py komutunu çalıştır.</Uyari>
      )}
      <Istatistik perf={perf} />
      <section className="panel icerik">
        <h3>Konum tespiti · Klasik yöntem ve filtre</h3>
        <div className="grid sm:grid-cols-2 gap-4 mt-4">
          {perf.genel
            .filter((s) => ['Kapanma sonrası', 'Filtre sonrası'].includes(s.yontem))
            .map((s) => (
              <div key={s.yontem}>
                <b>{s.yontem}</b>
                <p className="muted mt-1">
                  {s.FP} yanlış alarm · {s.FN} kaçan bölge · F1 {oran(s.F1, 2)}
                </p>
              </div>
            ))}
        </div>
      </section>
      <section className="panel icerik">
        <div className="mb-6">
          <Sekmeler
            ad="Grafik türü"
            deger={tab}
            sec={sec}
            liste={[
              ['turler', 'Türler'],
              ['genel', 'Yöntemler'],
              ['matris', 'Matris'],
              ['egitim', 'Eğitim'],
            ]}
          />
        </div>
        {tab === 'matris' ? (
          <Matris satirlar={perf.matris} />
        ) : tab === 'egitim' ? (
          <Egitim veri={perf.egitim} />
        ) : (
          <Puanlar veri={perf[tab]} />
        )}
      </section>
    </div>
  )
}
