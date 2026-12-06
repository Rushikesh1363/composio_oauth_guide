import asyncio
import json
import os
import re
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from google import genai
from google.genai import types

from database import find_guide_by_query, get_guide, upsert_guide
from schemas import EvidenceItem, OAuthGuide

COMPOSIO_CALLBACK = "https://backend.composio.dev/api/v3/toolkits/auth/callback"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_GEMINI_FALLBACK_MODEL = "gemini-3.8-flash"

JINA_READER_PREFIX = "https://r.jina.ai/"
DDG_HTML_URL = "https://html.duckduckgo.com/html/"

BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

OAUTH_KEYWORDS = (
    "oauth",
    "client_id",
    "client secret",
    "redirect",
    "scope",
    "authorization",
)

NOISE_DOMAINS = (
    "reddit.com",
    "youtube.com",
    "youtu.be",
    "stackoverflow.com",
    "medium.com",
    "quora.com",
    "facebook.com",
    "twitter.com",
    "x.com",
    "linkedin.com",
    "pinterest.com",
)

MAX_VALID_PAGES = 2
MAX_CHARS_PER_PAGE = 6500
HTTP_TIMEOUT_SECONDS = 8.0

SYNTHESIS_SYSTEM_INSTRUCTION = (
    "You are an Epistemic Auditor & OAuth 2.0 Developer Experience Architect. "
    "Synthesize retrieved official developer documentation into a strict, zero-redundancy, "
    "production-accurate OAuthGuide JSON object for AI agent developers migrating from "
    "managed OAuth prototypes to custom production OAuth 2.0 credentials (BYOA). "
    "Follow every engineering, scope hygiene, and epistemic classification rule strictly."
)


def _normalize_query(query: str) -> Tuple[str, str, Optional[str]]:
    """Return (display_app_name, alnum_slug, direct_url_or_none)."""
    raw = query.strip()
    direct_url: Optional[str] = None

    if raw.lower().startswith(("http://", "https://")):
        direct_url = raw
        parsed = urlparse(raw)
        host = (parsed.netloc or "").lower().split(":")[0]
        parts = [p for p in host.split(".") if p]
        strip_prefixes = {
            "www",
            "developers",
            "developer",
            "docs",
            "api",
            "app",
            "portal",
            "console",
        }
        while len(parts) > 2 and parts[0] in strip_prefixes:
            parts.pop(0)
        core = parts[0] if parts else "custom"
        slug = re.sub(r"[^a-z0-9]", "", core) or "app"
        if len(parts) >= 2 and parts[1] not in {"com", "us", "io", "co", "org", "net", "app"}:
            app_name = ".".join(parts[:2]).capitalize()
        elif core == "cal" and len(parts) >= 2 and parts[1] == "com":
            app_name = "Cal.com"
        else:
            app_name = core.capitalize()
        return app_name, slug, direct_url

    if "." in raw and " " not in raw:
        direct_url = f"https://{raw}"
        core = raw.lower().split(".")[0]
        slug = re.sub(r"[^a-z0-9]", "", core) or "app"
        app_name = raw.capitalize()
        return app_name, slug, direct_url

    slug = re.sub(r"[^a-z0-9]", "", raw.lower()) or "app"
    app_name = raw.strip()
    return app_name, slug, None


def _kebab_slug(value: str) -> str:
    cleaned = value.strip().lower()
    cleaned = re.sub(r"^https?://", "", cleaned)
    cleaned = re.sub(r"^www\.", "", cleaned)
    cleaned = cleaned.split("/")[0]
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    return cleaned[:64] or "custom-oauth-app"


def _is_valid_oauth_doc(text: str) -> Tuple[bool, int]:
    if not text or len(text) <= 600:
        return False, 0
    lower = text.lower()
    matches = sum(1 for kw in OAUTH_KEYWORDS if kw in lower)
    return matches >= 2, matches


def _is_noise_url(url: str) -> bool:
    try:
        host = (urlparse(url).netloc or "").lower()
    except Exception:
        return True
    if not host:
        return True
    return any(host == d or host.endswith(f".{d}") for d in NOISE_DOMAINS)


def _unwrap_ddg_url(href: str) -> Optional[str]:
    if not href:
        return None
    href = href.strip()
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    if "duckduckgo.com" in (parsed.netloc or "").lower() and parsed.path.startswith("/l/"):
        qs = parse_qs(parsed.query)
        uddg = qs.get("uddg", [])
        if uddg:
            return unquote(uddg[0])
        return None
    if href.startswith(("http://", "https://")):
        return href
    return None


async def _fetch_via_jina(
    client: httpx.AsyncClient, target_url: str
) -> Tuple[str, Optional[str], Optional[str]]:
    """Fetch a URL through Jina Reader (r.jina.ai). Returns (url, markdown_or_none, reason_or_none)."""
    jina_url = f"{JINA_READER_PREFIX}{target_url}"
    try:
        resp = await client.get(
            jina_url,
            headers={
                "X-Return-Format": "markdown",
                "Accept": "text/markdown, text/plain;q=0.9, */*;q=0.8",
            },
        )
        if resp.status_code != 200:
            return target_url, None, f"HTTP {resp.status_code}"
        text = resp.text.strip()
        is_valid, kw_hits = _is_valid_oauth_doc(text)
        if not is_valid:
            return (
                target_url,
                None,
                f"Filtered out (len={len(text)}, oauth_keywords={kw_hits})",
            )
        return (
            target_url,
            text[:MAX_CHARS_PER_PAGE],
            f"Matched ({kw_hits} OAuth keywords, {len(text)} chars)",
        )
    except Exception as exc:
        return target_url, None, f"Request error: {type(exc).__name__}"


async def fetch_live_oauth_docs(query: str) -> Dict[str, Any]:
    """
    3-layer zero-cost live documentation discovery cascade:
      Tier 1: Concurrent developer portal probing via Jina Reader (r.jina.ai) — up to 7 URLs in parallel
      Tier 2: DuckDuckGo HTML search fallback + Jina Reader extraction
      Tier 3: Graceful offline degradation (never raises HTTP 500)
    """
    app_name, slug, direct_url = _normalize_query(query)
    trace_logs: List[str] = []
    verified_urls: List[str] = []
    doc_sections: List[str] = []

    candidate_urls: List[str] = []
    if direct_url:
        candidate_urls.append(direct_url)
    if slug:
        candidate_urls.extend(
            [
                f"https://developers.{slug}.com",
                f"https://developer.{slug}.com",
                f"https://{slug}.app/developers/oauth-2-0-authentication",
                f"https://{slug}.app/developers",
                f"https://docs.{slug}.com/oauth",
                f"https://docs.{slug}.com/developers/oauth",
                f"https://{slug}.com/developers",
            ]
        )

    # Deduplicate preserving order and probe top 7 concurrently
    seen = set()
    unique_candidates: List[str] = []
    for url in candidate_urls:
        if url not in seen:
            seen.add(url)
            unique_candidates.append(url)
    probe_urls = unique_candidates[:7]

    trace_logs.append(
        f"Tier 1 (Jina Reader): Probing {len(probe_urls)} candidate developer portal URL(s) concurrently for '{app_name}'."
    )

    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT_SECONDS,
        follow_redirects=True,
        headers={"User-Agent": BROWSER_USER_AGENT},
    ) as client:
        results = await asyncio.gather(
            *[_fetch_via_jina(client, url) for url in probe_urls],
            return_exceptions=True,
        )

        # Prefer specific OAuth subpath docs first if multiple hit
        valid_hits: List[Tuple[str, str, str]] = []
        for res in results:
            if isinstance(res, Exception):
                continue
            orig_url, content, note = res
            if content:
                valid_hits.append((orig_url, content, note or "Matched"))

        valid_hits.sort(
            key=lambda item: (0 if "oauth" in item[0].lower() else 1, probe_urls.index(item[0]))
        )

        for orig_url, content, note in valid_hits[:MAX_VALID_PAGES]:
            verified_urls.append(orig_url)
            doc_sections.append(f"### SOURCE URL: {orig_url}\n{content}")
            trace_logs.append(
                f"Tier 1 HIT: {orig_url} — {note} (truncated to {len(content)} chars)."
            )

        if verified_urls:
            return {
                "app_name": app_name,
                "markdown_context": "\n\n---\n\n".join(doc_sections),
                "verified_urls": verified_urls,
                "trace_logs": trace_logs,
                "retrieval_mode": "direct_docs",
            }

        # Tier 2: DuckDuckGo HTML Search Fallback (Run ONLY if Tier 1 finds 0 valid pages)
        trace_logs.append(
            f"Tier 1 returned 0 OAuth-verified pages; running Tier 2 DuckDuckGo HTML search fallback for '{app_name}'."
        )
        ddg_urls: List[str] = []
        try:
            ddg_resp = await client.post(
                DDG_HTML_URL,
                data={
                    "q": f"{app_name} OAuth 2.0 app setup redirect URI scopes developer docs"
                },
                headers={
                    "User-Agent": BROWSER_USER_AGENT,
                    "Referer": DDG_HTML_URL,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
            if ddg_resp.status_code == 200 and ddg_resp.text:
                soup = BeautifulSoup(ddg_resp.text, "html.parser")
                for anchor in soup.select("a.result__a"):
                    raw_href = anchor.get("href", "")
                    if not isinstance(raw_href, str):
                        continue
                    unwrapped = _unwrap_ddg_url(raw_href)
                    if not unwrapped or _is_noise_url(unwrapped):
                        continue
                    if unwrapped not in ddg_urls:
                        ddg_urls.append(unwrapped)
                    if len(ddg_urls) >= 4:
                        break
                trace_logs.append(
                    f"Tier 2 (DuckDuckGo): Discovered {len(ddg_urls)} candidate official doc URL(s)."
                )
            else:
                trace_logs.append(
                    f"Tier 2 (DuckDuckGo): Returned HTTP {ddg_resp.status_code}."
                )
        except Exception as exc:
            trace_logs.append(
                f"Tier 2 (DuckDuckGo): Search request failed ({type(exc).__name__})."
            )

        if ddg_urls:
            top_urls = ddg_urls[:2]
            ddg_results = await asyncio.gather(
                *[_fetch_via_jina(client, url) for url in top_urls],
                return_exceptions=True,
            )
            for res in ddg_results:
                if isinstance(res, Exception):
                    continue
                orig_url, content, note = res
                if content and len(verified_urls) < MAX_VALID_PAGES:
                    verified_urls.append(orig_url)
                    doc_sections.append(f"### SOURCE URL: {orig_url}\n{content}")
                    trace_logs.append(
                        f"Tier 2 HIT: {orig_url} — {note} (truncated to {len(content)} chars)."
                    )

            if not verified_urls and len(ddg_urls) > 2:
                backup_results = await asyncio.gather(
                    *[_fetch_via_jina(client, url) for url in ddg_urls[2:4]],
                    return_exceptions=True,
                )
                for res in backup_results:
                    if isinstance(res, Exception):
                        continue
                    orig_url, content, note = res
                    if content and len(verified_urls) < MAX_VALID_PAGES:
                        verified_urls.append(orig_url)
                        doc_sections.append(
                            f"### SOURCE URL: {orig_url}\n{content}"
                        )
                        trace_logs.append(
                            f"Tier 2 HIT: {orig_url} — {note} (truncated to {len(content)} chars)."
                        )

        if verified_urls:
            return {
                "app_name": app_name,
                "markdown_context": "\n\n---\n\n".join(doc_sections),
                "verified_urls": verified_urls,
                "trace_logs": trace_logs,
                "retrieval_mode": "search_fallback",
            }

    # Tier 3: Graceful Offline Degradation
    trace_logs.append(
        "Live portal fetch blocked or timed out; synthesizing from model knowledge with strict uncertainty flags."
    )
    return {
        "app_name": app_name,
        "markdown_context": "",
        "verified_urls": [],
        "trace_logs": trace_logs,
        "retrieval_mode": "offline_knowledge",
    }


def _get_client_and_models() -> Tuple[genai.Client, str, str]:
    load_dotenv(override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_key_here":
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Add your free Google AI Studio key to backend/.env."
        )
    primary = (
        os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    )
    fallback = (
        os.getenv("GEMINI_FALLBACK_MODEL", DEFAULT_GEMINI_FALLBACK_MODEL).strip()
        or DEFAULT_GEMINI_FALLBACK_MODEL
    )
    client = genai.Client(api_key=api_key)
    return client, primary, fallback


def _is_retryable_model_error(exc: Exception) -> bool:
    msg = str(exc).upper()
    return any(
        token in msg
        for token in (
            "429",
            "503",
            "RESOURCE_EXHAUSTED",
            "UNAVAILABLE",
            "OVERLOADED",
            "RATE_LIMIT",
            "QUOTA",
        )
    )


def build_synthesis_prompt(query: str, retrieval: Dict[str, Any]) -> str:
    app_name = retrieval["app_name"]
    retrieval_mode = retrieval["retrieval_mode"]
    verified_urls: List[str] = retrieval["verified_urls"]
    trace_logs: List[str] = retrieval["trace_logs"]
    markdown_context: str = retrieval["markdown_context"]

    urls_block = (
        "\n".join(f"- {u}" for u in verified_urls)
        if verified_urls
        else "NONE (offline_knowledge mode — all external provider claims MUST be marked 'uncertain')"
    )
    trace_block = "\n".join(f"- {line}" for line in trace_logs)
    docs_block = (
        markdown_context
        if markdown_context
        else "No live documentation markdown was retrieved. Synthesize carefully from general knowledge and mark external provider claims as 'uncertain' with what to verify in the portal."
    )

    return f"""Target SaaS App / Query: {query}
Normalized App Name: {app_name}
Retrieval Mode: {retrieval_mode}

=== VERIFIED RETRIEVED DOCUMENTATION URLS ===
{urls_block}

=== STAGE 1 RETRIEVAL TRACE ===
{trace_block}

=== FETCHED OFFICIAL DOCUMENTATION MARKDOWN ===
{docs_block}

STRICT ENGINEERING & EPISTEMIC RULES (MANDATORY):
1. **3-Tier Evidence Classification (Never Mark Platform Constants Uncertain)**:
   - `"platform_verified"`: Use ONLY for first-party Composio platform constants such as Composio's standard v3 OAuth callback URL (`{COMPOSIO_CALLBACK}`) and Custom Auth Config schema. Never mark Composio's own callback URL as `"uncertain"`.
   - `"doc_verified"`: Use ONLY when the specific provider claim AND `source_url` are directly supported by the FETCHED OFFICIAL DOCUMENTATION MARKDOWN above.
   - `"uncertain"`: Use when `Retrieval Mode` is `"offline_knowledge"` OR when an external provider detail (such as workspace admin rules, app review SLA, or security audit requirements) is not explicitly written in the fetched Markdown above. Explain briefly what to check in the developer portal.
2. **Least-Privilege Scope Hygiene**:
   - Never include redundant parent+child scopes together (e.g., if `write` already encompasses `issues:create`, list only `read` and `issues:create` for least privilege, not `read,write,issues:create`).
   - Mention key provider-specific OAuth parameters when applicable (such as PKCE support or `actor=app` for bot/app identity in Linear).
3. **Composio BYOA Redirect URI Guidance**:
   - Always include Composio's callback URL `{COMPOSIO_CALLBACK}` and explain exact string-matching, HTTPS, and dev-vs-prod app separation rules.
   - Populate `composio_managed_status` cleanly (e.g., `"Managed Available (Custom needed for white-label / scale)"` vs. `"BYO OAuth App Required"`), and include a `blocker_recovery` tip advising prototyping on Composio-managed OAuth or sandbox/testing mode while custom OAuth review clears.
4. **Zero-Redundancy Step Playbook**:
   - Tag every playbook step clearly with `actor`: `"human"` or `"agent"`, including the exact portal URL, watch-out warning, and action details—so no separate duplicate "Responsibility Split" section is needed.
   - Include a balanced mix of `"human"` portal actions (portal login, 2FA, app creation, copying Client Secret, review submission) and `"agent"` automation steps (building OAuth authorize URL, least-privilege scope validation, Composio Custom Auth Config JSON, token exchange verification).
5. **Copy-Pasteable Starter Artifact**:
   - Output a ready-to-use `copyable_artifact` containing the OAuth 2.0 Authorization URL template + Composio Custom Auth Config JSON snippet with placeholders (`YOUR_CLIENT_ID`, `YOUR_CLIENT_SECRET`, `YOUR_SCOPES`) using `{COMPOSIO_CALLBACK}`.

Output rules:
- Write all prose, step instructions, scope explanations, and `primary_blocker` in clear, plain, outcome-driven English (no academic jargon).
- Format `primary_blocker` concisely as `<Short Headline> — <1-sentence explanation>` so the readiness summary stays crisp without truncation.
- `slug` must be concise lowercase kebab-case (e.g. `linear`, `airtable`, `zoom`).
- `is_seeded` MUST be `false`.
- Use ONLY `platform_verified`, `doc_verified`, or `uncertain` in `evidence_ledger`.
- Never fabricate review SLAs: if no exact SLA is in the fetched markdown, set `time_to_production` to `"Unverified — varies by reviewer"` (or include that phrase) and log an `"uncertain"` item.
"""


def _is_composio_platform_claim(item: EvidenceItem) -> bool:
    text = f"{item.claim} {item.note} {item.source_url or ''}".lower()
    return (
        COMPOSIO_CALLBACK.lower() in text
        or "backend.composio.dev" in text
        or ("composio" in text and ("callback" in text or "auth config" in text or "redirect" in text))
    )


def _audit_evidence_ledger(
    guide: OAuthGuide,
    verified_urls: List[str],
    retrieval_mode: str,
) -> List[EvidenceItem]:
    """
    Hard 3-tier epistemic guardrail for generated guides:
      - platform_verified: First-party Composio constants (never downgraded to uncertain)
      - doc_verified: Directly backed by a URL in verified_urls
      - uncertain: Offline mode or claims not directly backed by verified_urls
    """
    verified_set = {u.rstrip("/") for u in verified_urls}
    audited: List[EvidenceItem] = []
    has_platform_callback_entry = False

    for item in guide.evidence_ledger:
        status = item.status
        source_url = item.source_url
        note = item.note

        # First-party Composio platform constants are ALWAYS platform_verified
        if status == "platform_verified" or _is_composio_platform_claim(item):
            status = "platform_verified"
            has_platform_callback_entry = True
            if not source_url or "composio" not in source_url.lower():
                source_url = "https://docs.composio.dev"
            audited.append(
                item.model_copy(
                    update={"status": status, "source_url": source_url, "note": note}
                )
            )
            continue

        # Generated guides strictly use the 3-tier ladder (platform_verified / doc_verified / uncertain)
        if status in ("tested_live", "corrected"):
            normalized_src = (source_url or "").rstrip("/")
            status = (
                "doc_verified"
                if (retrieval_mode != "offline_knowledge" and normalized_src in verified_set)
                else "uncertain"
            )

        if retrieval_mode == "offline_knowledge":
            status = "uncertain"
            source_url = None
            if "verify" not in note.lower() and "portal" not in note.lower():
                note = f"{note} Verify directly in the provider developer portal."
        elif status == "doc_verified":
            normalized_src = (source_url or "").rstrip("/")
            if not normalized_src or normalized_src not in verified_set:
                status = "uncertain"
                if "verify" not in note.lower():
                    note = (
                        f"{note} (Marked uncertain because source URL was not directly "
                        "matched in retrieved Stage 1 documentation.)"
                    )

        audited.append(
            item.model_copy(
                update={
                    "status": status,
                    "source_url": source_url,
                    "note": note,
                }
            )
        )

    if not has_platform_callback_entry:
        audited.insert(
            0,
            EvidenceItem(
                claim=f"Composio's standard v3 OAuth callback URL is {COMPOSIO_CALLBACK} for Custom Auth Configs.",
                status="platform_verified",
                source_url="https://docs.composio.dev",
                note="First-party Composio platform constant for BYOA (Bring Your Own OAuth App) redirect URI registration.",
            ),
        )

    return audited


def synthesize_oauth_guide(
    query: str, retrieval: Dict[str, Any]
) -> Tuple[OAuthGuide, str]:
    """
    Stage 2: Structured Epistemic Synthesis via Free-Tier Gemini (NO tools attached).
    Tries GEMINI_MODEL first and automatically retries once on GEMINI_FALLBACK_MODEL
    if 429 / 503 / RESOURCE_EXHAUSTED occurs.
    """
    client, primary_model, fallback_model = _get_client_and_models()

    app_name = retrieval["app_name"]
    retrieval_mode = retrieval["retrieval_mode"]
    verified_urls: List[str] = retrieval["verified_urls"]
    trace_logs: List[str] = list(retrieval["trace_logs"])

    user_prompt = build_synthesis_prompt(query, retrieval)

    config = types.GenerateContentConfig(
        system_instruction=SYNTHESIS_SYSTEM_INSTRUCTION,
        temperature=0.1,
        response_mime_type="application/json",
        response_schema=OAuthGuide,
    )

    used_model = primary_model
    try:
        response = client.models.generate_content(
            model=primary_model,
            contents=user_prompt,
            config=config,
        )
    except Exception as exc:
        if (
            _is_retryable_model_error(exc)
            and fallback_model
            and fallback_model != primary_model
        ):
            trace_logs.append(
                f"Primary model '{primary_model}' hit transient quota/availability error; automatically retried with fallback model '{fallback_model}'."
            )
            used_model = fallback_model
            response = client.models.generate_content(
                model=fallback_model,
                contents=user_prompt,
                config=config,
            )
        else:
            raise

    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, OAuthGuide):
        guide = parsed
    else:
        raw_text = (getattr(response, "text", None) or "").strip()
        if not raw_text:
            raise RuntimeError("Gemini structured synthesis returned an empty response.")
        guide = OAuthGuide.model_validate_json(raw_text)

    clean_slug = _kebab_slug(guide.slug or app_name or query)
    existing = get_guide(clean_slug)
    if existing and existing.is_seeded:
        clean_slug = f"{clean_slug}-live"

    audited_evidence = _audit_evidence_ledger(guide, verified_urls, retrieval_mode)

    final_trace = trace_logs + [
        f"Stage 2 (Epistemic Synthesis): Structured OAuthGuide generated via '{used_model}' (mode={retrieval_mode}, 0 paid search tools).",
        f"Evidence Audit: {sum(1 for e in audited_evidence if e.status == 'platform_verified')} platform_verified, "
        f"{sum(1 for e in audited_evidence if e.status == 'doc_verified')} doc_verified, and "
        f"{sum(1 for e in audited_evidence if e.status == 'uncertain')} uncertain claim(s).",
        f"Persisted guide to SQLite under permanent route /guide/{clean_slug}.",
    ]

    final_guide = guide.model_copy(
        update={
            "slug": clean_slug,
            "is_seeded": False,
            "evidence_ledger": audited_evidence,
            "agent_trace": final_trace,
        }
    )
    return final_guide, used_model


async def stream_generate_guide(
    query: str, force_refresh: bool = False
) -> AsyncIterator[Dict[str, Any]]:
    cleaned_query = query.strip()
    if not cleaned_query:
        yield {"error": "Please enter an app name or website URL.", "done": True}
        return

    if not force_refresh:
        existing = find_guide_by_query(cleaned_query)
        if existing is not None:
            yield {
                "step": f"Matched existing persisted guide for {existing.app_name} in library...",
                "status": "done",
            }
            yield {
                "done": True,
                "slug": existing.slug,
                "cached": True,
                "guide": existing.model_dump(),
            }
            return

    try:
        _get_client_and_models()
    except Exception as exc:
        yield {"error": str(exc), "done": True}
        return

    step1 = "Checking official developer portal & OAuth docs..."
    yield {"step": step1, "status": "running"}

    retrieval = await fetch_live_oauth_docs(cleaned_query)
    yield {"step": step1, "status": "done"}

    step2 = "Extracting callback URL rules, minimal permissions & review blockers..."
    yield {"step": step2, "status": "running"}
    await asyncio.sleep(0.15)
    yield {"step": step2, "status": "done"}

    step3 = "Writing plain-English setup steps & verifying sources..."
    yield {"step": step3, "status": "running"}

    try:
        guide, _used_model = await asyncio.to_thread(
            synthesize_oauth_guide, cleaned_query, retrieval
        )
    except Exception as exc:
        yield {
            "step": step3,
            "status": "error",
            "error": f"Could not generate setup guide: {exc}",
            "done": True,
        }
        return

    yield {"step": step3, "status": "done"}

    step4 = "Saving guide to your library..."
    yield {"step": step4, "status": "running"}
    await asyncio.to_thread(upsert_guide, guide)
    yield {"step": step4, "status": "done"}

    yield {
        "done": True,
        "slug": guide.slug,
        "cached": False,
        "retrieval_mode": retrieval["retrieval_mode"],
        "verified_urls": retrieval["verified_urls"],
        "guide": guide.model_dump(),
    }


async def generate_guide_sync(query: str, force_refresh: bool = False) -> OAuthGuide:
    final_guide = None
    last_error = None
    async for event in stream_generate_guide(query, force_refresh=force_refresh):
        if event.get("error"):
            last_error = event["error"]
        if event.get("guide"):
            final_guide = OAuthGuide.model_validate(event["guide"])

    if last_error:
        raise RuntimeError(last_error)
    if final_guide is None:
        raise RuntimeError("Guide generation completed without producing a guide.")
    return final_guide


def format_sse(payload: Dict[str, Any]) -> str:
    return f"data: {json.dumps(payload)}\n\n"
