"use client";

import { Brain } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { EmptyState } from "@/components/empty-state";
import { MemoryRecordCard } from "@/components/memory/memory-record-card";
import { MemorySearchBar } from "@/components/memory/memory-search-bar";
import { PageHeader } from "@/components/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { useDeleteMemory, useMemory } from "@/lib/queries/memory";
import type { MemoryType } from "@/types/memory";

export default function MemoryPage() {
  const [query, setQuery] = useState("");
  const [memoryType, setMemoryType] = useState<MemoryType | "all">("all");

  const { data: records, isLoading } = useMemory({
    query: query || undefined,
    memory_type: memoryType === "all" ? undefined : memoryType,
    limit: 50,
  });
  const deleteMemory = useDeleteMemory();

  function handleDelete(id: string) {
    deleteMemory.mutate(id, {
      onSuccess: () => toast.success("Memory deleted"),
      onError: (error) => toast.error(error.message),
    });
  }

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Memory"
        description="Everything Nexus has stored across chat, documents, and agent runs."
      />

      <div className="border-b p-4">
        <MemorySearchBar
          query={query}
          onQueryChange={setQuery}
          memoryType={memoryType}
          onMemoryTypeChange={setMemoryType}
        />
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {isLoading && (
          <div className="flex flex-col gap-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-24 w-full rounded-lg" />
            ))}
          </div>
        )}

        {!isLoading && records?.length === 0 && (
          <EmptyState
            icon={Brain}
            title={query ? "No matching memories" : "No memories stored yet"}
            description={
              query
                ? "Try a different search term or clear the filter."
                : "Memories accumulate automatically from chat, document ingestion, and agent runs."
            }
          />
        )}

        <div className="flex flex-col gap-3">
          {records?.map((record) => (
            <MemoryRecordCard
              key={record.id}
              record={record}
              onDelete={handleDelete}
              isDeleting={deleteMemory.isPending && deleteMemory.variables === record.id}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
