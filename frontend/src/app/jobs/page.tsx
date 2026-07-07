"use client";

import { ListChecks } from "lucide-react";
import { useState } from "react";

import { EmptyState } from "@/components/empty-state";
import { JobRow } from "@/components/jobs/job-row";
import { PageHeader } from "@/components/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useJobs } from "@/lib/queries/jobs";
import type { JobStatus } from "@/types/job";

const FILTERS: { label: string; value: JobStatus | "all" }[] = [
  { label: "All", value: "all" },
  { label: "Pending", value: "pending" },
  { label: "Running", value: "running" },
  { label: "Completed", value: "completed" },
  { label: "Failed", value: "failed" },
];

export default function JobsPage() {
  const [filter, setFilter] = useState<JobStatus | "all">("all");
  const { data: jobs, isLoading } = useJobs(filter === "all" ? {} : { status: filter });

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Jobs"
        description="Background work — document ingestion and agent runs. Refreshes automatically."
      />

      <div className="border-b p-4">
        <Tabs value={filter} onValueChange={(v) => setFilter(v as JobStatus | "all")}>
          <TabsList>
            {FILTERS.map((f) => (
              <TabsTrigger key={f.value} value={f.value}>
                {f.label}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {isLoading && (
          <div className="flex flex-col gap-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-14 w-full rounded-lg" />
            ))}
          </div>
        )}

        {!isLoading && jobs?.length === 0 && (
          <EmptyState
            icon={ListChecks}
            title="No jobs in this view"
            description="Jobs appear here when you upload a document or run the agent playground."
          />
        )}

        <div className="flex flex-col gap-2">
          {jobs?.map((job) => (
            <JobRow key={job.id} job={job} />
          ))}
        </div>
      </div>
    </div>
  );
}
