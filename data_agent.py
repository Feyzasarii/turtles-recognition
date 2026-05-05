"""
DataProcessorAgent — Veri İşleme Ajanı
=======================================
Deniz kaplumbağası Photo-ID projesi için veri yükleme, doğrulama ve
görsel–etiket eşleştirme işlemlerinden sorumlu tek-sorumluluk (SRP) ajanı.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Loglama yapılandırması
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("DataProcessorAgent")


# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------
DEFAULT_DATASET_DIR = Path(__file__).resolve().parent / "dataset"
DEFAULT_LABELS_CSV = DEFAULT_DATASET_DIR / "labels.csv"
DEFAULT_IMAGES_DIR = DEFAULT_DATASET_DIR / "images" / "IMAGES_512"
SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff"}
DEFAULT_OUTPUT_DIR = DEFAULT_DATASET_DIR / "processed_faces"
DEFAULT_IMAGE_SIZE = 512


# ---------------------------------------------------------------------------
# Veri sınıfı — tek bir bounding-box kaydını temsil eder
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class BBoxRecord:
    """Bir görsel için YOLO formatında normalize bounding-box kaydı."""

    image_id: str
    cx: float  # merkez x (normalize)
    cy: float  # merkez y (normalize)
    w: float   # genişlik  (normalize)
    h: float   # yükseklik (normalize)


# ---------------------------------------------------------------------------
# Ana ajan sınıfı
# ---------------------------------------------------------------------------
class DataProcessorAgent:
    """
    Veri işleme ajanı.

    Sorumlulukları (Single Responsibility):
      1. CSV etiket dosyasını yüklemek ve yapısını raporlamak.
      2. Görselleri tarayıp etiketlerle eşleştirmek.
      3. Eşleşme istatistiklerini raporlamak.
      4. Eşleşen yüzleri kırpıp diske kaydetmek.
    """

    def __init__(
        self,
        labels_csv: Path = DEFAULT_LABELS_CSV,
        images_dir: Path = DEFAULT_IMAGES_DIR,
        output_dir: Path = DEFAULT_OUTPUT_DIR,
        image_size: int = DEFAULT_IMAGE_SIZE,
    ) -> None:
        """
        Args:
            labels_csv: Etiketlerin bulunduğu CSV dosyasının yolu.
            images_dir: 512×512 görsellerin bulunduğu klasörün yolu.
            output_dir: Kırpılmış yüzlerin kaydedileceği klasör.
            image_size: Görsellerin piksel boyutu (varsayılan 512).
        """
        self._labels_csv = Path(labels_csv)
        self._images_dir = Path(images_dir)
        self._output_dir = Path(output_dir)
        self._image_size = image_size
        self._df: Optional[pd.DataFrame] = None
        self._image_paths: dict[str, Path] = {}  # image_id -> dosya yolu
        self._matched_records: List[BBoxRecord] = []

    # -----------------------------------------------------------------------
    # 1) CSV yükleme ve yapı raporlama
    # -----------------------------------------------------------------------
    def load_labels(self) -> pd.DataFrame:
        """
        CSV dosyasını yükler, sütun başlıklarını ve genel yapıyı terminale
        yazdırır.

        Returns:
            Yüklenen DataFrame.

        Raises:
            FileNotFoundError: CSV dosyası bulunamazsa.
            ValueError: CSV boşsa veya beklenen sütunlar eksikse.
        """
        try:
            if not self._labels_csv.exists():
                raise FileNotFoundError(
                    f"Etiket dosyası bulunamadı: {self._labels_csv}"
                )

            self._df = pd.read_csv(self._labels_csv)

            if self._df.empty:
                raise ValueError("CSV dosyası boş — hiçbir veri satırı yok.")

            # Beklenen sütunları doğrula
            expected_cols = {"Image_ID", "x", "y", "w", "h"}
            missing = expected_cols - set(self._df.columns)
            if missing:
                raise ValueError(
                    f"CSV'de beklenen sütunlar eksik: {missing}"
                )

            self._report_csv_structure()
            return self._df

        except FileNotFoundError:
            logger.exception("CSV dosyası bulunamadı.")
            raise
        except ValueError:
            logger.exception("CSV yapısı geçersiz.")
            raise
        except Exception as exc:
            logger.exception("CSV yüklenirken beklenmeyen hata: %s", exc)
            raise

    def _report_csv_structure(self) -> None:
        """CSV yapısını terminale özet olarak yazdırır."""
        assert self._df is not None
        separator = "=" * 60

        print(f"\n{separator}")
        print("📋  CSV YAPI RAPORU")
        print(separator)
        print(f"Dosya         : {self._labels_csv}")
        print(f"Satır sayısı  : {len(self._df)}")
        print(f"Sütun sayısı  : {len(self._df.columns)}")
        print(f"Sütun başlıkları: {list(self._df.columns)}")
        print(f"\nVeri tipleri:\n{self._df.dtypes.to_string()}")
        print(f"\nİlk 5 satır:\n{self._df.head().to_string(index=False)}")
        print(f"\nTemel istatistikler:\n{self._df.describe().to_string()}")
        print(separator)

    # -----------------------------------------------------------------------
    # 2) Görsel tarama
    # -----------------------------------------------------------------------
    def scan_images(self) -> dict[str, Path]:
        """
        Görsel klasörünü tarar ve desteklenen dosyaları {image_id: Path}
        sözlüğüne kaydeder.

        Returns:
            image_id → dosya yolu eşlemesi.

        Raises:
            FileNotFoundError: Görsel klasörü bulunamazsa.
        """
        try:
            if not self._images_dir.exists():
                raise FileNotFoundError(
                    f"Görsel klasörü bulunamadı: {self._images_dir}"
                )

            self._image_paths = {}
            for file in self._images_dir.iterdir():
                if file.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                    image_id = file.stem  # dosya adı (uzantısız)
                    self._image_paths[image_id] = file

            logger.info(
                "Görsel tarama tamamlandı — %d desteklenen dosya bulundu.",
                len(self._image_paths),
            )
            return self._image_paths

        except FileNotFoundError:
            logger.exception("Görsel klasörü bulunamadı.")
            raise
        except Exception as exc:
            logger.exception("Görseller taranırken hata: %s", exc)
            raise

    # -----------------------------------------------------------------------
    # 3) Eşleştirme
    # -----------------------------------------------------------------------
    def match_labels_to_images(
        self,
    ) -> Tuple[List[BBoxRecord], List[str], List[str]]:
        """
        CSV etiketlerini görsel dosyalarıyla eşleştirir.

        Returns:
            Üçlü demet:
              - matched   : Eşleşen BBoxRecord listesi.
              - unmatched_labels : CSV'de olup görseli olmayan Image_ID'ler.
              - unlabeled_images : Görseli olup CSV'de etiketi olmayan ID'ler.

        Raises:
            RuntimeError: Önce load_labels() ve scan_images() çağrılmadıysa.
        """
        if self._df is None:
            raise RuntimeError(
                "Önce load_labels() çağrılmalıdır."
            )
        if not self._image_paths:
            raise RuntimeError(
                "Önce scan_images() çağrılmalıdır."
            )

        label_ids = set(self._df["Image_ID"].astype(str))
        image_ids = set(self._image_paths.keys())

        # Eşleşenler
        common_ids = label_ids & image_ids
        matched: List[BBoxRecord] = []
        for _, row in self._df.iterrows():
            img_id = str(row["Image_ID"])
            if img_id in common_ids:
                matched.append(
                    BBoxRecord(
                        image_id=img_id,
                        cx=float(row["x"]),
                        cy=float(row["y"]),
                        w=float(row["w"]),
                        h=float(row["h"]),
                    )
                )

        # Eşleşmeyenler
        unmatched_labels = sorted(label_ids - image_ids)
        unlabeled_images = sorted(image_ids - label_ids)

        self._matched_records = matched

        self._report_match_results(
            matched, unmatched_labels, unlabeled_images
        )

        return matched, unmatched_labels, unlabeled_images

    def _report_match_results(
        self,
        matched: List[BBoxRecord],
        unmatched_labels: List[str],
        unlabeled_images: List[str],
    ) -> None:
        """Eşleştirme sonuçlarını terminale yazdırır."""
        separator = "=" * 60
        print(f"\n{separator}")
        print("🔗  EŞLEŞTIRME RAPORU")
        print(separator)
        print(f"Eşleşen kayıt sayısı        : {len(matched)}")
        print(f"Etiketi olup görseli olmayan : {len(unmatched_labels)}")
        print(f"Görseli olup etiketi olmayan : {len(unlabeled_images)}")

        if unmatched_labels:
            print(f"\n⚠  Görseli eksik etiketler (ilk 10):")
            for uid in unmatched_labels[:10]:
                print(f"   - {uid}")

        if unlabeled_images:
            print(f"\n⚠  Etiketi eksik görseller (ilk 10):")
            for uid in unlabeled_images[:10]:
                print(f"   - {uid}")

        print(separator)

    # -----------------------------------------------------------------------
    # 4) Yüz kırpma ve kaydetme
    # -----------------------------------------------------------------------
    @staticmethod
    def _normalized_to_pixel(
        cx: float, cy: float, w: float, h: float, img_size: int,
    ) -> Tuple[int, int, int, int]:
        """
        YOLO formatındaki normalize merkez koordinatlarını piksel cinsinden
        (x1, y1, x2, y2) sol-üst / sağ-alt köşe koordinatlarına dönüştürür.

        Hesaplama:
            x1 = (cx - w/2) * img_size
            y1 = (cy - h/2) * img_size
            x2 = (cx + w/2) * img_size
            y2 = (cy + h/2) * img_size

        Args:
            cx: Normalize merkez X.
            cy: Normalize merkez Y.
            w:  Normalize genişlik.
            h:  Normalize yükseklik.
            img_size: Görselin piksel boyutu (kare kabul edilir).

        Returns:
            (x1, y1, x2, y2) piksel koordinatları, [0, img_size] aralığına
            kırpılmış (clamp).
        """
        x1 = int((cx - w / 2) * img_size)
        y1 = int((cy - h / 2) * img_size)
        x2 = int((cx + w / 2) * img_size)
        y2 = int((cy + h / 2) * img_size)

        # Sınır taşmalarını önle
        x1 = max(0, min(x1, img_size))
        y1 = max(0, min(y1, img_size))
        x2 = max(0, min(x2, img_size))
        y2 = max(0, min(y2, img_size))

        return x1, y1, x2, y2

    def crop_and_save_faces(self) -> int:
        """
        Eşleşen her kayıt için görselden yüz bölgesini kırpar ve
        processed_faces klasörüne kaydeder.

        Returns:
            Başarıyla kırpılıp kaydedilen yüz sayısı.

        Raises:
            RuntimeError: Önce match_labels_to_images() çağrılmadıysa.
        """
        if not self._matched_records:
            raise RuntimeError(
                "Önce match_labels_to_images() çağrılarak eşleşme "
                "yapılmalıdır."
            )

        # Çıktı klasörünü oluştur
        try:
            self._output_dir.mkdir(parents=True, exist_ok=True)
            logger.info("Çıktı klasörü hazır: %s", self._output_dir)
        except OSError as exc:
            logger.exception("Çıktı klasörü oluşturulamadı: %s", exc)
            raise

        success_count = 0
        fail_count = 0

        for record in self._matched_records:
            image_path = self._image_paths.get(record.image_id)
            if image_path is None:
                logger.warning(
                    "Görsel yolu bulunamadı, atlanıyor: %s", record.image_id
                )
                fail_count += 1
                continue

            try:
                img = cv2.imread(str(image_path))
                if img is None:
                    logger.warning(
                        "Görsel okunamadı, atlanıyor: %s", image_path
                    )
                    fail_count += 1
                    continue

                # Normalize → piksel dönüşümü
                x1, y1, x2, y2 = self._normalized_to_pixel(
                    record.cx, record.cy, record.w, record.h,
                    self._image_size,
                )

                # Geçerlilik kontrolü
                if x2 <= x1 or y2 <= y1:
                    logger.warning(
                        "Geçersiz bounding-box, atlanıyor: %s → "
                        "(%d,%d,%d,%d)",
                        record.image_id, x1, y1, x2, y2,
                    )
                    fail_count += 1
                    continue

                # Kırpma (NumPy dizi dilimleme: [y1:y2, x1:x2])
                face_crop = img[y1:y2, x1:x2]

                # Kaydet
                output_path = self._output_dir / f"{record.image_id}.jpg"
                cv2.imwrite(str(output_path), face_crop)
                success_count += 1

            except Exception as exc:
                logger.exception(
                    "Kırpma sırasında hata (%s): %s", record.image_id, exc
                )
                fail_count += 1

        # Sonuç raporu
        separator = "=" * 60
        print(f"\n{separator}")
        print("✂️   KIRPMA RAPORU")
        print(separator)
        print(f"Toplam {success_count} adet yüz başarıyla kırpıldı ve kaydedildi.")
        if fail_count:
            print(f"⚠  {fail_count} adet kayıt işlenemedi.")
        print(f"Çıktı klasörü: {self._output_dir}")
        print(separator)

        return success_count

    # -----------------------------------------------------------------------
    # Yardımcı getter'lar
    # -----------------------------------------------------------------------
    @property
    def dataframe(self) -> Optional[pd.DataFrame]:
        """Yüklenen etiket DataFrame'ini döndürür."""
        return self._df

    @property
    def image_paths(self) -> dict[str, Path]:
        """Taranan görsel yolları sözlüğünü döndürür."""
        return dict(self._image_paths)

    def get_image_path(self, image_id: str) -> Optional[Path]:
        """
        Belirtilen Image_ID için dosya yolunu döndürür.

        Args:
            image_id: Aranacak görsel kimliği.

        Returns:
            Dosya yolu veya bulunamazsa None.
        """
        return self._image_paths.get(image_id)


# ---------------------------------------------------------------------------
# Çalıştırılabilir test bloğu
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("  Deniz Kaplumbağası Photo-ID — Veri İşleme Ajanı Testi")
    print("=" * 60)

    agent = DataProcessorAgent()

    # 1) CSV yükle ve yapısını yazdır
    df = agent.load_labels()

    # 2) Görselleri tara
    images = agent.scan_images()

    # 3) Etiket ↔ görsel eşleştir
    matched, unmatched, unlabeled = agent.match_labels_to_images()

    # 4) Yüzleri kırp ve kaydet
    saved = agent.crop_and_save_faces()

    print(f"\n✅ Test tamamlandı. Toplam eşleşen: {len(matched)}, "
          f"kırpılan yüz: {saved}")
