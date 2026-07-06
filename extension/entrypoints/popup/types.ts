// Типы, зеркалирующие контракт бэкенда (app/schemas.py).

export type Severity = "low" | "medium" | "high";
export type RunStatus = "pending" | "succeeded" | "failed";

export interface Risk {
  risk: string;
  severity: Severity;
  reason: string;
}

export interface BriefResult {
  summary: string;
  goals: string[];
  deliverables: string[];
  constraints: string[];
  risks: Risk[];
  clarifying_questions: string[];
  recommended_next_action: string;
}

export interface SafeError {
  code: string;
  message: string;
}

export interface RunResponse {
  id: string;
  status: RunStatus;
  input_text: string;
  result: BriefResult | null;
  error: SafeError | null;
  created_at: string;
  updated_at: string;
}
