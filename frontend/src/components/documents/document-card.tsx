"use client";

import { FileText, RefreshCw, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import type { DocumentSummaryOut } from "@/types/document";

interface DocumentCardProps {
  document: DocumentSummaryOut;
  onReindex: (source: string) => void;
  onDelete: (source: string) => void;
  isReindexing: boolean;
  isDeleting: boolean;
}

export function DocumentCard({
  document,
  onReindex,
  onDelete,
  isReindexing,
  isDeleting,
}: DocumentCardProps) {
  return (
    <div className="flex items-center gap-3 rounded-lg border p-4">
      <FileText className="size-5 shrink-0 text-muted-foreground" />
      <div className="min-w-0 flex-1">
        <p className="truncate font-medium">{document.title ?? document.source}</p>
        <p className="truncate text-xs text-muted-foreground">{document.source}</p>
        <p className="text-xs text-muted-foreground">
          {document.indexed_chunks} chunk(s) indexed · hash {document.file_hash.slice(0, 10)}…
        </p>
      </div>
      <div className="flex shrink-0 items-center gap-1">
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Reindex document"
          disabled={isReindexing}
          onClick={() => onReindex(document.source)}
        >
          <RefreshCw className={isReindexing ? "size-3.5 animate-spin" : "size-3.5"} />
        </Button>
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Delete document"
          disabled={isDeleting}
          onClick={() => onDelete(document.source)}
        >
          <Trash2 className="size-3.5" />
        </Button>
      </div>
    </div>
  );
}
