"use client";

import { Trash2 } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatRelativeTime } from "@/lib/utils/format";
import type { MemoryRecordOut } from "@/types/memory";

interface MemoryRecordCardProps {
  record: MemoryRecordOut;
  onDelete: (id: string) => void;
  isDeleting: boolean;
}

const TYPE_VARIANT: Record<string, "default" | "secondary" | "outline"> = {
  semantic: "default",
  episodic: "secondary",
  procedural: "outline",
  working: "outline",
};

export function MemoryRecordCard({ record, onDelete, isDeleting }: MemoryRecordCardProps) {
  const [showMetadata, setShowMetadata] = useState(false);
  const hasMetadata = Object.keys(record.metadata).length > 0;

  return (
    <div className="flex flex-col gap-2 rounded-lg border p-4">
      <div className="flex items-start justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={TYPE_VARIANT[record.memory_type] ?? "outline"}>
            {record.memory_type}
          </Badge>
          <span className="text-xs text-muted-foreground">source: {record.source}</span>
          <span className="text-xs text-muted-foreground">
            {formatRelativeTime(record.created_at)}
          </span>
          <span className="text-xs text-muted-foreground">
            importance: {record.importance_score.toFixed(2)}
          </span>
        </div>
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Delete memory"
          disabled={isDeleting}
          onClick={() => onDelete(record.id)}
        >
          <Trash2 className="size-3.5" />
        </Button>
      </div>

      <p className="text-sm whitespace-pre-wrap">{record.content}</p>

      {record.tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {record.tags.map((tag) => (
            <Badge key={tag} variant="outline" className="text-xs">
              {tag}
            </Badge>
          ))}
        </div>
      )}

      {hasMetadata && (
        <div>
          <button
            className="text-xs text-muted-foreground underline underline-offset-2"
            onClick={() => setShowMetadata((v) => !v)}
          >
            {showMetadata ? "Hide metadata" : "Show metadata"}
          </button>
          {showMetadata && (
            <pre className="mt-1 overflow-x-auto rounded bg-muted p-2 text-xs">
              {JSON.stringify(record.metadata, null, 2)}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
