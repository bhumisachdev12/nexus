import { Badge } from "@/components/ui/badge";

export function SettingsRow({
  label,
  value,
}: {
  label: string;
  value: string | number | boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-4 py-2">
      <span className="text-sm text-muted-foreground">{label}</span>
      {typeof value === "boolean" ? (
        <Badge variant={value ? "default" : "secondary"}>{value ? "Enabled" : "Disabled"}</Badge>
      ) : (
        <span className="font-mono text-sm">{value}</span>
      )}
    </div>
  );
}
