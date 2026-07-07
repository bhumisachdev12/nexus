export interface ChatRequest {
  message: string;
  conversation_id?: string | null;
  stream?: boolean;
}

export interface MessageResponse {
  role: string;
  content: string;
}

export interface ChatResponse {
  conversation_id: string;
  message: MessageResponse;
}

export interface StreamChunk {
  conversation_id: string;
  delta: string;
  done: boolean;
}
