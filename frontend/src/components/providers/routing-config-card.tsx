import type { RoutingConfigOut } from "@/types/provider";

export function RoutingConfigCard({ routing }: { routing: RoutingConfigOut }) {
  const rows: [string, string][] = [
    ["Default provider", routing.default_provider],
    ["Routing strategy", routing.routing_strategy],
    ["Current model", routing.current_model],
    ["Local only", routing.local_only ? "Yes" : "No"],
    ["Allow cloud", routing.allow_cloud ? "Yes" : "No"],
  ];

  return (
    <div className="rounded-lg border p-4">
      <h2 className="mb-3 text-sm font-semibold">Active routing configuration</h2>
      <dl className="grid grid-cols-1 gap-x-6 gap-y-2 sm:grid-cols-2">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between text-sm sm:justify-start sm:gap-2">
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="font-medium">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
