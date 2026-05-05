/**
 * TurtleID API client — FastAPI köprüsüne yapılan çağrıları kapsüller.
 */
import type { BiometricReport } from "./types";

const API_BASE: string =
  (import.meta.env.VITE_API_BASE as string | undefined) ??
  "http://localhost:8000";

interface RawRejection {
  id: string;
  similarity: number;
}

interface RawRecognitionResponse {
  matched_id: string;
  confidence: number;
  keypoints_query: number;
  keypoints_match: number;
  good_matches: number;
  total_matches: number;
  rejections: RawRejection[];
  cropped_image_b64: string;
  gallery_size: number;
  elapsed_ms: number;
  is_match: boolean;
  verdict_label: string;
  verdict_reason: string | null;
  separation_ratio: number;
  match_density: number;
}

export interface RecognitionResult {
  report: BiometricReport;
  croppedImageDataUri: string;
  gallerySize: number;
  elapsedMs: number;
}

/**
 * Görseli FastAPI sunucusuna gönderir ve biyometrik raporu döndürür.
 *
 * @throws Error — sunucu hatası, ağ hatası veya geçersiz görsel durumunda.
 */
export async function recognizeTurtle(file: File): Promise<RecognitionResult> {
  const fd = new FormData();
  fd.append("file", file);

  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api/recognize`, {
      method: "POST",
      body: fd,
    });
  } catch (err) {
    throw new Error(
      `Sunucuya bağlanılamadı (${API_BASE}). Backend çalışıyor mu?`,
    );
  }

  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }

  const raw = (await res.json()) as RawRecognitionResponse;

  return {
    report: {
      matchedId: raw.matched_id,
      confidence: raw.confidence,
      keypointsQuery: raw.keypoints_query,
      keypointsMatch: raw.keypoints_match,
      goodMatches: raw.good_matches,
      totalMatches: raw.total_matches,
      rejections: raw.rejections.map((r) => ({
        id: r.id,
        similarity: r.similarity,
      })),
      isMatch: raw.is_match,
      verdictLabel: raw.verdict_label,
      verdictReason: raw.verdict_reason,
      separationRatio: raw.separation_ratio,
      matchDensity: raw.match_density,
    },
    croppedImageDataUri: raw.cropped_image_b64,
    gallerySize: raw.gallery_size,
    elapsedMs: raw.elapsed_ms,
  };
}

export interface HealthStatus {
  status: string;
  gallery_size: number;
  agents: string[];
  threshold: number;
}

export async function getHealth(): Promise<HealthStatus | null> {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    if (!res.ok) return null;
    return (await res.json()) as HealthStatus;
  } catch {
    return null;
  }
}
