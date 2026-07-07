"use client";

import { MessageSquarePlus } from "lucide-react";

import { ConversationListItem } from "@/components/sidebar/conversation-list-item";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { useConversations } from "@/lib/queries/conversations";
import { useChatStore } from "@/stores/chat-store";

export function ChatSidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { data: conversations, isLoading } = useConversations();
  const activeConversationId = useChatStore((s) => s.activeConversationId);
  const setActiveConversationId = useChatStore((s) => s.setActiveConversationId);

  return (
    <div className="flex h-full flex-col">
      <div className="p-2">
        <Button
          variant="outline"
          className="w-full justify-start gap-2"
          onClick={() => {
            setActiveConversationId(null);
            onNavigate?.();
          }}
        >
          <MessageSquarePlus className="size-4" />
          New chat
        </Button>
      </div>

      <ScrollArea className="flex-1">
        <div className="flex flex-col gap-1 p-2 pt-0">
          {isLoading &&
            Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-11 w-full rounded-md" />
            ))}

          {!isLoading && conversations?.length === 0 && (
            <p className="px-3 py-6 text-center text-sm text-muted-foreground">
              No conversations yet
            </p>
          )}

          {conversations?.map((conversation) => (
            <ConversationListItem
              key={conversation.id}
              conversation={conversation}
              isActive={conversation.id === activeConversationId}
              onSelect={() => {
                setActiveConversationId(conversation.id);
                onNavigate?.();
              }}
            />
          ))}
        </div>
      </ScrollArea>
    </div>
  );
}
