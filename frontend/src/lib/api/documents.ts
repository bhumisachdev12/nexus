import { apiDelete, apiGet, apiPost, apiUpload } from "@/lib/api/client";
import type {
  DeleteDocumentResponse,
  DocumentSummaryOut,
  ReindexResponse,
  UploadResponse,
} from "@/types/document";

export function listDocuments(): Promise<DocumentSummaryOut[]> {
  return apiGet<DocumentSummaryOut[]>("/documents");
}

export function uploadDocument(file: File): Promise<UploadResponse> {
  return apiUpload<UploadResponse>("/documents", file);
}

export function reindexDocument(source: string): Promise<ReindexResponse> {
  return apiPost<ReindexResponse>("/documents/reindex", { source });
}

export function deleteDocument(source: string): Promise<DeleteDocumentResponse> {
  // `source` is a filesystem path and the backend route is a `:path`
  // converter expecting literal slashes (not `%2F`) — see the matching e2e
  // test in tests/e2e/test_documents_api.py, which sends the raw path too.
  return apiDelete<DeleteDocumentResponse>(`/documents/${source}`);
}
