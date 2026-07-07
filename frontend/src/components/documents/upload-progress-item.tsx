"use client";

import { useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import { useEffect, useRef } from "react";

import { documentKeys } from "@/lib/queries/documents";
import { useJob } from "@/lib/queries/jobs";

interface UploadProgressItemProps {
  jobId: string;
  fileName: string;
  onDone: (jobId: string) => void;
}

export function UploadProgressItem({ jobId, fileName, onDone }: UploadProgressItemProps) {
  const { data: job } = useJob(jobId);
  const queryClient = useQueryClient();
  const settled = useRef(false);

  useEffect(() => {
    if (!job || settled.current) return;
    if (job.status === "completed" || job.status === "failed") {
      settled.current = true;
      void queryClient.invalidateQueries({ queryKey: documentKeys.all });
      const timer = setTimeout(() => onDone(jobId), 3000);
      return () => clearTimeout(timer);
    }
  }, [job, jobId, onDone, queryClient]);

  const status = job?.status ?? "pending";

  return (
    <div className="flex items-center gap-3 rounded-lg border p-3 text-sm">
      {(status === "pending" || status === "running") && (
        <Loader2 className="size-4 shrink-0 animate-spin text-muted-foreground" />
      )}
      {status === "completed" && <CheckCircle2 className="size-4 shrink-0 text-emerald-500" />}
      {status === "failed" && <XCircle className="size-4 shrink-0 text-destructive" />}

      <div className="min-w-0 flex-1">
        <p className="truncate font-medium">{fileName}</p>
        <p className="text-xs text-muted-foreground">
          {status === "pending" && "Queued for ingestion…"}
          {status === "running" && "Ingesting…"}
          {status === "completed" &&
            `Ingested — ${(job?.result?.chunks_stored as number) ?? 0} chunk(s) stored`}
          {status === "failed" && (job?.error ?? "Ingestion failed")}
        </p>
      </div>
    </div>
  );
}
