import { CheckCircle2, XCircle } from "lucide-react";

import { formatDuration } from "@/lib/utils/format";
import type { OrchestrationTimelineEntry } from "@/types/job";

export function ExecutionTimeline({ entries }: { entries: OrchestrationTimelineEntry[] }) {
  return (
    <div className="flex flex-col gap-2">
      {entries.map((entry, i) => (
        <div key={i} className="flex items-start gap-3 rounded-lg border p-3 text-sm">
          {entry.success ? (
            <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-500" />
          ) : (
            <XCircle className="mt-0.5 size-4 shrink-0 text-destructive" />
          )}
          <div className="min-w-0 flex-1">
            <p className="font-medium">{entry.task_title}</p>
            <p className="text-xs text-muted-foreground">
              agent: {entry.agent_capability} · {entry.attempts} attempt(s) · {entry.tool_calls}{" "}
              tool call(s) · {entry.memory_retrievals} memory lookup(s) ·{" "}
              {formatDuration(entry.duration_seconds)}
            </p>
            {entry.error && <p className="mt-1 text-xs text-destructive">{entry.error}</p>}
          </div>
        </div>
      ))}
    </div>
  );
}
