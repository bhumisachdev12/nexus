"use client";

import { Upload } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { useUploadDocument } from "@/lib/queries/documents";
import { cn } from "@/lib/utils";

const ACCEPTED_EXTENSIONS = [".pdf", ".docx", ".md", ".markdown", ".txt", ".html", ".htm"];

interface DocumentUploadZoneProps {
  onUploaded: (jobId: string, fileName: string) => void;
}

export function DocumentUploadZone({ onUploaded }: DocumentUploadZoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const upload = useUploadDocument();

  function handleFiles(files: FileList | null) {
    const file = files?.[0];
    if (!file) return;

    upload.mutate(file, {
      onSuccess: (response) => onUploaded(response.job_id, file.name),
      onError: (error) => toast.error(error.message),
    });
  }

  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed p-8 text-center transition-colors",
        isDragging ? "border-primary bg-primary/5" : "border-border",
      )}
      onDragOver={(e: DragEvent) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e: DragEvent) => {
        e.preventDefault();
        setIsDragging(false);
        handleFiles(e.dataTransfer.files);
      }}
    >
      <Upload className="size-6 text-muted-foreground" />
      <p className="text-sm font-medium">Drag & drop a document, or</p>
      <Button
        variant="outline"
        size="sm"
        disabled={upload.isPending}
        onClick={() => inputRef.current?.click()}
      >
        {upload.isPending ? "Uploading…" : "Browse files"}
      </Button>
      <p className="text-xs text-muted-foreground">
        Supports {ACCEPTED_EXTENSIONS.join(", ")}
      </p>
      <input
        ref={inputRef}
        type="file"
        className="hidden"
        accept={ACCEPTED_EXTENSIONS.join(",")}
        onChange={(e) => handleFiles(e.target.files)}
      />
    </div>
  );
}
