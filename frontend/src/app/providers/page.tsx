"use client";

import { Boxes } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { ProviderCard } from "@/components/providers/provider-card";
import { RoutingConfigCard } from "@/components/providers/routing-config-card";
import { Skeleton } from "@/components/ui/skeleton";
import { useProviders } from "@/lib/queries/providers";

export default function ProvidersPage() {
  const { data, isLoading } = useProviders();

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Providers"
        description="Registered LLM providers, their health, and the active routing configuration."
      />

      <div className="flex-1 overflow-y-auto p-4">
        <div className="mx-auto flex max-w-3xl flex-col gap-4">
          {isLoading && (
            <div className="flex flex-col gap-3">
              <Skeleton className="h-24 w-full rounded-lg" />
              <Skeleton className="h-32 w-full rounded-lg" />
            </div>
          )}

          {data && <RoutingConfigCard routing={data.routing} />}

          {!isLoading && data?.providers.length === 0 && (
            <EmptyState
              icon={Boxes}
              title="No providers registered"
              description="Configure at least one LLM provider in the backend settings."
            />
          )}

          <div className="flex flex-col gap-3">
            {data?.providers.map((provider) => (
              <ProviderCard key={provider.name} provider={provider} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
