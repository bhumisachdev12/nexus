"use client";

import { CheckCircle2, RefreshCw, XCircle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { MCPServerOut } from "@/types/mcp";

interface MCPServerCardProps {
  server: MCPServerOut;
  onReconnect: (name: string) => void;
  onSync: (name: string) => void;
  isReconnecting: boolean;
  isSyncing: boolean;
}

export function MCPServerCard({
  server,
  onReconnect,
  onSync,
  isReconnecting,
  isSyncing,
}: MCPServerCardProps) {
  return (
    <div className="flex flex-col gap-3 rounded-lg border p-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {server.connected ? (
            <CheckCircle2 className="size-4 text-emerald-500" />
          ) : (
            <XCircle className="size-4 text-destructive" />
          )}
          <span className="font-medium">{server.name}</span>
          <Badge variant={server.connected ? "default" : "destructive"}>
            {server.connected ? "connected" : "disconnected"}
          </Badge>
        </div>
        <div className="flex gap-1">
          <Button
            variant="outline"
            size="sm"
            disabled={isReconnecting}
            onClick={() => onReconnect(server.name)}
          >
            <RefreshCw className={isReconnecting ? "size-3.5 animate-spin" : "size-3.5"} />
            Reconnect
          </Button>
          <Button variant="outline" size="sm" disabled={isSyncing} onClick={() => onSync(server.name)}>
            Sync tools
          </Button>
        </div>
      </div>

      <div className="flex flex-wrap gap-1">
        {server.tools.length === 0 && (
          <span className="text-xs text-muted-foreground">No tools discovered</span>
        )}
        {server.tools.map((tool) => (
          <Badge key={tool} variant="secondary" className="text-xs">
            {tool}
          </Badge>
        ))}
      </div>
    </div>
  );
}
