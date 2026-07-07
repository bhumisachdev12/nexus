export interface ConversationSummary {
  id: string;
  title: string | null;
  model_name: string | null;
  created_at: string;
  updated_at: string;
  last_message_at: string | null;
  message_count: number;
}

export type MessageRole = "system" | "user" | "assistant";

export interface MessageOut {
  id: string;
  role: MessageRole;
  content: string;
  created_at: string;
}
