import { apiGet } from "@/lib/api/client";
import type { SettingsOut } from "@/types/settings";

export function getSettings(): Promise<SettingsOut> {
  return apiGet<SettingsOut>("/settings");
}
