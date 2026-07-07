import { useQuery } from "@tanstack/react-query";

import { getConversationMessages, listConversations } from "@/lib/api/conversations";

export const conversationKeys = {
  all: ["conversations"] as const,
  messages: (id: string) => ["conversations", id, "messages"] as const,
};

export function useConversations() {
  return useQuery({
    queryKey: conversationKeys.all,
    queryFn: listConversations,
    refetchInterval: 5000,
    refetchIntervalInBackground: true,
  });
}

export function useConversationMessages(conversationId: string | null) {
  return useQuery({
    queryKey: conversationId ? conversationKeys.messages(conversationId) : ["conversations", "none"],
    queryFn: () => getConversationMessages(conversationId as string),
    enabled: conversationId !== null,
  });
}
