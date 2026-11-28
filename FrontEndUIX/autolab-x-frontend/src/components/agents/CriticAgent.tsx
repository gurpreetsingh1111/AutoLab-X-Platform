"use client";

import { ShieldCheck } from "lucide-react";
import AgentCard from "@/components/agents/AgentCard";

export default function CriticAgent() {
  return (
    <AgentCard
      name="Critic Agent"
      description="Evaluates experiment results, detects failures, and validates scientific hypotheses."
      icon={ShieldCheck}
      status="running"
      health="healthy"
      cpuUsage={39}
      memoryUsage={47}
      tasksCompleted={98}
      progress={91}
      color="orange"
    />
  );
}