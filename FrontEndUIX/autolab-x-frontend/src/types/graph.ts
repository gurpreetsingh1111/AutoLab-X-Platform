export interface KGNode {
  id: string;
  uuid: string;
  label: string;
  labels: string[];
  properties: Record<string, unknown>;
  x?: number;
  y?: number;
}

export interface KGEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  properties: Record<string, unknown>;
}

export interface KGGraph {
  nodes: KGNode[];
  edges: KGEdge[];
}

export interface DomainSummary {
  hypothesis_count: number;
  experiment_count: number;
  discovery_count: number;
  avg_confidence: number;
}

export interface KGNeighbour {
  uuid: string;
  labels: string[];
  [key: string]: unknown;
}

export interface KGLineage {
  goal: Record<string, unknown>;
  hypothesis: Record<string, unknown>;
  experiment: Record<string, unknown>;
  discoveries: Record<string, unknown>[];
}