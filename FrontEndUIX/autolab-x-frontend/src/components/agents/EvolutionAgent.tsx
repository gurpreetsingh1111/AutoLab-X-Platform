"use client";

import { ClipboardCheck } from "lucide-react";
import AgentCard from "@/components/agents/AgentCard";

export default function EvaluationAgent() {
  return (
    <AgentCard
      name="Evaluation Agent"
      description="Analyzes experiment outcomes, validates metrics, and scores scientific performance."
      icon={ClipboardCheck}
      status="running"
      health="healthy"
      cpuUsage={42}
      memoryUsage={54}
      tasksCompleted={116}
      progress={94}
      color="emerald"
    />
  );
}