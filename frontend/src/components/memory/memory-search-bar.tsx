"use client";

import { Search, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { MemoryType } from "@/types/memory";

const MEMORY_TYPES: MemoryType[] = ["episodic", "semantic", "procedural", "working"];

interface MemorySearchBarProps {
  query: string;
  onQueryChange: (value: string) => void;
  memoryType: MemoryType | "all";
  onMemoryTypeChange: (value: MemoryType | "all") => void;
}

export function MemorySearchBar({
  query,
  onQueryChange,
  memoryType,
  onMemoryTypeChange,
}: MemorySearchBarProps) {
  return (
    <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
      <div className="relative flex-1">
        <Search className="absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
          placeholder="Search memories by meaning…"
          className="pl-8"
        />
        {query && (
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label="Clear search"
            className="absolute top-1/2 right-1 -translate-y-1/2"
            onClick={() => onQueryChange("")}
          >
            <X className="size-3.5" />
          </Button>
        )}
      </div>

      <Select
        value={memoryType}
        onValueChange={(value) => onMemoryTypeChange(value as MemoryType | "all")}
      >
        <SelectTrigger className="w-full sm:w-40">
          <SelectValue placeholder="All types" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All types</SelectItem>
          {MEMORY_TYPES.map((type) => (
            <SelectItem key={type} value={type}>
              {type}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
