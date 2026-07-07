"use client";

import { useCallback, useRef, useState } from "react";

import { ApiError } from "@/lib/api/client";
import { streamMessage } from "@/lib/api/chat";

interface UseChatStreamOptions {
  onComplete: (conversationId: string) => void;
}

interface ChatStreamState {
  isStreaming: boolean;
  streamedText: string;
  error: string | null;
}

/**
 * Owns the imperative async-generator consumption `streamMessage()` requires —
 * this doesn't fit TanStack Query's request/response model, so it's a plain
 * hook instead of a query. `onComplete` lets the caller refresh the
 * conversation list/history (a new conversation's id isn't known until the
 * first SSE chunk arrives) without this hook needing to know about caching.
 */
export function useChatStream({ onComplete }: UseChatStreamOptions) {
  const [state, setState] = useState<ChatStreamState>({
    isStreaming: false,
    streamedText: "",
    error: null,
  });
  const abortRef = useRef<AbortController | null>(null);

  const send = useCallback(
    async (content: string, conversationId: string | null) => {
      const controller = new AbortController();
      abortRef.current = controller;
      setState({ isStreaming: true, streamedText: "", error: null });

      let resolvedConversationId: string | null = null;
      try {
        for await (const chunk of streamMessage(
          { message: content, conversation_id: conversationId },
          controller.signal,
        )) {
          resolvedConversationId = chunk.conversation_id;
          setState((prev) => ({ ...prev, streamedText: prev.streamedText + chunk.delta }));
        }
        setState((prev) => ({ ...prev, isStreaming: false }));
        if (resolvedConversationId) {
          onComplete(resolvedConversationId);
        }
      } catch (error) {
        if (controller.signal.aborted) {
          setState((prev) => ({ ...prev, isStreaming: false }));
          return;
        }
        const message = error instanceof ApiError ? error.message : "Failed to reach the server.";
        setState({ isStreaming: false, streamedText: "", error: message });
      }
    },
    [onComplete],
  );

  const cancel = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  return { ...state, send, cancel };
}
