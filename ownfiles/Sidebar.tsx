
"use client";

// AutoLab-X Professional Sidebar Template
// NOTE: This is a starter production-ready skeleton.
// Customize routes and backend stats later.

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,Bot,FlaskConical,GitBranch,TrendingUp,
  Monitor,MessageSquare,Compass,Database,Settings,
  Atom,Activity,Plus,Upload,Play
} from "lucide-react";

const NAV = [
 {label:"Dashboard",href:"/",icon:LayoutDashboard},
 {label:"Agents",href:"/agents",icon:Bot},
 {label:"Experiments",href:"/experiments",icon:FlaskConical},
 {label:"Knowledge Graph",href:"/knowledge-graph",icon:GitBranch},
 {label:"Evolution (PPO)",href:"/evolution",icon:TrendingUp},
 {label:"Monitoring",href:"/monitoring",icon:Monitor},
 {label:"AI Scientist Chat",href:"/chat",icon:MessageSquare},
 {label:"Discoveries",href:"/discoveries",icon:Compass},
 {label:"Datasets",href:"/datasets",icon:Database},
 {label:"Settings",href:"/settings",icon:Settings},
];

export default function Sidebar(){
 const path=usePathname();
 return(
 <aside className="w-64 h-screen bg-[#0F1629] border-r border-[#1E2D47] flex flex-col">
   <div className="p-5 border-b border-[#1E2D47] flex items-center gap-3">
      <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-600 to-indigo-400 flex items-center justify-center">
        <Atom className="text-white w-5 h-5"/>
      </div>
      <div>
        <h1 className="text-white font-bold">AutoLab-X</h1>
        <p className="text-xs text-slate-400">Autonomous AI Research Lab</p>
      </div>
   </div>

   <nav className="flex-1 overflow-y-auto p-3 space-y-1">
    {NAV.map(({label,href,icon:Icon})=>{
      const active=href==="/"?path==="/":path.startsWith(href);
      return(
      <Link key={href} href={href}
      className={`flex items-center gap-3 rounded-lg px-3 py-2 transition-all ${
      active
      ?"bg-violet-600/20 text-violet-300 border-l-4 border-violet-500"
      :"text-slate-400 hover:bg-slate-800 hover:text-white"
      }`}>
        <Icon className="w-4 h-4"/>
        <span>{label}</span>
      </Link>);
    })}
   </nav>

   <div className="p-4 border-t border-[#1E2D47]">
      <h3 className="text-xs text-slate-500 mb-2">QUICK ACTIONS</h3>
      <button className="w-full mb-2 rounded-lg bg-violet-600 text-white p-2 flex items-center justify-center gap-2"><Plus size={16}/>New Experiment</button>
      <button className="w-full mb-2 rounded-lg bg-slate-800 text-slate-300 p-2 flex items-center justify-center gap-2"><Upload size={16}/>Upload Dataset</button>
      <button className="w-full rounded-lg bg-slate-800 text-slate-300 p-2 flex items-center justify-center gap-2"><Play size={16}/>Run Evolution</button>
   </div>

   <div className="p-4 border-t border-[#1E2D47]">
      <div className="flex items-center gap-2 text-emerald-400">
         <Activity className="w-4 h-4"/>
         <span className="text-sm font-semibold">All Systems Operational</span>
      </div>
      <div className="mt-3 text-xs text-slate-400">AutoLab-X v1.0.0</div>
   </div>
 </aside>);
}
