"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard,Bot,FlaskConical,GitBranch,TrendingUp,Monitor,MessageSquare,Compass,Database,Settings,Atom } from "lucide-react";

const NAV=[
  {label:"Dashboard",         href:"/",                icon:LayoutDashboard},
  {label:"Agents",            href:"/agents",          icon:Bot},
  {label:"Experiments",       href:"/experiments",     icon:FlaskConical},
  {label:"Knowledge Graph",   href:"/knowledge-graph", icon:GitBranch},
  {label:"Evolution (PPO)",   href:"/evolution",       icon:TrendingUp},
  {label:"Monitoring",        href:"/monitoring",      icon:Monitor},
  {label:"Chat with Scientist",href:"/chat",           icon:MessageSquare},
  {label:"Discoveries",       href:"/discoveries",     icon:Compass},
  {label:"Datasets",          href:"/datasets",        icon:Database},
  {label:"Settings",          href:"/settings",        icon:Settings},
];
const STATS=[
  ["Total Experiments","127"],["Total Discoveries","23"],
  ["Hypotheses Generated","342"],["Knowledge Nodes","15,892"],["PPO Iterations","3,512"],
];

export default function Sidebar(){
  const p=usePathname();
  return(
    <aside style={{width:220,minWidth:220,background:"#0F1629",borderRight:"1px solid #1E2D47",display:"flex",flexDirection:"column",height:"100vh",overflow:"hidden"}}>
      {/* Logo */}
      <div style={{display:"flex",alignItems:"center",gap:12,padding:"20px 16px 16px",borderBottom:"1px solid #1E2D47"}}>
        <div style={{width:36,height:36,borderRadius:10,background:"linear-gradient(135deg,#6C5CE7,#a29bfe)",display:"flex",alignItems:"center",justifyContent:"center",flexShrink:0}}>
          <Atom size={18} color="#fff"/>
        </div>
        <div>
          <div style={{fontSize:14,fontWeight:800,color:"#F1F5F9",lineHeight:1}}>AutoLab-X</div>
          <div style={{fontSize:10,color:"#4A5568",marginTop:3}}>Autonomous AI Research Lab</div>
        </div>
      </div>
      {/* Nav */}
      <nav style={{flex:1,overflowY:"auto",padding:"8px 0"}}>
        {NAV.map(({label,href,icon:Icon})=>{
          const active=href==="/"?p==="/":p.startsWith(href);
          return(
            <Link key={label} href={href} style={{textDecoration:"none"}}>
              <div style={{display:"flex",alignItems:"center",gap:10,margin:"1px 8px",padding:"9px 12px",borderRadius:8,fontSize:13,fontWeight:500,cursor:"pointer",transition:"all .15s",color:active?"#a29bfe":"#94A3B8",background:active?"rgba(108,92,231,.18)":"transparent",borderLeft:active?"3px solid #6C5CE7":"3px solid transparent"}}>
                <Icon size={15} style={{flexShrink:0}}/><span>{label}</span>
              </div>
            </Link>
          );
        })}
      </nav>
      {/* Lab Status */}
      <div style={{padding:"10px 16px",borderTop:"1px solid #1E2D47"}}>
        <div style={{fontSize:10,color:"#4A5568",fontWeight:700,textTransform:"uppercase",letterSpacing:"0.07em",marginBottom:6}}>LAB STATUS</div>
        <div style={{display:"flex",alignItems:"center",gap:6}}>
          <span style={{width:8,height:8,borderRadius:"50%",background:"#00B894",display:"inline-block",boxShadow:"0 0 6px #00B894"}}/>
          <span style={{fontSize:12,color:"#00B894",fontWeight:600}}>All Systems Operational</span>
        </div>
        <svg width="170" height="18" style={{marginTop:6,opacity:.6}}>
          <polyline points="0,10 12,6 24,12 36,4 48,9 60,4 72,10 84,6 96,11 108,7 120,5 132,10 144,6 156,9 170,7"
            fill="none" stroke="#00B894" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
        </svg>
      </div>
      {/* Quick Actions */}
      <div style={{padding:"10px 16px",borderTop:"1px solid #1E2D47"}}>
        <div style={{fontSize:10,color:"#4A5568",fontWeight:700,textTransform:"uppercase",letterSpacing:"0.07em",marginBottom:8}}>QUICK ACTIONS</div>
        <Link href="/experiments" style={{textDecoration:"none"}}>
          <button style={{width:"100%",display:"flex",alignItems:"center",gap:8,padding:"8px 12px",borderRadius:8,background:"#6C5CE7",color:"#fff",fontSize:12,fontWeight:700,border:"none",cursor:"pointer",marginBottom:4}}>
            <span style={{fontSize:16,lineHeight:1}}>+</span> New Experiment
          </button>
        </Link>
        {[["⬆","Upload Dataset"],["▷","Run Evolution"],["⊕","Add Knowledge"]].map(([ic,lb])=>(
          <button key={lb} style={{width:"100%",display:"flex",alignItems:"center",gap:8,padding:"7px 12px",borderRadius:8,background:"transparent",color:"#94A3B8",fontSize:12,fontWeight:500,border:"none",cursor:"pointer",marginBottom:2}}>
            <span style={{fontSize:11,width:14,textAlign:"center"}}>{ic}</span>{lb}
          </button>
        ))}
      </div>
      {/* Stats */}
      <div style={{padding:"10px 16px",borderTop:"1px solid #1E2D47"}}>
        {STATS.map(([l,v])=>(
          <div key={l} style={{display:"flex",justifyContent:"space-between",marginBottom:5}}>
            <span style={{fontSize:11,color:"#4A5568"}}>{l}</span>
            <span style={{fontSize:11,fontWeight:700,color:"#F1F5F9"}}>{v}</span>
          </div>
        ))}
      </div>
      {/* Footer */}
      <div style={{padding:"10px 16px",borderTop:"1px solid #1E2D47",display:"flex",alignItems:"center",gap:8}}>
        <div style={{width:28,height:28,borderRadius:"50%",background:"rgba(108,92,231,.2)",border:"1px solid rgba(108,92,231,.3)",display:"flex",alignItems:"center",justifyContent:"center",flexShrink:0}}>
          <Atom size={13} color="#a29bfe"/>
        </div>
        <div>
          <div style={{fontSize:11,color:"#94A3B8",fontWeight:600}}>AutoLab-X v1.0.0</div>
          <div style={{fontSize:10,color:"#4A5568"}}>© 2026 AutoLab-X Labs</div>
        </div>
      </div>
    </aside>
  );
}
