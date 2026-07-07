"use client";

import { Loader2 } from "lucide-react";
import { useState } from "react";

import { JobStatusBadge } from "@/components/jobs/job-status-badge";
import { formatRelativeTime } from "@/lib/utils/format";
import type { JobOut } from "@/types/job";

export function JobRow({ job }: { job: JobOut }) {
  const [expanded, setExpanded] = useState(false);
  const isActive = job.status === "pending" || job.status === "running";

  return (
    <div className="rounded-lg border">
      <button
        className="flex w-full items-center gap-3 p-3 text-left"
        onClick={() => setExpanded((v) => !v)}
      >
        {isActive && <Loader2 className="size-4 shrink-0 animate-spin text-muted-foreground" />}
        <JobStatusBadge status={job.status} />
        <span className="min-w-0 flex-1 truncate text-sm font-medium">{job.type}</span>
        {job.retry_count > 0 && (
          <span className="text-xs text-muted-foreground">
            retry {job.retry_count}/{job.max_retries}
          </span>
        )}
        <span className="shrink-0 text-xs text-muted-foreground">
          {formatRelativeTime(job.created_at)}
        </span>
      </button>

      {expanded && (
        <div className="space-y-2 border-t p-3 text-xs">
          <div>
            <span className="font-medium text-muted-foreground">Payload: </span>
            <pre className="mt-1 overflow-x-auto rounded bg-muted p-2">
              {JSON.stringify(job.payload, null, 2)}
            </pre>
          </div>
          {job.result && (
            <div>
              <span className="font-medium text-muted-foreground">Result: </span>
              <pre className="mt-1 overflow-x-auto rounded bg-muted p-2">
                {JSON.stringify(job.result, null, 2)}
              </pre>
            </div>
          )}
          {job.error && (
            <div>
              <span className="font-medium text-destructive">Error: </span>
              <p className="mt-1 text-destructive">{job.error}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
