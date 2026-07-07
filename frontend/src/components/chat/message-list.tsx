"use client";

import { AlertCircle, Bot, Sparkles } from "lucide-react";
import { useEffect, useRef } from "react";

import { MessageBubble } from "@/components/chat/message-bubble";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";
import type { MessageOut } from "@/types/conversation";

interface MessageListProps {
  messages: MessageOut[];
  isLoading: boolean;
  pendingUserMessage: string | null;
  streamedText: string;
  isStreaming: boolean;
  error: string | null;
}

export function MessageList({
  messages,
  isLoading,
  pendingUserMessage,
  streamedText,
  isStreaming,
  error,
}: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, streamedText, pendingUserMessage]);

  const isEmpty =
    !isLoading && messages.length === 0 && !pendingUserMessage && !streamedText && !error;

  if (isEmpty) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-2 text-center">
        <Sparkles className="size-8 text-muted-foreground" />
        <p className="text-lg font-medium">Start a new conversation</p>
        <p className="max-w-sm text-sm text-muted-foreground">
          Ask anything — Nexus routes your message through whichever provider is configured.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col py-4">
      {isLoading && (
        <div className="flex flex-col gap-4 px-4">
          <Skeleton className="ml-auto h-10 w-2/3 rounded-2xl" />
          <Skeleton className="h-16 w-3/4 rounded-2xl" />
        </div>
      )}

      {messages.map((message) => (
        <MessageBubble key={message.id} role={message.role} content={message.content} />
      ))}

      {pendingUserMessage && !messages.some((m) => m.content === pendingUserMessage) && (
        <MessageBubble role="user" content={pendingUserMessage} />
      )}

      {isStreaming && (
        <div className="flex gap-3 px-4 py-3">
          <div className="flex size-7 shrink-0 items-center justify-center rounded-full bg-secondary text-secondary-foreground">
            <Bot className="size-4" />
          </div>
          <div className="max-w-[85%] rounded-2xl bg-muted px-4 py-2.5">
            {streamedText ? (
              <span className="whitespace-pre-wrap text-sm">{streamedText}</span>
            ) : (
              <span className="flex gap-1">
                <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:-0.3s]" />
                <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:-0.15s]" />
                <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground" />
              </span>
            )}
          </div>
        </div>
      )}

      {error && (
        <div className="px-4 py-2">
          <Alert variant="destructive">
            <AlertCircle className="size-4" />
            <AlertTitle>Something went wrong</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
