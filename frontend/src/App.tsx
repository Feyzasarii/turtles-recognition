import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Server } from "lucide-react";
import { Header } from "./components/Header";
import { DataInputPanel } from "./components/DataInputPanel";
import { AgentTerminal } from "./components/AgentTerminal";
import { BiometricMatchReport } from "./components/BiometricMatchReport";
import { getHealth, recognizeTurtle } from "./api";
import type { HealthStatus } from "./api";
import type { BiometricReport, TerminalLine } from "./types";

/**
 * Pre-scripted terminal log entries. Step IDs 1–8 simulate live agent
 * activity while the real /api/recognize request is in flight. Steps 9–10
 * are filled in with the actual response data.
 */
const TERMINAL_TIMELINE: Omit<TerminalLine, "timestamp">[] = [
  {
    id: "1",
    agent: "Orchestrator",
    level: "info",
    message: "Pipeline başlatıldı — sorgu görseli alındı.",
  },
  {
    id: "2",
    agent: "DataAgent",
    level: "info",
    message: "Görsel sunucuya yükleniyor (multipart/form-data)...",
  },
  {
    id: "3",
    agent: "DataAgent",
    level: "ok",
    message: "Görsel alındı · ROI çıkarımı tamamlandı.",
  },
  {
    id: "4",
    agent: "MatcherAgent",
    level: "info",
    message: "CLAHE kontrast iyileştirmesi uygulandı.",
  },
  {
    id: "5",
    agent: "MatcherAgent",
    level: "info",
    message: "ORB kilit noktaları çıkarılıyor (n_features=1000)...",
  },
  {
    id: "6",
    agent: "MatcherAgent",
    level: "info",
    message: "Galeri ile çapraz eşleştirme (BFMatcher · Hamming)...",
  },
  {
    id: "7",
    agent: "MatcherAgent",
    level: "info",
    message: "Lowe Oran Testi uygulanıyor (k=2, τ=0.75)...",
  },
];

const TERMINAL_STEP_MS = 550;

export default function App() {
  const [terminalLines, setTerminalLines] = useState<TerminalLine[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [report, setReport] = useState<BiometricReport | null>(null);
  const [croppedSrc, setCroppedSrc] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealthStatus] = useState<HealthStatus | null>(null);

  // Backend sağlık kontrolü
  useEffect(() => {
    getHealth().then(setHealthStatus);
  }, []);

  const reset = useCallback(() => {
    setTerminalLines([]);
    setReport(null);
    setCroppedSrc(null);
    setError(null);
  }, []);

  /**
   * Gerçek FastAPI çağrısı + paralel terminal animasyonu.
   * Animasyon ile fetch eşzamanlı çalışır; en geç biten ekranı tamamlar.
   */
  const runAnalysis = useCallback(
    async (file: File) => {
      reset();
      setIsStreaming(true);

      const stamp = () => new Date().toTimeString().slice(0, 8);
      const append = (line: TerminalLine) =>
        setTerminalLines((prev) => [...prev, line]);

      // 1) Pre-scripted log akışı
      const timeline = TERMINAL_TIMELINE.map((l, i) =>
        window.setTimeout(
          () => append({ ...l, timestamp: stamp() }),
          i * TERMINAL_STEP_MS,
        ),
      );

      // 2) Eşzamanlı gerçek API çağrısı
      try {
        const result = await recognizeTurtle(file);

        // Terminal animasyonunun bitmesini bekle (en az son log gösterilsin)
        const minDuration = TERMINAL_TIMELINE.length * TERMINAL_STEP_MS;
        await new Promise((r) => setTimeout(r, Math.max(0, minDuration - result.elapsedMs)));

        // 3) Final logları gerçek verilerle yaz
        append({
          id: "8",
          agent: "MatcherAgent",
          level: "ok",
          message: `Eşleşme bulundu: ${result.report.matchedId} · güven %${result.report.confidence.toFixed(1)}`,
          timestamp: stamp(),
        });
        append({
          id: "9",
          agent: "Orchestrator",
          level: "ok",
          message: `Pipeline tamamlandı · ${result.gallerySize} aday · ${result.elapsedMs}ms`,
          timestamp: stamp(),
        });

        setReport(result.report);
        setCroppedSrc(result.croppedImageDataUri);
      } catch (err) {
        // Animasyonu temizle ve hata satırı ekle
        timeline.forEach(window.clearTimeout);
        const message = err instanceof Error ? err.message : "Bilinmeyen hata";
        append({
          id: "err",
          agent: "Orchestrator",
          level: "err",
          message: `Hata: ${message}`,
          timestamp: stamp(),
        });
        setError(message);
      } finally {
        setIsStreaming(false);
      }
    },
    [reset],
  );

  return (
    <div className="flex min-h-screen flex-col">
      <Header />

      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-6">
        {/* Workspace label */}
        <div className="mb-5 flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="font-sans text-2xl font-semibold tracking-tight text-sand-50">
              Numune Tanımlama Çalışma Alanı
            </h2>
            <p className="font-mono text-[12px] uppercase tracking-[0.18em] text-ocean-300">
              Göz Arkası Pul · ORB Foto-Kimlik · Çoklu Ajan Pipeline’ı
            </p>
          </div>
          <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-ocean-300">
            {health && (
              <span className="flex items-center gap-1.5 rounded-md border border-seaglass-500/40 bg-seaglass-900/30 px-2 py-1 text-seaglass-200">
                <Server className="h-3 w-3" />
                Galeri: {health.gallery_size} numune
              </span>
            )}
            <span className="rounded-md border border-ocean-700/60 bg-ocean-900/40 px-2 py-1">
              Oturum #LAB-{new Date().toISOString().slice(0, 10)}
            </span>
          </div>
        </div>

        {/* Hata bandı */}
        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-lg border border-coral-500/40 bg-coral-500/10 px-4 py-3 text-coral-300">
            <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0" />
            <div className="flex-1">
              <p className="font-mono text-[11px] uppercase tracking-wider text-coral-400">
                Tanıma Hatası
              </p>
              <p className="mt-0.5 font-sans text-sm text-coral-200">{error}</p>
            </div>
            <button
              onClick={() => setError(null)}
              className="font-mono text-[11px] uppercase tracking-wider text-coral-400 hover:text-coral-200"
            >
              Kapat
            </button>
          </div>
        )}

        {/* Split workspace */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <DataInputPanel
            croppedSrc={croppedSrc}
            isAnalyzing={isStreaming}
            onAnalyze={runAnalysis}
            onReset={reset}
          />

          <div className="flex flex-col gap-6">
            <AgentTerminal lines={terminalLines} isStreaming={isStreaming} />
            <BiometricMatchReport report={report} />
          </div>
        </div>
      </main>

      <footer className="border-t border-ocean-700/50 bg-ocean-950/60">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3 font-mono text-[10px] uppercase tracking-wider text-ocean-400">
          <span>TurtleID Lab · v0.1 · Çoklu Ajan Foto-Kimlik</span>
          <span>
            {health
              ? `Veri: ${health.gallery_size} numune · ORB · BFMatcher · Lowe 0.75`
              : "Backend bağlantısı bekleniyor..."}
          </span>
        </div>
      </footer>
    </div>
  );
}
