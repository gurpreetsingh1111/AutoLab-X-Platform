export interface ChatMessage {
  role: "user" | "assistant" | "system";
  content: string;
  timestamp?: string;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  experiment_id?: string;
  history: ChatMessage[];
}

export interface ChatResponse {
  conversation_id: string;
  reply: string;
  intent: string | null;
  actions_taken: string[];
  suggested_followups: string[];
  metadata: Record<string, unknown>;
}

export interface SystemLog {
  timestamp: string;
  level: "INFO" | "WARNING" | "ERROR" | "CRITICAL";
  message: string;
  source?: string;
}