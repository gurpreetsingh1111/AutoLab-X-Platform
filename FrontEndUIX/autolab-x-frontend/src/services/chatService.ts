import api from "./api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: string;
  citations?: Array<{
    paperId: string;
    title: string;
    year?: number;
    relevance: number;
  }>;
  toolCalls?: Array<{
    tool: string;
    parameters: Record<string, unknown>;
    result?: unknown;
  }>;
  thinkingTime?: number; // in ms
}

export interface ChatSession {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  model: string;
  totalMessages: number;
  lastTopic?: string;
}

export interface ResearchQueryResponse {
  message: ChatMessage;
  suggestedFollowUps: string[];
  relatedPapers?: Array<{
    id: string;
    title: string;
    authors: string[];
    year: number;
  }>;
}

const chatService = {
  /**
   * Get all chat sessions
   */
  async getSessions(): Promise<ChatSession[]> {
    try {
      const response = await api.get<ChatSession[]>("/chat/sessions/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch chat sessions:", error);
      throw new Error("Unable to load chat history.");
    }
  },

  /**
   * Get single session details
   */
  async getSession(id: string): Promise<ChatSession> {
    try {
      const response = await api.get<ChatSession>(`/chat/sessions/${id}/`);
      return response.data;
    } catch (error) {
      console.error(`Failed to fetch session ${id}:`, error);
      throw new Error("Chat session not found.");
    }
  },

  /**
   * Create new research chat session
   */
  async createSession(title?: string): Promise<ChatSession> {
    try {
      const response = await api.post<ChatSession>("/chat/sessions/", {
        title: title || "New Research Discussion",
        context: "research-assistant", // Helps backend route to proper model
      });
      return response.data;
    } catch (error) {
      console.error("Failed to create session:", error);
      throw new Error("Failed to start new research session.");
    }
  },

  /**
   * Get messages for a session
   */
  async getMessages(sessionId: string): Promise<ChatMessage[]> {
    try {
      const response = await api.get<ChatMessage[]>(`/chat/sessions/${sessionId}/messages/`);
      return response.data;
    } catch (error) {
      console.error(`Failed to fetch messages for session ${sessionId}:`, error);
      throw new Error("Unable to load chat messages.");
    }
  },

  /**
   * Send message to research assistant
   */
  async sendMessage(
    sessionId: string,
    message: string,
    options?: { 
      useTools?: boolean; 
      temperature?: number; 
      maxTokens?: number;
    }
  ): Promise<ResearchQueryResponse> {
    try {
      const response = await api.post<ResearchQueryResponse>(
        `/chat/sessions/${sessionId}/messages/`,
        { 
          message,
          ...options 
        }
      );
      return response.data;
    } catch (error) {
      console.error(`Failed to send message in session ${sessionId}:`, error);
      throw new Error("Research assistant is currently unavailable.");
    }
  },

  /**
   * Regenerate last assistant response
   */
  async regenerateResponse(sessionId: string): Promise<ChatMessage> {
    try {
      const response = await api.post<ChatMessage>(
        `/chat/sessions/${sessionId}/regenerate/`
      );
      return response.data;
    } catch (error) {
      console.error(`Failed to regenerate response:`, error);
      throw new Error("Failed to regenerate response.");
    }
  },

  /**
   * Clear all messages in a session
   */
  async clearMessages(sessionId: string): Promise<void> {
    try {
      await api.delete(`/chat/sessions/${sessionId}/messages/`);
    } catch (error) {
      console.error(`Failed to clear messages:`, error);
      throw new Error("Failed to clear chat history.");
    }
  },

  /**
   * Delete entire session
   */
  async deleteSession(id: string): Promise<void> {
    try {
      await api.delete(`/chat/sessions/${id}/`);
    } catch (error) {
      console.error(`Failed to delete session ${id}:`, error);
      throw new Error("Failed to delete chat session.");
    }
  },

  /**
   * Export chat as research notes (Markdown / PDF ready)
   */
  async exportSession(sessionId: string, format: "markdown" | "json" = "markdown"): Promise<Blob> {
    try {
      const response = await api.get(`/chat/sessions/${sessionId}/export/`, {
        params: { format },
        responseType: "blob",
      });
      return response.data;
    } catch (error) {
      throw new Error("Failed to export chat session.");
    }
  },
};

export default chatService;