import { useCallback, useRef, useState } from "react";
import {
  Crop,
  ImageIcon,
  Loader2,
  Play,
  ScanLine,
  Trash2,
  UploadCloud,
} from "lucide-react";

interface Props {
  croppedSrc: string | null;
  isAnalyzing: boolean;
  onAnalyze: (file: File) => void;
  onReset: () => void;
}

export function DataInputPanel({
  croppedSrc,
  isAnalyzing,
  onAnalyze,
  onReset,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFile = useCallback((f: File) => {
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }, []);

  const onPick = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const f = e.target.files?.[0];
      if (f) handleFile(f);
    },
    [handleFile],
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const f = e.dataTransfer.files?.[0];
      if (f) handleFile(f);
    },
    [handleFile],
  );

  const reset = () => {
    if (preview) URL.revokeObjectURL(preview);
    setFile(null);
    setPreview(null);
    onReset();
  };

  return (
    <section className="flex h-full flex-col gap-4">
      {/* Section header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-6 w-6 items-center justify-center rounded-md bg-seaglass-500/15 text-seaglass-300">
            <ImageIcon className="h-3.5 w-3.5" />
          </span>
          <h2 className="font-mono text-xs uppercase tracking-[0.2em] text-seaglass-300">
            01 · Veri Edinimi
          </h2>
        </div>
        {file && (
          <button
            onClick={reset}
            disabled={isAnalyzing}
            className="flex items-center gap-1.5 rounded-md border border-ocean-700 bg-ocean-900/60 px-2.5 py-1 font-mono text-[11px] text-ocean-200 transition hover:border-coral-500/50 hover:text-coral-400 disabled:opacity-40"
          >
            <Trash2 className="h-3 w-3" />
            TEMİZLE
          </button>
        )}
      </div>

      {/* Drop-zone / preview */}
      <div className="flex flex-col gap-4">
        <Card
          title="Numune Fotoğrafı"
          subtitle={file ? file.name : "Girdi bekleniyor"}
          icon={<UploadCloud className="h-3.5 w-3.5" />}
        >
          {!preview ? (
            <label
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={onDrop}
              className={`group relative flex aspect-square w-full cursor-pointer flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed transition ${
                dragOver
                  ? "border-seaglass-400 bg-seaglass-500/10"
                  : "border-ocean-700/70 bg-ocean-950/40 hover:border-seaglass-500/60 hover:bg-ocean-900/40"
              }`}
            >
              <input
                ref={inputRef}
                type="file"
                accept="image/*"
                hidden
                onChange={onPick}
              />
              <UploadCloud className="h-10 w-10 text-seaglass-400/80 transition group-hover:scale-110" />
              <div className="text-center">
                <p className="font-sans text-sm font-medium text-sand-100">
                  Kaplumbağa numune görselini bırakın
                </p>
                <p className="mt-1 font-mono text-[11px] uppercase tracking-wider text-ocean-300">
                  veya tıklayıp seçin · JPG · PNG · maks 8MB
                </p>
              </div>
              <div className="absolute inset-x-3 bottom-3 flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-ocean-400/70">
                <span>FORMAT::RGB · 512×512</span>
                <span>KANAL::3</span>
              </div>
            </label>
          ) : (
            <div className="relative aspect-square w-full overflow-hidden rounded-lg border border-ocean-700/70 bg-ocean-950">
              <img
                src={preview}
                alt="Specimen"
                className="h-full w-full object-cover"
              />
              {/* Analytical overlay */}
              <div className="pointer-events-none absolute inset-0">
                <div className="absolute left-2 top-2 rounded bg-ocean-950/70 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-seaglass-300">
                  HAM::GİRDİ
                </div>
                <div className="absolute bottom-2 right-2 rounded bg-ocean-950/70 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-ocean-200">
                  {(file!.size / 1024).toFixed(1)} KB
                </div>
              </div>
            </div>
          )}
        </Card>

        {/* Cropped ROI placeholder */}
        <Card
          title="Ajanın Çıkardığı ROI (Pullar)"
          subtitle="Göz arkası bölge · YOLO bbox kırpımı"
          icon={<Crop className="h-3.5 w-3.5" />}
        >
          <div className="relative aspect-square w-full overflow-hidden rounded-lg border border-ocean-700/70 bg-ocean-950">
            {croppedSrc ? (
              <>
                <img
                  src={croppedSrc}
                  alt="Cropped ROI"
                  className="h-full w-full object-cover animate-fade-up"
                />
                <div className="pointer-events-none absolute inset-0">
                  <div className="absolute left-2 top-2 rounded bg-ocean-950/70 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-coral-400">
                    ROI::KIRPIM
                  </div>
                  <CornerMarkers />
                </div>
              </>
            ) : (
              <div className="flex h-full w-full flex-col items-center justify-center gap-2 text-ocean-400">
                {isAnalyzing ? (
                  <>
                    <Loader2 className="h-6 w-6 animate-spin text-seaglass-400" />
                    <p className="font-mono text-[11px] uppercase tracking-wider text-seaglass-300">
                      DataAgent · ROI kırpılıyor...
                    </p>
                  </>
                ) : (
                  <>
                    <ScanLine className="h-6 w-6 text-ocean-500" />
                    <p className="font-mono text-[11px] uppercase tracking-wider text-ocean-400">
                      Ajan çıkarımı bekleniyor
                    </p>
                  </>
                )}
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* Run button */}
      <button
        disabled={!file || isAnalyzing}
        onClick={() => file && onAnalyze(file)}
        className="group mt-auto flex items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-seaglass-500 to-seaglass-600 px-4 py-3 font-sans text-sm font-semibold text-ocean-950 shadow-lg shadow-seaglass-500/20 transition hover:shadow-seaglass-500/40 disabled:cursor-not-allowed disabled:from-ocean-700 disabled:to-ocean-800 disabled:text-ocean-400 disabled:shadow-none"
      >
        {isAnalyzing ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Çoklu Ajan Analizi Çalışıyor…
          </>
        ) : (
          <>
            <Play className="h-4 w-4 fill-current" />
            Ajan Ağına Gönder
          </>
        )}
      </button>
    </section>
  );
}

function Card({
  title,
  subtitle,
  icon,
  children,
}: {
  title: string;
  subtitle: string;
  icon: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-ocean-700/60 bg-ocean-900/40 shadow-lg shadow-ocean-950/40">
      <div className="flex items-center justify-between border-b border-ocean-700/60 bg-ocean-950/40 px-3 py-2">
        <div className="flex items-center gap-2">
          <span className="text-seaglass-400">{icon}</span>
          <h3 className="font-sans text-xs font-semibold tracking-wide text-sand-50">
            {title}
          </h3>
        </div>
        <span className="font-mono text-[10px] uppercase tracking-wider text-ocean-300">
          {subtitle}
        </span>
      </div>
      <div className="p-3">{children}</div>
    </div>
  );
}

function CornerMarkers() {
  const base = "absolute h-3 w-3 border-coral-400";
  return (
    <>
      <span className={`${base} left-1.5 top-1.5 border-l-2 border-t-2`} />
      <span className={`${base} right-1.5 top-1.5 border-r-2 border-t-2`} />
      <span className={`${base} bottom-1.5 left-1.5 border-b-2 border-l-2`} />
      <span className={`${base} bottom-1.5 right-1.5 border-b-2 border-r-2`} />
    </>
  );
}
