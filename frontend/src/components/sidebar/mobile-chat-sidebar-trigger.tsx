"use client";

import { PanelLeft } from "lucide-react";
import { useState } from "react";

import { ChatSidebarContent } from "@/components/sidebar/chat-sidebar-content";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";

export function MobileChatSidebarTrigger() {
  const [open, setOpen] = useState(false);

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <Button
        variant="ghost"
        size="icon"
        className="md:hidden"
        aria-label="Open conversation history"
        onClick={() => setOpen(true)}
      >
        <PanelLeft className="size-4" />
      </Button>
      <SheetContent side="left" className="w-72 p-0">
        <SheetHeader className="border-b px-4 py-3">
          <SheetTitle>Conversations</SheetTitle>
        </SheetHeader>
        <ChatSidebarContent onNavigate={() => setOpen(false)} />
      </SheetContent>
    </Sheet>
  );
}
