from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ScopeItem(BaseModel):
    scope: str = Field(
        description="Exact OAuth scope string, e.g. 'gmail.readonly' or 'chat:write'"
    )
    purpose: str = Field(
        description="Plain-English explanation of what this scope unlocks"
    )
    risk_level: Literal["Low", "Sensitive", "Restricted"] = Field(
        description="Approval friction level of this scope"
    )


class SetupStep(BaseModel):
    step_number: int
    title: str
    actor: Literal["human", "agent"] = Field(
        default="human",
        description="Who executes this step: 'human' (portal login, 2FA, legal, secrets) or 'agent' (config, manifest, scope validation, code)",
    )
    instruction: str = Field(description="Actionable click-by-click instruction")
    portal_url: Optional[str] = Field(
        default=None, description="Direct URL to the provider's developer console/page"
    )
    blocker_warning: Optional[str] = Field(
        default=None, description="Specific pitfall or UI quirk at this step"
    )


class EvidenceItem(BaseModel):
    claim: str = Field(description="Specific technical or policy claim made in this guide")
    status: Literal[
        "platform_verified", "tested_live", "doc_verified", "corrected", "uncertain"
    ]
    source_url: Optional[str] = Field(
        default=None, description="Official documentation URL if doc_verified"
    )
    note: str = Field(
        description="Why this status applies—e.g. platform constant, live portal finding, doc quote, or what to verify in portal"
    )


class OAuthGuide(BaseModel):
    slug: str = Field(
        description="URL-safe lowercase kebab-case identifier, e.g. 'google-gmail'"
    )
    app_name: str
    app_url: str
    category: str = Field(
        description="e.g. 'Developer Tools', 'Team Messaging', 'Email & Productivity', 'CRM'"
    )
    difficulty: Literal["Easy", "Moderate", "Hard", "Gated"]
    time_to_sandbox: str = Field(
        description="Realistic time to test with developer/test accounts, e.g. '~5 mins'"
    )
    time_to_production: str = Field(
        description="Realistic wait time for public end-user approval, e.g. 'Instant' or '3–6 weeks (CASA Audit)'"
    )
    primary_blocker: str = Field(
        description="Single-sentence summary of the biggest approval or technical hurdle"
    )
    composio_managed_status: str = Field(
        default="Managed Available (Custom needed for white-label / scale)",
        description=(
            "Whether Composio offers managed OAuth for fast prototyping vs. requiring a custom app upfront, "
            "e.g. 'Managed Available (Custom needed for white-label / scale)' or 'BYO OAuth App Required'"
        ),
    )
    redirect_uri_guidance: str = Field(
        description="Exact redirect URI matching rules, localhost support, and Composio v3 callback example"
    )
    minimal_scopes: List[ScopeItem]
    steps: List[SetupStep]
    blocker_recovery: List[str] = Field(
        description="Concrete workarounds if the developer hits review delays or org blocks"
    )
    agent_can_automate: List[str] = Field(
        description="Tasks an AI agent can prepare or generate automatically"
    )
    human_must_do: List[str] = Field(
        description="Tasks requiring human identity, 2FA, legal docs, or manual review submission"
    )
    copyable_artifact_title: Optional[str] = Field(
        default=None,
        description="Title of copy-pasteable starter config, e.g. 'Slack App Manifest (JSON)'",
    )
    copyable_artifact: Optional[str] = Field(
        default=None,
        description="Ready-to-use JSON manifest, OAuth authorize URL template, or scope config",
    )
    evidence_ledger: List[EvidenceItem]
    agent_trace: List[str] = Field(
        description="Ordered log of investigation steps taken by the agent"
    )
    is_seeded: bool = False


class GenerateRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Third-party app name or website URL, e.g. 'Linear', 'Airtable', or 'https://cal.com'",
    )
    force_refresh: bool = Field(
        default=False,
        description="If true, bypass any existing cached guide and re-run the Gemini research pipeline",
    )
