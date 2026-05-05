# Kaplumbağa Yüz Tanıma Projesi - Gelişim Raporu

## Gün 1: Analiz, Literatür ve Temel Mimari

- **Problemin Tespiti:** Proje kapsamında kaplumbağaları tanımak için %60 başarı oranı hedeflendi. İncelediğim literatürde (örn. Chabrolle & Dumont-Dayot, 2015), fiziksel etiketlemenin (tagging) hayvanlara zarar verdiğini ve güvenilmez olduğunu gösteriliyordu. Bu nedenle, bireylerin göz arkasındaki (post-ocular) pullarının şekline dayalı, hayvanlara zarar vermeyen (non-invasive) "Fotoğrafla Tanımlama" (Photo-ID) yöntemini seçtim.

- **Mimari Karar:** Tüm işlemleri tek bir dosyaya (monolith) yığmak yerine, kod okunabilirliğini (Clean Code) ve test edilebilirliğini artırmak için sistemi **Çoklu Ajan (Multi-Agent)** mimarisiyle tasarlamaya karar verdim. Python dilini ve bağımlılıkları izole etmek için `venv` sanal ortamını kurdum.

- **Veri Seti:** Kaggle üzerinden kaplumbağa yüz koordinatlarını (bounding box) içeren bir veri seti bularak projeye dahil ettim.

---

## Gün 2: Veri İşleme Ajanı (DataProcessorAgent) ve YOLO Koordinatları

- **Geliştirme:** İlk ajanım olan Veri İşleyiciyi yazdım. Amacı, sadece `labels.csv` dosyasını okuyup fotoğraflardaki yüz kısımlarını kırpmaktı.

- **Karşılaşılan Sorun ve Çözüm:** Veri setinin içinde 2023 fotoğraf olmasına rağmen sadece 1326'sının etiketi vardı. Etiketsiz olan 697 fotoğrafı (kirli veri) sistemden tamamen dışladım. Ayrıca, CSV'den gelen koordinatlar YOLO formatında normalize edilmişti (0 ile 1 arası). Bunları, OpenCV'nin kullanabileceği piksel değerlerine çevirmek için matematiksel bir formül (`_normalized_to_pixel`) yazarak koda entegre ettim. Sistem sıfır hata ile 1326 yüzü başarıyla kırptı.

---

## Gün 3: Özellik Çıkarıcı Ajan (TurtleMatcherAgent) ve Algoritma Seçimi

- **Algoritma:** Kırpılan yüzlerdeki pulları tespit etmek için OpenCV'nin **ORB** algoritmasını kullandım. Sualtı fotoğraflarının kalitesi düşük olduğu için, algoritmaya girmeden önce fotoğrafların kontrastını **CLAHE** yöntemiyle iyileştirdim.

- **Filtreleme:** Sahte eşleşmeleri önlemek (yanlış pozitif oranını düşürmek) için "Lowe's Ratio Test" (0.75 eşik değeri) kullandım. Ajanımı ilk test ettiğimde, iki farklı kaplumbağayı %1.67 gibi düşük bir oranla eşleştirdi; yani sistemin farklı bireyleri ayırt edebildiğini kanıtladım.

---

## Gün 4: Orkestrasyon ve Nihai Testler

- **Sistem Entegrasyonu:** Ajanları yönetmesi için `TurtleIDSystem` adında bir ana sınıf oluşturdum.

- **Sonuç:** Yaptığım testler sonucunda sistem **%94.55** gibi yüksek bir kendini tanıma başarı oranına ulaştı. Hedeflenen %60'lık sınır aşıldı. En önemlisi, farklı bireyleri karşılaştırdığım çapraz testlerde **0 yanlış pozitif** elde ettim; sistem hiçbir kaplumbağayı bir başkasıyla karıştırmıyor.

---

## Gün 5: Full-Stack Entegrasyonu ve Web Arayüzü (Marine Dashboard)

- **API Köprüsü (FastAPI):** Python ajanlarımı sadece terminalde çalışan bir betik olmaktan çıkarıp dış dünyaya açmak için FastAPI kullanarak bir sunucu köprüsü (`server.py`) mimarisi kurdum. Böylece yazdığım algoritma, gerçek zamanlı HTTP isteklerini karşılayabilen bir web servisine dönüştü.

- **Kullanıcı Arayüzü (React & Tailwind):** Araştırmacıların kaplumbağa fotoğraflarını kolayca sisteme yükleyip analiz edebilmesi için React, TypeScript ve Tailwind CSS teknolojilerini kullanarak "Deniz Biyolojisi Araştırma Laboratuvarı" konseptinde profesyonel ve modern bir web arayüzü (Frontend) geliştirdim.

- **Canlı Doğrulama:** Tasarladığım arayüzü FastAPI sunucuma bağlayarak sistemi uçtan uca test ettim. Yüklenen fotoğrafların arka plandaki ajanlar tarafından saniyeler içinde işlenip, matematiksel eşleşme yüzdelerinin arayüze başarıyla yansıdığını doğruladım. Projemi algoritmik bir temelden çıkarıp, tam teşekküllü (Full-Stack) bir karar destek sistemi olarak tamamladım.
