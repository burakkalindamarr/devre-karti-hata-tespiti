# Devre kartı hata tespiti

Dijital Görüntü Çözümleme dersi için hazırladığım bu projede, sağlam bir devre kartıyla kontrol edilecek kartı karşılaştırarak hatalı bölgeleri bulmayı amaçlıyorum.

İki görüntü arasındaki farkı OpenCV ile çıkarıp şüpheli bölgeleri kutu içine alıyorum. Daha sonra bir evrişimli sinir ağı (CNN) her kutudaki hata türünü tahmin ediyor.

**Test sonucu** · 500 kart çiftindeki 3.140 hatanın 2.904'ünü doğru yerde ve doğru türde buldum. Sistemin F1 skoru %93,00 oldu. [Grafikler ve hata analizi](performans.ipynb)

## Kart analizi ekranı

PCB Vision ile örnek bir kart seçebilir veya kendi referans ve kontrol görüntülerinizi yükleyebilirsiniz. Arayüzü React ve Tailwind CSS ile hazırladım. FastAPI, görüntüleri bilgisayarda OpenCV ve eğittiğim CNN ile işler.

İlk kurulumda Python 3.10, Node.js 22.22 ve pnpm 11 kullandım. Proje klasöründe şu komutları çalıştırın. Veri seti, model ve test sonuçları hazırsa ilk kod bloğunu atlayabilirsiniz.

```bash
python -m pip install -r requirements.txt
python veri_indir.py
python veri_hazirla.py
python aday_filtre.py
python model_egit.py
python performans.py
```

Arayüzü bir kez derleyin.

```bash
cd web
pnpm install --frozen-lockfile
pnpm build
cd ..
```

Sonraki açılışlarda proje klasöründe `python uygulama.py` komutunu çalıştırıp [yerel sayfayı](http://127.0.0.1:5055) açın. Arayüz kodunu değiştirirseniz `web` klasöründe tekrar `pnpm build` çalıştırın.

- **Kart analizi** açıldığında eğitim kümesinden bir örnek gösterilir. Kart numarasına tıklayarak 800 eğitim ve 200 doğrulama örneği arasında arama yapabilirsiniz.
- **Yeni analiz** için aynı kartı aynı kadrajda gösteren iki görüntü seçin. En-boy oranları aynı olmalı. Çözünürlükler farklıysa referans, kontrol görüntüsünün boyutuna ölçeklenir. Her kenar 64–4096 piksel olabilir. PNG veya JPEG dosyası başına sınır 5 MB. Renkli görünüm yalnızca önizlemedir. Palet simgesiyle analizde kullanılan gri görüntüyü görebilirsiniz.
- **Bulgular** bölümünde bir satıra tıklayınca aynı bölgenin referans, kontrol ve fark görüntüleri açılır. Model puanı, seçilen türün softmax değeridir. Yanlış alarm olasılığını ölçmez.
- **İşlem adımları** ara görüntüleri, **Performans** ise ayrı tutulan 500 test kartındaki sonuçları ve eğitim eğrilerini gösterir.
- **Deney** ekranında örnek kartın gerçek etiketlerini tahminlerle karşılaştırabilirsiniz. Aynı kutu en fazla bir kez eşleşir. Yüklenen kartlarda etiket bulunmadığından histogram ve ayarlar açılır. Eşik, açılma ve kapanma yalnızca deney maskesini değiştirir. Başlangıçta kartın kendi fark eşiği kullanılır. Açılma kapalıdır, kapanma 13 × 13 boyutundadır.
- **Rapor indir** ile yazdırılabilir HTML raporu, CSV tablosu veya işaretli PNG kaydedebilirsiniz. Son beş analiz sekmenin belleğinde tutulur ve sayfa yenilendiğinde silinir.

### Yüklenen kartları hazırlama

Yüklenen görüntüler gri tonlarda açılır. Palet düğmesiyle renkli önizlemeye geçebilirsiniz. **Ön işlem** düğmesiyle düzeltme öncesi ve sonrası fark görüntülerini karşılaştırabilirsiniz. Hazır DeepPCB örnekleri ve kayıtlı test ölçümleri bu adımdan geçmez.

1. Her görüntünün ton aralığını histogramın %0,5 ve %99,5 noktalarından hesaplıyorum. Aralık 32 seviyeden darsa görüntüyü reddediyorum. 32–239 arasındaysa tonları 0–255 aralığına yayıyorum.
2. Referansın ortasındaki deseni kontrol kartında OpenCV şablon eşleştirmesi ile arıyorum. En iyi normalize korelasyon 0,80’in altındaysa işlem duruyor. Benzer desenli kartlar bu kontrolden geçebilir. Ekrandaki benzerlik değeri bir olasılık değil.
3. Uyum düşükse küçük kopyalarda farklı açıları deniyorum. Eşleşme belirgin şekilde iyileşirse referansı en fazla 5° döndürüyorum. Her eksende en fazla 12 piksel kaydırma yapılabiliyor. Kontrol kartı sabit kalıyor. Örtüşmeyen köşeler ve kenarlar karşılaştırma dışında kalıyor. Perspektif düzeltmesi yok.
4. Ara tonları baskın ve arka plan farkı düşük yüklemelerde eşiği görüntüye göre seçiyorum. 5 × 5 ortalama farkın yüzde 99’luk diliminin dört katını kullanıyorum. Alt sınır 16. Aday kutularına 15 piksel pay ekliyorum. Her adayın referans ve kontrol kesitlerini aynı Otsu eşiğiyle ikili görüntüye çeviriyorum. Zemin koyuysa tonları ters çeviriyorum. Bu kesitleri hem rastgele ormana hem CNN’e veriyorum. Diğer kartlarda eşik 170 ve pay 13 piksel kalıyor.
5. İkili kesitte CNN kısa devre tahmini yaparsa iki ayrı bakır yolun kontrol görüntüsünde birleşip birleşmediğine bakıyorum. Birleşiyorsa sonuç kutusunu her yönde uzun kenarın %15’i kadar genişletiyorum. Ek payı ince bölgelerde sınırlıyorum. Komşu bir bulguyla çakışma olursa kutuyu koruyorum. Bu işlem modelin tahminini ve puanını değiştirmiyor.

`python on_isleme_dogrula.py` ile klasik yöntemin 200 doğrulama kartındaki konum F1 skorlarını karşılaştırabilirsiniz. Kontrol kartıyla birlikte etiket kutularını da kaydırdım. Reddedilen kartların etiketlerini kaçan hata olarak saydım.

| Deneme | Önce | Sonra | Reddedilen çift |
|---|---:|---:|---:|
| Orijinal | %96,50 | %96,78 | 0 |
| 3 piksel sağa | %76,97 | %96,03 | 0 |
| 5 piksel sağa | %20,37 | %96,38 | 0 |
| İki görüntüde %30 kontrast kaybı | %0 | %96,75 | 0 |
| Aynı kontrast kaybı, 4 piksel sola ve 3 piksel aşağı | %0 | %96,27 | 1 |

Bu denemelerde kayma ve kontrast kaybı yapay olarak uygulandı. Yalnızca kutu konumlarını değerlendirdim. CNN’in hata türü tahmini bu ölçüme dahil değil.

## Veri seti

[DeepPCB](https://github.com/tangsanli5201/DeepPCB) veri setinde her örnek için bir referans görüntüsü, bir kontrol görüntüsü ve hataların yerlerini gösteren bir metin dosyası var. Veri seti araştırma amaçlı kullanıma açık. Görüntüleri bu depoya eklemiyorum.

## Kurulum

Python 3.10 ile proje klasöründe şu komutları çalıştırın.

```bash
python -m pip install -r requirements.txt
python veri_indir.py
```

İlk çalıştırmada yaklaşık 87 MB boyutunda bir arşiv indirilir. Görüntüler ve etiketler `veri/PCBData` klasörüne çıkarılır. Aynı komutu tekrar çalıştırınca mevcut dosyalar korunur.

## Veriyi hazırlama

```bash
python veri_hazirla.py
```

Kod, 640 × 640 piksellik görüntüleri okuyup her hata kutusunun kartın sınırları içinde kaldığını ve sınıf numarasının 1–6 arasında olduğunu kontrol eder. Kart numaraları başında sıfır içerebildiği için CSV dosyalarını okurken `no` sütununu metin olarak kullanın.

| Küme | Görüntü çifti | Etiketli hata | Dosya |
|---|---:|---:|---|
| Eğitim | 800 | 5.338 | `veri/egitim.csv` |
| Doğrulama | 200 | 1.535 | `veri/dogrulama.csv` |
| Test | 500 | 3.140 | `veri/test.csv` |
| **Toplam** | **1.500** | **10.013** | |

DeepPCB'nin test listesini olduğu gibi bıraktım. Eğitim ve doğrulama listesindeki `group00041` grubunu doğrulama için ayırdım. Böylece bu gruptaki benzer örnekler eğitim ve doğrulama arasında dağılmadı. Ayrıca kümeler arasında aynı görüntünün tekrarlanmadığını piksel değerleri üzerinden kontrol ettim.

Hata konumları ve türleri `veri/etiketler.csv` dosyasına yazılır. Tablodaki sayılar veri setindeki etiketlerden gelir.

## Kart üzerinde hata arama

```bash
python goruntu_isleme.py 00041000
```

Kart numarasını `egitim.csv` veya `dogrulama.csv` içinden seçin. Kod iki görüntüyü karşılaştırır. Kutuları çizerken etiket dosyasını kullanmaz. `sonuclar/00041000/` klasöründe işaretli kartı (`sonuc.png`), ara görüntüleri ve kutu konumlarını (`kutular.csv`) bulabilirsiniz.

[Hata tespiti defterinde](hata_tespiti.ipynb) işlemleri adım adım gösterdim. Bu yöntem, aynı ölçekte ve hizalanmış kartlar için hazırlandı. 640 × 640 piksel görüntülerde mutlak farkın 5 × 5 komşuluk ortalamasını alıp 190 ile eşikledim. 3 × 3 çekirdekle açılma ince izleri temizledi. 21 × 21 çekirdekle kapanma yakın parçaları birleştirdi. Her kutuya çevreden 13 piksel pay ekledim.

## Konum doğrulama sonuçları

```bash
python dogrula.py
```

Tahmin ve etiket kutularının kesişim alanını birleşim alanına böldüm (IoU). En yüksek örtüşmeden başlayarak oranı en az 0,50 olan kutuları bire bir eşleştirdim. Hata türünü bu ölçüme katmadım.

| İşlem | Eşleşen | Yanlış alarm | Kaçan | F1 |
|---|---:|---:|---:|---:|
| Eşikleme | 1.527 | 667 | 8 | %81,90 |
| Açılma sonrası | 1.488 | 132 | 47 | %94,33 |
| Kapanma sonrası | 1.490 | 63 | 45 | %96,50 |

Açılma ve kapanma sonrasında 604 yanlış alarm elendi ama 37 ek bölge kaçtı. Sonuçlar ayarları seçerken kullandığım 200 doğrulama çiftine ait. 500 test çiftini ayar seçiminde kullanmadım.

Kart bazında sonuçlar `sonuclar/dogrulama.csv` dosyasına yazılır. Örnek kontrolleri veri seti olmadan da `python -m unittest -v` ile çalıştırabilirsiniz.

## Küçük hatalar ve yanlış alarmlar

Klasik yöntemde aşındırma bazı küçük izleri tamamen siliyordu. İkinci yöntemde 5 × 5 ortalama farkı 170 ile eşikledim. Aşındırmayı atlayıp 13 × 13 elipsle kapanma uyguladım. Kutuların çevresinde yine 13 piksel pay var.

Eğitimdeki 800 karttan 9.099 aday çıktı. 5.076 kutu bir etiketle eşleşti, 4.023 kutu eşleşmedi. Kutunun boyutu, merkezindeki ve çevresindeki farkların yoğunluğu ve hangi yönde değiştiği gibi 22 özelliği kullandım. `python aday_filtre.py` bu verileri yerel `modeller/adaylar.npz` dosyasına yazar. Uygulama ilk tahminde bu verilerle 60 ağaçlı bir rastgele orman kurar. Eşleşme puanı en az 0,50 olan kutular CNN'e gider. CNN'in ağırlıklarını değiştirmedim.

Arayüzde **İşlem adımları** bölümünde referans karttan sınıflandırmaya kadar yedi adımı inceleyebilirsiniz. `goruntu_isleme.py` ve `dogrula.py` klasik yöntemi gösterir.

## Hata türünü tahmin etme

Veriyi hazırladıktan sonra aşağıdaki komutları sırasıyla çalıştırın.

```bash
python aday_filtre.py
python model_egit.py
python siniflandir.py 00041000
python cnn_dogrula.py
```

1. İlk komut filtre verilerini hazırlar. Eğitim kodu, doğrulama kaybı en düşük modeli `modeller/kart_cnn.keras` dosyasına kaydeder. Eğitim geçmişi `sonuclar/egitim.csv` dosyasındadır. Model dosyası yerelde kalır. Depoyu ilk kez indirdiğinizde modeli eğitmeniz gerekir.
2. Üçüncü komut bir kartı analiz eder. Numaralı görüntüyü ve tahminleri `sonuclar/00041000/` içinde `tahminler.png` ve `tahminler.csv` olarak kaydeder.
3. Son komut, 200 doğrulama kartının sonuçlarını `sonuclar/cnn_dogrulama.csv` dosyasına yazar.

[CNN defterinde](cnn.ipynb) modelin girişini, örnek bir kartı ve yanlış sınıflandırılan bir bölgeyi inceledim.

### Model nasıl çalışıyor?

Her kutu için sağlam karttan, kontrol kartından ve mutlak farktan birer parça alıyorum. Bu üç kanalı 32 × 32 piksele getiriyorum. Model değerleri 255'e bölüyor. Üç evrişim bloğunda 16, 32 ve 64 filtre, ReLU ve max pooling var. Son katman altı hata türü için birer puan üretiyor.

800 eğitim kartındaki 5.338 etiketli bölgeye, OpenCV'nin bu kartlarda bulduğu 4.753 farklı kırpımı ekledim. Bu ek örneklerin her biri bir etiketle en az 0,50 IoU ile eşleşti. Doğrulama görüntülerini eğitime katmadım. Eğitim 20 tur sürdü. En düşük doğrulama kaybına 15. turda ulaştım.

### Doğrulamada ne buldum?

| Ölçüm | Doğru / toplam | Oran |
|---|---:|---:|
| Konumu hazır verilen bölgelerde doğru tür | 1.533 / 1.535 | %99,87 |
| Filtre sonrası doğru konumlarda doğru tür | 1.513 / 1.519 | %99,61 |
| Tüm etiketler içinde hem konumu hem türü doğru bulunanlar | 1.513 / 1.535 | %98,57 |

Filtre sonrası 16 bölge kaçtı. CNN eşleşen 6 bölgenin türünü yanlış bildi. 25 kutu hiçbir etiketle eşleşmedi. Yüksek softmax puanı tahminin doğru olduğunu garanti etmiyor.

Bu sayılar doğrulama kümesindeki bir eğitim çalışmasına ait. Test sonuçlarını doğrulama sonuçlarından ayrı hesapladım.

## Örnek inceleme

[Veri inceleme defterinde](veri_inceleme.ipynb) altı hata türünün eğitim kümesinde kaç kez görüldüğünü gösteren grafik var. Bir görüntü çiftinde ortalama 6,67 hata işaretlenmiş.

Kartları yan yana görmek için defteri Jupyter'da açıp kurulum yaptığınız Python ortamını seçin. Son hücredeki `sira` değerini 0 ile 799 arasında değiştirerek başka bir örneğe bakabilirsiniz. Turuncu çerçeveler DeepPCB'nin işaretlediği hata bölgelerini gösterir.

## Bağımsız test sonuçları

DeepPCB'nin 500 test çiftini 15. turdaki kayıtlı modelle değerlendirdim. Önceki yöntemin hata analizinden sonra filtre ayarlarını doğrulama kartlarında seçtim. Karşılaştırmada aynı test kartlarını tekrar kullandım. Bir tahmini doğru saymak için kutunun bir etiketle eşleşmesi (IoU ≥ 0,50) ve hata türünün doğru olması gerekiyor.

| Ölçüm | Sonuç |
|---|---:|
| Konumu verilen kutularda CNN doğruluğu | %99,01 |
| Filtre sonrası konum F1 skoru | %93,87 |
| Konum ve tür birlikte değerlendirildiğinde kesinlik | %93,53 |
| Konum ve tür birlikte değerlendirildiğinde duyarlılık | %92,48 |
| Genel F1 skoru | %93,00 |
| Altı hata türünün F1 ortalaması | %93,29 |

| Aynı 500 kartta karşılaştırma | Klasik yöntem + CNN | Filtreli yöntem + CNN |
|---|---:|---:|
| Konum ve tür F1 | %84,75 | %93,00 |
| Yanlış alarm | 585 | 174 |
| Kaçan bölge | 340 | 209 |
| Yanlış tür | 35 | 27 |
| Eksiksiz ve fazladan kutusuz kart | 226 | 334 |

Alanı en küçük dörtte birlik grupta (986 piksel kare ve altı, 788 kutu) kaçan hata sayısı 162’den 56’ya indi. Kısa devrede konum ve türü doğru tahmin edilen sayı 433’ten 429’a düştü. 174 yanlış alarmın 96’sında CNN puanı 0,99’un üzerinde kaldı. Testteki her kartta hata etiketi olduğu için sonuçlar tamamen sağlam kartlardaki yanlış alarm oranını göstermiyor.

### Analizi çalıştırma

Veriyi hazırlayıp modeli eğittikten sonra proje klasöründe aşağıdaki komutları çalıştırın.

```bash
python performans.py
python grafikler.py
```

[Performans defterinde](performans.ipynb) eğitim eğrileri, hata dağılımı, karışıklık matrisi ve aşamalara göre sonuçlar yer alıyor. Örnek kart görüntülerini görmek için defteri yerelde çalıştırın.

- `sonuclar/performans/genel.csv` ve `turler.csv` genel ve sınıf bazında sonuçları içerir.
- `kartlar.csv` her adımda bulunan bölgeleri, `bolgeler.csv` tek tek eşleşmeleri gösterir. 0 kodu eşleşme olmadığını belirtir. Kart numaralarını metin olarak okuyun.
- `matris.csv` tüm sistemi, `cnn_matrisi.csv` konumu hazır verilen kutulardaki sınıflandırmayı gösterir.
- Aynı klasörde beş grafik ve CNN, filtre verileri ve eşiklerin ortak SHA-256 özeti bulunur.
