"""
TurtleID FastAPI Bridge
========================
DataProcessorAgent + TurtleMatcherAgent ajanlarını HTTP üzerinden React
istemcisine sunan ince köprü katmanı.

Endpoints:
  GET  /api/health      → sistem durumu, galeri boyutu
  POST /api/recognize   → yüklenen görseli galerideki tüm bireylerle
                          karşılaştırır ve biyometrik raporu döndürür
"""

from __future__ import annotations

import base64
import logging
import shutil
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from recognition_agent import DEFAULT_FACES_DIR, TurtleMatcherAgent

# ---------------------------------------------------------------------------
# Loglama
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("server")


# ---------------------------------------------------------------------------
# Galeri önbelleği — başlangıçta 1326 yüzden ORB tanımlayıcıları çıkarılır
# ---------------------------------------------------------------------------
class GalleryEntry:
    __slots__ = ("image_id", "descriptors", "keypoint_count")

    def __init__(self, image_id: str, descriptors, keypoint_count: int) -> None:
        self.image_id = image_id
        self.descriptors = descriptors
        self.keypoint_count = keypoint_count


_matcher: TurtleMatcherAgent
_gallery: List[GalleryEntry] = []


def _build_gallery() -> None:
    """processed_faces klasöründeki tüm yüzleri tarayıp özellikleri önceden
    çıkarır. Bu sayede her sorgu için galeri yeniden işlenmez."""
    global _gallery
    _gallery = []

    faces = _matcher.list_face_images()
    logger.info("Galeri inşa ediliyor: %d yüz işlenecek...", len(faces))
    skipped = 0
    t0 = time.time()

    for face_path in faces:
        try:
            feat = _matcher.extract_features(face_path)
            if feat.descriptors is not None and feat.keypoint_count > 0:
                _gallery.append(
                    GalleryEntry(
                        image_id=feat.image_id,
                        descriptors=feat.descriptors,
                        keypoint_count=feat.keypoint_count,
                    )
                )
            else:
                skipped += 1
        except Exception as exc:
            logger.warning("Atlandı %s: %s", face_path.name, exc)
            skipped += 1

    elapsed = round(time.time() - t0, 2)
    logger.info(
        "Galeri hazır: %d giriş · %d atlandı · %ss",
        len(_gallery),
        skipped,
        elapsed,
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Uygulama yaşam döngüsü: önyükleme = galeri hazırla."""
    global _matcher
    _matcher = TurtleMatcherAgent()
    _build_gallery()
    yield
    logger.info("Sunucu kapanıyor.")


# ---------------------------------------------------------------------------
# FastAPI uygulaması
# ---------------------------------------------------------------------------
app = FastAPI(
    title="TurtleID Ajan Ağı API",
    description="Multi-Agent OpenCV/ORB Photo-ID köprüsü",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Yanıt şemaları (Pydantic)
# ---------------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    gallery_size: int
    agents: List[str]
    threshold: float


class RejectionItem(BaseModel):
    id: str
    similarity: float


class RecognitionResponse(BaseModel):
    matched_id: str
    confidence: float
    keypoints_query: int
    keypoints_match: int
    good_matches: int
    total_matches: int
    rejections: List[RejectionItem]
    cropped_image_b64: str
    gallery_size: int
    elapsed_ms: int
    # Açık-küme (open-set) karar mekanizması
    is_match: bool
    verdict_label: str
    verdict_reason: Optional[str] = None
    separation_ratio: float
    match_density: float


# ---------------------------------------------------------------------------
# Açık-küme karar parametreleri
# ---------------------------------------------------------------------------
# Galeride benzer bir yüz olmasa bile sistem en yakın eşleşmeyi seçer.
# Bu yüzden mutlak güven dışında iki ek kapı daha değerlendirilir:
#   1) Top-1 vs Top-2 ayrım oranı — gerçek eşleşme kalabalıktan ayrılmalı.
#   2) Match yoğunluğu (good / min(kp_q, kp_m)) — düşük yoğunluk = silinmış
#      gibi tekstürsüz / alakasız görsel.
GATE_MIN_CONFIDENCE = 60.0       # %
GATE_MIN_SEPARATION = 1.6        # top1.good / top2.good
GATE_MIN_DENSITY = 0.10          # good / min(kp_q, kp_m)


def _evaluate_verdict(
    confidence: float,
    top_good: int,
    runner_up_good: int,
    keypoints_query: int,
    keypoints_match: int,
) -> tuple[bool, str, Optional[str], float, float]:
    """
    Üç-kapılı açık-küme kararlayıcısı.

    Returns:
        (is_match, label, reason, separation_ratio, density)
    """
    separation = top_good / max(runner_up_good, 1)
    density = top_good / max(min(keypoints_query, keypoints_match), 1)

    if confidence < GATE_MIN_CONFIDENCE:
        return (
            False,
            "TANINAMADI",
            f"Güven skoru eşiğin altında (%{confidence:.1f} < %{GATE_MIN_CONFIDENCE}).",
            round(separation, 2),
            round(density, 3),
        )

    if separation < GATE_MIN_SEPARATION:
        return (
            False,
            "EŞLEŞME BULUNAMADI",
            (
                f"En iyi aday diğerlerinden yeterince ayrışmıyor "
                f"(ayrım {separation:.2f}× < {GATE_MIN_SEPARATION}×). "
                f"Görsel galerideki bireylerden farklı olabilir."
            ),
            round(separation, 2),
            round(density, 3),
        )

    if density < GATE_MIN_DENSITY:
        return (
            False,
            "DÜŞÜK KALİTE EŞLEŞME",
            (
                f"Eşleşme yoğunluğu düşük "
                f"({density*100:.1f}% < {GATE_MIN_DENSITY*100:.0f}%). "
                f"Görsel kaplumbağa yüzü olmayabilir veya çok düşük çözünürlükte."
            ),
            round(separation, 2),
            round(density, 3),
        )

    return (
        True,
        "POZİTİF TANIMA",
        None,
        round(separation, 2),
        round(density, 3),
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        gallery_size=len(_gallery),
        agents=["DataAgent", "MatcherAgent", "Orchestrator"],
        threshold=60.0,
    )


@app.post("/api/recognize", response_model=RecognitionResponse)
async def recognize(file: UploadFile = File(...)) -> RecognitionResponse:
    """
    Yüklenen görseli galerideki tüm bireylerle karşılaştırır.

    İşlem akışı:
      1. Görseli geçici dosyaya kaydet (DataAgent rolü).
      2. ORB ile sorgu özelliklerini çıkar (MatcherAgent rolü).
      3. Galeri içindeki her birey için Lowe Oran Testi ile eşleştir.
      4. En yüksek skoru "matched_id" olarak, sonraki 6'sını "rejections"
         olarak döndür.
    """
    if not _gallery:
        raise HTTPException(
            status_code=503,
            detail="Galeri henüz hazır değil. Lütfen biraz sonra deneyin.",
        )

    if not file.filename:
        raise HTTPException(status_code=400, detail="Dosya adı eksik.")

    t_start = time.time()

    # 1) Geçici dosyaya yaz
    suffix = Path(file.filename).suffix.lower() or ".jpg"
    if suffix not in {".jpg", ".jpeg", ".png", ".bmp", ".tiff"}:
        raise HTTPException(
            status_code=400,
            detail=f"Desteklenmeyen dosya türü: {suffix}",
        )

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        try:
            shutil.copyfileobj(file.file, tmp)
        finally:
            file.file.close()
        tmp_path = Path(tmp.name)

    try:
        # 2) Sorgu özellikleri (MatcherAgent)
        query = _matcher.extract_features(tmp_path)
        if query.descriptors is None or query.keypoint_count == 0:
            raise HTTPException(
                status_code=422,
                detail="Görselde kilit nokta tespit edilemedi. "
                "Lütfen daha net bir kaplumbağa yüzü görseli yükleyin.",
            )

        # 3) Galeri ile eşleştirme
        ratio = _matcher._ratio_threshold
        ceiling = _matcher._good_match_ceiling
        bf = _matcher._matcher

        scored: list[tuple[str, float, int, int]] = []
        for entry in _gallery:
            try:
                raw_pairs = bf.knnMatch(query.descriptors, entry.descriptors, k=2)
            except Exception:
                continue

            good = 0
            for pair in raw_pairs:
                if len(pair) == 2:
                    m, n = pair
                    if m.distance < ratio * n.distance:
                        good += 1

            similarity = min((good / ceiling) * 100.0, 100.0)
            scored.append((entry.image_id, similarity, good, entry.keypoint_count))

        if not scored:
            raise HTTPException(
                status_code=500,
                detail="Galeri ile eşleştirme yapılamadı.",
            )

        # 4) Sırala — en yüksek skor matched_id, sonraki 6'sı rejections
        scored.sort(key=lambda x: x[1], reverse=True)
        top = scored[0]
        runner_up_good = scored[1][2] if len(scored) > 1 else 0
        rejection_pool = scored[1:7]

        # Açık-küme verdict değerlendirmesi
        is_match, verdict_label, verdict_reason, separation, density = (
            _evaluate_verdict(
                confidence=top[1],
                top_good=top[2],
                runner_up_good=runner_up_good,
                keypoints_query=query.keypoint_count,
                keypoints_match=top[3],
            )
        )

        # 5) Görseli base64'e çevir (frontend ROI gösterimi için)
        mime = file.content_type or "image/jpeg"
        b64 = base64.b64encode(tmp_path.read_bytes()).decode("ascii")
        b64_uri = f"data:{mime};base64,{b64}"

        elapsed_ms = int((time.time() - t_start) * 1000)

        logger.info(
            "Tanıma → %s · güven %%%s · ayrım %sx · yoğunluk %s · "
            "verdict=%s · %d/%d aday · %dms",
            top[0],
            round(top[1], 2),
            separation,
            density,
            verdict_label,
            len(scored),
            len(_gallery),
            elapsed_ms,
        )

        return RecognitionResponse(
            matched_id=top[0],
            confidence=round(top[1], 2),
            keypoints_query=query.keypoint_count,
            keypoints_match=top[3],
            good_matches=top[2],
            total_matches=query.keypoint_count,
            rejections=[
                RejectionItem(id=r[0], similarity=round(r[1], 2))
                for r in rejection_pool
            ],
            cropped_image_b64=b64_uri,
            gallery_size=len(_gallery),
            elapsed_ms=elapsed_ms,
            is_match=is_match,
            verdict_label=verdict_label,
            verdict_reason=verdict_reason,
            separation_ratio=separation,
            match_density=density,
        )

    finally:
        tmp_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Yerel çalıştırma yardımcısı
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False)
