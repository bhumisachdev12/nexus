"use client";

import { useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { ExecutionTimeline } from "@/components/agents/execution-timeline";
import { ObjectiveForm } from "@/components/agents/objective-form";
import { TaskDag } from "@/components/agents/task-dag";
import { MarkdownContent } from "@/components/chat/markdown-content";
import { PageHeader } from "@/components/page-header";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { useRunAgent } from "@/lib/queries/agents";
import { jobKeys, useJob } from "@/lib/queries/jobs";
import type { OrchestrationResult } from "@/types/job";

export default function AgentsPage() {
  const [jobId, setJobId] = useState<string | null>(null);
  const runAgent = useRunAgent();
  const { data: job } = useJob(jobId);
  const queryClient = useQueryClient();

  const isRunning = job ? job.status === "pending" || job.status === "running" : runAgent.isPending;
  const result = job?.status === "completed" ? (job.result as unknown as OrchestrationResult) : null;

  function handleRun(objective: string) {
    setJobId(null);
    runAgent.mutate(objective, {
      onSuccess: (response) => {
        setJobId(response.job_id);
        void queryClient.invalidateQueries({ queryKey: jobKeys.all });
      },
      onError: (error) => toast.error(error.message),
    });
  }

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Agent Playground"
        description="Give Nexus an objective — Planner decomposes it into tasks, Orchestrator runs them."
      />

      <div className="flex-1 overflow-y-auto p-4">
        <div className="mx-auto flex max-w-4xl flex-col gap-6">
          <ObjectiveForm onSubmit={handleRun} isRunning={isRunning} />

          {isRunning && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="size-4 animate-spin" />
              {job?.status === "running" ? "Executing tasks…" : "Planning…"}
            </div>
          )}

          {job?.status === "failed" && (
            <Alert variant="destructive">
              <AlertTitle>Run failed</AlertTitle>
              <AlertDescription>{job.error}</AlertDescription>
            </Alert>
          )}

          {result && (
            <div className="flex flex-col gap-6">
              <div>
                <h2 className="mb-2 text-sm font-semibold">Final answer</h2>
                <div className="rounded-lg border bg-card p-4">
                  <MarkdownContent content={result.final_answer} />
                </div>
              </div>

              <div>
                <h2 className="mb-2 text-sm font-semibold">Task plan</h2>
                <TaskDag tasks={result.tasks} />
              </div>

              <div>
                <h2 className="mb-2 text-sm font-semibold">Execution timeline</h2>
                <ExecutionTimeline entries={result.timeline} />
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
