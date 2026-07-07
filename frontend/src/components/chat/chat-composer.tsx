"use client";

import { Square, ArrowUp } from "lucide-react";
import { useState, type KeyboardEvent } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

interface ChatComposerProps {
  onSend: (content: string) => void;
  onCancel: () => void;
  isStreaming: boolean;
}

export function ChatComposer({ onSend, onCancel, isStreaming }: ChatComposerProps) {
  const [value, setValue] = useState("");

  function handleSubmit() {
    const trimmed = value.trim();
    if (!trimmed || isStreaming) return;
    onSend(trimmed);
    setValue("");
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSubmit();
    }
  }

  return (
    <div className="border-t p-3">
      <div className="flex items-end gap-2 rounded-2xl border bg-background p-2 shadow-sm">
        <Textarea
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Message Nexus… (Enter to send, Shift+Enter for a new line)"
          rows={1}
          className="max-h-40 min-h-9 resize-none border-0 shadow-none focus-visible:ring-0"
        />
        {isStreaming ? (
          <Button size="icon" variant="secondary" onClick={onCancel} aria-label="Stop generating">
            <Square className="size-4" />
          </Button>
        ) : (
          <Button
            size="icon"
            onClick={handleSubmit}
            disabled={!value.trim()}
            aria-label="Send message"
          >
            <ArrowUp className="size-4" />
          </Button>
        )}
      </div>
    </div>
  );
}
