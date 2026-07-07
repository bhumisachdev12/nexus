import {
  Boxes,
  Brain,
  FileText,
  ListChecks,
  MessageSquare,
  Plug,
  Settings,
  Sparkles,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
}

export const NAV_ITEMS: NavItem[] = [
  { href: "/chat", label: "Chat", icon: MessageSquare },
  { href: "/agents", label: "Agent Playground", icon: Sparkles },
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/memory", label: "Memory", icon: Brain },
  { href: "/jobs", label: "Jobs", icon: ListChecks },
  { href: "/providers", label: "Providers", icon: Boxes },
  { href: "/mcp", label: "MCP", icon: Plug },
  { href: "/settings", label: "Settings", icon: Settings },
];
