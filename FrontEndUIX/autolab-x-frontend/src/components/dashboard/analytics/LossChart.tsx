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
  Legend,
  ReferenceLine,
} from "recharts";

interface LossDataPoint {
  epoch: number;
  trainLoss: number;
  valLoss: number;
}

const generateLossData = (): LossDataPoint[] => {
  const data: LossDataPoint[] = [];
  let train = 2.85;
  let val = 3.12;

  for (let i = 0; i <= 65; i++) {
    train = Math.max(0.16, train * 0.962 + (Math.random() - 0.5) * 0.07);
    val = Math.max(0.22, val * 0.97 + (Math.random() - 0.5) * 0.11);

    data.push({
      epoch: i * 10,
      trainLoss: Number(train.toFixed(4)),
      valLoss: Number(val.toFixed(4)),
    });
  }
  return data;
};

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload || !payload.length) return null;

  return (
    <div className="bg-[#0F1629] border border-[#334155] rounded-2xl p-4 shadow-xl">
      <p className="text-slate-400 text-xs mb-2">Epoch {label}</p>
      {payload.map((entry: any, index: number) => (
        <p key={index} className="text-sm flex items-center gap-2">
          <span style={{ color: entry.color }}>●</span>
          <span>{entry.name}:</span>
          <span className="font-mono font-semibold">{entry.value}</span>
        </p>
      ))}
    </div>
  );
};

export default function LossChart() {
  const [data, setData] = useState<LossDataPoint[]>(generateLossData);
  const [smoothing, setSmoothing] = useState<"raw" | "smoothed">("raw");

  // Live updates
  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => {
        const last = prev[prev.length - 1];
        const newPoint: LossDataPoint = {
          epoch: last.epoch + 10,
          trainLoss: Number(Math.max(0.14, last.trainLoss * 0.958 + (Math.random() - 0.5) * 0.065).toFixed(4)),
          valLoss: Number(Math.max(0.19, last.valLoss * 0.965 + (Math.random() - 0.5) * 0.095).toFixed(4)),
        };
        return [...prev.slice(-90), newPoint];
      });
    }, 2600);

    return () => clearInterval(interval);
  }, []);

  const bestValLoss = useMemo(() => Math.min(...data.map(d => d.valLoss)), [data]);
  const latest = useMemo(() => data.at(-1), [data]);
  const avgLoss = useMemo(() => 
    Number((data.reduce((sum, d) => sum + d.valLoss, 0) / data.length).toFixed(4)), 
  [data]);

  const gap = latest ? Number((latest.valLoss - latest.trainLoss).toFixed(4)) : 0;
  const convergence = latest ? Math.max(0, Math.min(100, 100 - (gap * 120))) : 0;

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h2 className="text-2xl font-bold text-white">Loss Analysis</h2>
          <p className="text-slate-400">Training vs Validation • Real-time monitoring</p>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex bg-[#131B2E] rounded-2xl p-1">
            <button
              onClick={() => setSmoothing("raw")}
              className={`px-5 py-2 text-sm rounded-xl transition ${smoothing === "raw" ? "bg-violet-600 text-white" : "text-slate-400"}`}
            >
              Raw
            </button>
            <button
              onClick={() => setSmoothing("smoothed")}
              className={`px-5 py-2 text-sm rounded-xl transition ${smoothing === "smoothed" ? "bg-violet-600 text-white" : "text-slate-400"}`}
            >
              Smoothed
            </button>
          </div>
        </div>
      </div>

      <div className="h-[460px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" />
            <XAxis dataKey="epoch" stroke="#475569" fontSize={12} tickLine={false} />
            <YAxis stroke="#475569" fontSize={12} tickLine={false} domain={[0, 3.5]} />

            <Tooltip content={<CustomTooltip />} />

            <Legend wrapperStyle={{ color: "#CBD5E1", paddingTop: 20 }} />

            {/* Training Loss */}
            <Line
              type="monotone"
              dataKey="trainLoss"
              stroke="#f87171"
              strokeWidth={3.5}
              dot={false}
              activeDot={{ r: 6, stroke: "#fff", strokeWidth: 2 }}
              name="Training Loss"
              isAnimationActive
              animationDuration={900}
            />

            {/* Validation Loss */}
            <Line
              type="monotone"
              dataKey="valLoss"
              stroke="#60a5fa"
              strokeWidth={3.5}
              dot={false}
              activeDot={{ r: 6, stroke: "#fff", strokeWidth: 2 }}
              name="Validation Loss"
              isAnimationActive
              animationDuration={900}
            />

            {/* Best Loss Line */}
            <ReferenceLine 
              y={bestValLoss} 
              stroke="#a78bfa" 
              strokeDasharray="6 3"
              label={{ 
                value: `Best: ${bestValLoss.toFixed(4)}`, 
                position: "topRight",
                fill: "#c4b5fd",
                fontSize: 13 
              }} 
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Advanced Summary */}
      {latest && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-10 pt-8 border-t border-[#1E2D47]">
          <div>
            <p className="text-xs text-slate-500">CURRENT TRAIN LOSS</p>
            <p className="text-3xl font-mono text-red-400">{latest.trainLoss}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">CURRENT VAL LOSS</p>
            <p className="text-3xl font-mono text-blue-400">{latest.valLoss}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">BEST VALIDATION</p>
            <p className="text-3xl font-mono text-violet-400">{bestValLoss}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">CONVERGENCE</p>
            <p className="text-3xl font-mono text-emerald-400">{convergence.toFixed(1)}%</p>
          </div>
        </div>
      )}

      {gap > 0.25 && (
        <div className="mt-6 p-4 bg-amber-500/10 border border-amber-500/30 rounded-2xl text-amber-400 text-sm flex items-center gap-3">
          ⚠️ Possible overfitting detected (Gap = {gap})
        </div>
      )}
    </div>
  );
}