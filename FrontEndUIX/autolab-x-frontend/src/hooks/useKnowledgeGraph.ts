"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import axios from "axios";
import api from "@/lib/axios";

export interface KnowledgeNode {
  id: string;
  label: string;
  type: string;
  description?: string;
  properties?: Record<string, unknown>;
}

export interface KnowledgeEdge {
  id: string;
  source: string;
  target: string;
  relation: string;
  weight?: number;
}

export interface KnowledgeGraph {
  nodes: KnowledgeNode[];
  edges: KnowledgeEdge[];
}

export default function useKnowledgeGraph() {
  const [graph, setGraph] = useState<KnowledgeGraph>({
    nodes: [],
    edges: [],
  });

  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /* ========================== FETCH GRAPH ========================== */
  const fetchKnowledgeGraph = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await api.get("/knowledge-graph/");
      setGraph(response.data);
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
        setError(err.response?.data?.message ?? "Failed to load knowledge graph");
      } else {
        setError("Unexpected error occurred");
      }
      console.error("Failed to fetch knowledge graph:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  /* ========================== NODE ACTIONS ========================== */
  const addNode = useCallback(
    async (node: Omit<KnowledgeNode, "id">) => {
      try {
        await api.post("/knowledge-graph/nodes/", node);
        await fetchKnowledgeGraph();
      } catch (err: unknown) {
        console.error("Failed to add node:", err);
      }
    },
    [fetchKnowledgeGraph]
  );

  const updateNode = useCallback(
    async (id: string, node: Partial<KnowledgeNode>) => {
      try {
        await api.put(`/knowledge-graph/nodes/${id}/`, node);
        await fetchKnowledgeGraph();
      } catch (err: unknown) {
        console.error("Failed to update node:", err);
      }
    },
    [fetchKnowledgeGraph]
  );

  const deleteNode = useCallback(
    async (id: string) => {
      try {
        await api.delete(`/knowledge-graph/nodes/${id}/`);
        await fetchKnowledgeGraph();
      } catch (err: unknown) {
        console.error("Failed to delete node:", err);
      }
    },
    [fetchKnowledgeGraph]
  );

  /* ========================== EDGE ACTIONS ========================== */
  const addEdge = useCallback(
    async (edge: Omit<KnowledgeEdge, "id">) => {
      try {
        await api.post("/knowledge-graph/edges/", edge);
        await fetchKnowledgeGraph();
      } catch (err: unknown) {
        console.error("Failed to add edge:", err);
      }
    },
    [fetchKnowledgeGraph]
  );

  const updateEdge = useCallback(
    async (id: string, edge: Partial<KnowledgeEdge>) => {
      try {
        await api.put(`/knowledge-graph/edges/${id}/`, edge);
        await fetchKnowledgeGraph();
      } catch (err: unknown) {
        console.error("Failed to update edge:", err);
      }
    },
    [fetchKnowledgeGraph]
  );

  const deleteEdge = useCallback(
    async (id: string) => {
      try {
        await api.delete(`/knowledge-graph/edges/${id}/`);
        await fetchKnowledgeGraph();
      } catch (err: unknown) {
        console.error("Failed to delete edge:", err);
      }
    },
    [fetchKnowledgeGraph]
  );

  /* ========================== FILTERED NODES ========================== */
  const filteredNodes = useMemo(() => {
    if (!searchQuery.trim()) return graph.nodes;

    const query = searchQuery.toLowerCase().trim();

    return graph.nodes.filter(
      (node) =>
        node.label.toLowerCase().includes(query) ||
        node.type.toLowerCase().includes(query)
    );
  }, [graph.nodes, searchQuery]);

  /* ========================== METRICS ========================== */
  const totalNodes = useMemo(() => graph.nodes.length, [graph.nodes]);
  const totalEdges = useMemo(() => graph.edges.length, [graph.edges]);
  const totalRelationships = totalEdges;

  const nodeTypes = useMemo(() => {
    return [...new Set(graph.nodes.map((n) => n.type))];
  }, [graph.nodes]);

  const relationshipTypes = useMemo(() => {
    return [...new Set(graph.edges.map((e) => e.relation))];
  }, [graph.edges]);

  const isEmpty = totalNodes === 0 && totalEdges === 0;

  /* ========================== INITIAL LOAD ========================== */
  useEffect(() => {
    fetchKnowledgeGraph();
  }, [fetchKnowledgeGraph]);

  return {
    graph,

    nodes: graph.nodes,
    edges: graph.edges,
    filteredNodes,

    loading,
    error,
    searchQuery,
    setSearchQuery,

    refreshKnowledgeGraph: fetchKnowledgeGraph,

    addNode,
    updateNode,
    deleteNode,

    addEdge,
    updateEdge,
    deleteEdge,

    totalNodes,
    totalEdges,
    totalRelationships,

    nodeTypes,
    relationshipTypes,

    isEmpty,
  };
}