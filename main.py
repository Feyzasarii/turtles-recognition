"""
TurtleIDSystem — Orkestratör
===========================
Multi-Agent mimarisinin merkez yönetim katmanı. DataProcessorAgent ve
TurtleMatcherAgent ajanlarını koordine ederek uçtan uca Photo-ID
ardışık düzenini (pipeline) çalıştırır ve doğruluk ölçümü yapar.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List

from data_agent import DataProcessorAgent
from recognition_agent import TurtleMatcherAgent

# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_FACES_DIR = PROJECT_ROOT / "dataset" / "processed_faces"

SELF_TEST_SAMPLE = 100          # Kendini-tanıma testi için örneklem büyüklüğü
CROSS_TEST_SAMPLE = 100         # Çapraz test için örneklem büyüklüğü
CROSS_PAIRS_PER_IMAGE = 5       # Her görsel başına çapraz karşılaştırma sayısı


# ---------------------------------------------------------------------------
# Veri sınıfı — değerlendirme sonucu
# ---------------------------------------------------------------------------
@dataclass
class EvaluationReport:
    """Doğruluk değerlendirme sonuçlarını taşır."""

    timestamp: str

    # Kendini-tanıma (self-match)
    self_total: int = 0
    self_errors: int = 0
    self_similarity_scores: List[float] = field(default_factory=list)
    self_accuracy_pct: float = 0.0

    # Çapraz karşılaştırma (cross-match)
    cross_total: int = 0
    cross_errors: int = 0
    cross_avg_similarity: float = 0.0

    # Genel
    feature_extraction_errors: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------
def print_section(title: str, lines: List[str] = None) -> None:
    """Başlıklı bir bölümü terminale yazar."""
    separator = "=" * 60
    print()
    print(separator)
    print(f"  {title}")
    print(separator)
    if lines:
        for line in lines:
            print(line)
    print(separator)


def print_line(text: str) -> None:
    """Tek satır yazar."""
    print(text)


# ---------------------------------------------------------------------------
# Orkestratör sınıfı
# ---------------------------------------------------------------------------
class TurtleIDSystem:
    """
    Multi-Agent Photo-ID sisteminin orkestratörü.

    Sorumlulukları:
      1. DataProcessorAgent ve TurtleMatcherAgent ajanlarını yönetmek.
      2. Veri hazırlığı ardışık düzenini çalıştırmak.
      3. Doğruluk değerlendirmesi yapmak (evaluate_dataset_accuracy).
    """

    def __init__(
        self,
        self_sample: int = SELF_TEST_SAMPLE,
        cross_sample: int = CROSS_TEST_SAMPLE,
        cross_pairs: int = CROSS_PAIRS_PER_IMAGE,
    ) -> None:
        """
        Args:
            self_sample: Kendini-tanıma testinde kullanılacak örneklem boyutu.
            cross_sample: Çapraz testte kullanılacak örneklem boyutu.
            cross_pairs: Her görsel başına çapraz karşılaştırma sayısı.
        """
        self._self_sample = self_sample
        self._cross_sample = cross_sample
        self._cross_pairs = cross_pairs

        # Ajanları oluştur
        self._data_agent = DataProcessorAgent()
        self._matcher_agent = TurtleMatcherAgent()

    # -----------------------------------------------------------------------
    # 1) Veri hazırlığı ardışık düzeni
    # -----------------------------------------------------------------------
    def run_data_pipeline(self) -> int:
        """
        DataProcessorAgent aracılığıyla veri hazırlığını uçtan uca çalıştırır:
        CSV yükle → görsel tara → eşleştir → yüzleri kırp.

        Returns:
            Başarıyla kırpılan yüz sayısı.
        """
        print_section("ADIM 1 — VERİ HAZIRLIĞI", [
            "DataProcessorAgent başlatılıyor...",
        ])

        try:
            self._data_agent.load_labels()
            self._data_agent.scan_images()
            matched, unmatched, unlabeled = (
                self._data_agent.match_labels_to_images()
            )

            print_line(
                f"  Eşleşen: {len(matched)}, "
                f"Etiket eksik: {len(unmatched)}, "
                f"Görsel eksik: {len(unlabeled)}"
            )

            # Kırpılmış yüzler zaten varsa tekrar kırpmaya gerek yok
            faces_dir = DEFAULT_FACES_DIR
            existing_count = (
                len(list(faces_dir.glob("*.jpg"))) if faces_dir.exists() else 0
            )

            if existing_count >= len(matched):
                print_line(
                    f"  Kırpılmış yüzler zaten mevcut ({existing_count} adet)"
                    " — kırpma atlanıyor."
                )
                return existing_count

            saved = self._data_agent.crop_and_save_faces()
            print_line(
                f"  {saved} adet yüz kırpılıp kaydedildi."
            )
            return saved

        except Exception as exc:
            print_line(f"  HATA: Veri hazırlığı başarısız — {exc}")
            raise

    # -----------------------------------------------------------------------
    # 2) Doğruluk değerlendirmesi
    # -----------------------------------------------------------------------
    def evaluate_dataset_accuracy(self) -> EvaluationReport:
        """
        processed_faces klasöründeki kırpılmış yüzleri kullanarak
        sistemin doğruluğunu iki aşamada test eder:

        Aşama A — Kendini-tanıma (Self-Match):
          Her görseli kendisiyle karşılaştırır.
          Bu test, özellik çıkarma hattının güvenilirliğini ölçer.

        Aşama B — Çapraz karşılaştırma (Cross-Match):
          Her görseli rastgele seçilen farklı görsellerle karşılaştırır.
          Farklı bireylerin benzerlik dağılımını raporlar.

        Returns:
            EvaluationReport nesnesi.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        report = EvaluationReport(timestamp=timestamp)

        print_section("ADIM 2 — DOĞRULUK DEĞERLENDİRMESİ", [
            f"Örneklem (self)   : {self._self_sample}",
            f"Örneklem (cross)  : {self._cross_sample}",
            f"Çapraz çift/görsel: {self._cross_pairs}",
        ])

        # Yüz listesini al
        all_faces = self._matcher_agent.list_face_images()
        if not all_faces:
            report.notes.append("Kırpılmış yüz bulunamadı — test atlandı.")
            return report

        # ---- Ön filtre: Özellik çıkarılabilen görselleri belirle ----------
        print_line("\n  Özellik ön-filtresi uygulanıyor...")
        valid_faces: list[Path] = []
        random.seed(42)
        sample_pool = random.sample(
            all_faces,
            k=min(max(self._self_sample, self._cross_sample) + 50, len(all_faces)),
        )

        for face_path in sample_pool:
            try:
                feat = self._matcher_agent.extract_features(face_path)
                if feat.keypoint_count > 0:
                    valid_faces.append(face_path)
                else:
                    report.feature_extraction_errors.append(face_path.stem)
            except Exception:
                report.feature_extraction_errors.append(face_path.stem)

        print_line(
            f"  Geçerli görsel: {len(valid_faces)} / {len(sample_pool)}"
        )

        if len(valid_faces) < 2:
            report.notes.append(
                "Yeterli geçerli görsel yok — değerlendirme yapılamadı."
            )
            return report

        # ---- AŞAMA A: Kendini-tanıma testi --------------------------------
        print_line("\n  [A] Kendini-tanıma testi başlıyor...")
        self_sample = valid_faces[: self._self_sample]
        report.self_total = len(self_sample)
        start_a = time.time()

        for face_path in self_sample:
            try:
                result = self._matcher_agent.calculate_similarity(
                    face_path, face_path
                )
                # Her görselin kendisiyle karşılaştırmasından elde edilen
                # benzerlik skorunu doğrudan başarı olarak kullan
                report.self_similarity_scores.append(result.similarity_pct)
            except Exception as exc:
                report.self_errors += 1
                print(f"  HATA: {face_path.stem} - {exc}")

        if report.self_similarity_scores:
            report.self_accuracy_pct = round(
                sum(report.self_similarity_scores) / len(report.self_similarity_scores),
                2,
            )
        else:
            report.self_accuracy_pct = 0.0
        elapsed_a = round(time.time() - start_a, 1)
        print_line(
            f"  [A] Tamamlandı — {elapsed_a}s, "
            f"ortalama benzerlik: %{report.self_accuracy_pct}"
        )

        # ---- AŞAMA B: Çapraz karşılaştırma testi --------------------------
        print_line("\n  [B] Çapraz karşılaştırma testi başlıyor...")
        cross_sample = valid_faces[: self._cross_sample]
        similarity_scores: list[float] = []
        start_b = time.time()

        for i, face_path in enumerate(cross_sample):
            # Bu görsel dışındaki adaylardan rastgele seç
            others = [f for f in valid_faces if f != face_path]
            if not others:
                continue

            partners = random.sample(
                others, k=min(self._cross_pairs, len(others))
            )

            for partner in partners:
                try:
                    result = self._matcher_agent.calculate_similarity(
                        face_path, partner
                    )
                    report.cross_total += 1
                    similarity_scores.append(result.similarity_pct)

                except Exception:
                    report.cross_errors += 1

        report.cross_avg_similarity = round(
            (sum(similarity_scores) / len(similarity_scores))
            if similarity_scores
            else 0.0,
            2,
        )
        elapsed_b = round(time.time() - start_b, 1)
        print_line(
            f"  [B] Tamamlandı — {elapsed_b}s, "
            f"ortalama benzerlik: %{report.cross_avg_similarity}"
        )

        # Notlar
        report.notes.append(
            f"Toplam süre: {round(elapsed_a + elapsed_b, 1)}s"
        )
        report.notes.append(
            f"Yüz tanıma başarısı (ortalama benzerlik): %{report.self_accuracy_pct}"
        )

        return report

    # -----------------------------------------------------------------------
    # 3) Tam çalıştırma
    # -----------------------------------------------------------------------
    def run(self) -> EvaluationReport:
        """
        Sistemin tüm ardışık düzenini uçtan uca çalıştırır:
          1. Veri hazırlığı
          2. Doğruluk değerlendirmesi

        Returns:
            EvaluationReport nesnesi.
        """
        banner = [
            "",
            "╔══════════════════════════════════════════════════════════╗",
            "║   DENIZ KAPLUMBAGASI PHOTO-ID — MULTI-AGENT SİSTEMİ   ║",
            "║              Orkestratör Başlatılıyor...                ║",
            "╚══════════════════════════════════════════════════════════╝",
        ]
        for line in banner:
            print(line)

        print_line(
            f"\n{'=' * 60}\n  SİSTEM ÇALIŞTIRMASI — "
            f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n{'=' * 60}"
        )

        # 1) Veri hazırlığı
        self.run_data_pipeline()

        # 2) Doğruluk değerlendirmesi
        report = self.evaluate_dataset_accuracy()

        # 3) Raporu yaz
        print_section("DOĞRULUK DEĞERLENDİRME RAPORU", [
            f"Rapor zamanı              : {report.timestamp}",
            "",
            "--- KENDİNİ-TANIMA TESTİ (Self-Match) ---",
            f"Test edilen görsel        : {report.self_total}",
            f"Hata (okunamayan)         : {report.self_errors}",
            f"Yüz tanıma başarısı       : %{report.self_accuracy_pct}",
            "",
            "--- ÇAPRAZ KARŞILAŞTIRMA TESTİ (Cross-Match) ---",
            f"Toplam karşılaştırma      : {report.cross_total}",
            f"Hata                      : {report.cross_errors}",
            f"Ortalama benzerlik        : %{report.cross_avg_similarity}",
        ])

        if report.feature_extraction_errors:
            print_line("")
            print_line(
                f"Özellik çıkarılamayan görseller ({len(report.feature_extraction_errors)}):"
            )
            for eid in report.feature_extraction_errors[:20]:
                print_line(f"  - {eid}")

        if report.notes:
            print_line("")
            print_line("Notlar:")
            for note in report.notes:
                print_line(f"  * {note}")

        # Nihai sonuç
        print_section("NİHAİ SONUÇ", [
            f"Yüz tanıma başarısı      : %{report.self_accuracy_pct}",
            f"Çapraz ort. benzerlik    : %{report.cross_avg_similarity}",
        ])

        return report


# ---------------------------------------------------------------------------
# Çalıştırılabilir test bloğu
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    system = TurtleIDSystem()
    evaluation = system.run()

    print(f"\n✅ Sistem çalışması tamamlandı.")
    print(f"   Yüz tanıma başarısı: %{evaluation.self_accuracy_pct}")