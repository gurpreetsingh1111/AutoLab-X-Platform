"use client";

import { Cpu } from "lucide-react";
import AgentCard from "@/components/agents/AgentCard";

export default function ExecutorAgent() {
  return (
    <AgentCard
      name="Executor Agent"
      description="Executes scientific experiments, orchestrates workflows, and manages computational resources."
      icon={Cpu}
      status="running"
      health="healthy"
      cpuUsage={81}
      memoryUsage={72}
      tasksCompleted={187}
      progress={88}
      color="blue"
    />
  );
}