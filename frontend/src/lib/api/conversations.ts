import { apiGet } from "@/lib/api/client";
import type { ConversationSummary, MessageOut } from "@/types/conversation";

export function listConversations(): Promise<ConversationSummary[]> {
  return apiGet<ConversationSummary[]>("/conversations");
}

export function getConversationMessages(conversationId: string): Promise<MessageOut[]> {
  return apiGet<MessageOut[]>(`/conversations/${conversationId}/messages`);
}
