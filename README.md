# 🐢 Deniz Kaplumbağası Photo-ID — Multi-Agent Sistemi

Deniz kaplumbağalarını yüz bölgesi pul desenlerinden otomatik olarak tanımlayan, multi-agent mimarisi üzerine kurulu bir Photo-ID sistemi. OpenCV ORB özellik çıkarımı ve Lowe's Ratio Test kullanılarak bireysel biyometrik eşleştirme yapılır; sonuçlar gerçek zamanlı bir React arayüzünde sunulur.

---

## Mimari

```
turtle-agent/
├── data_agent.py          # DataProcessorAgent — veri hazırlama
├── recognition_agent.py   # TurtleMatcherAgent — ORB eşleştirme
├── server.py              # FastAPI köprüsü (REST API)
├── main.py                # Orkestratör + doğruluk değerlendirmesi
├── dataset/               # Ham görseller ve işlenmiş yüzler
├── frontend/              # React + Vite + Tailwind arayüzü
├── requirements.txt
├── package.json
└── start.sh               # Tek komutla tüm sistemi başlat
```

### Ajanlar

| Ajan                   | Dosya                  | Sorumluluk                                         |
| ---------------------- | ---------------------- | -------------------------------------------------- |
| **DataProcessorAgent** | `data_agent.py`        | CSV etiket yükleme, görsel tarama, yüz kırpma      |
| **TurtleMatcherAgent** | `recognition_agent.py` | ORB özellik çıkarma, BFMatcher + Lowe's Ratio Test |

---

## Teknoloji Yığını

**Backend**

- Python 3.11+
- OpenCV (`opencv-python-headless`) — ORB, CLAHE, BFMatcher
- FastAPI + Uvicorn — REST API köprüsü
- NumPy, Pandas

**Frontend**

- React 18 + TypeScript
- Vite
- Tailwind CSS
- Lucide React

---

## Kurulum

### 1. Python bağımlılıkları

```bash
cd turtle-agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Frontend bağımlılıkları

```bash
npm run install:frontend
```

---

## Çalıştırma

### Yöntem A — Tek komutla (önerilen)

```bash
./start.sh
```

### Yöntem B — Ayrı terminaller

**Terminal 1 — Backend:**

```bash
npm run backend
```

**Terminal 2 — Frontend:**

```bash
npm run dev
```

| Servis      | URL                              |
| ----------- | -------------------------------- |
| Frontend    | http://localhost:5173            |
| Backend API | http://localhost:8000            |
| API Sağlık  | http://localhost:8000/api/health |

---

## API

### `POST /api/recognize`

Yüklenen görseli galeriyle karşılaştırır.

**İstek:** `multipart/form-data` — `file` alanı (jpg, jpeg, png, bmp, tiff)

**Yanıt:**

```json
{
  "matched_id": "A3F2B1C4",
  "confidence": 72.5,
  "is_match": true,
  "verdict_label": "POZİTİF TANIMA",
  "verdict_reason": null,
  "separation_ratio": 2.1,
  "match_density": 0.15,
  "good_matches": 18,
  "total_matches": 120,
  "keypoints_query": 487,
  "keypoints_match": 512,
  "rejections": [...],
  "gallery_size": 1286,
  "elapsed_ms": 340
}
```

### `GET /api/health`

Sunucu durumu ve galeri boyutunu döndürür.

---

## Açık Küme Karar Mekanizması

Sistem, rastgele görsellerin yanlış pozitif tanınmasını önlemek için üç kapılı bir karar mekanizması uygular:

| Kriter       | Eşik   | Açıklama                          |
| ------------ | ------ | --------------------------------- |
| **Güven**    | ≥ %60  | En iyi eşleşmenin normalize skoru |
| **Ayrım**    | ≥ 1.6× | Top-1 / Top-2 iyi eşleşme oranı   |
| **Yoğunluk** | ≥ %10  | İyi eşleşme / kilit nokta sayısı  |

Herhangi bir kriter sağlanmazsa `is_match: false` ve `verdict_label: "EŞLEŞME BULUNAMADI"` döner.

---

## Doğruluk Değerlendirmesi

`main.py` çalıştırılarak sistem iki aşamada test edilir:

```bash
venv/bin/python main.py
```

- **Kendini-tanıma (Self-Match):** Her görsel kendisiyle karşılaştırılır → özellik çıkarma güvenilirliği ölçülür.
- **Çapraz karşılaştırma (Cross-Match):** Farklı bireylerin ortalama benzerliği raporlanır.

Örnek çıktı:

```
Yüz tanıma başarısı  : %94.55
Çapraz ort. benzerlik: %2.18
```
