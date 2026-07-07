import { MessageSquare } from "lucide-react";

import { cn } from "@/lib/utils";
import { formatRelativeTime, truncate } from "@/lib/utils/format";
import type { ConversationSummary } from "@/types/conversation";

interface ConversationListItemProps {
  conversation: ConversationSummary;
  isActive: boolean;
  onSelect: () => void;
}

export function ConversationListItem({
  conversation,
  isActive,
  onSelect,
}: ConversationListItemProps) {
  return (
    <button
      onClick={onSelect}
      className={cn(
        "flex w-full flex-col gap-0.5 rounded-md px-3 py-2 text-left text-sm transition-colors",
        isActive
          ? "bg-secondary text-secondary-foreground"
          : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground",
      )}
    >
      <div className="flex items-center gap-2">
        <MessageSquare className="size-3.5 shrink-0" />
        <span className="truncate font-medium">
          {conversation.title ? truncate(conversation.title, 32) : "New conversation"}
        </span>
      </div>
      {conversation.last_message_at && (
        <span className="pl-6 text-xs text-muted-foreground/80">
          {formatRelativeTime(conversation.last_message_at)}
        </span>
      )}
    </button>
  );
}
