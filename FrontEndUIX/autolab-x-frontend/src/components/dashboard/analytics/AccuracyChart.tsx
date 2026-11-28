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

interface AccuracyPoint {
  epoch: number;
  trainAcc: number;
  valAcc: number;
}

const generateInitialData = (): AccuracyPoint[] => {
  const data: AccuracyPoint[] = [];
  let train = 67.4;
  let val = 64.8;

  for (let i = 0; i <= 75; i++) {
    const progress = i / 75;
    train = Math.min(99.6, train + (Math.random() - 0.38) * (1 - progress) * 0.8);
    val = Math.min(98.4, val + (Math.random() - 0.42) * (1 - progress) * 0.6);

    data.push({
      epoch: i * 10,
      trainAcc: Number(train.toFixed(2)),
      valAcc: Number(val.toFixed(2)),
    });
  }
  return data;
};

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload || !payload.length) return null;

  const train = payload.find((p: any) => p.dataKey === "trainAcc");
  const val = payload.find((p: any) => p.dataKey === "valAcc");

  return (
    <div className="bg-[#0F1629] border border-[#334155] rounded-2xl p-4 shadow-xl">
      <p className="text-slate-400 text-xs mb-3">Epoch {label}</p>
      {train && (
        <p className="flex justify-between gap-8 text-sm">
          <span className="text-emerald-400">Training Accuracy</span>
          <span className="font-mono font-bold">{train.value}%</span>
        </p>
      )}
      {val && (
        <p className="flex justify-between gap-8 text-sm mt-1">
          <span className="text-blue-400">Validation Accuracy</span>
          <span className="font-mono font-bold">{val.value}%</span>
        </p>
      )}
    </div>
  );
};

export default function AccuracyChart() {
  const [data, setData] = useState<AccuracyPoint[]>(generateInitialData);
  const [range, setRange] = useState<"all" | "50" | "20">("all");

  // Live simulation
  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => {
        const last = prev[prev.length - 1];
        const progress = Math.min(1, last.epoch / 800);

        const newPoint: AccuracyPoint = {
          epoch: last.epoch + 10,
          trainAcc: Math.min(99.7, last.trainAcc + (Math.random() - 0.4) * (1 - progress) * 0.55),
          valAcc: Math.min(98.6, last.valAcc + (Math.random() - 0.45) * (1 - progress) * 0.42),
        };
        return [...prev.slice(-90), newPoint];
      });
    }, 2200);

    return () => clearInterval(interval);
  }, []);

  const displayedData = useMemo(() => {
    if (range === "all") return data;
    if (range === "50") return data.slice(-50);
    return data.slice(-20);
  }, [data, range]);

  const latest = displayedData[displayedData.length - 1];
  const bestValAcc = useMemo(() => Math.max(...data.map(d => d.valAcc)), [data]);
  const generalizationGap = latest ? Number((latest.trainAcc - latest.valAcc).toFixed(2)) : 0;

  const getGapStatus = (gap: number) => {
    if (gap < 1) return { label: "Healthy", color: "text-emerald-400" };
    if (gap < 2) return { label: "Moderate", color: "text-amber-400" };
    return { label: "Warning", color: "text-red-400" };
  };

  const gapStatus = getGapStatus(generalizationGap);

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h2 className="text-2xl font-bold text-white">Accuracy Analysis</h2>
          <p className="text-slate-400">Training vs Validation • Real-time convergence</p>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-4 py-2 rounded-2xl">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            LIVE
          </div>
          <div className="flex gap-2">
            {(["all", "50", "20"] as const).map((r) => (
              <button
                key={r}
                onClick={() => setRange(r)}
                className={`px-5 py-2 text-sm rounded-2xl transition ${
                  range === r ? "bg-violet-600 text-white" : "bg-[#131B2E] text-slate-400 hover:bg-[#1A2338]"
                }`}
              >
                {r === "all" ? "Full" : r === "50" ? "Last 50" : "Last 20"}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="h-[460px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={displayedData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1E2D47" opacity={0.4} />
            <XAxis dataKey="epoch" stroke="#475569" fontSize={12} tickLine={false} />
            <YAxis stroke="#475569" fontSize={12} tickLine={false} domain={[60, 100]} />

            <Tooltip content={<CustomTooltip />} />

            <Legend wrapperStyle={{ color: "#CBD5E1", paddingTop: 20 }} />

            {/* Training Accuracy */}
            <Line
              type="monotone"
              dataKey="trainAcc"
              stroke="#22C55E"
              strokeWidth={3.5}
              dot={false}
              activeDot={{ r: 7, stroke: "#fff", strokeWidth: 2 }}
              name="Training Accuracy"
              isAnimationActive
              animationDuration={800}
            />

            {/* Validation Accuracy */}
            <Line
              type="monotone"
              dataKey="valAcc"
              stroke="#60A5FA"
              strokeWidth={3.5}
              strokeDasharray="6 3"
              dot={false}
              activeDot={{ r: 7, stroke: "#fff", strokeWidth: 2 }}
              name="Validation Accuracy"
              isAnimationActive
              animationDuration={800}
            />

            {/* Best Validation */}
            <ReferenceLine 
              y={bestValAcc} 
              stroke="#A78BFA" 
              strokeDasharray="6 3"
              label={{ value: `Best: ${bestValAcc}%`, position: "topRight", fill: "#A78BFA" }} 
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Summary Stats */}
      {latest && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-10 pt-8 border-t border-[#1E2D47]">
          <div>
            <p className="text-xs text-slate-500">TRAIN ACCURACY</p>
            <p className="text-4xl font-mono text-emerald-400 mt-1">{latest.trainAcc}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">VALIDATION ACCURACY</p>
            <p className="text-4xl font-mono text-blue-400 mt-1">{latest.valAcc}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">BEST VALIDATION</p>
            <p className="text-4xl font-mono text-violet-400 mt-1">{bestValAcc}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">GAP STATUS</p>
            <p className={`text-4xl font-mono mt-1 ${gapStatus.color}`}>
              {gapStatus.label}
            </p>
          </div>
        </div>
      )}

      {generalizationGap > 3 && (
        <div className="mt-6 p-4 bg-amber-500/10 border border-amber-500/30 rounded-2xl text-amber-400 text-sm flex items-center gap-3">
          ⚠️ Moderate generalization gap detected. Consider regularization techniques.
        </div>
      )}
    </div>
  );
}