import { CheckCircle2, CircleDashed, XCircle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { OrchestrationTask } from "@/types/job";

const STATUS_ICON = {
  completed: <CheckCircle2 className="size-4 text-emerald-500" />,
  failed: <XCircle className="size-4 text-destructive" />,
  skipped: <CircleDashed className="size-4 text-muted-foreground" />,
};

export function TaskNode({ task }: { task: OrchestrationTask }) {
  return (
    <div className="flex w-64 flex-col gap-1.5 rounded-lg border bg-card p-3 shadow-sm">
      <div className="flex items-center gap-2">
        {STATUS_ICON[task.status]}
        <span className="min-w-0 flex-1 truncate text-sm font-medium">{task.title}</span>
      </div>
      <p className="text-xs text-muted-foreground">{task.description}</p>
      {task.assigned_agent && (
        <Badge variant="outline" className="w-fit text-xs">
          {task.assigned_agent}
        </Badge>
      )}
      {task.result && (
        <p className="line-clamp-3 rounded bg-muted p-1.5 text-xs">{task.result}</p>
      )}
      {task.retry_count > 0 && (
        <span className="text-xs text-muted-foreground">retried {task.retry_count}x</span>
      )}
    </div>
  );
}
