import { OAuthGuide, StreamEvent } from "../types";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  import.meta.env.VITE_API_URL ||
  "http://localhost:8000"
).replace(/\/+$/, "");

export const COMPOSIO_CALLBACK_URL =
  "https://backend.composio.dev/api/v3/toolkits/auth/callback";

export async function fetchGuides(
  difficulty?: string,
  search?: string
): Promise<OAuthGuide[]> {
  const params = new URLSearchParams();
  if (difficulty && difficulty !== "All") {
    params.set("difficulty", difficulty);
  }
  if (search && search.trim()) {
    params.set("search", search.trim());
  }
  const qs = params.toString() ? `?${params.toString()}` : "";
  const response = await fetch(`${API_BASE_URL}/api/guides${qs}`);
  if (!response.ok) {
    throw new Error(`Failed to load guides (${response.status})`);
  }
  return response.json();
}

export async function fetchGuideBySlug(slug: string): Promise<OAuthGuide> {
  const response = await fetch(
    `${API_BASE_URL}/api/guides/${encodeURIComponent(slug)}`
  );
  if (response.status === 404) {
    throw new Error(`Guide '${slug}' was not found.`);
  }
  if (!response.ok) {
    throw new Error(`Failed to load guide (${response.status})`);
  }
  return response.json();
}

export async function streamGenerateGuide(
  query: string,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
  forceRefresh = false
): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/generate/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify({ query, force_refresh: forceRefresh }),
    signal,
  });

  if (!response.ok || !response.body) {
    const errorText = await response.text().catch(() => "");
    throw new Error(
      errorText || `Generation request failed (${response.status})`
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";

    for (const part of parts) {
      const lines = part
        .split("\n")
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).trim());

      if (lines.length === 0) continue;
      const rawJson = lines.join("\n");
      try {
        const parsed = JSON.parse(rawJson) as StreamEvent;
        onEvent(parsed);
      } catch {
        // Ignore malformed partial chunks
      }
    }
  }
}
