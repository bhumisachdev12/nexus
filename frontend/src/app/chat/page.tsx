"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { ChatComposer } from "@/components/chat/chat-composer";
import { MessageList } from "@/components/chat/message-list";
import { ChatSidebar } from "@/components/sidebar/chat-sidebar";
import { MobileChatSidebarTrigger } from "@/components/sidebar/mobile-chat-sidebar-trigger";
import { useChatStream } from "@/hooks/use-chat-stream";
import { conversationKeys, useConversationMessages } from "@/lib/queries/conversations";
import { useChatStore } from "@/stores/chat-store";

export default function ChatPage() {
  const queryClient = useQueryClient();
  const activeConversationId = useChatStore((s) => s.activeConversationId);
  const setActiveConversationId = useChatStore((s) => s.setActiveConversationId);
  const [pendingUserMessage, setPendingUserMessage] = useState<string | null>(null);

  const { data: messages, isLoading } = useConversationMessages(activeConversationId);

  const { isStreaming, streamedText, error, send, cancel } = useChatStream({
    onComplete: (conversationId) => {
      setPendingUserMessage(null);
      void queryClient.invalidateQueries({ queryKey: conversationKeys.messages(conversationId) });
      void queryClient.invalidateQueries({ queryKey: conversationKeys.all });
      if (conversationId !== activeConversationId) {
        setActiveConversationId(conversationId);
      }
    },
  });

  function handleSend(content: string) {
    setPendingUserMessage(content);
    void send(content, activeConversationId);
  }

  return (
    <div className="flex h-full">
      <ChatSidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex items-center border-b px-2 py-1 md:hidden">
          <MobileChatSidebarTrigger />
          <span className="px-2 text-sm font-medium text-muted-foreground">Chat</span>
        </div>
        <MessageList
          messages={messages ?? []}
          isLoading={isLoading && activeConversationId !== null}
          pendingUserMessage={pendingUserMessage}
          streamedText={streamedText}
          isStreaming={isStreaming}
          error={error}
        />
        <ChatComposer onSend={handleSend} onCancel={cancel} isStreaming={isStreaming} />
      </div>
    </div>
  );
}
