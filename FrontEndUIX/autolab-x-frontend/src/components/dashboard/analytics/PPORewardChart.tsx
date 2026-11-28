"use client";

import { useState, useEffect, useMemo } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Legend,
} from "recharts";

interface RewardPoint {
  episode: number;
  reward: number;
  avgReward: number;
}

const generateInitialData = (): RewardPoint[] => {
  const data: RewardPoint[] = [];
  let base = 1.8;

  for (let i = 0; i <= 85; i++) {
    base = Math.max(0.6, Math.min(5.8, base + (Math.random() - 0.48) * 0.42));
    const recentAvg = data.length > 8 
      ? data.slice(-8).reduce((sum, d) => sum + d.reward, 0) / 8 
      : base;

    data.push({
      episode: i * 50,
      reward: Number(base.toFixed(2)),
      avgReward: Number(recentAvg.toFixed(2)),
    });
  }
  return data;
};

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload || !payload.length) return null;

  const reward = payload.find((p: any) => p.dataKey === "reward");
  const avg = payload.find((p: any) => p.dataKey === "avgReward");

  return (
    <div className="bg-[#0F1629] border border-[#334155] rounded-2xl p-4 shadow-2xl">
      <p className="text-slate-400 text-xs mb-3">Episode {label}</p>
      {reward && (
        <p className="flex justify-between gap-8 text-sm">
          <span className="text-violet-400">Instant Reward</span>
          <span className="font-mono font-bold">{reward.value}</span>
        </p>
      )}
      {avg && (
        <p className="flex justify-between gap-8 text-sm mt-1">
          <span className="text-emerald-400">Moving Avg (8)</span>
          <span className="font-mono font-bold">{avg.value}</span>
        </p>
      )}
    </div>
  );
};

export default function PPORewardChart() {
  const [data, setData] = useState<RewardPoint[]>(generateInitialData);
  const [range, setRange] = useState<"100" | "500" | "all">("all");

  // Live PPO simulation
  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => {
        const last = prev[prev.length - 1];
        const newReward = Math.max(0.4, Math.min(6.2, last.reward + (Math.random() - 0.5) * 0.65));

        const recent8 = prev.slice(-7).map(d => d.reward);
        const movingAvg = [...recent8, newReward].reduce((a, b) => a + b, 0) / (recent8.length + 1);

        const newPoint: RewardPoint = {
          episode: last.episode + 50,
          reward: Number(newReward.toFixed(2)),
          avgReward: Number(movingAvg.toFixed(2)),
        };

        return [...prev.slice(-140), newPoint];
      });
    }, 1850);

    return () => clearInterval(interval);
  }, []);

  const displayedData = useMemo(() => {
    if (range === "all") return data;
    if (range === "100") return data.slice(-20);
    return data.slice(-10);
  }, [data, range]);

  const latest = displayedData[displayedData.length - 1];
  const bestReward = useMemo(() => Math.max(...data.map(d => d.reward)), [data]);
  const targetReward = 4.8;

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h2 className="text-2xl font-bold text-white">PPO Reward Dynamics</h2>
          <p className="text-slate-400">Proximal Policy Optimization • Live Training</p>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-4 py-2 rounded-2xl">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            LIVE
          </div>
          <div className="flex gap-2">
            {(["100", "500", "all"] as const).map(r => (
              <button
                key={r}
                onClick={() => setRange(r)}
                className={`px-5 py-2 text-sm rounded-2xl transition ${range === r ? "bg-violet-600 text-white" : "bg-[#131B2E] text-slate-400 hover:bg-[#1A2338]"}`}
              >
                {r === "all" ? "Full" : r}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="h-[460px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={displayedData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" opacity={0.4} />
            <XAxis dataKey="episode" stroke="#475569" fontSize={12} tickLine={false} />
            <YAxis stroke="#475569" fontSize={12} tickLine={false} domain={[0, 6.5]} />

            <Tooltip content={<CustomTooltip />} />

            <Legend wrapperStyle={{ color: "#CBD5E1", paddingTop: 20 }} />

            {/* Instant Reward */}
            <Line
              type="monotone"
              dataKey="reward"
              stroke="#A855F7"
              strokeWidth={3.5}
              dot={false}
              activeDot={{ r: 7, stroke: "#fff", strokeWidth: 3 }}
              name="Instant Reward"
              isAnimationActive
              animationDuration={700}
            />

            {/* Moving Average */}
            <Line
              type="monotone"
              dataKey="avgReward"
              stroke="#22C55E"
              strokeWidth={2.8}
              strokeDasharray="7 3"
              dot={false}
              name="Moving Avg (8)"
              isAnimationActive
              animationDuration={700}
            />

            {/* Best Reward */}
            <ReferenceLine 
              y={bestReward} 
              stroke="#FACC15" 
              strokeDasharray="6 3"
              label={{ value: `Best: ${bestReward}`, position: "topRight", fill: "#FACC15" }} 
            />

            {/* Target Reward */}
            <ReferenceLine 
              y={targetReward} 
              stroke="#64748B" 
              strokeDasharray="4 4"
              label={{ value: "Target 4.8", position: "bottomRight", fill: "#64748B" }} 
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* PPO Metrics Summary */}
      {latest && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-10 pt-8 border-t border-[#1E2D47]">
          <div>
            <p className="text-xs text-slate-500">CURRENT REWARD</p>
            <p className="text-4xl font-mono text-violet-400 mt-1">{latest.reward}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">BEST REWARD</p>
            <p className="text-4xl font-mono text-amber-400 mt-1">{bestReward}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">MOVING AVG</p>
            <p className="text-4xl font-mono text-emerald-400 mt-1">{latest.avgReward}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">TOTAL EPISODES</p>
            <p className="text-4xl font-mono text-white mt-1">{latest.episode}</p>
          </div>
        </div>
      )}
    </div>
  );
}