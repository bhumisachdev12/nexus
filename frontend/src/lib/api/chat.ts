import { API_URL, ApiError, apiPost } from "@/lib/api/client";
import type { ChatRequest, ChatResponse, StreamChunk } from "@/types/chat";

export function sendMessage(request: ChatRequest): Promise<ChatResponse> {
  return apiPost<ChatResponse>("/chat", { ...request, stream: false });
}

/**
 * The chat endpoint streams via SSE over a POST body, so `EventSource`
 * (GET-only) can't be used — this reads the response body as a stream and
 * parses each `data: {...}` line itself, mirroring what the backend's
 * `_stream_as_sse` generator actually emits.
 */
export async function* streamMessage(
  request: ChatRequest,
  signal?: AbortSignal,
): AsyncGenerator<StreamChunk> {
  const response = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...request, stream: true }),
    signal,
  });

  if (!response.ok || !response.body) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: string };
      detail = body.detail ?? detail;
    } catch {
      // response wasn't JSON; keep statusText
    }
    throw new ApiError(response.status, detail);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n\n");
    buffer = lines.pop() ?? "";

    for (const rawEvent of lines) {
      if (rawEvent.startsWith("event: error")) {
        const dataLine = rawEvent.split("\n").find((l) => l.startsWith("data: "));
        const detail = dataLine
          ? (JSON.parse(dataLine.slice("data: ".length)) as { detail: string }).detail
          : "Streaming error";
        throw new ApiError(503, detail);
      }
      if (rawEvent.startsWith("data: ")) {
        yield JSON.parse(rawEvent.slice("data: ".length)) as StreamChunk;
      }
    }
  }
}
