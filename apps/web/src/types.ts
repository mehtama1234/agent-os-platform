export interface Citation {
  claim: string;
  source_id: string;
  sha256: string;
  span: string;
}
export interface Score {
  mcc: number;
  tp: number;
  tn: number;
  fp: number;
  fn: number;
  insufficient_support: boolean;
}
export interface Eval {
  per_family: Record<string, Score>;
  macro_mcc: number;
  macro_accuracy: number;
  constant_predictions: boolean;
}
export interface Telemetry {
  queued: number[];
  kept: number[];
  max_lag: number;
  version: number;
  turns: number;
  sequences: number;
  packed_tokens: number;
  unpacked_tokens: number;
}
export interface Evidence {
  diff?: string;
  test_sha256?: string;
  locked_tests_passed?: boolean;
  reproduced?: boolean;
  pinned_citations?: Citation[];
  evaluation?: Eval;
  telemetry?: Telemetry;
  before_cents?: number;
  after_cents?: number;
  zero_raw_secrets_verified?: boolean;
  decision?: string;
}
export interface Proof {
  product: string;
  verified: boolean;
  summary_bullets: string[];
  evidence: Evidence;
  what_proof_does_not_establish: string;
}
export interface Question {
  id: string;
  prompt: string;
  recommended: string;
}
export interface Turn {
  prompt_token_ids: number[];
  output_token_ids: number[];
  sampling_logprobs: number[];
  action_loss_mask: number[];
  extends_prev_turn: boolean;
}
export interface Interrupt {
  turn_id: string;
  reason: string;
  call: {
    connector: string;
    action: string;
    params: { amount_cents: number; charge_id: string };
  };
  before_cents: number;
  proposed_cents: number;
  cap_cents: number;
}
export interface TraceEvent {
  event_id: string;
  type: string;
  run_id: string;
  timestamp: string;
  payload: {
    questions?: Question[];
    action?: { name: string; description: string } | string;
    turn?: Turn;
    tokens?: number;
    prefix_reuse_ratio?: number;
    skills?: string[];
    skill_revisions?: Record<string, { sha256: string; proof_id: string | null }>;
    cost_usd?: number | null;
    proof?: Proof;
    reason?: string;
    status?: string;
  } & Partial<Interrupt>;
}
export async function api(path: string, body?: unknown, headers?: HeadersInit) {
  const r = await fetch("/v1/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!r.ok) throw new Error((await r.json()).detail || "Request failed");
  return r.json();
}
