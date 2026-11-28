import api from "./api";

export interface KnowledgeNode {
  id: string;
  label: string;
  type: string;
  description?: string;
  properties?: Record<string, unknown>;
  createdAt?: string;
  updatedAt?: string;
  embedding?: number[]; // optional vector embedding
}

export interface KnowledgeEdge {
  id: string;
  source: string;
  target: string;
  relation: string;
  weight?: number;
  confidence?: number;
  createdAt?: string;
}

export interface KnowledgeGraph {
  nodes: KnowledgeNode[];
  edges: KnowledgeEdge[];
  nodeCount: number;
  edgeCount: number;
  lastUpdated?: string;
}

export interface GraphStats {
  totalNodes: number;
  totalEdges: number;
  avgDegree: number;
  density: number;
  connectedComponents: number;
  lastSynced: string;
}

const graphService = {
  /**
   * Fetch complete knowledge graph
   */
  async getKnowledgeGraph(): Promise<KnowledgeGraph> {
    try {
      const response = await api.get<KnowledgeGraph>("/knowledge-graph/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch knowledge graph:", error);
      throw new Error("Unable to load knowledge graph. Please try again.");
    }
  },

  /**
   * Fetch single node by ID
   */
  async getNodeById(id: string): Promise<KnowledgeNode> {
    try {
      const response = await api.get<KnowledgeNode>(`/knowledge-graph/nodes/${id}/`);
      return response.data;
    } catch (error) {
      console.error(`Failed to fetch node ${id}:`, error);
      throw new Error(`Node ${id} not found.`);
    }
  },

  /**
   * Get graph statistics (for dashboard)
   */
  async getGraphStats(): Promise<GraphStats> {
    try {
      const response = await api.get<GraphStats>("/knowledge-graph/stats/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch graph statistics:", error);
      return {
        totalNodes: 0,
        totalEdges: 0,
        avgDegree: 0,
        density: 0,
        connectedComponents: 0,
        lastSynced: new Date().toISOString(),
      };
    }
  },

  /**
   * Create a new knowledge node
   */
  async createNode(
    node: Omit<KnowledgeNode, "id" | "createdAt" | "updatedAt">
  ): Promise<KnowledgeNode> {
    try {
      const response = await api.post<KnowledgeNode>("/knowledge-graph/nodes/", node);
      return response.data;
    } catch (error) {
      console.error("Failed to create node:", error);
      throw new Error("Failed to create knowledge node.");
    }
  },

  /**
   * Update existing node
   */
  async updateNode(
    id: string,
    node: Partial<KnowledgeNode>
  ): Promise<KnowledgeNode> {
    try {
      const response = await api.put<KnowledgeNode>(`/knowledge-graph/nodes/${id}/`, node);
      return response.data;
    } catch (error) {
      console.error(`Failed to update node ${id}:`, error);
      throw new Error("Failed to update node.");
    }
  },

  /**
   * Delete a node
   */
  async deleteNode(id: string): Promise<void> {
    try {
      await api.delete(`/knowledge-graph/nodes/${id}/`);
    } catch (error) {
      console.error(`Failed to delete node ${id}:`, error);
      throw new Error("Failed to delete node.");
    }
  },

  /**
   * Create a new edge
   */
  async createEdge(
    edge: Omit<KnowledgeEdge, "id" | "createdAt">
  ): Promise<KnowledgeEdge> {
    try {
      const response = await api.post<KnowledgeEdge>("/knowledge-graph/edges/", edge);
      return response.data;
    } catch (error) {
      console.error("Failed to create edge:", error);
      throw new Error("Failed to create relationship.");
    }
  },

  /**
   * Update edge
   */
  async updateEdge(
    id: string,
    edge: Partial<KnowledgeEdge>
  ): Promise<KnowledgeEdge> {
    try {
      const response = await api.put<KnowledgeEdge>(`/knowledge-graph/edges/${id}/`, edge);
      return response.data;
    } catch (error) {
      console.error(`Failed to update edge ${id}:`, error);
      throw new Error("Failed to update relationship.");
    }
  },

  /**
   * Delete edge
   */
  async deleteEdge(id: string): Promise<void> {
    try {
      await api.delete(`/knowledge-graph/edges/${id}/`);
    } catch (error) {
      console.error(`Failed to delete edge ${id}:`, error);
      throw new Error("Failed to delete relationship.");
    }
  },

  /**
   * Bulk operations (future-ready)
   */
  async bulkDeleteNodes(ids: string[]): Promise<void> {
    try {
      await api.post("/knowledge-graph/nodes/bulk-delete/", { ids });
    } catch (error) {
      throw new Error("Bulk delete operation failed.");
    }
  },
};

export default graphService;