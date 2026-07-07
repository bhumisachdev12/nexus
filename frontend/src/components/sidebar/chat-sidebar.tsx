import { ChatSidebarContent } from "@/components/sidebar/chat-sidebar-content";

export function ChatSidebar() {
  return (
    <div className="hidden h-full w-64 shrink-0 flex-col border-r md:flex">
      <ChatSidebarContent />
    </div>
  );
}
