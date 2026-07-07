"use client";

import { PageHeader } from "@/components/page-header";
import { SettingsRow } from "@/components/settings/settings-row";
import { SettingsSection } from "@/components/settings/settings-section";
import { Skeleton } from "@/components/ui/skeleton";
import { useSettings } from "@/lib/queries/settings";

export default function SettingsPage() {
  const { data, isLoading } = useSettings();

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Settings"
        description="Current backend configuration — read-only, set at process start from environment variables."
      />

      <div className="flex-1 overflow-y-auto p-4">
        <div className="mx-auto flex max-w-2xl flex-col gap-4">
          {isLoading && (
            <div className="flex flex-col gap-4">
              <Skeleton className="h-32 w-full rounded-lg" />
              <Skeleton className="h-32 w-full rounded-lg" />
              <Skeleton className="h-32 w-full rounded-lg" />
            </div>
          )}

          {data && (
            <>
              <SettingsSection title="General">
                <SettingsRow label="App name" value={data.app_name} />
                <SettingsRow label="Environment" value={data.environment} />
              </SettingsSection>

              <SettingsSection title="Providers & routing">
                <SettingsRow label="Default provider" value={data.default_provider} />
                <SettingsRow label="Routing strategy" value={data.routing_strategy} />
                <SettingsRow label="Allow cloud providers" value={data.allow_cloud} />
                <SettingsRow label="Local only" value={data.local_only} />
                <SettingsRow label="Unhealthy threshold" value={data.provider_unhealthy_threshold} />
                <SettingsRow label="Cooldown (seconds)" value={data.provider_cooldown_seconds} />
              </SettingsSection>

              <SettingsSection title="Embeddings & memory">
                <SettingsRow label="Embedding provider" value={data.embedding_provider} />
                <SettingsRow label="Embedding model" value={data.embedding_model} />
              </SettingsSection>

              <SettingsSection title="Document ingestion">
                <SettingsRow label="Chunking strategy" value={data.chunking_strategy} />
                <SettingsRow label="Chunk size" value={data.chunk_size} />
                <SettingsRow label="Chunk overlap" value={data.chunk_overlap} />
              </SettingsSection>

              <SettingsSection title="Background jobs">
                <SettingsRow label="Worker count" value={data.job_worker_count} />
                <SettingsRow label="Default max retries" value={data.job_default_max_retries} />
                <SettingsRow label="Retry backoff (seconds)" value={data.job_retry_backoff_seconds} />
              </SettingsSection>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
