import { CheckCircle2, XCircle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { ProviderStatusOut } from "@/types/provider";

const COST_LABEL: Record<string, string> = {
  free: "Free",
  low: "Low cost",
  medium: "Medium cost",
  high: "High cost",
};

const LATENCY_LABEL: Record<string, string> = {
  low: "Low latency",
  medium: "Medium latency",
  high: "High latency",
};

export function ProviderCard({ provider }: { provider: ProviderStatusOut }) {
  return (
    <div className="flex flex-col gap-3 rounded-lg border p-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {provider.healthy ? (
            <CheckCircle2 className="size-4 text-emerald-500" />
          ) : (
            <XCircle className="size-4 text-destructive" />
          )}
          <span className="font-medium">{provider.name}</span>
          <Badge variant="outline">{provider.provider_type}</Badge>
          <Badge variant="outline">{provider.is_local ? "local" : "cloud"}</Badge>
          {!provider.enabled && <Badge variant="secondary">disabled</Badge>}
        </div>
        <div className="flex gap-1">
          <Badge variant="outline">{COST_LABEL[provider.cost_tier] ?? provider.cost_tier}</Badge>
          <Badge variant="outline">
            {LATENCY_LABEL[provider.latency_tier] ?? provider.latency_tier}
          </Badge>
        </div>
      </div>

      <div className="flex flex-wrap gap-1">
        {provider.supported_models.map((model) => (
          <Badge key={model} variant="secondary" className="text-xs">
            {model}
          </Badge>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-muted-foreground sm:grid-cols-4">
        <span>Requests: {provider.total_requests}</span>
        <span>Successful: {provider.successful_requests}</span>
        <span>Failed: {provider.failed_requests}</span>
        <span>Avg latency: {provider.average_latency_seconds.toFixed(2)}s</span>
      </div>

      <div className="flex flex-wrap gap-1 text-xs">
        {provider.supports_streaming && <Badge variant="outline">streaming</Badge>}
        {provider.supports_tool_calling && <Badge variant="outline">tool calling</Badge>}
        {provider.supports_reasoning && <Badge variant="outline">reasoning</Badge>}
        {provider.supports_embeddings && <Badge variant="outline">embeddings</Badge>}
      </div>
    </div>
  );
}
