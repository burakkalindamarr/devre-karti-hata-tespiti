# Devre kartı hata tespiti

Dijital Görüntü Çözümleme dersi için hazırladığım bu uygulama, sağlam bir kartla kontrol kartını karşılaştırır. Kopuk yol, kısa devre, kenar oyuğu, çıkıntı, fazladan bakır ve küçük delik olmak üzere altı hata türünü işaretler.

## Nasıl çalışır?

1. [Ön işlem](kart/on_isleme.py) referansı kontrol görüntüsüne göre ölçekler ve hizalar.
2. [OpenCV](kart/goruntu_isleme.py) iki görüntünün mutlak farkını alır. Ortalama filtresi, eşikleme ve kapanma ile aday bölgeleri bulur.
3. [Rastgele orman](kart/aday_filtre.py) yanlış alarm olabilecek bölgeleri eler.
4. [CNN](kart/siniflandir.py) kalan bölgelerin türünü tahmin eder. Kısa devrelerde iki yolun birleşip birleşmediği kontrol edilerek kutu genişletilebilir.

## İlk kurulum

Python 3.10, Node.js 22 ve pnpm 11 kullandım. Komutları proje klasöründe çalıştırın.
Veri, model ve sonuç dosyaları depoda yer almıyor. İlk kurulumda internet gerekir.

```bash
python -m pip install -r requirements.txt
python -m egitim.veri_indir
python -m egitim.veri_hazirla
python -m kart.aday_filtre
python -m egitim.model_egit
python -m testler.performans
cd web
pnpm install --frozen-lockfile
pnpm build
cd ..
```

## Kullanım

Kurulumdan sonra her açılışta `python uygulama.py` komutunu çalıştırın ve [yerel uygulamayı](http://127.0.0.1:5055/) açın. Uygulama çalışırken terminal açık kalmalı.

**Yeni analiz** bölümünden örnek seçin veya aynı kartın sağlam ve kontrol görüntülerini yükleyin.
İki görüntünün kadrajı ve en-boy oranı aynı olmalı. Her kenar 64–4096 piksel, her PNG veya JPEG dosyası en fazla 5 MB olabilir. Hizalama sınırı 5° dönüş ve her eksende 12 piksel kaymadır.

Kart analizi ekranındaki **Son analizler** bölümünden aynı sekmede açtığınız son 5 karta dönebilirsiniz. Sayfayı yenileyince liste sıfırlanır.
İşlem adımlarını inceleyebilir, sonuçları HTML, PNG veya CSV olarak indirebilirsiniz. Performans sayfasında modelin test sonuçları yer alır.

## Veri ve sonuçlar

[DeepPCB](https://github.com/tangsanli5201/DeepPCB) veri setinin 800 çiftini eğitim, 200 çiftini doğrulama ve 500 çiftini test için kullandım.
Testte 3.140 hatanın 2.904’ü doğru konum ve türde bulundu. **F1 skoru %93,00** oldu.
Doğru konum için tahmin ve etiket kutularının en az %50 örtüşmesi (IoU) gerekiyor. Bu sonuç DeepPCB test kümesine aittir.

## Kod ve testler

[Uygulama](uygulama.py) FastAPI ile çalışır. [Arayüzü](web/src) React ve Tailwind CSS ile hazırladım.
[Eğitim kodları](egitim/), [Jupyter defterleri](defterler/) ve [testler](testler/) ayrı klasörlerde.

Birim testleri için `python -m unittest discover`, performans ölçümü için `python -m testler.performans` kullanın.
Doğrulama örneklerini incelemek için `python -m testler.dogrula` komutuna `konum`, `cnn` veya `on_isleme` ekleyin.
