export interface DocumentSummaryOut {
  source: string;
  title: string | null;
  indexed_chunks: number;
  file_hash: string;
}

export interface UploadResponse {
  job_id: string;
  path: string;
}

export interface ReindexResponse {
  job_id: string;
}

export interface DeleteDocumentResponse {
  deleted_chunks: number;
}
