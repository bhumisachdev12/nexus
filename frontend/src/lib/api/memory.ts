import { apiDelete, apiGet } from "@/lib/api/client";
import type { MemoryRecordOut, MemoryType } from "@/types/memory";

export interface MemoryQuery {
  query?: string;
  memory_type?: MemoryType;
  limit?: number;
  [key: string]: string | number | boolean | undefined | null;
}

export function browseOrSearchMemory(params: MemoryQuery): Promise<MemoryRecordOut[]> {
  return apiGet<MemoryRecordOut[]>("/memory", params);
}

export function deleteMemory(id: string): Promise<void> {
  return apiDelete<void>(`/memory/${encodeURIComponent(id)}`);
}
