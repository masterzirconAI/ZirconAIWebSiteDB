"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Activity, AlertTriangle, AppWindow, ArrowUpRight, BellRing, BriefcaseBusiness, Bot, CheckSquare, ClipboardList, FileCheck, Flag, GitBranch, LayoutDashboard, LogOut, MessageSquare, Settings, ShieldCheck, Wrench } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

type Organization={id:string;name:string;slug:string;status:string;role:string};
type Collection={items:Record<string,unknown>[]};
const modules=[{name:"Victor AI",path:"victor",icon:Bot},{name:"Projets",path:"projects",icon:BriefcaseBusiness},{name:"Applications",path:"applications",icon:AppWindow},{name:"Incidents",path:"incidents",icon:AlertTriangle},{name:"Demandes de service",path:"service-requests",icon:MessageSquare},{name:"Tâches",path:"tasks",icon:CheckSquare},{name:"Jalons",path:"milestones",icon:Flag},{name:"Livrables",path:"deliverables",icon:FileCheck},{name:"Décisions",path:"decisions",icon:GitBranch},{name:"Contacts CRM",path:"crm-contacts",icon:ClipboardList},{name:"Opportunités CRM",path:"crm-opportunities",icon:BriefcaseBusiness},{name:"Supervision",path:"monitoring-events",icon:Activity},{name:"Maintenance",path:"maintenance-plans",icon:Wrench},{name:"Règles d’alerte",path:"alert-rules",icon:BellRing},{name:"Approbations",path:"approval-requests",icon:ShieldCheck},{name:"Exécutions IA",path:"ai-agent-runs",icon:Bot},{name:"Approbations IA",path:"ai-approval-requests",icon:ShieldCheck}];

export default function DashboardPage(){
 const router=useRouter(); const [email,setEmail]=useState(""); const [orgs,setOrgs]=useState<Organization[]>([]);
 const [counts,setCounts]=useState<Record<string,number>>({});
 const [busy,setBusy]=useState(true); const [error,setError]=useState("");
 useEffect(()=>{let active=true;(async()=>{
  try{
   const supabase=createClient();const {data:{session},error:authError}=await supabase.auth.getSession();
   if(authError||!session){router.replace("/login");return;}
   if(!active)return;setEmail(session.user.email??"");
   const base="/api/backend";
   const headers={Authorization:`Bearer ${session.access_token}`,Accept:"application/json"};
   const response=await fetch(`${base}/api/v1/organizations/`,{headers,cache:"no-store"});
   if(!response.ok)throw new Error(response.status===503?"L'API Django ou Supabase n'est pas encore configurée.":`Erreur API organisations (${response.status}).`);
   const payload=await response.json();const rows:Organization[]=payload.items||[];
   if(!active)return;setOrgs(rows);
   if(rows.length){const orgId=rows[0].id;
    const entries=await Promise.all(modules.map(async m=>{try{const r=await fetch(`${base}/api/v1/organizations/${encodeURIComponent(orgId)}/${m.path}/?limit=100`,{headers,cache:"no-store"});if(!r.ok)return [m.path,0] as const;const data:Collection=await r.json();return [m.path,data.items?.length??0] as const;}catch{return [m.path,0] as const;}}));
    if(active)setCounts(Object.fromEntries(entries));
   }
  }catch(e){if(active)setError(e instanceof Error?e.message:"Impossible de charger les données.");}
  finally{if(active)setBusy(false);}
 })();return()=>{active=false;};},[router]);
 async function signOut(){const supabase=createClient();await supabase.auth.signOut();router.replace("/login");router.refresh();}
 const totalProjects=counts.projects??0,totalApps=counts.applications??0,totalIncidents=counts.incidents??0;
 return <div className="shell"><header className="topbar"><Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link><div style={{display:"flex",alignItems:"center",gap:12}}><span className="user-pill">{email||"Session utilisateur"}</span><button className="btn btn-ghost" onClick={signOut}><LogOut size={15}/> Déconnexion</button></div></header>
 <div className="dashboard"><aside className="sidebar"><div className="side-label">Workspace</div><Link href="/dashboard" className="side-link active"><LayoutDashboard size={17}/> Vue d'ensemble</Link><div className="side-label" style={{marginTop:18}}>Assistant</div><Link href="/dashboard/victor" className="side-link"><Bot size={16}/>Victor AI</Link><div className="side-label" style={{marginTop:18}}>Opérations</div>{modules.filter(m=>m.path!=="victor").map(m=><Link href={`/dashboard/${m.path}`} className="side-link" key={m.path}><m.icon size={16}/>{m.name}</Link>)}<div className="side-label" style={{marginTop:18}}>Configuration</div><div className="side-link"><Settings size={16}/> Paramètres</div></aside>
 <main className="main"><div className="main-head"><div><div className="eyebrow">Workspace / Overview</div><h1>Vue d'ensemble</h1><p>Bienvenue dans votre espace de pilotage ZirconAI.</p></div><span className="tag">Données en direct · API</span></div>
 {error&&<div className="message error">{error} Vérifiez les variables d'environnement et la disponibilité de l'API.</div>}
 {busy?<div className="loading">Chargement de vos organisations et de vos données…</div>:<>
 <section className="stats"><div className="stat-card"><small>Organisations</small><strong>{orgs.length}</strong><span>Espaces auxquels vous êtes rattaché</span></div><div className="stat-card"><small>Projets</small><strong>{totalProjects}</strong><span>Résultats accessibles</span></div><div className="stat-card"><small>Applications</small><strong>{totalApps}</strong><span>Résultats accessibles</span></div><div className="stat-card"><small>Incidents</small><strong>{totalIncidents}</strong><span>Résultats accessibles</span></div></section>
 <section className="content-grid"><article className="data-card"><h3>Mes organisations</h3><p className="muted">Espaces associés à votre compte Supabase.</p><div className="org-list">{orgs.length?orgs.map(o=><div className="org-row" key={o.id}><div><strong>{o.name||"Organisation"}</strong><div className="muted">{o.slug||o.id}</div></div><span className="tag">{o.role}</span></div>):<div className="empty">Aucune organisation n'est encore associée à ce compte. Un administrateur doit vous ajouter dans les adhésions de l'organisation.</div>}</div></article>
 <article className="data-card"><h3>Modules de la plateforme</h3><p className="muted">État de la connexion aux collections.</p><div className="module-list">{modules.map(m=><div className="module-row" key={m.path}><m.icon size={16}/><span style={{flex:1}}>{m.name}</span><span className="muted">{counts[m.path]??"—"}</span><ArrowUpRight size={14}/></div>)}</div></article></section>
 <div className="muted" style={{marginTop:18}}>Les compteurs affichent les lignes renvoyées par l'API (maximum 100 par collection). Les droits sont appliqués par Supabase RLS. Les modules sont actuellement en lecture seule.</div>
 </>}
 </main></div></div>;
}
