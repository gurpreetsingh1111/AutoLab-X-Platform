"use client";

import { useState, useEffect, useCallback } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

interface ChartData {
  epoch: number;
  loss: number;
  accuracy: number;
  reward: number;
  gpuUtil: number;
}

const randomBetween = (min: number, max: number): number => 
  Math.random() * (max - min) + min;

const generateInitialData = (): ChartData[] => {
  const data: ChartData[] = [];
  for (let i = 0; i <= 25; i++) {
    data.push({
      epoch: i * 5,
      loss: Math.max(0.85 - i * 0.032 + randomBetween(-0.05, 0.05), 0.009),
      accuracy: Math.min(62 + i * 1.65 + randomBetween(-1, 2), 98.9),
      reward: Math.max(0.45 + i * 0.13 + randomBetween(-0.1, 0.2), 2.65),
      gpuUtil: Math.floor(randomBetween(52, 94)),
    });
  }
  return data;
};

export default function MetricsChart() {
  const [data, setData] = useState<ChartData[]>(() => generateInitialData());
  const [timeRange, setTimeRange] = useState<"1h" | "6h" | "24h" | "7d">("6h");

  // Live simulation
  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => {
        const last = prev[prev.length - 1];
        const newPoint: ChartData = {
          epoch: last.epoch + 5,
          loss: Math.max(last.loss * 0.982 + randomBetween(-0.012, 0.018), 0.008),
          accuracy: Math.min(last.accuracy + randomBetween(-0.3, 0.6), 99.4),
          reward: last.reward + randomBetween(-0.08, 0.22),
          gpuUtil: Math.floor(Math.max(48, Math.min(97, last.gpuUtil + randomBetween(-7, 9)))),
        };
        return [...prev.slice(-24), newPoint];
      });
    }, 2200);

    return () => clearInterval(interval);
  }, []);

  const latest = data[data.length - 1];

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-8">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-emerald-400 text-sm font-medium">LIVE</span>
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Training Dynamics</h2>
            <p className="text-slate-400 text-sm">Real-time loss, accuracy &amp; reward curves</p>
          </div>
        </div>

        <div className="flex gap-2 mt-4 sm:mt-0">
          {(["1h", "6h", "24h", "7d"] as const).map((range) => (
            <button
              key={range}
              onClick={() => setTimeRange(range)}
              className={`px-5 py-2 text-sm rounded-2xl transition font-medium ${
                timeRange === range 
                  ? "bg-violet-600 text-white shadow-lg" 
                  : "bg-[#131B2E] text-slate-400 hover:bg-[#1A2338]"
              }`}
            >
              {range}
            </button>
          ))}
        </div>
      </div>

      {/* Chart */}
      <div className="h-[420px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 20, right: 30, left: 10, bottom: 10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" />
            <XAxis 
              dataKey="epoch" 
              stroke="#475569" 
              fontSize={12}
              tickLine={false}
            />
            <YAxis 
              yAxisId="left" 
              stroke="#475569" 
              fontSize={12}
              tickLine={false}
            />
            <YAxis 
              yAxisId="right" 
              orientation="right" 
              stroke="#475569" 
              fontSize={12}
              tickLine={false}
            />

            <Tooltip 
              cursor={{ stroke: "#8B5CF6", strokeWidth: 1, strokeDasharray: "4 2" }}
              contentStyle={{
                backgroundColor: "#0F1629",
                border: "1px solid #334155",
                borderRadius: "12px",
                color: "#e2e8f0",
              }}
            />

            <Legend 
              wrapperStyle={{ 
                color: "#CBD5E1", 
                paddingTop: 20,
                fontSize: "13px" 
              }}
            />

            {/* Loss */}
            <Line
              yAxisId="left"
              type="monotone"
              dataKey="loss"
              stroke="#ef4444"
              strokeWidth={3.5}
              dot={false}
              name="Loss"
              isAnimationActive
              animationDuration={800}
            />

            {/* Accuracy */}
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="accuracy"
              stroke="#22c55e"
              strokeWidth={3.5}
              dot={false}
              name="Accuracy (%)"
              isAnimationActive
              animationDuration={800}
            />

            {/* PPO Reward */}
            <Line
              yAxisId="left"
              type="monotone"
              dataKey="reward"
              stroke="#a855f7"
              strokeWidth={3}
              strokeDasharray="7 3"
              dot={false}
              name="PPO Reward"
              isAnimationActive
              animationDuration={800}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Live Summary Stats */}
      {latest && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-10 pt-6 border-t border-[#1E2D47]">
          <div>
            <p className="text-xs text-slate-500">CURRENT LOSS</p>
            <p className="text-3xl font-mono text-red-400 mt-1">{latest.loss.toFixed(4)}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">ACCURACY</p>
            <p className="text-3xl font-mono text-emerald-400 mt-1">{latest.accuracy.toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">AVG REWARD</p>
            <p className="text-3xl font-mono text-violet-400 mt-1">{latest.reward.toFixed(2)}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">GPU UTILIZATION</p>
            <p className="text-3xl font-mono text-pink-400 mt-1">{latest.gpuUtil}%</p>
          </div>
        </div>
      )}
    </div>
  );
}