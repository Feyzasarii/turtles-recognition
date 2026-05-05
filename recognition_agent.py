"""
TurtleMatcherAgent — Özellik Çıkarıcı ve Eşleştirici Ajan
==========================================================
Deniz kaplumbağası Photo-ID projesi için kırpılmış yüz görsellerinden
kilit nokta (keypoint) ve tanımlayıcı (descriptor) çıkaran, ardından
iki görseli karşılaştırarak benzerlik skoru üreten ajan.

Kullanılan yöntem:
  - Özellik çıkarma : ORB (Oriented FAST and Rotated BRIEF)
  - Eşleştirme      : BFMatcher + Lowe's Ratio Test
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np

# ---------------------------------------------------------------------------
# Loglama yapılandırması
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("TurtleMatcherAgent")

# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------
DEFAULT_FACES_DIR = Path(__file__).resolve().parent / "dataset" / "processed_faces"

# ORB varsayılan parametreleri
ORB_N_FEATURES = 1000          # Tespit edilecek maksimum kilit nokta sayısı
ORB_SCALE_FACTOR = 1.2         # Piramit ölçek faktörü
ORB_N_LEVELS = 8               # Piramit seviye sayısı

# Lowe's Ratio Test eşiği
RATIO_THRESHOLD = 0.75

# Benzerlik skoru hesabında "iyi eşleşme" referans sayısı.
# Bu değer, skoru %0-100 aralığına normalize etmek için kullanılır.
GOOD_MATCH_CEILING = 120


# ---------------------------------------------------------------------------
# Veri sınıfı — özellik çıkarma sonucu
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FeatureResult:
    """Bir görselden çıkarılan özellik bilgilerini taşır."""

    image_id: str
    keypoint_count: int
    descriptors: Optional[np.ndarray]
    keypoints: tuple  # cv2.KeyPoint nesneleri (pickle-safe değil, referans)


# ---------------------------------------------------------------------------
# Veri sınıfı — eşleştirme sonucu
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class MatchResult:
    """İki görsel arasındaki eşleştirme sonucunu taşır."""

    image1_id: str
    image2_id: str
    total_matches: int
    good_matches: int
    similarity_pct: float  # %0 – %100


# ---------------------------------------------------------------------------
# Ana ajan sınıfı
# ---------------------------------------------------------------------------
class TurtleMatcherAgent:
    """
    Özellik çıkarma ve eşleştirme ajanı.

    Sorumlulukları (Single Responsibility):
      1. Kırpılmış yüz görsellerinden ORB kilit noktaları ve
         tanımlayıcıları çıkarmak.
      2. İki görselin tanımlayıcılarını BFMatcher ile karşılaştırıp
         benzerlik skoru hesaplamak.
    """

    def __init__(
        self,
        faces_dir: Path = DEFAULT_FACES_DIR,
        n_features: int = ORB_N_FEATURES,
        scale_factor: float = ORB_SCALE_FACTOR,
        n_levels: int = ORB_N_LEVELS,
        ratio_threshold: float = RATIO_THRESHOLD,
        good_match_ceiling: int = GOOD_MATCH_CEILING,
    ) -> None:
        """
        Args:
            faces_dir: Kırpılmış yüzlerin bulunduğu klasör yolu.
            n_features: ORB'un tespit edeceği maksimum kilit nokta sayısı.
            scale_factor: ORB piramit ölçek faktörü.
            n_levels: ORB piramit seviye sayısı.
            ratio_threshold: Lowe's Ratio Test eşiği (0–1).
            good_match_ceiling: %100 skoru için referans iyi eşleşme sayısı.
        """
        self._faces_dir = Path(faces_dir)
        self._ratio_threshold = ratio_threshold
        self._good_match_ceiling = good_match_ceiling

        # ORB dedektörünü oluştur
        self._orb = cv2.ORB_create(
            nfeatures=n_features,
            scaleFactor=scale_factor,
            nlevels=n_levels,
        )

        # BFMatcher — ORB (binary descriptor) için Hamming mesafesi kullanılır
        self._matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)

        logger.info(
            "TurtleMatcherAgent başlatıldı — ORB(n=%d), BFMatcher(HAMMING)",
            n_features,
        )

    # -----------------------------------------------------------------------
    # 1) Özellik çıkarma
    # -----------------------------------------------------------------------
    def extract_features(self, image_path: str | Path) -> FeatureResult:
        """
        Bir görselden ORB kilit noktalarını ve tanımlayıcılarını çıkarır.

        İşlem adımları:
          1. Görseli gri tonlamalı (grayscale) olarak oku.
          2. Kontrast iyileştirmesi için CLAHE uygula.
          3. ORB ile kilit nokta ve tanımlayıcı tespit et.

        Args:
            image_path: Görselin dosya yolu.

        Returns:
            FeatureResult nesnesi (keypoints, descriptors vb.).

        Raises:
            FileNotFoundError: Görsel dosyası bulunamazsa.
            ValueError: Görsel okunamazsa veya özellik çıkarılamazsa.
        """
        image_path = Path(image_path)

        try:
            if not image_path.exists():
                raise FileNotFoundError(
                    f"Görsel dosyası bulunamadı: {image_path}"
                )

            # Gri tonlamalı oku
            gray = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
            if gray is None:
                raise ValueError(
                    f"Görsel okunamadı (bozuk veya desteklenmeyen format): "
                    f"{image_path}"
                )

            # CLAHE ile kontrast iyileştirmesi — pul desenlerini belirginleştirir
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)

            # ORB ile kilit nokta ve tanımlayıcı çıkar
            keypoints, descriptors = self._orb.detectAndCompute(enhanced, None)

            if descriptors is None or len(keypoints) == 0:
                logger.warning(
                    "Hiçbir kilit nokta bulunamadı: %s", image_path.name
                )
                return FeatureResult(
                    image_id=image_path.stem,
                    keypoint_count=0,
                    descriptors=None,
                    keypoints=(),
                )

            logger.debug(
                "%s → %d kilit nokta tespit edildi.",
                image_path.name,
                len(keypoints),
            )

            return FeatureResult(
                image_id=image_path.stem,
                keypoint_count=len(keypoints),
                descriptors=descriptors,
                keypoints=tuple(keypoints),
            )

        except (FileNotFoundError, ValueError):
            raise
        except Exception as exc:
            logger.exception(
                "Özellik çıkarma sırasında beklenmeyen hata (%s): %s",
                image_path.name,
                exc,
            )
            raise

    # -----------------------------------------------------------------------
    # 2) Benzerlik hesaplama
    # -----------------------------------------------------------------------
    def calculate_similarity(
        self,
        image1_path: str | Path,
        image2_path: str | Path,
    ) -> MatchResult:
        """
        İki kırpılmış yüz görselini karşılaştırarak benzerlik skoru üretir.

        İşlem adımları:
          1. Her iki görselden özellik çıkar.
          2. BFMatcher.knnMatch ile k=2 en yakın komşu eşleştirmesi yap.
          3. Lowe's Ratio Test uygulayarak iyi eşleşmeleri filtrele.
          4. İyi eşleşme sayısını normalize ederek %0-100 skor hesapla.

        Args:
            image1_path: Birinci görselin dosya yolu.
            image2_path: İkinci görselin dosya yolu.

        Returns:
            MatchResult nesnesi (benzerlik skoru dahil).

        Raises:
            ValueError: Görsellerden birinde özellik çıkarılamazsa.
        """
        try:
            feat1 = self.extract_features(image1_path)
            feat2 = self.extract_features(image2_path)

            # Tanımlayıcı kontrolü
            if feat1.descriptors is None or feat2.descriptors is None:
                logger.warning(
                    "Tanımlayıcı eksik — eşleştirme yapılamıyor: %s vs %s",
                    feat1.image_id,
                    feat2.image_id,
                )
                return MatchResult(
                    image1_id=feat1.image_id,
                    image2_id=feat2.image_id,
                    total_matches=0,
                    good_matches=0,
                    similarity_pct=0.0,
                )

            # kNN eşleştirme (k=2, Lowe's Ratio Test için)
            raw_matches = self._matcher.knnMatch(
                feat1.descriptors, feat2.descriptors, k=2
            )

            # Lowe's Ratio Test — iyi eşleşmeleri filtrele
            good_matches: list = []
            for match_pair in raw_matches:
                if len(match_pair) == 2:
                    m, n = match_pair
                    if m.distance < self._ratio_threshold * n.distance:
                        good_matches.append(m)

            # Benzerlik skoru (%0-100)
            # Üst sınır (ceiling) aşılırsa %100'de sabitlenir.
            similarity = min(
                (len(good_matches) / self._good_match_ceiling) * 100.0,
                100.0,
            )

            result = MatchResult(
                image1_id=feat1.image_id,
                image2_id=feat2.image_id,
                total_matches=len(raw_matches),
                good_matches=len(good_matches),
                similarity_pct=round(similarity, 2),
            )

            logger.info(
                "Eşleştirme: %s vs %s → %d/%d iyi eşleşme, %%%s benzerlik",
                result.image1_id,
                result.image2_id,
                result.good_matches,
                result.total_matches,
                result.similarity_pct,
            )

            return result

        except Exception as exc:
            logger.exception(
                "Benzerlik hesaplanırken hata: %s", exc
            )
            raise

    # -----------------------------------------------------------------------
    # Yardımcı: Klasördeki tüm yüz dosyalarını listele
    # -----------------------------------------------------------------------
    def list_face_images(self) -> List[Path]:
        """
        processed_faces klasöründeki tüm .jpg dosyalarını döndürür.

        Returns:
            Dosya yolu listesi.

        Raises:
            FileNotFoundError: Klasör bulunamazsa.
        """
        if not self._faces_dir.exists():
            raise FileNotFoundError(
                f"Yüz klasörü bulunamadı: {self._faces_dir}"
            )

        faces = sorted(
            f for f in self._faces_dir.iterdir()
            if f.suffix.lower() in {".jpg", ".jpeg", ".png"}
        )
        logger.info("Toplam %d kırpılmış yüz bulundu.", len(faces))
        return faces


# ---------------------------------------------------------------------------
# Çalıştırılabilir test bloğu
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    separator = "=" * 60

    print(f"\n{separator}")
    print("  Deniz Kaplumbağası Photo-ID — Eşleştirme Ajanı Testi")
    print(separator)

    agent = TurtleMatcherAgent()

    # Kırpılmış yüzleri listele
    faces = agent.list_face_images()

    if len(faces) < 2:
        print("⚠  Test için en az 2 kırpılmış yüz gerekli.")
    else:
        # Özellik çıkarılabilen görselleri filtrele
        valid_faces: list[Path] = []
        random.seed(42)
        candidates = random.sample(faces, k=min(200, len(faces)))
        for f in candidates:
            feat = agent.extract_features(f)
            if feat.keypoint_count > 0:
                valid_faces.append(f)
            if len(valid_faces) >= 2:
                break

        if len(valid_faces) < 2:
            print("⚠  Yeterli boyutta en az 2 görsel bulunamadı.")
        else:
            img1, img2 = valid_faces[0], valid_faces[1]

            print(f"\n🔍 Karşılaştırılan görseller:")
            print(f"   1) {img1.name}")
            print(f"   2) {img2.name}")

            # Özellik çıkar ve raporla
            feat1 = agent.extract_features(img1)
            feat2 = agent.extract_features(img2)

            print(f"\n📊 Özellik çıkarma sonuçları:")
            print(f"   {feat1.image_id}: {feat1.keypoint_count} kilit nokta")
            print(f"   {feat2.image_id}: {feat2.keypoint_count} kilit nokta")

            # Benzerlik hesapla
            result = agent.calculate_similarity(img1, img2)

            print(f"\n🔗 Eşleştirme sonucu:")
            print(f"   Toplam eşleşme   : {result.total_matches}")
            print(f"   İyi eşleşme      : {result.good_matches}")
            print(f"   Benzerlik skoru  : %{result.similarity_pct}")

            # Karar
            threshold = 60.0
            if result.similarity_pct >= threshold:
                print(f"\n✅ SONUÇ: Aynı birey olabilir (skor ≥ %{threshold})")
            else:
                print(f"\n❌ SONUÇ: Farklı bireyler (skor < %{threshold})")

    print(separator)
