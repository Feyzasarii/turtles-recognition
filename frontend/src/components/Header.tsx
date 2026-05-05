import { Activity, Network, Waves } from "lucide-react";

const AGENTS = ["DataAgent", "MatcherAgent", "Orchestrator"] as const;

export function Header() {
  return (
    <header className="border-b border-ocean-700/60 bg-ocean-900/70 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="relative flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-seaglass-500 to-ocean-600 shadow-lg shadow-seaglass-500/20">
            <Waves className="h-5 w-5 text-sand-50" strokeWidth={2.4} />
          </div>
          <div>
            <h1 className="font-sans text-lg font-semibold tracking-tight text-sand-50">
              TurtleID <span className="text-seaglass-300">Ajan Ağı</span>
            </h1>
            <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-ocean-300">
              Deniz Biyolojisi · Foto-Kimlik · Çoklu Ajan
            </p>
          </div>
        </div>

        {/* Agent badges + status */}
        <div className="flex items-center gap-3">
          <div className="hidden items-center gap-2 rounded-md border border-ocean-700/70 bg-ocean-950/60 px-3 py-1.5 md:flex">
            <Network className="h-3.5 w-3.5 text-seaglass-400" />
            <span className="font-mono text-[11px] uppercase tracking-wider text-ocean-200">
              {AGENTS.length} Ajan
            </span>
            <div className="ml-1 flex gap-1">
              {AGENTS.map((a) => (
                <span
                  key={a}
                  title={a}
                  className="h-1.5 w-1.5 rounded-full bg-seaglass-400 shadow-[0_0_8px] shadow-seaglass-400/70"
                />
              ))}
            </div>
          </div>

          <div className="flex items-center gap-2 rounded-md border border-seaglass-500/40 bg-seaglass-900/40 px-3 py-1.5">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-seaglass-400 opacity-75" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-seaglass-400" />
            </span>
            <Activity className="h-3.5 w-3.5 text-seaglass-300" />
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-seaglass-200">
              Sistem Durumu: Tüm Ajanlar Çevrimiçi
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
