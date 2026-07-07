"use client";

import { FileText } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { DocumentCard } from "@/components/documents/document-card";
import { DocumentUploadZone } from "@/components/documents/document-upload-zone";
import { UploadProgressItem } from "@/components/documents/upload-progress-item";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { useDeleteDocument, useDocuments, useReindexDocument } from "@/lib/queries/documents";

interface TrackedUpload {
  jobId: string;
  fileName: string;
}

export default function DocumentsPage() {
  const [uploads, setUploads] = useState<TrackedUpload[]>([]);
  const { data: documents, isLoading } = useDocuments();
  const reindex = useReindexDocument();
  const deleteDocument = useDeleteDocument();

  function handleReindex(source: string) {
    reindex.mutate(source, {
      onSuccess: () => toast.success("Reindex job enqueued"),
      onError: (error) => toast.error(error.message),
    });
  }

  function handleDelete(source: string) {
    deleteDocument.mutate(source, {
      onSuccess: (result) => toast.success(`Deleted ${result.deleted_chunks} chunk(s)`),
      onError: (error) => toast.error(error.message),
    });
  }

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Documents"
        description="Upload PDFs, Word docs, Markdown, or text files for Nexus to index."
      />

      <div className="flex-1 overflow-y-auto p-4">
        <div className="mx-auto flex max-w-3xl flex-col gap-4">
          <DocumentUploadZone
            onUploaded={(jobId, fileName) =>
              setUploads((prev) => [...prev, { jobId, fileName }])
            }
          />

          {uploads.length > 0 && (
            <div className="flex flex-col gap-2">
              {uploads.map((u) => (
                <UploadProgressItem
                  key={u.jobId}
                  jobId={u.jobId}
                  fileName={u.fileName}
                  onDone={(jobId) =>
                    setUploads((prev) => prev.filter((item) => item.jobId !== jobId))
                  }
                />
              ))}
            </div>
          )}

          {isLoading && (
            <div className="flex flex-col gap-3">
              {Array.from({ length: 3 }).map((_, i) => (
                <Skeleton key={i} className="h-16 w-full rounded-lg" />
              ))}
            </div>
          )}

          {!isLoading && documents?.length === 0 && (
            <EmptyState
              icon={FileText}
              title="No documents indexed yet"
              description="Upload a file above to make it searchable through Memory and available to agents."
            />
          )}

          <div className="flex flex-col gap-2">
            {documents?.map((document) => (
              <DocumentCard
                key={document.source}
                document={document}
                onReindex={handleReindex}
                onDelete={handleDelete}
                isReindexing={reindex.isPending && reindex.variables === document.source}
                isDeleting={deleteDocument.isPending && deleteDocument.variables === document.source}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
