export type RiskLevel = "Low" | "Sensitive" | "Restricted";

export type StepActor = "human" | "agent";

export type EvidenceStatus =
  | "platform_verified"
  | "tested_live"
  | "doc_verified"
  | "corrected"
  | "uncertain";

export type Difficulty = "Easy" | "Moderate" | "Hard" | "Gated";

export interface ScopeItem {
  scope: string;
  purpose: string;
  risk_level: RiskLevel;
}

export interface SetupStep {
  step_number: number;
  title: string;
  actor?: StepActor;
  instruction: string;
  portal_url?: string | null;
  blocker_warning?: string | null;
}

export interface EvidenceItem {
  claim: string;
  status: EvidenceStatus;
  source_url?: string | null;
  note: string;
}

export interface OAuthGuide {
  slug: string;
  app_name: string;
  app_url: string;
  category: string;
  difficulty: Difficulty;
  time_to_sandbox: string;
  time_to_production: string;
  primary_blocker: string;
  composio_managed_status: string;
  redirect_uri_guidance: string;
  minimal_scopes: ScopeItem[];
  steps: SetupStep[];
  blocker_recovery: string[];
  agent_can_automate: string[];
  human_must_do: string[];
  copyable_artifact_title?: string | null;
  copyable_artifact?: string | null;
  evidence_ledger: EvidenceItem[];
  agent_trace: string[];
  is_seeded: boolean;
}

export interface StreamEvent {
  step?: string;
  status?: "running" | "done" | "error";
  done?: boolean;
  slug?: string;
  cached?: boolean;
  error?: string;
  guide?: OAuthGuide;
}
