import { useEffect, useRef } from "react";
import { Terminal } from "lucide-react";
import type { AgentTag, LogLevel, TerminalLine } from "../types";

interface Props {
  lines: TerminalLine[];
  isStreaming: boolean;
}

const AGENT_COLOR: Record<AgentTag, string> = {
  DataAgent: "text-seaglass-300",
  MatcherAgent: "text-coral-400",
  Orchestrator: "text-sand-200",
  System: "text-ocean-300",
};

const LEVEL_COLOR: Record<LogLevel, string> = {
  info: "text-ocean-200",
  ok: "text-seaglass-300",
  warn: "text-amber-300",
  err: "text-coral-500",
};

const LEVEL_GLYPH: Record<LogLevel, string> = {
  info: "›",
  ok: "✓",
  warn: "!",
  err: "×",
};

export function AgentTerminal({ lines, isStreaming }: Props) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [lines]);

  return (
    <section className="flex flex-col overflow-hidden rounded-xl border border-ocean-700/60 bg-ocean-950/80 shadow-lg shadow-ocean-950/50">
      {/* Terminal chrome */}
      <header className="flex items-center justify-between border-b border-ocean-700/70 bg-ocean-950/90 px-4 py-2.5">
        <div className="flex items-center gap-3">
          <div className="flex gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-coral-500/80" />
            <span className="h-2.5 w-2.5 rounded-full bg-amber-400/80" />
            <span className="h-2.5 w-2.5 rounded-full bg-seaglass-400/80" />
          </div>
          <div className="flex items-center gap-2">
            <Terminal className="h-3.5 w-3.5 text-seaglass-400" />
            <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-ocean-200">
              Ajan Aktivite Konsolu
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-wider text-ocean-300">
          <span className="hidden sm:inline">tty/agents.log</span>
          <span className="flex items-center gap-1.5">
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                isStreaming
                  ? "animate-pulse-soft bg-seaglass-400"
                  : "bg-ocean-600"
              }`}
            />
            {isStreaming ? "AKTARIM" : "BOŞTA"}
          </span>
        </div>
      </header>

      {/* Lines */}
      <div
        ref={scrollRef}
        className="terminal-scroll h-[340px] overflow-y-auto bg-[#020912] px-4 py-3 font-mono text-[12.5px] leading-relaxed"
      >
        {lines.length === 0 ? (
          <p className="text-ocean-500">
            <span className="text-seaglass-400">turtleid@lab</span>:~$ numune
            bekleniyor…
            <span className="ml-1 inline-block h-3 w-2 align-middle bg-seaglass-400 animate-blink-cursor" />
          </p>
        ) : (
          lines.map((line) => (
            <div key={line.id} className="animate-fade-up">
              <span className="text-ocean-500">[{line.timestamp}]</span>{" "}
              <span className={`font-semibold ${AGENT_COLOR[line.agent]}`}>
                [{line.agent}]
              </span>{" "}
              <span className={LEVEL_COLOR[line.level]}>
                {LEVEL_GLYPH[line.level]}
              </span>{" "}
              <span className="text-sand-100">{line.message}</span>
            </div>
          ))
        )}
        {isStreaming && lines.length > 0 && (
          <span className="ml-1 inline-block h-3 w-2 align-middle bg-seaglass-400 animate-blink-cursor" />
        )}
      </div>
    </section>
  );
}
