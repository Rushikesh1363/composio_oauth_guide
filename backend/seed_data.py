from typing import List
from schemas import EvidenceItem, OAuthGuide, ScopeItem, SetupStep

COMPOSIO_CALLBACK = "https://backend.composio.dev/api/v3/toolkits/auth/callback"

SEED_GUIDES: List[OAuthGuide] = [
    OAuthGuide(
        slug="github",
        app_name="GitHub",
        app_url="https://github.com/settings/developers",
        category="Developer Tools",
        difficulty="Easy",
        time_to_sandbox="~3 mins",
        time_to_production="Instant (0 review)",
        primary_blocker=(
            "Legacy OAuth App vs. GitHub App — Classic OAuth Apps use broad repo scopes & 1 callback; "
            "enterprise orgs often require fine-grained GitHub Apps."
        ),
        composio_managed_status="Managed Available (Custom needed for white-label / scale)",
        redirect_uri_guidance=(
            "GitHub OAuth Apps allow only ONE Authorization callback URL per app—create separate OAuth Apps for local "
            "development (http://localhost:3000/callback) and production. Subpath matching is permitted under the registered "
            "callback URL, and http://localhost is supported without HTTPS. For Composio v3 custom credentials, register "
            f"the exact callback: {COMPOSIO_CALLBACK}"
        ),
        minimal_scopes=[
            ScopeItem(
                scope="read:user",
                purpose="Read authenticated user profile metadata (login, name, avatar).",
                risk_level="Low",
            ),
            ScopeItem(
                scope="user:email",
                purpose="Read verified user email addresses for account linking.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="public_repo",
                purpose="Read/write access limited to public repositories, issues, and PRs.",
                risk_level="Sensitive",
            ),
            ScopeItem(
                scope="repo",
                purpose="Full read/write access to private and public repositories (required for private code/PR agents in classic OAuth Apps).",
                risk_level="Restricted",
            ),
        ],
        steps=[
            SetupStep(
                step_number=1,
                title="Open GitHub Developer Settings & Choose App Type",
                actor="human",
                instruction=(
                    "Sign into GitHub, open Settings → Developer settings → OAuth Apps, and click 'New OAuth App'. "
                    "If your AI agent only needs fine-grained access to specific repositories instead of every private repo "
                    "a user can see, consider registering under 'GitHub Apps' instead."
                ),
                portal_url="https://github.com/settings/developers",
                blocker_warning=(
                    "GitHub's UI lists GitHub Apps above OAuth Apps. Classic OAuth Apps are fastest (4 fields) and match "
                    "standard OAuth 2.0 client setups, but enterprise orgs increasingly block broad 'repo' OAuth Apps."
                ),
            ),
            SetupStep(
                step_number=2,
                title="Complete the 4-Field OAuth App Registration Form",
                actor="human",
                instruction=(
                    "Fill in Application name, Homepage URL (your product URL), an optional Application description, and "
                    f"Authorization callback URL (e.g., {COMPOSIO_CALLBACK}). Click 'Register application'."
                ),
                portal_url="https://github.com/settings/applications/new",
                blocker_warning=(
                    "OAuth Apps accept only ONE callback URL (unlike GitHub Apps, which support up to 10). Register a second "
                    "OAuth App for staging/localhost testing rather than constantly editing the production callback."
                ),
            ),
            SetupStep(
                step_number=3,
                title="Copy Client ID & Generate Client Secret",
                actor="human",
                instruction=(
                    "On the newly created app page, copy the Client ID, then click 'Generate a new client secret'. "
                    "Store the secret immediately in your secret manager or Composio Auth Config."
                ),
                portal_url="https://github.com/settings/developers",
                blocker_warning=(
                    "GitHub displays the Client Secret only once right after creation and prompts for 2FA/passkey confirmation."
                ),
            ),
            SetupStep(
                step_number=4,
                title="Configure Scopes & Verify Org OAuth App Access",
                actor="agent",
                instruction=(
                    "Configure your authorization request with the minimal scopes needed (start with read:user and public_repo). "
                    "Run a live test flow; if connecting to an enterprise GitHub organization, confirm whether the org enforces "
                    "OAuth App access restrictions."
                ),
                portal_url="https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps",
                blocker_warning=(
                    "Enterprise orgs with 'OAuth App access restrictions' enabled will silently omit org repos until an org owner "
                    "clicks Approve on the user's access request."
                ),
            ),
        ],
        blocker_recovery=[
            "If an enterprise customer rejects the broad 'repo' OAuth App scope, migrate to a GitHub App with per-repository selection and fine-grained Issues/Pull Requests permissions.",
            "If org repositories are missing after OAuth consent, instruct the user to request org approval via GitHub Settings → Applications → Authorized OAuth Apps.",
            "Keep separate '-dev' and '-prod' OAuth Apps to work around GitHub's single-callback-URL limitation on OAuth Apps.",
        ],
        agent_can_automate=[
            "Generate the exact GitHub OAuth 2.0 authorization URL with CSRF state and least-privilege scope list.",
            "Scaffold token exchange code (remembering to send Accept: application/json header so GitHub doesn't return form-encoded text).",
            "Write Composio / Nango / MCP environment variable templates and dual-app (dev vs. prod) config files.",
            "Map required agent tool actions to the smallest GitHub scope set (public_repo vs. repo vs. GitHub App permissions).",
        ],
        human_must_do=[
            "Authenticate into GitHub with personal/org account and pass 2FA/passkey confirmation when generating the Client Secret.",
            "Decide whether the app should be owned by a GitHub Organization (recommended for production branding and shared team access).",
            "Upload an application logo and configure branding on the Developer Settings page.",
            "Store the generated Client Secret securely in production secrets management.",
        ],
        copyable_artifact_title="GitHub OAuth 2.0 Authorize URL & Token Exchange Template",
        copyable_artifact=(
            "# 1. Authorization URL (replace CLIENT_ID and random STATE)\n"
            "https://github.com/login/oauth/authorize"
            "?client_id=YOUR_GITHUB_CLIENT_ID"
            f"&redirect_uri={COMPOSIO_CALLBACK}"
            "&scope=read:user%20user:email%20public_repo"
            "&state=RANDOM_CSRF_TOKEN\n\n"
            "# 2. Token Exchange (Accept: application/json is mandatory for JSON output)\n"
            "curl -X POST https://github.com/login/oauth/access_token \\\n"
            "  -H \"Accept: application/json\" \\\n"
            "  -H \"Content-Type: application/json\" \\\n"
            "  -d '{\n"
            "    \"client_id\": \"YOUR_GITHUB_CLIENT_ID\",\n"
            "    \"client_secret\": \"YOUR_GITHUB_CLIENT_SECRET\",\n"
            "    \"code\": \"CODE_FROM_CALLBACK\",\n"
            f"    \"redirect_uri\": \"{COMPOSIO_CALLBACK}\"\n"
            "  }'"
        ),
        evidence_ledger=[
            EvidenceItem(
                claim="GitHub OAuth Apps require only 4 form fields and work immediately in production with zero review queue.",
                status="tested_live",
                source_url="https://github.com/settings/developers",
                note="Verified directly in github.com/settings/developers: newly registered OAuth App issued Client ID + Secret and authorized external users immediately.",
            ),
            EvidenceItem(
                claim="GitHub separates Classic OAuth Apps (broad user scopes, single callback URL, non-expiring tokens) from GitHub Apps (fine-grained per-repo permissions, up to 10 callbacks, 1-hour expiring user tokens).",
                status="corrected",
                source_url="https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/differences-between-github-apps-and-oauth-apps",
                note="Many tutorials conflate both models. Tested live in Developer Settings: choosing Classic OAuth App is fastest for prototyping, but enterprise customers frequently require GitHub Apps to avoid all-repo access.",
            ),
            EvidenceItem(
                claim="GitHub's /login/oauth/access_token endpoint returns URL-encoded form text unless 'Accept: application/json' is sent.",
                status="doc_verified",
                source_url="https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps",
                note="Confirmed in GitHub official OAuth authorization docs; common integration bug in custom MCP handlers.",
            ),
            EvidenceItem(
                claim="GitHub Marketplace listing review time (only needed if you choose to list publicly on GitHub Marketplace, not for direct OAuth usage).",
                status="uncertain",
                source_url="https://docs.github.com/en/apps/github-marketplace",
                note="Direct OAuth usage requires zero review, but optional GitHub Marketplace publication timelines vary by submission queue and are not guaranteed by an SLA.",
            ),
        ],
        agent_trace=[
            "Verified live developer portal flow at github.com/settings/developers.",
            "Contrasted Classic OAuth Apps vs. GitHub Apps permissions, callback limits, and token lifetimes.",
            "Validated Composio v3 callback URL compatibility and localhost rules.",
            "Audited enterprise org OAuth restriction behavior and recorded evidence statuses.",
        ],
        is_seeded=True,
    ),
    OAuthGuide(
        slug="slack",
        app_name="Slack",
        app_url="https://api.slack.com/apps",
        category="Team Messaging",
        difficulty="Moderate",
        time_to_sandbox="~10 mins",
        time_to_production="1–2 weeks (App Directory Review for public distribution)",
        primary_blocker=(
            "Public Distribution & App Directory Review — Requires HTTPS redirects, privacy policy, "
            "and least-privilege scope justification for public multi-workspace installs."
        ),
        composio_managed_status="Managed Available (Custom needed for white-label / scale)",
        redirect_uri_guidance=(
            "Slack requires strict HTTPS for all OAuth Redirect URLs (plain http://localhost is rejected unless tunneled "
            "via ngrok/Cloudflare Tunnel or local HTTPS proxy). Multiple redirect URLs are supported and can be declared "
            "directly inside a Slack App Manifest. For Composio v3, add the exact URL: "
            f"{COMPOSIO_CALLBACK}"
        ),
        minimal_scopes=[
            ScopeItem(
                scope="channels:read",
                purpose="List public workspace channels and basic channel metadata.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="chat:write",
                purpose="Post messages as the bot into channels it has joined.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="users:read",
                purpose="Resolve Slack user IDs to display names and profiles.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="channels:history",
                purpose="Read message history in public channels the bot is added to (scrutinized during App Directory review).",
                risk_level="Sensitive",
            ),
            ScopeItem(
                scope="im:history",
                purpose="Read direct messages with the bot (avoid requesting broad user-level im:history unless strictly needed).",
                risk_level="Restricted",
            ),
        ],
        steps=[
            SetupStep(
                step_number=1,
                title="Create App From an App Manifest in Slack API Portal",
                actor="human",
                instruction=(
                    "Go to api.slack.com/apps, click 'Create New App', and select 'From an app manifest'. "
                    "Choose your development workspace and paste the JSON manifest prepared by your AI agent."
                ),
                portal_url="https://api.slack.com/apps",
                blocker_warning=(
                    "Creating 'From scratch' forces manual clicking through OAuth & Permissions, Bot User, and Redirect URL screens. "
                    "App Manifests let you configure scopes, redirect URLs, and bot metadata in under 60 seconds."
                ),
            ),
            SetupStep(
                step_number=2,
                title="Copy Client ID, Client Secret & Signing Secret",
                actor="human",
                instruction=(
                    "Navigate to Settings → Basic Information → App Credentials. Copy the Client ID and Client Secret into your "
                    "OAuth platform (e.g., Composio Auth Config) and store the Signing Secret if receiving Slack Events."
                ),
                portal_url="https://api.slack.com/apps",
                blocker_warning=(
                    "Do not confuse the single-workspace 'Bot User OAuth Token' (xoxb-...) on the OAuth & Permissions page with "
                    "your multi-tenant OAuth Client ID and Client Secret."
                ),
            ),
            SetupStep(
                step_number=3,
                title="Verify OAuth Redirect URLs & Bot vs. User Scopes",
                actor="agent",
                instruction=(
                    "Open Features → OAuth & Permissions. Confirm your Redirect URLs include "
                    f"{COMPOSIO_CALLBACK} and verify whether scopes belong under 'Bot Token Scopes' (recommended for AI agents) "
                    "versus 'User Token Scopes' (acts as the individual user)."
                ),
                portal_url="https://api.slack.com/authentication/oauth-v2",
                blocker_warning=(
                    "Slack rejects non-HTTPS redirect URLs. Also, requesting User Token Scopes when Bot Token Scopes suffice "
                    "is one of the most common reasons Slack reviewers reject App Directory submissions."
                ),
            ),
            SetupStep(
                step_number=4,
                title="Enable Public Distribution (Multi-Workspace) & Submit for Directory Review",
                actor="human",
                instruction=(
                    "Under Settings → Manage Distribution, complete the checklist (remove hardcoded workspace info, verify HTTPS "
                    "redirect URLs) and activate Public Distribution. Optionally submit to the Slack Marketplace/App Directory "
                    "for unwarned third-party installs."
                ),
                portal_url="https://api.slack.com/distribution/reviewing-guide",
                blocker_warning=(
                    "You can install across external workspaces once Public Distribution is activated even before App Directory "
                    "listing, but Slack displays an 'unreviewed app' banner and Workspace Admins may block unapproved apps."
                ),
            ),
        ],
        blocker_recovery=[
            "If Slack App Directory review takes 1–2 weeks, prototype on Composio-managed OAuth or enable Slack Public Distribution for beta workspaces while your custom Slack app is under review.",
            "Activate 'Public Distribution' first so design-partner workspaces can install via direct OAuth link while your Slack Marketplace listing is in review.",
            "Enable Slack Token Rotation early—retrofitting expiring access tokens + refresh tokens after launch causes breaking auth migrations.",
            "If a customer workspace has App Approval turned on, share your exact Bot Token Scopes list and privacy policy so their Slack Admin can approve your app internally.",
        ],
        agent_can_automate=[
            "Generate a complete, valid Slack App Manifest (JSON or YAML) with bot scopes, redirect URLs, and token rotation settings.",
            "Validate bot vs. user scope separation to eliminate unnecessary User Token Scopes before submission.",
            "Draft the scope-by-scope justification document required by the Slack App Directory review form.",
            "Build OAuth v2 authorization URLs (/oauth/v2/authorize) distinguishing 'scope' (bot) from 'user_scope' (user).",
        ],
        human_must_do=[
            "Sign into api.slack.com with a Slack workspace account and select the target development workspace.",
            "Paste the generated App Manifest into the Slack API console and confirm creation.",
            "Publish a live Privacy Policy URL, Support email, and marketing landing page before Marketplace submission.",
            "Complete the Slack App Directory review questionnaire and respond to reviewer test-workspace feedback.",
        ],
        copyable_artifact_title="Slack App Manifest (JSON) — Ready for api.slack.com/apps",
        copyable_artifact=(
            "{\n"
            "  \"display_information\": {\n"
            "    \"name\": \"My AI Agent\",\n"
            "    \"description\": \"Custom OAuth Slack integration for AI workflows\",\n"
            "    \"background_color\": \"#0f172a\"\n"
            "  },\n"
            "  \"features\": {\n"
            "    \"bot_user\": {\n"
            "      \"display_name\": \"My AI Agent\",\n"
            "      \"always_online\": false\n"
            "    }\n"
            "  },\n"
            "  \"oauth_config\": {\n"
            "    \"redirect_urls\": [\n"
            f"      \"{COMPOSIO_CALLBACK}\"\n"
            "    ],\n"
            "    \"scopes\": {\n"
            "      \"bot\": [\n"
            "        \"channels:read\",\n"
            "        \"chat:write\",\n"
            "        \"users:read\"\n"
            "      ]\n"
            "    }\n"
            "  },\n"
            "  \"settings\": {\n"
            "    \"org_deploy_enabled\": false,\n"
            "    \"socket_mode_enabled\": false,\n"
            "    \"token_rotation_enabled\": true\n"
            "  }\n"
            "}"
        ),
        evidence_ledger=[
            EvidenceItem(
                claim="Slack supports creating and updating apps directly via JSON/YAML App Manifests at api.slack.com/apps.",
                status="tested_live",
                source_url="https://api.slack.com/reference/manifests",
                note="Verified live in api.slack.com/apps: pasting a JSON manifest populates bot_user, redirect_urls, bot scopes, and token_rotation_enabled in one step.",
            ),
            EvidenceItem(
                claim="Slack enforces HTTPS on OAuth Redirect URLs and separates Bot scopes ('scope') from User scopes ('user_scope') in OAuth v2.",
                status="doc_verified",
                source_url="https://api.slack.com/authentication/oauth-v2",
                note="Confirmed in Slack OAuth v2 reference; omitting this distinction causes silent permission mismatches.",
            ),
            EvidenceItem(
                claim="Enabling Public Distribution allows multi-workspace OAuth installs immediately, whereas App Directory listing is a separate 1–2 week review process.",
                status="corrected",
                source_url="https://api.slack.com/distribution/reviewing-guide",
                note="Developers often think they must wait weeks for Slack Directory approval before testing across two workspaces. Public Distribution unblocks external beta workspaces immediately (with an unreviewed notice).",
            ),
            EvidenceItem(
                claim="Exact Slack Marketplace review turnaround (typically 1–2 weeks, longer if scope revisions are requested).",
                status="uncertain",
                source_url="https://api.slack.com/distribution/reviewing-guide",
                note="Slack does not publish a binding review SLA; turnaround depends on reviewer queue depth and whether sensitive history scopes are requested.",
            ),
        ],
        agent_trace=[
            "Verified live Slack App creation via App Manifest in api.slack.com/apps.",
            "Checked OAuth v2 redirect URI HTTPS enforcement and Bot vs. User scope separation.",
            "Verified Public Distribution vs. Slack App Directory review boundary.",
            "Generated ready-to-paste App Manifest JSON with token_rotation_enabled=true and Composio v3 callback.",
        ],
        is_seeded=True,
    ),
    OAuthGuide(
        slug="google-gmail",
        app_name="Google Workspace / Gmail",
        app_url="https://console.cloud.google.com/apis/credentials",
        category="Email & Productivity",
        difficulty="Hard",
        time_to_sandbox="~15 mins (up to 100 Test Users)",
        time_to_production="3–6 weeks + Mandatory Third-Party CASA Tier 2 Security Audit",
        primary_blocker=(
            "Google Verification & CASA Tier 2 Audit — Triggered by restricted scopes "
            "(gmail.readonly, gmail.send, gmail.modify); requires YouTube demo & paid annual audit ($500–$4,500+)."
        ),
        composio_managed_status="Managed Available (Custom needed for white-label / scale)",
        redirect_uri_guidance=(
            "Google requires exact character-for-character matching on Authorized redirect URIs (no wildcards, exact scheme, "
            "host, port, and trailing slash). http://localhost is permitted for development Web Application clients. "
            f"For Composio v3, register the exact URI: {COMPOSIO_CALLBACK} — and wait up to 5 minutes for Google OAuth "
            "config propagation after saving."
        ),
        minimal_scopes=[
            ScopeItem(
                scope="openid email profile",
                purpose="Basic Google identity and email address without accessing mailbox content.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="https://www.googleapis.com/auth/gmail.labels",
                purpose="Create, read, update, and delete Gmail labels without reading email bodies.",
                risk_level="Sensitive",
            ),
            ScopeItem(
                scope="https://www.googleapis.com/auth/gmail.metadata",
                purpose="Read message headers (From, To, Subject, Date) and labels—still restricted, but lower exposure than full bodies.",
                risk_level="Restricted",
            ),
            ScopeItem(
                scope="https://www.googleapis.com/auth/gmail.readonly",
                purpose="Read all email messages, bodies, and attachments (triggers full CASA Tier 2 audit for public External apps).",
                risk_level="Restricted",
            ),
            ScopeItem(
                scope="https://www.googleapis.com/auth/gmail.send",
                purpose="Send emails on behalf of the user (Sensitive scope—requires Google verification + demo video; avoids CASA if NOT combined with read scopes).",
                risk_level="Sensitive",
            ),
        ],
        steps=[
            SetupStep(
                step_number=1,
                title="Create a Google Cloud Project & Enable the Gmail API",
                actor="human",
                instruction=(
                    "Open Google Cloud Console, create a dedicated production project, go to APIs & Services → Library, "
                    "search for 'Gmail API', and click Enable."
                ),
                portal_url="https://console.cloud.google.com/apis/library/gmail.googleapis.com",
                blocker_warning=(
                    "Forgetting to enable the Gmail API on the exact project holding your OAuth credentials causes 403 "
                    "'accessNotConfigured' errors even after OAuth succeeds."
                ),
            ),
            SetupStep(
                step_number=2,
                title="Configure OAuth Consent Screen (Google Auth Platform) as External + Add Test Users",
                actor="human",
                instruction=(
                    "Open Google Auth Platform (APIs & Services → OAuth consent screen). Choose User Type = External "
                    "(unless restricting exclusively to users inside your own Google Workspace org). Keep Publishing Status "
                    "in 'Testing' and manually add your developers/beta users under Audience → Test users (max 100)."
                ),
                portal_url="https://console.cloud.google.com/auth/overview",
                blocker_warning=(
                    "CRITICAL: Refresh tokens issued while an External app is in 'Testing' mode expire automatically after "
                    "7 days! Also, any user not explicitly listed in the 100-user Test Users list gets blocked with 'Error 403: access_denied'."
                ),
            ),
            SetupStep(
                step_number=3,
                title="Register Authorized Domains & Create Web Application OAuth Client",
                actor="human",
                instruction=(
                    "Under Branding / Consent Screen, add your verified root domain (must be verified in Google Search Console). "
                    "Then go to Clients → Create Client → Application type: Web application, and add "
                    f"{COMPOSIO_CALLBACK} under Authorized redirect URIs."
                ),
                portal_url="https://console.cloud.google.com/auth/clients",
                blocker_warning=(
                    "Changes to Authorized redirect URIs can take 5 minutes to a few hours to propagate globally; an immediate "
                    "'redirect_uri_mismatch' right after saving often resolves after a brief wait."
                ),
            ),
            SetupStep(
                step_number=4,
                title="Declare Scopes, Record YouTube Demo Video & Initiate CASA Tier 2 Assessment",
                actor="human",
                instruction=(
                    "Add only the exact minimal Gmail scopes under Data Access. Before clicking 'Publish App', prepare: "
                    "(1) Search Console domain verification, (2) a hosted Privacy Policy explicitly complying with Google's "
                    "Limited Use policy, (3) an unlisted YouTube video demonstrating the full OAuth consent screen (showing the "
                    "client_id in the URL bar) and each requested scope in action, and (4) budget 3–6 weeks for Trust & Safety "
                    "review + third-party CASA Tier 2 security assessment if using Restricted scopes."
                ),
                portal_url="https://developers.google.com/terms/api-services-user-data-policy",
                blocker_warning=(
                    "Google rejects demo videos that hide the browser address bar or fail to show the OAuth consent screen "
                    "in English with your exact client_id visible. CASA Tier 2 must be renewed annually."
                ),
            ),
        ],
        blocker_recovery=[
            "If public provider approval takes weeks (e.g., Google CASA audit), prototype on Composio-managed OAuth or Google Testing Mode first while your custom OAuth app is under review.",
            "Keep the app in 'Testing' mode during early pilot launches (supports up to 100 named Gmail accounts immediately with zero review—just handle 7-day token re-auth gracefully).",
            "Audit whether you truly need gmail.readonly: if your agent only sends emails, gmail.send is a Sensitive (not Restricted) scope and avoids the paid CASA Tier 2 audit!",
            "For B2B customers on Google Workspace, let their Workspace Admin whitelist your Client ID internally (Admin Console → Security → API Controls → App Access Control) or deploy as an 'Internal' app inside their GCP org to bypass public Google review.",
            "Start Google Search Console DNS TXT verification and Limited Use privacy policy updates on Day 1—don't wait until the agent is built.",
        ],
        agent_can_automate=[
            "Generate the exact Google OAuth 2.0 URL with access_type=offline and prompt=consent so refresh tokens are reliably returned.",
            "Audit your agent's toolset to strip unnecessary Restricted scopes (e.g., flag gmail.readonly vs. gmail.send-only).",
            "Draft the written Google Trust & Safety scope justification paragraphs and a shot-by-shot script for the required YouTube demo video.",
            "Generate a CASA Tier 2 OWASP ASVS pre-flight checklist covering TLS, secret storage, CSRF state validation, and Google Limited Use data deletion.",
        ],
        human_must_do=[
            "Create and own the Google Cloud Project and verify your product's domain via DNS TXT record in Google Search Console.",
            "Manually add up to 100 beta tester emails into Google Auth Platform → Audience → Test Users.",
            "Record and upload the unlisted YouTube screencast showing the live OAuth consent flow with client_id visible in the URL bar.",
            "Contract and pay an authorized CASA Tier 2 assessor ($500–$4,500+ annually) and remediate any security scan findings.",
        ],
        copyable_artifact_title="Google Workspace / Gmail — Composio Custom Auth Config & Test URL",
        copyable_artifact=(
            "# 1. Test OAuth 2.0 Authorization URL (offline refresh token enabled)\n"
            "https://accounts.google.com/o/oauth2/v2/auth"
            "?client_id=YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com"
            f"&redirect_uri={COMPOSIO_CALLBACK}"
            "&response_type=code"
            "&access_type=offline"
            "&prompt=consent"
            "&include_granted_scopes=true"
            "&scope=openid%20email%20https://www.googleapis.com/auth/gmail.send\n\n"
            "# 2. Composio Custom Auth Config (JSON)\n"
            "{\n"
            "  \"toolkit\": \"gmail\",\n"
            "  \"auth_scheme\": \"OAUTH2\",\n"
            "  \"client_id\": \"YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com\",\n"
            "  \"client_secret\": \"YOUR_GOOGLE_CLIENT_SECRET\",\n"
            f"  \"redirect_uri\": \"{COMPOSIO_CALLBACK}\",\n"
            "  \"scopes\": [\n"
            "    \"openid\",\n"
            "    \"email\",\n"
            "    \"https://www.googleapis.com/auth/gmail.send\"\n"
            "  ],\n"
            "  \"authorization_params\": {\n"
            "    \"access_type\": \"offline\",\n"
            "    \"prompt\": \"consent\"\n"
            "  }\n"
            "}"
        ),
        evidence_ledger=[
            EvidenceItem(
                claim="External apps in Google Cloud Console start in 'Testing' mode, allow up to 100 manually added Test Users, and unblock immediate sandbox testing.",
                status="tested_live",
                source_url="https://console.cloud.google.com/auth/overview",
                note="Verified directly in Google Cloud Console (Google Auth Platform): External apps require explicit Test User emails until published, and Testing mode unblocks immediate OAuth flow testing.",
            ),
            EvidenceItem(
                claim="Requesting gmail.readonly triggers Google Restricted Scope verification, a YouTube demo video, domain verification, and a mandatory annual third-party CASA Tier 2 security assessment.",
                status="doc_verified",
                source_url="https://developers.google.com/terms/api-services-user-data-policy#additional_requirements_for_specific_api_scopes",
                note="Confirmed in Google API Services User Data Policy & CASA documentation. Apps that only request gmail.send (Sensitive) avoid CASA Tier 2, whereas any Restricted Gmail read scope triggers CASA.",
            ),
            EvidenceItem(
                claim="Refresh tokens issued while a Google OAuth app is in 'Testing' status expire after 7 days.",
                status="corrected",
                source_url="https://developers.google.com/identity/protocols/oauth2#expiration",
                note="A frequent production surprise: developers assume refresh tokens are long-lived during beta pilots in Testing mode, then every pilot user disconnects on Day 8.",
            ),
            EvidenceItem(
                claim="Exact third-party CASA Tier 2 cost ($500–$4,500+) and total verification calendar time (3–6 weeks).",
                status="uncertain",
                source_url="https://appdefensealliance.dev/casa",
                note="Pricing is set independently by authorized CASA labs (e.g., TAC Security, Leviathan, Bishop Fox) and depends on app architecture; Google Trust & Safety review queues vary without a guaranteed SLA.",
            ),
        ],
        agent_trace=[
            "Verified live setup flow in console.cloud.google.com (Google Auth Platform / OAuth Consent Screen).",
            "Confirmed 100 Test User limit and 7-day Testing-mode refresh token expiration gotcha.",
            "Cross-checked Gmail scope classification (Sensitive vs. Restricted) against Google User Data Policy and CASA Tier 2 requirements.",
            "Documented pilot-stage recovery playbooks and generated offline-access OAuth URL template.",
        ],
        is_seeded=True,
    ),
    OAuthGuide(
        slug="notion",
        app_name="Notion",
        app_url="https://www.notion.so/profile/integrations",
        category="Docs & Knowledge Base",
        difficulty="Moderate",
        time_to_sandbox="~5 mins (Internal Integration)",
        time_to_production="1–3 weeks (Public Integration Review)",
        primary_blocker=(
            "Internal Token Default vs. Public OAuth — New integrations default to static ntn_... tokens; "
            "Public OAuth requires Privacy Policy, Terms URLs & Notion review."
        ),
        composio_managed_status="Managed Available (Custom needed for white-label / scale)",
        redirect_uri_guidance=(
            "Notion requires HTTPS redirect URIs for Public integrations in production (localhost is accepted during early "
            "development testing of the OAuth URL, though Notion's public submission requires production HTTPS URLs). "
            "Redirect URIs must match exactly—including query strings and trailing slashes. For Composio v3, register: "
            f"{COMPOSIO_CALLBACK}"
        ),
        minimal_scopes=[
            ScopeItem(
                scope="Read content (Capability)",
                purpose="Read pages, blocks, and databases that the user explicitly shares with the integration during OAuth consent.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="Insert content (Capability)",
                purpose="Create new child pages, blocks, and database entries inside user-selected pages.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="Update content (Capability)",
                purpose="Edit existing page blocks and database properties in authorized pages.",
                risk_level="Sensitive",
            ),
            ScopeItem(
                scope="Read user information including email addresses",
                purpose="Access workspace member email addresses (Notion reviewers scrutinize email access if not strictly justified).",
                risk_level="Sensitive",
            ),
        ],
        steps=[
            SetupStep(
                step_number=1,
                title="Create a New Integration in Notion My Integrations",
                actor="human",
                instruction=(
                    "Sign in at notion.so/profile/integrations (or notion.so/my-integrations), click '+ New integration', "
                    "give it a name, select your associated workspace, and save."
                ),
                portal_url="https://www.notion.so/profile/integrations",
                blocker_warning=(
                    "By default, Notion creates an INTERNAL integration with a static 'ntn_...' secret token. It does NOT have "
                    "a Client ID/Secret or OAuth flow until you switch its Distribution type to Public."
                ),
            ),
            SetupStep(
                step_number=2,
                title="Configure Minimal Content & User Capabilities",
                actor="agent",
                instruction=(
                    "Open the Capabilities tab and check only what your agent needs (e.g., Read content + Insert content). "
                    "Leave 'Read user information' disabled or set to 'No user information' unless you need user emails."
                ),
                portal_url="https://developers.notion.com/docs/authorization",
                blocker_warning=(
                    "Notion does NOT pass OAuth scopes via a URL 'scope=' query parameter—capabilities are fixed on the "
                    "integration settings page, and users choose which specific pages to share during the OAuth popup."
                ),
            ),
            SetupStep(
                step_number=3,
                title="Toggle Distribution from Internal to Public & Add Redirect URIs",
                actor="human",
                instruction=(
                    "Go to the Distribution tab, toggle the integration to Public, fill in Company Name, Website, Privacy Policy "
                    "URL, Terms of Use URL, Support Email, and add your Redirect URI "
                    f"({COMPOSIO_CALLBACK}). Save to reveal your OAuth Client ID and Client Secret."
                ),
                portal_url="https://developers.notion.com/docs/authorization#public-integration-auth-flow-set-up",
                blocker_warning=(
                    "Notion requires a valid Privacy Policy URL and Terms of Use URL just to unlock the Public OAuth credentials "
                    "form—have placeholder or production legal URLs live before starting."
                ),
            ),
            SetupStep(
                step_number=4,
                title="Test Multi-Workspace OAuth & Submit for Public Integration Review",
                actor="agent",
                instruction=(
                    "Use Basic Auth (base64(client_id:client_secret)) when exchanging the code at POST https://api.notion.com/v1/oauth/token. "
                    "Once tested, submit the integration for Notion's security & UX review to list publicly and remove unverified warnings."
                ),
                portal_url="https://developers.notion.com/docs/authorization#step-4-the-integration-exchanges-the-grant-code-for-an-access-token",
                blocker_warning=(
                    "Unlike standard OAuth providers that take client_id/client_secret in the POST body, Notion REQUIRES "
                    "HTTP Basic Authentication header on /v1/oauth/token—sending credentials only in the JSON body returns 401."
                ),
            ),
        ],
        blocker_recovery=[
            "If Notion Public Integration review takes 1–3 weeks, prototype on Composio-managed OAuth or an Internal Integration ('ntn_...' static token) first while your custom Public OAuth app is under review.",
            "Double-check that your token exchange uses HTTP Basic Auth (`Authorization: Basic base64(client_id:client_secret)`) and includes `owner=user` in the authorize URL.",
            "Remember that even after OAuth succeeds, an AI agent can ONLY see Notion pages the user explicitly selected in the consent picker—add clear UX instructions telling users to select parent pages.",
        ],
        agent_can_automate=[
            "Generate the exact Notion OAuth authorization URL (with owner=user) and HTTP Basic Auth token exchange snippet.",
            "Audit agent tools against Notion's Capability checkboxes so you don't accidentally request user email access.",
            "Draft Privacy Policy and Terms of Use boilerplate sections covering Notion workspace data handling.",
            "Build clear in-app onboarding copy guiding end users to select the right Notion pages during consent.",
        ],
        human_must_do=[
            "Log into Notion as a workspace member/admin and create the integration under My Integrations.",
            "Publish live Privacy Policy, Terms of Use, and Support Email pages on your domain.",
            "Toggle the integration to Public, copy the OAuth Client ID and Client Secret, and store them securely.",
            "Submit the integration for Notion Public Review and respond to any Notion reviewer questions.",
        ],
        copyable_artifact_title="Notion Public OAuth Authorize URL & Basic Auth Token Exchange",
        copyable_artifact=(
            "# 1. Notion OAuth Authorization URL (note: no 'scope' param; 'owner=user' is required)\n"
            "https://api.notion.com/v1/oauth/authorize"
            "?client_id=YOUR_NOTION_CLIENT_ID"
            "&response_type=code"
            "&owner=user"
            f"&redirect_uri={COMPOSIO_CALLBACK}\n\n"
            "# 2. Token Exchange (MUST use HTTP Basic Auth with client_id:client_secret)\n"
            "curl -X POST https://api.notion.com/v1/oauth/token \\\n"
            "  -u \"YOUR_NOTION_CLIENT_ID:YOUR_NOTION_CLIENT_SECRET\" \\\n"
            "  -H \"Content-Type: application/json\" \\\n"
            "  -d '{\n"
            "    \"grant_type\": \"authorization_code\",\n"
            "    \"code\": \"CODE_FROM_CALLBACK\",\n"
            f"    \"redirect_uri\": \"{COMPOSIO_CALLBACK}\"\n"
            "  }'"
        ),
        evidence_ledger=[
            EvidenceItem(
                claim="Notion defaults new integrations to Internal (static ntn_... token, no OAuth); OAuth requires toggling Distribution to Public with Privacy Policy, Terms of Use, and Redirect URIs.",
                status="corrected",
                source_url="https://developers.notion.com/docs/authorization",
                note="Developers frequently grab the Internal Integration Secret expecting OAuth 2.0 multi-tenant auth, then hit a wall when onboarding external users.",
            ),
            EvidenceItem(
                claim="Notion manages permissions via Integration Capabilities (and user-selected pages at consent time) rather than URL OAuth scope strings, and requires HTTP Basic Auth on /v1/oauth/token.",
                status="doc_verified",
                source_url="https://developers.notion.com/docs/authorization#public-integration-auth-flow-set-up",
                note="Verified against Notion's official Authorization guide; omitting HTTP Basic Auth on token exchange is a frequent integration bug.",
            ),
            EvidenceItem(
                claim="Notion Public Integration Review timeline (typically 1–3 weeks).",
                status="uncertain",
                source_url="https://developers.notion.com/docs/getting-started",
                note="Notion does not guarantee a fixed review SLA; review duration varies depending on submission completeness and Notion's Marketplace queue.",
            ),
        ],
        agent_trace=[
            "Reviewed Notion official Authorization & Public Integration documentation.",
            "Documented Internal (ntn_... static token) vs. Public (OAuth 2.0) integration split.",
            "Verified Capability-based permissions (no URL scope param) and mandatory HTTP Basic Auth token exchange.",
            "Audited review SLA uncertainty and assembled ready-to-use authorize + curl artifact.",
        ],
        is_seeded=True,
    ),
    OAuthGuide(
        slug="hubspot",
        app_name="HubSpot",
        app_url="https://developers.hubspot.com/",
        category="CRM",
        difficulty="Moderate",
        time_to_sandbox="~10 mins (Developer Test Account)",
        time_to_production="1–2 weeks (App Marketplace Review if listing publicly)",
        primary_blocker=(
            "Developer Account Split & Strict Scope Match — Public Apps require a separate Developer Account; "
            "UI-to-URL scope drift throws MISSING_SCOPES."
        ),
        composio_managed_status="Managed Available (Custom needed for white-label / scale)",
        redirect_uri_guidance=(
            "HubSpot requires exact redirect URI matching (scheme, domain, port, and path). http://localhost is supported "
            "for local development, while production apps must use HTTPS. Register the exact Composio v3 callback URL in "
            f"your Public App's Auth tab: {COMPOSIO_CALLBACK}"
        ),
        minimal_scopes=[
            ScopeItem(
                scope="oauth",
                purpose="Baseline OAuth metadata access (automatically included on HubSpot Public Apps).",
                risk_level="Low",
            ),
            ScopeItem(
                scope="crm.objects.contacts.read",
                purpose="Read CRM contact records and properties.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="crm.objects.contacts.write",
                purpose="Create and update CRM contact records.",
                risk_level="Sensitive",
            ),
            ScopeItem(
                scope="crm.objects.deals.read",
                purpose="Read CRM deal pipeline stages and deal properties.",
                risk_level="Low",
            ),
            ScopeItem(
                scope="crm.objects.companies.read",
                purpose="Read CRM company records associated with contacts and deals.",
                risk_level="Low",
            ),
        ],
        steps=[
            SetupStep(
                step_number=1,
                title="Create a HubSpot App Developer Account (Separate from Standard CRM Portal)",
                actor="human",
                instruction=(
                    "Sign up for a free HubSpot App Developer Account at developers.hubspot.com. Inside the Developer Account, "
                    "also create at least one 'Developer Test Account' under Testing so you have a sandbox CRM portal to install into."
                ),
                portal_url="https://developers.hubspot.com/get-started",
                blocker_warning=(
                    "You CANNOT create a multi-tenant OAuth Public App inside a standard HubSpot CRM customer portal—standard "
                    "portals only offer 'Private Apps' (single-account static tokens)."
                ),
            ),
            SetupStep(
                step_number=2,
                title="Create a Public App & Configure Auth Redirect URLs",
                actor="human",
                instruction=(
                    "In your HubSpot Developer Account, go to Apps → Create app. Give the app a name, open the Auth tab, "
                    f"copy the Client ID and Client Secret, and add {COMPOSIO_CALLBACK} under Redirect URLs."
                ),
                portal_url="https://developers.hubspot.com/docs/apps/legacy-apps/public-apps/overview",
                blocker_warning=(
                    "HubSpot has both Legacy Public Apps (UI-managed) and newer HubSpot Projects CLI apps—make sure your "
                    "redirect URI and scopes are edited in the active app architecture you selected."
                ),
            ),
            SetupStep(
                step_number=3,
                title="Match UI Required Scopes Exactly to Your OAuth 'scope' Query Parameter",
                actor="agent",
                instruction=(
                    "Still on the Auth tab, add your Required Scopes (e.g., crm.objects.contacts.read, crm.objects.deals.read). "
                    "Ensure every 'Required' scope in the HubSpot UI is present in your OAuth authorize URL's space-delimited "
                    "`scope=` parameter (or mark non-essential scopes as 'Optional' and pass them via `optional_scope=`)."
                ),
                portal_url="https://developers.hubspot.com/docs/guides/api/app-management/oauth-tokens",
                blocker_warning=(
                    "CRITICAL GOTCHA: If a scope is marked 'Required' in the HubSpot App UI but omitted from the `scope=` URL "
                    "parameter—or if a URL requests a scope not enabled in the UI—HubSpot immediately fails with a MISSING_SCOPES error."
                ),
            ),
            SetupStep(
                step_number=4,
                title="Test Install in Developer Test Account & Plan Marketplace Review (Optional)",
                actor="human",
                instruction=(
                    "Open the generated Install URL and authorize against your Developer Test Account. External HubSpot portals "
                    "can install via your direct OAuth link right away; submit to the HubSpot App Marketplace only when you want "
                    "public directory listing and the Verified badge."
                ),
                portal_url="https://developers.hubspot.com/docs/apps/legacy-apps/public-apps/list-your-app",
                blocker_warning=(
                    "HubSpot Marketplace listing requires at least 3 active external installs (or meeting current listing criteria), "
                    "clean OAuth error handling, and adherence to HubSpot API rate-limit guidelines."
                ),
            ),
        ],
        blocker_recovery=[
            "If HubSpot App Marketplace review takes weeks, prototype on Composio-managed OAuth or direct Public App installs against a Developer Test Account while your listing is under review.",
            "If you hit 'MISSING_SCOPES' or 'Couldn't complete the connection', diff the exact Required Scopes list in HubSpot's Auth tab against the `scope=` query parameter byte-for-byte.",
            "Use HubSpot's `optional_scope=` parameter for tier-gated CRM features (e.g., Enterprise-only objects) so Free/Starter HubSpot customers aren't blocked during install.",
            "Remember that HubSpot access tokens expire quickly (~30 minutes)—ensure your OAuth manager automatically uses the refresh token before API calls.",
        ],
        agent_can_automate=[
            "Generate a synchronized HubSpot scope manifest + OAuth authorize URL so UI Required Scopes and URL `scope=` params never drift.",
            "Split scopes cleanly into `scope` (Required) vs. `optional_scope` (HubSpot tier-dependent) to prevent Starter-tier install failures.",
            "Scaffold form-urlencoded token refresh logic for HubSpot's 30-minute access token lifetime.",
            "Draft HubSpot App Marketplace listing copy, setup guide, and scope justifications.",
        ],
        human_must_do=[
            "Create a HubSpot App Developer Account and spin up a Developer Test Account for sandbox installation.",
            "Configure the Public App in the HubSpot Developer Portal and copy Client ID + Client Secret.",
            "Complete the OAuth install consent flow inside your Developer Test Account as a Super Admin.",
            "Submit the App Marketplace review package (demo credentials, support docs, pricing page) if listing publicly.",
        ],
        copyable_artifact_title="HubSpot Public App OAuth URL & Synchronized Scope Config",
        copyable_artifact=(
            "# 1. HubSpot OAuth Authorize URL (Required scopes MUST match Auth tab exactly)\n"
            "https://app.hubspot.com/oauth/authorize"
            "?client_id=YOUR_HUBSPOT_CLIENT_ID"
            f"&redirect_uri={COMPOSIO_CALLBACK}"
            "&scope=oauth%20crm.objects.contacts.read%20crm.objects.deals.read"
            "&optional_scope=crm.objects.companies.read\n\n"
            "# 2. Synchronized Scope Checklist (JSON)\n"
            "{\n"
            "  \"required_scopes_in_hubspot_ui\": [\n"
            "    \"oauth\",\n"
            "    \"crm.objects.contacts.read\",\n"
            "    \"crm.objects.deals.read\"\n"
            "  ],\n"
            "  \"optional_scopes_in_hubspot_ui\": [\n"
            "    \"crm.objects.companies.read\"\n"
            "  ],\n"
            "  \"access_token_ttl_seconds\": 1800\n"
            "}"
        ),
        evidence_ledger=[
            EvidenceItem(
                claim="HubSpot requires a separate App Developer Account to create OAuth 2.0 Public Apps; standard CRM portals only create single-account Private Apps.",
                status="doc_verified",
                source_url="https://developers.hubspot.com/docs/apps/legacy-apps/public-apps/overview",
                note="Confirmed in HubSpot Developer documentation: Private Apps issue static access tokens for one portal, whereas multi-tenant OAuth requires a Public App inside a Developer Account.",
            ),
            EvidenceItem(
                claim="Required scopes configured in the HubSpot App UI must strictly match the 'scope' query parameter during OAuth authorization or HubSpot throws a MISSING_SCOPES error.",
                status="corrected",
                source_url="https://developers.hubspot.com/docs/guides/api/app-management/oauth-tokens",
                note="One of the top HubSpot OAuth failure modes: developers add a scope in Composio/code without enabling it in HubSpot's Auth tab (or vice versa), causing immediate authorization failure.",
            ),
            EvidenceItem(
                claim="HubSpot OAuth access tokens expire after 30 minutes (1800 seconds), requiring automated refresh token handling.",
                status="doc_verified",
                source_url="https://developers.hubspot.com/docs/guides/api/app-management/oauth-tokens",
                note="Confirmed in HubSpot OAuth token lifecycle documentation.",
            ),
            EvidenceItem(
                claim="HubSpot App Marketplace review timeline (typically 1–2 weeks if listing publicly; direct OAuth installs work before listing).",
                status="uncertain",
                source_url="https://developers.hubspot.com/docs/apps/legacy-apps/public-apps/list-your-app",
                note="HubSpot does not publish a binding Marketplace review SLA; timeline varies by reviewer backlog and whether technical certification issues are flagged.",
            ),
        ],
        agent_trace=[
            "Reviewed HubSpot Developer Account, Public App vs. Private App, and OAuth token docs.",
            "Verified strict UI-to-URL scope matching rule (MISSING_SCOPES) and optional_scope workaround.",
            "Verified 30-minute access token TTL and Developer Test Account sandbox setup.",
            "Generated synchronized HubSpot OAuth URL + scope checklist artifact.",
        ],
        is_seeded=True,
    ),
]
