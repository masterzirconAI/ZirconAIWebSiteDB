"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, RefreshCw } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

const modules: Record<string,{title:string;description:string;columns:string[]}> = {
  applications:{title:"Applications",description:"Portefeuille des applications de l'organisation.",columns:["name","ownership_type","criticality","status","created_at"]},
  incidents:{title:"Incidents",description:"Incidents et suivi de leur résolution.",columns:["title","severity","status","detected_at","resolved_at"]},
  "service-requests":{title:"Demandes de service",description:"Demandes, changements et problèmes déclarés.",columns:["reference","title","request_type","priority","status","created_at"]},
  tasks:{title:"Tâches",description:"Tâches rattachées aux projets de l'organisation.",columns:["title","status","priority","due_date","created_at"]},
  "crm/contacts":{title:"Contacts CRM",description:"Contacts et entreprises suivis dans le CRM.",columns:["company_name","first_name","last_name","email","lifecycle_status"]},
  "monitoring/events":{title:"Supervision",description:"Événements de supervision remontés par les ressources.",columns:["event_type","severity","title","source","occurred_at"]},
  "maintenance/plans":{title:"Maintenance",description:"Plans de maintenance des applications.",columns:["title","maintenance_type","cadence","status","next_due_at"]}
};
const labels:Record<string,string>={name:"Nom",ownership_type:"Type",criticality:"Criticité",status:"Statut",created_at:"Créé le",title:"Titre",severity:"Sévérité",detected_at:"Détecté le",resolved_at:"Résolu le",reference:"Référence",request_type:"Type",priority:"Priorité",due_date:"Échéance",company_name:"Entreprise",first_name:"Prénom",last_name:"Nom",email:"E-mail",lifecycle_status:"Cycle de vie",event_type:"Événement",source:"Source",occurred_at:"Date",maintenance_type:"Maintenance",cadence:"Fréquence",next_due_at:"Prochaine échéance"};
function format(value:unknown){if(value===null||value===undefined||value==="")return "—";if(typeof value==="string"&&/^\d{4}-\d\d-\d\dT/.test(value)){const date=new Date(value);return Number.isNaN(date.getTime())?value:date.toLocaleString("fr-FR");}if(typeof value==="object")return JSON.stringify(value);return String(value);}

export default function ModulePage(){
 const params=useParams<{module:string[]}>();const key=(params.module??[]).join("/");
 const config=modules[key];const router=useRouter();
 const [email,setEmail]=useState("");const [orgId,setOrgId]=useState("");const [rows,setRows]=useState<Record<string,unknown>[]>([]);
 const [busy,setBusy]=useState(true);const [error,setError]=useState("");
 useEffect(()=>{let active=true;(async()=>{try{
   const supabase=createClient();const {data:{session},error:authError}=await supabase.auth.getSession();
   if(authError||!session){router.replace("/login");return;}if(!active)return;setEmail(session.user.email??"");
   const orgResponse=await fetch("/api/backend/api/v1/organizations/",{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});
   if(!orgResponse.ok)throw new Error(`Chargement des organisations impossible (${orgResponse.status}).`);
   const orgPayload=await orgResponse.json();const organizationId=orgPayload.results?.[0]?.organization_id??"";
   if(!active)return;setOrgId(organizationId);
   if(!organizationId){setRows([]);return;}
   const response=await fetch(`/api/backend/api/v1/${key}/?organization_id=${encodeURIComponent(organizationId)}`,{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});
   if(!response.ok)throw new Error(`Chargement impossible (${response.status}).`);
   const payload=await response.json();if(active)setRows(Array.isArray(payload.results)?payload.results:[]);
  }catch(e){if(active)setError(e instanceof Error?e.message:"Erreur inattendue.");}finally{if(active)setBusy(false);}})();return()=>{active=false;};},[key,router]);
 const columns=config?.columns??[];const count=useMemo(()=>rows.length, [rows]);
 async function refresh(){setBusy(true);setError("");try{const supabase=createClient();const {data:{session}}=await supabase.auth.getSession();if(!session){router.replace("/login");return;}const orgResponse=await fetch("/api/backend/api/v1/organizations/",{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});if(!orgResponse.ok)throw new Error("Impossible de charger l'organisation.");const orgPayload=await orgResponse.json();const id=orgPayload.results?.[0]?.organization_id??"";if(!id){setRows([]);return;}const response=await fetch(`/api/backend/api/v1/${key}/?organization_id=${encodeURIComponent(id)}`,{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});if(!response.ok)throw new Error(`Chargement impossible (${response.status}).`);const payload=await response.json();setRows(Array.isArray(payload.results)?payload.results:[]);}catch(e){setError(e instanceof Error?e.message:"Erreur inattendue.");}finally{setBusy(false);}}
 if(!config)return <main className="main"><h1>Module introuvable</h1><Link href="/dashboard">Retour au dashboard</Link></main>;
 return <div className="shell"><header className="topbar"><Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link><span className="user-pill">{email||"Session utilisateur"}</span></header>
 <main className="main" style={{maxWidth:1250,margin:"0 auto",width:"100%"}}>
 <div className="main-head"><div><Link href="/dashboard" className="muted" style={{display:"inline-flex",alignItems:"center",gap:7,marginBottom:12}}><ArrowLeft size={14}/> Retour au dashboard</Link><div className="eyebrow">Workspace / Operations</div><h1>{config.title}</h1><p>{config.description}</p></div><span className="tag">Lecture seule · RLS activé</span></div>
 {error&&<div className="message error">{error}</div>}
 <section className="stats" style={{gridTemplateColumns:"minmax(180px,260px)"}}><div className="stat-card"><small>Enregistrements visibles</small><strong>{count}</strong><span>Selon les droits de votre organisation</span></div></section>
 <section className="data-card" style={{marginTop:18}}><div style={{display:"flex",justifyContent:"space-between",alignItems:"center",gap:12,marginBottom:16}}><div><h3>{config.title}</h3><p className="muted">Données de l'organisation sélectionnée.</p></div><button className="btn btn-ghost" onClick={refresh} disabled={busy}><RefreshCw size={15}/> Actualiser</button></div>
 {busy?<div className="loading">Chargement…</div>:!orgId?<div className="empty">Aucune organisation n'est associée à ce compte.</div>:rows.length===0?<div className="empty">Aucun enregistrement disponible.</div>:<div style={{overflowX:"auto"}}><table style={{width:"100%",borderCollapse:"collapse",fontSize:13,minWidth:650}}><thead><tr style={{textAlign:"left",color:"var(--muted)",borderBottom:"1px solid var(--line)"}}>{columns.map(column=><th key={column} style={{padding:12}}>{labels[column]??column}</th>)}</tr></thead><tbody>{rows.map((row,index)=><tr key={String(row.id??index)} style={{borderBottom:"1px solid rgba(145,162,186,.1)"}}>{columns.map(column=><td key={column} style={{padding:12,maxWidth:300,overflowWrap:"anywhere"}}>{format(row[column])}</td>)}</tr>)}</tbody></table></div>}
 <p className="muted" style={{marginTop:15}}>Maximum 100 enregistrements renvoyés par l'API. Consultation uniquement : aucune modification n'est autorisée par les politiques RLS actuelles.</p></section>
 </main></div>;
}
