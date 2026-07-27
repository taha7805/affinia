import type {
  Answers,
  DomainMeta,
  QuestionsResponse,
  RecommendResponse,
} from "./types";

// Same-origin in the browser (Next rewrites /api/* -> FastAPI). On the server
// (RSC/build) hit FastAPI directly.
const SERVER_ORIGIN = process.env.API_ORIGIN || "http://localhost:8000";

function base(): string {
  return typeof window === "undefined" ? SERVER_ORIGIN : "";
}

async function getJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${base()}${path}`, { cache: "no-store", ...init });
  if (!res.ok) {
    throw new Error(`API ${path} failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export function getDomains(): Promise<DomainMeta[]> {
  return getJSON<DomainMeta[]>("/api/domains");
}

export function getQuestions(key: string): Promise<QuestionsResponse> {
  return getJSON<QuestionsResponse>(`/api/domains/${key}/questions`);
}

export function getRecommendations(
  key: string,
  answers: Answers,
  k = 12,
): Promise<RecommendResponse> {
  return getJSON<RecommendResponse>(`/api/domains/${key}/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answers, k }),
  });
}
