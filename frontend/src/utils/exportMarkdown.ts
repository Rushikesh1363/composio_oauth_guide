import { EvidenceStatus, OAuthGuide } from "../types";

const STATUS_LABELS: Record<EvidenceStatus, string> = {
  tested_live: "Tested in Portal",
  doc_verified: "Official Docs",
  corrected: "Important Nuance",
  platform_verified: "Composio Standard",
  uncertain: "Verify in Portal",
};

export function exportGuideToMarkdown(guide: OAuthGuide): string {
  const lines: string[] = [];

  const humanCount = guide.steps.filter(
    (s) => (s.actor || "human") === "human"
  ).length;
  const agentCount = guide.steps.filter((s) => s.actor === "agent").length;

  lines.push(`# ${guide.app_name} OAuth Setup Guide`);
  lines.push("");
  lines.push(`- **Developer Portal:** ${guide.app_url}`);
  lines.push(`- **Setup Difficulty:** ${guide.difficulty}`);
  lines.push(`- **Composio Quick Start:** ${guide.composio_managed_status}`);
  lines.push(`- **Estimated Time:** ${guide.time_to_sandbox}`);
  lines.push(`- **External Users:** ${guide.time_to_production}`);
  lines.push(`- **Main Watch-Out:** ${guide.primary_blocker}`);
  lines.push("");

  lines.push("## Callback URL (Redirect URI)");
  lines.push("");
  lines.push(guide.redirect_uri_guidance);
  lines.push("");

  lines.push("## Permissions to Request (Scopes)");
  lines.push("");
  lines.push("| Scope | Purpose | Risk Level |");
  lines.push("| :--- | :--- | :--- |");
  for (const item of guide.minimal_scopes) {
    lines.push(
      `| \`${item.scope}\` | ${item.purpose.replace(/\|/g, "\\|")} | **${item.risk_level}** |`
    );
  }
  lines.push("");

  lines.push("## Step-by-Step Setup");
  lines.push("");
  lines.push(
    `*${guide.steps.length} Steps · ${humanCount} You Do in Portal · ${agentCount} Agent Ready*`
  );
  lines.push("");
  for (const step of guide.steps) {
    const actorTag =
      (step.actor || "human") === "agent" ? "Agent Ready" : "You Do in Portal";
    lines.push(`### Step ${step.step_number}: ${step.title} (${actorTag})`);
    lines.push("");
    lines.push(step.instruction);
    if (step.blocker_warning) {
      lines.push("");
      lines.push(`> **Tip:** ${step.blocker_warning}`);
    }
    lines.push("");
  }

  if (guide.copyable_artifact) {
    lines.push(
      `## Ready-to-Use Composio Auth Config & Test URL`
    );
    lines.push("");
    lines.push("```");
    lines.push(guide.copyable_artifact);
    lines.push("```");
    lines.push("");
  }

  lines.push("## Troubleshooting & Blockers");
  lines.push("");
  for (const item of guide.blocker_recovery) {
    lines.push(`- ${item}`);
  }
  lines.push("");

  lines.push("## How We Verified This Guide");
  lines.push("");
  for (const item of guide.evidence_ledger) {
    const badge = STATUS_LABELS[item.status] || item.status;
    const source = item.source_url ? ` ([Source](${item.source_url}))` : "";
    lines.push(`- **[${badge}]** ${item.claim}${source}`);
    lines.push(`  - *Note:* ${item.note}`);
  }
  lines.push("");

  lines.push("---");
  lines.push(
    "*Generated with Composio OAuth Guide — confirm portal labels before submitting for review.*"
  );

  return lines.join("\n");
}

export function buildCodingAgentPrompt(guide: OAuthGuide): string {
  const scopesList = guide.minimal_scopes
    .map((s) => `- \`${s.scope}\` (${s.risk_level}): ${s.purpose}`)
    .join("\n");

  const agentSteps = guide.steps
    .filter((s) => s.actor === "agent")
    .map((s) => `- Step ${s.step_number} (${s.title}): ${s.instruction}`);
  const humanSteps = guide.steps
    .filter((s) => (s.actor || "human") === "human")
    .map((s) => `- Step ${s.step_number} (${s.title}): ${s.instruction}`);

  const automateList =
    agentSteps.length > 0
      ? agentSteps.join("\n")
      : guide.agent_can_automate.map((item) => `- ${item}`).join("\n");

  const humanList =
    humanSteps.length > 0
      ? humanSteps.join("\n")
      : guide.human_must_do.map((item) => `- ${item}`).join("\n");

  const artifactSection = guide.copyable_artifact
    ? `\n### Starter Config\n\`\`\`\n${guide.copyable_artifact}\n\`\`\`\n`
    : "";

  return `You are helping me connect custom production OAuth 2.0 credentials for **${guide.app_name}** (${guide.app_url}) to Composio.

### Readiness Summary
- Setup Difficulty: ${guide.difficulty}
- Composio Quick Start: ${guide.composio_managed_status}
- Estimated Time: ${guide.time_to_sandbox}
- External Users: ${guide.time_to_production}
- Main Watch-Out: ${guide.primary_blocker}

### Callback URL (Redirect URI)
${guide.redirect_uri_guidance}

### Permissions to Request (Scopes)
${scopesList}

### Agent Ready Tasks (Automate These Now)
${automateList}

### Portal Tasks (I Will Handle Manually)
${humanList}
${artifactSection}
Please:
1. Audit our codebase for any hardcoded managed OAuth references for ${guide.app_name}.
2. Scaffold the custom OAuth 2.0 configuration, environment variables (\`CLIENT_ID\`, \`CLIENT_SECRET\`), minimal scopes, and token refresh handling without hardcoding secrets.
3. Give me the exact checklist of values I need to paste back after I complete the portal steps above.`;
}
