export type MemoryType = "working" | "episodic" | "semantic" | "procedural";

export interface MemoryRecordOut {
  id: string;
  memory_type: MemoryType;
  content: string;
  source: string;
  created_at: string;
  importance_score: number;
  tags: string[];
  conversation_id: string | null;
  metadata: Record<string, unknown>;
}
