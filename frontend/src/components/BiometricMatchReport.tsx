import {
  AlertTriangle,
  CheckCircle2,
  Fingerprint,
  ShieldCheck,
  Sigma,
  XCircle,
} from "lucide-react";
import type { BiometricReport } from "../types";

interface Props {
  report: BiometricReport | null;
  threshold?: number;
}

export function BiometricMatchReport({ report, threshold = 60 }: Props) {
  return (
    <section className="flex flex-col overflow-hidden rounded-xl border border-ocean-700/60 bg-ocean-900/40 shadow-lg shadow-ocean-950/40">
      <header className="flex items-center justify-between border-b border-ocean-700/60 bg-ocean-950/40 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-6 w-6 items-center justify-center rounded-md bg-coral-500/15 text-coral-400">
            <Fingerprint className="h-3.5 w-3.5" />
          </span>
          <h2 className="font-mono text-xs uppercase tracking-[0.2em] text-coral-400">
            03 · Biyometrik Eşleşme Raporu
          </h2>
        </div>
        <span className="font-mono text-[10px] uppercase tracking-wider text-ocean-300">
          τ ≥ %{threshold} · Lowe oranı 0.75
        </span>
      </header>

      {!report ? (
        <EmptyState />
      ) : (
        <div className="flex flex-col gap-5 p-5">
          <PrimaryMatchPanel report={report} />
          <RejectionsPanel rejections={report.rejections} />
        </div>
      )}
    </section>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-14 text-center">
      <Sigma className="h-7 w-7 text-ocean-500" />
      <p className="font-sans text-sm text-ocean-200">
        Henüz biyometrik rapor oluşturulmadı.
      </p>
      <p className="font-mono text-[11px] uppercase tracking-wider text-ocean-400">
        Analitik sonuçlar için ajan ağını çalıştırın.
      </p>
    </div>
  );
}

function PrimaryMatchPanel({ report }: { report: BiometricReport }) {
  const pass = report.isMatch;

  return (
    <div
      className={`relative overflow-hidden rounded-lg border ${
        pass
          ? "border-seaglass-500/50 bg-seaglass-900/30"
          : "border-coral-500/40 bg-coral-500/5"
      } p-5`}
    >
      {!pass && report.verdictReason && (
        <div className="relative mb-4 flex items-start gap-2 rounded-md border border-coral-500/30 bg-coral-500/5 px-3 py-2">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-coral-400" />
          <p className="font-sans text-[12px] leading-snug text-coral-200">
            {report.verdictReason}
          </p>
        </div>
      )}

      {/* Decorative grid */}
      <div className="pointer-events-none absolute inset-0 opacity-[0.06] [background-image:linear-gradient(to_right,white_1px,transparent_1px),linear-gradient(to_bottom,white_1px,transparent_1px)] [background-size:18px_18px]" />

      <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        {/* Left: ID + verdict */}
        <div className="flex flex-col gap-1.5">
          <span className="font-mono text-[11px] uppercase tracking-[0.22em] text-ocean-300">
            Eşleşen Numune
          </span>
          <div className="flex items-center gap-2">
            {pass ? (
              <ShieldCheck className="h-5 w-5 text-seaglass-400" />
            ) : (
              <XCircle className="h-5 w-5 text-coral-500" />
            )}
            <span className="font-mono text-2xl font-semibold tracking-wide text-sand-50">
              {pass ? report.matchedId : "—"}
            </span>
          </div>
          <span
            className={`mt-1 inline-flex w-fit items-center gap-1.5 rounded-md px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider ${
              pass
                ? "bg-seaglass-500/20 text-seaglass-200"
                : "bg-coral-500/15 text-coral-400"
            }`}
          >
            {report.verdictLabel}
          </span>
        </div>

        {/* Right: confidence dial */}
        <ConfidenceGauge value={report.confidence} pass={pass} />
      </div>

      {/* Stats row */}
      <div className="relative mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        <Stat label="Kilit Nokta (S)" value={report.keypointsQuery} />
        <Stat label="Kilit Nokta (E)" value={report.keypointsMatch} />
        <Stat label="İyi Eşleşme" value={report.goodMatches} />
        <Stat label="Toplam Eşleşme" value={report.totalMatches} />
        <Stat label="Ayrım" value={`${report.separationRatio.toFixed(2)}×`} />
        <Stat
          label="Yoğunluk"
          value={`%${(report.matchDensity * 100).toFixed(1)}`}
        />
      </div>
    </div>
  );
}

function ConfidenceGauge({ value, pass }: { value: number; pass: boolean }) {
  const r = 36;
  const c = 2 * Math.PI * r;
  const dash = (value / 100) * c;

  return (
    <div className="flex items-center gap-3">
      <div className="relative h-24 w-24">
        <svg viewBox="0 0 100 100" className="h-full w-full -rotate-90">
          <circle
            cx="50"
            cy="50"
            r={r}
            fill="none"
            stroke="rgba(255,255,255,0.08)"
            strokeWidth="8"
          />
          <circle
            cx="50"
            cy="50"
            r={r}
            fill="none"
            stroke={pass ? "#4dbf9d" : "#ff6b50"}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={`${dash} ${c}`}
            className="transition-all duration-700"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span
            className={`font-mono text-xl font-bold ${
              pass ? "text-seaglass-200" : "text-coral-400"
            }`}
          >
            {value.toFixed(1)}
          </span>
          <span className="font-mono text-[9px] uppercase tracking-wider text-ocean-300">
            güven
          </span>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-md border border-ocean-700/60 bg-ocean-950/50 px-3 py-2">
      <p className="font-mono text-[10px] uppercase tracking-wider text-ocean-300">
        {label}
      </p>
      <p className="mt-0.5 font-mono text-base font-semibold text-sand-50">
        {value}
      </p>
    </div>
  );
}

function RejectionsPanel({
  rejections,
}: {
  rejections: BiometricReport["rejections"];
}) {
  return (
    <div className="rounded-lg border border-ocean-700/60 bg-ocean-950/50 p-4">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="h-3.5 w-3.5 text-seaglass-400" />
          <h3 className="font-mono text-[11px] uppercase tracking-[0.2em] text-seaglass-300">
            Yanlış Pozitif Redleri
          </h3>
        </div>
        <span className="font-mono text-[10px] uppercase tracking-wider text-ocean-300">
          {rejections.length} aday · doğru şekilde elendi
        </span>
      </div>

      <ul className="space-y-1.5">
        {rejections.map((r) => (
          <li
            key={r.id}
            className="grid grid-cols-[140px_1fr_60px] items-center gap-3 rounded-md bg-ocean-900/40 px-3 py-2 transition hover:bg-ocean-900/70"
          >
            <span className="font-mono text-xs text-sand-100">{r.id}</span>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-ocean-800">
              <div
                className="h-full rounded-full bg-gradient-to-r from-coral-500/60 to-coral-400"
                style={{ width: `${Math.max(r.similarity, 1)}%` }}
              />
            </div>
            <span className="text-right font-mono text-xs text-coral-400">
              {r.similarity.toFixed(1)}%
            </span>
          </li>
        ))}
      </ul>

      <p className="mt-3 font-mono text-[10px] uppercase tracking-wider text-ocean-400">
        Eşleşen kimliğe kıyasla Δ güven, ORB + Lowe filtresinin ayırt edici
        gücünü gösterir.
      </p>
    </div>
  );
}
