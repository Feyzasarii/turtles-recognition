export type AgentTag = "DataAgent" | "MatcherAgent" | "Orchestrator" | "System";

export type LogLevel = "info" | "ok" | "warn" | "err";

export interface TerminalLine {
  id: string;
  agent: AgentTag;
  level: LogLevel;
  message: string;
  timestamp: string;
}

export interface RejectionEntry {
  id: string;
  similarity: number; // 0–100
}

export interface BiometricReport {
  matchedId: string;
  confidence: number; // 0–100
  keypointsQuery: number;
  keypointsMatch: number;
  goodMatches: number;
  totalMatches: number;
  rejections: RejectionEntry[];
  // Açık-küme verdict
  isMatch: boolean;
  verdictLabel: string;
  verdictReason?: string | null;
  separationRatio: number;
  matchDensity: number;
}
