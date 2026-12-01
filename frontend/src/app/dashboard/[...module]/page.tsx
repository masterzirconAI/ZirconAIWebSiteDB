"use client";

import Link from "next/link";
import { type FormEvent, useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, RefreshCw } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

const modules: Record<string,{title:string;description:string;columns:string[]}> = {
  applications:{title:"Applications",description:"Portefeuille des applications de l'organisation.",columns:["name","ownership_type","criticality","status","created_at"]},
  incidents:{title:"Incidents",description:"Incidents et suivi de leur résolution.",columns:["title","severity","status","detected_at","resolved_at"]},
  "service-requests":{title:"Demandes de service",description:"Demandes, changements et problèmes déclarés.",columns:["reference","title","request_type","priority","status","created_at"]},
  tasks:{title:"Tâches",description:"Tâches et activités rattachées aux projets.",columns:["title","status","priority","assigned_to","due_at","created_at"]},
  milestones:{title:"Jalons",description:"Jalons et échéances des projets.",columns:["name","description","due_date","status"]},
  deliverables:{title:"Livrables",description:"Livrables produits et état de validation.",columns:["title","deliverable_type","status","version","approved_at"]},
  decisions:{title:"Décisions",description:"Décisions projet et éléments de justification.",columns:["title","decision","rationale","decided_by","decided_at"]},

  "crm-contacts":{title:"Contacts CRM",description:"Contacts et entreprises suivis dans le CRM.",columns:["company_name","first_name","last_name","email","lifecycle_status"]},
  "crm-opportunities":{title:"Opportunités CRM",description:"Pipeline commercial et opportunités suivies.",columns:["name","stage","amount","currency","expected_close_date"]},
  "monitoring-events":{title:"Supervision",description:"Événements de supervision remontés par les ressources.",columns:["event_type","severity","title","source","occurred_at"]},
  "maintenance-plans":{title:"Maintenance",description:"Plans de maintenance des applications.",columns:["title","maintenance_type","cadence","status","next_due_at"]},
  "alert-rules":{title:"Règles d’alerte",description:"Règles de détection et d'escalade des événements monitoring.",columns:["name","resource_type","severity","condition","enabled","created_at"]},
  "approval-requests":{title:"Approbations",description:"Demandes d'approbation et décisions associées.",columns:["action_type","status","requested_by","approver_id","decided_at"]},
  "ai-agent-runs":{title:"Exécutions IA",description:"Historique des exécutions d'agents et consommation.",columns:["agent_name","provider","model","task_type","status","tokens_input","tokens_output","cost_amount","cost_currency","started_at"]},
  "ai-approval-requests":{title:"Approbations IA",description:"Actions proposées par les agents et soumises à validation humaine.",columns:["operation","proposed_action","status","requested_by","approver_id","decided_at","decision_reason"]}
};
const labels:Record<string,string>={resource_type:"Type de ressource",enabled:"Activée",agent_name:"Agent",provider:"Fournisseur",model:"Modèle",task_type:"Type de tâche",tokens_input:"Tokens entrée",tokens_output:"Tokens sortie",cost_amount:"Coût",cost_currency:"Devise",operation:"Opération",action_type:"Type d’action",assigned_to:"Assigné à",name:"Nom",ownership_type:"Type",criticality:"Criticité",status:"Statut",created_at:"Créé le",due_date:"Échéance",version:"Version",approved_at:"Approuvé le",decided_by:"Décidé par",decided_at:"Décidé le",expected_close_date:"Clôture prévue",amount:"Montant",stage:"Étape",title:"Titre",severity:"Sévérité",detected_at:"Détecté le",resolved_at:"Résolu le",reference:"Référence",request_type:"Type",priority:"Priorité",due_at:"Échéance",company_name:"Entreprise",first_name:"Prénom",last_name:"Nom",email:"E-mail",lifecycle_status:"Cycle de vie",event_type:"Événement",source:"Source",occurred_at:"Date",maintenance_type:"Maintenance",cadence:"Fréquence",next_due_at:"Prochaine échéance"};
function format(value:unknown){if(value===null||value===undefined||value==="")return "—";if(typeof value==="string"&&/^\d{4}-\d\d-\d\dT/.test(value)){const date=new Date(value);return Number.isNaN(date.getTime())?value:date.toLocaleString("fr-FR");}if(typeof value==="object")return JSON.stringify(value);return String(value);}

export default function ModulePage(){
 const params=useParams<{module:string[]}>();const key=(params.module??[]).join("/");
 const config=modules[key];const router=useRouter();
 const [email,setEmail]=useState("");const [orgId,setOrgId]=useState("");const [orgRole,setOrgRole]=useState("");const [rows,setRows]=useState<Record<string,unknown>[]>([]);
 const [createOpen,setCreateOpen]=useState(false);const [createBusy,setCreateBusy]=useState(false);const [updatingIncidentId,setUpdatingIncidentId]=useState("");const [updatingApprovalId,setUpdatingApprovalId]=useState("");const [decisionReason,setDecisionReason]=useState("");const [updatingTaskId,setUpdatingTaskId]=useState("");
 const [ruleName,setRuleName]=useState("");const [ruleResourceType,setRuleResourceType]=useState("server");
 const [ruleSeverity,setRuleSeverity]=useState("critical");const [ruleEventType,setRuleEventType]=useState("");
 const [ruleSource,setRuleSource]=useState("");const [ruleTitleContains,setRuleTitleContains]=useState("");const [ruleMinSeverity,setRuleMinSeverity]=useState("critical");
 const [projects,setProjects]=useState<{id:string;code:string;name:string}[]>([]);
 const [taskCreateOpen,setTaskCreateOpen]=useState(false);const [taskProjectId,setTaskProjectId]=useState("");
 const [taskTitle,setTaskTitle]=useState("");const [taskDescription,setTaskDescription]=useState("");
 const [taskPriority,setTaskPriority]=useState("medium");const [taskDueAt,setTaskDueAt]=useState("");
 const [busy,setBusy]=useState(true);const [error,setError]=useState("");
 useEffect(()=>{let active=true;(async()=>{try{
   const supabase=createClient();const {data:{session},error:authError}=await supabase.auth.getSession();
   if(authError||!session){router.replace("/login");return;}if(!active)return;setEmail(session.user.email??"");
   const orgResponse=await fetch("/api/backend/api/v1/organizations/",{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});
   if(!orgResponse.ok)throw new Error(`Chargement des organisations impossible (${orgResponse.status}).`);
   const orgPayload=await orgResponse.json();const organization=orgPayload.items?.[0];const organizationId=organization?.id??"";
   if(!active)return;setOrgId(organizationId);setOrgRole(organization?.role??"");
   if(!organizationId){setRows([]);return;}
   if(key==="tasks"){
    const projectResponse=await fetch("/api/backend/api/v1/organizations/"+encodeURIComponent(organizationId)+"/projects/?limit=100",{headers:{Authorization:"Bearer "+session.access_token},cache:"no-store"});
    if(!projectResponse.ok)throw new Error("Impossible de charger les projets pour les tâches.");
    const projectPayload=await projectResponse.json();const projectRows=Array.isArray(projectPayload.items)?projectPayload.items:[];
    if(active){setProjects(projectRows);setTaskProjectId(current=>current||projectRows[0]?.id||"");}
   }
   const response=await fetch(`/api/backend/api/v1/organizations/${encodeURIComponent(organizationId)}/${key}/?limit=100`,{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});
   if(!response.ok)throw new Error(`Chargement impossible (${response.status}).`);
   const payload=await response.json();if(active)setRows(Array.isArray(payload.items)?payload.items:[]);
  }catch(e){if(active)setError(e instanceof Error?e.message:"Erreur inattendue.");}finally{if(active)setBusy(false);}})();return()=>{active=false;};},[key,router]);
 const columns=config?.columns??[];const count=useMemo(()=>rows.length, [rows]);
 const canManageRules=key==="alert-rules"&&["owner","pilot","admin","tech_lead"].includes(orgRole);
 const canUpdateIncidents=key==="incidents"&&["owner","pilot","admin","tech_lead","support"].includes(orgRole);
 const canDecideAI=key==="ai-approval-requests"&&["owner","pilot","admin","tech_lead"].includes(orgRole);
 const canManageTasks=key==="tasks"&&["owner","pilot","admin","project_manager","tech_lead"].includes(orgRole);
 const canUpdateTasks=canManageTasks;
 async function decideAIApproval(approvalId:string,status:"approved"|"rejected"){
  setUpdatingApprovalId(approvalId);setError("");
  try{const {data:{session}}=await createClient().auth.getSession();if(!session){router.replace("/login");return;}
   const response=await fetch("/api/backend/api/v1/organizations/"+encodeURIComponent(orgId)+"/ai-approval-requests/",{method:"PATCH",headers:{Authorization:"Bearer "+session.access_token,"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({approval_id:approvalId,status,decision_reason:decisionReason})});
   const payload=await response.json().catch(()=>({}));if(!response.ok)throw new Error(payload.detail||payload.status||"Décision impossible ("+response.status+").");
   setRows(current=>current.map(row=>String(row.id)===approvalId?{...row,...payload}:row));setDecisionReason("");
  }catch(e){setError(e instanceof Error?e.message:"Décision impossible.");}
  finally{setUpdatingApprovalId("");}
 }
 async function updateIncidentStatus(incidentId:string,status:string){
  setUpdatingIncidentId(incidentId);setError("");
  try{const {data:{session}}=await createClient().auth.getSession();if(!session){router.replace("/login");return;}
   const response=await fetch("/api/backend/api/v1/organizations/"+encodeURIComponent(orgId)+"/incidents/",{method:"PATCH",headers:{Authorization:"Bearer "+session.access_token,"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({incident_id:incidentId,status})});
   const payload=await response.json().catch(()=>({}));if(!response.ok)throw new Error(payload.detail||payload.status||"Mise à jour impossible ("+response.status+").");
   setRows(current=>current.map(row=>String(row.id)===incidentId?{...row,...payload}:row));
  }catch(e){setError(e instanceof Error?e.message:"Mise à jour de l’incident impossible.");}
  finally{setUpdatingIncidentId("");}
 }
 async function submitTask(event:FormEvent<HTMLFormElement>){
  event.preventDefault();if(!orgId||!taskProjectId)return;setCreateBusy(true);setError("");
  try{
   const {data:{session}}=await createClient().auth.getSession();if(!session){router.replace("/login");return;}
   const response=await fetch("/api/backend/api/v1/organizations/"+encodeURIComponent(orgId)+"/tasks/",{
    method:"POST",headers:{Authorization:"Bearer "+session.access_token,"Content-Type":"application/json",Accept:"application/json"},
    body:JSON.stringify({project_id:taskProjectId,title:taskTitle,description:taskDescription,priority:taskPriority,due_at:taskDueAt||null})
   });
   const payload=await response.json().catch(()=>({}));if(!response.ok)throw new Error(payload.detail||payload.title||payload.project_id||"Création de la tâche impossible ("+response.status+").");
   setRows(current=>[payload,...current]);setTaskTitle("");setTaskDescription("");setTaskDueAt("");setTaskCreateOpen(false);
  }catch(e){setError(e instanceof Error?e.message:"Création de la tâche impossible.");}
  finally{setCreateBusy(false);}
 }
 async function updateTaskStatus(taskId:string,status:string){
  setUpdatingTaskId(taskId);setError("");
  try{
   const {data:{session}}=await createClient().auth.getSession();if(!session){router.replace("/login");return;}
   const response=await fetch("/api/backend/api/v1/organizations/"+encodeURIComponent(orgId)+"/tasks/",{
    method:"PATCH",headers:{Authorization:"Bearer "+session.access_token,"Content-Type":"application/json",Accept:"application/json"},
    body:JSON.stringify({task_id:taskId,status})
   });
   const payload=await response.json().catch(()=>({}));if(!response.ok)throw new Error(payload.detail||payload.status||"Mise à jour impossible ("+response.status+").");
   setRows(current=>current.map(row=>String(row.id)===taskId?{...row,...payload}:row));
  }catch(e){setError(e instanceof Error?e.message:"Mise à jour de la tâche impossible.");}
  finally{setUpdatingTaskId("");}
 }
 async function submitAlertRule(event:FormEvent<HTMLFormElement>){
  event.preventDefault();if(!orgId)return;setCreateBusy(true);setError("");
  const condition:Record<string,string>={};
  if(ruleEventType.trim())condition.event_type=ruleEventType.trim();
  if(ruleSource.trim())condition.source=ruleSource.trim();
  if(ruleTitleContains.trim())condition.title_contains=ruleTitleContains.trim();
  if(ruleMinSeverity)condition.severity_at_least=ruleMinSeverity;
  try{
   const {data:{session}}=await createClient().auth.getSession();if(!session){router.replace("/login");return;}
   const response=await fetch("/api/backend/api/v1/organizations/"+encodeURIComponent(orgId)+"/alert-rules/",{
    method:"POST",headers:{Authorization:"Bearer "+session.access_token,"Content-Type":"application/json",Accept:"application/json"},
    body:JSON.stringify({name:ruleName,resource_type:ruleResourceType||null,severity:ruleSeverity,condition,enabled:true})
   });
   const payload=await response.json().catch(()=>({}));
   if(!response.ok)throw new Error(payload.detail||payload.condition||payload.name||"Création de la règle impossible ("+response.status+").");
   setRows(current=>[payload,...current]);setRuleName("");setRuleEventType("");setRuleSource("");setRuleTitleContains("");setCreateOpen(false);
  }catch(e){setError(e instanceof Error?e.message:"Création de la règle impossible.");}
  finally{setCreateBusy(false);}
 }
 async function refresh(){setBusy(true);setError("");try{const supabase=createClient();const {data:{session}}=await supabase.auth.getSession();if(!session){router.replace("/login");return;}const orgResponse=await fetch("/api/backend/api/v1/organizations/",{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});if(!orgResponse.ok)throw new Error("Impossible de charger l'organisation.");const orgPayload=await orgResponse.json();const id=orgPayload.items?.[0]?.id??"";if(!id){setRows([]);return;}const response=await fetch(`/api/backend/api/v1/organizations/${encodeURIComponent(id)}/${key}/?limit=100`,{headers:{Authorization:`Bearer ${session.access_token}`},cache:"no-store"});if(!response.ok)throw new Error(`Chargement impossible (${response.status}).`);const payload=await response.json();setRows(Array.isArray(payload.items)?payload.items:[]);}catch(e){setError(e instanceof Error?e.message:"Erreur inattendue.");}finally{setBusy(false);}}
 if(!config)return <main className="main"><h1>Module introuvable</h1><Link href="/dashboard">Retour au dashboard</Link></main>;
 return <div className="shell"><header className="topbar"><Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link><span className="user-pill">{email||"Session utilisateur"}</span></header>
 <main className="main" style={{maxWidth:1250,margin:"0 auto",width:"100%"}}>
 <div className="main-head"><div><Link href="/dashboard" className="muted" style={{display:"inline-flex",alignItems:"center",gap:7,marginBottom:12}}><ArrowLeft size={14}/> Retour au dashboard</Link><div className="eyebrow">Workspace / Operations</div><h1>{config.title}</h1><p>{config.description}</p></div><span className="tag">Accès contrôlé</span></div>
 {error&&<div className="message error">{error}</div>}
 <section className="stats" style={{gridTemplateColumns:"minmax(180px,260px)"}}><div className="stat-card"><small>Enregistrements visibles</small><strong>{count}</strong><span>Selon les droits de votre organisation</span></div></section>
 <section className="data-card" style={{marginTop:18}}><div style={{display:"flex",justifyContent:"space-between",alignItems:"center",gap:12,marginBottom:16}}><div><h3>{config.title}</h3><p className="muted">Données de l'organisation sélectionnée.</p></div><div style={{display:"flex",gap:8}}>{canManageTasks&&<button className="btn btn-primary" onClick={()=>setTaskCreateOpen(value=>!value)}>＋ Nouvelle tâche</button>}{canManageRules&&<button className="btn btn-primary" onClick={()=>setCreateOpen(value=>!value)}>＋ Nouvelle règle</button>}<button className="btn btn-ghost" onClick={refresh} disabled={busy}><RefreshCw size={15}/> Actualiser</button></div></div>
 {createOpen&&canManageRules&&<form onSubmit={submitAlertRule} className="data-card" style={{marginBottom:16}}>
  <h3>Créer une règle d’alerte</h3><p className="muted">Une règle error ou critical peut générer automatiquement un incident lors de l’ingestion d’un événement correspondant.</p>
  <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(180px,1fr))",gap:12,marginTop:14}}>
   <label className="muted">Nom<input required maxLength={160} value={ruleName} onChange={e=>setRuleName(e.target.value)} placeholder="CPU critique" style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>
   <label className="muted">Type de ressource<select value={ruleResourceType} onChange={e=>setRuleResourceType(e.target.value)} style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,background:"#0b1422",color:"var(--text)",border:"1px solid var(--line)"}}>{["server","vm","container","database","api","application","network","other"].map(value=><option key={value} value={value}>{value}</option>)}</select></label>
   <label className="muted">Sévérité de la règle<select value={ruleSeverity} onChange={e=>setRuleSeverity(e.target.value)} style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,background:"#0b1422",color:"var(--text)",border:"1px solid var(--line)"}}>{["info","warning","error","critical"].map(value=><option key={value} value={value}>{value}</option>)}</select></label>
   <label className="muted">Seuil minimal<select value={ruleMinSeverity} onChange={e=>setRuleMinSeverity(e.target.value)} style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,background:"#0b1422",color:"var(--text)",border:"1px solid var(--line)"}}>{["info","warning","error","critical"].map(value=><option key={value} value={value}>{value}</option>)}</select></label>
   <label className="muted">Type d’événement<input value={ruleEventType} onChange={e=>setRuleEventType(e.target.value)} placeholder="cpu_high" style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>
   <label className="muted">Source<input value={ruleSource} onChange={e=>setRuleSource(e.target.value)} placeholder="agent-monitoring" style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>
   <label className="muted">Texte contenu dans le titre<input value={ruleTitleContains} onChange={e=>setRuleTitleContains(e.target.value)} placeholder="CPU" style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>
  </div>
  <button className="btn btn-primary" disabled={createBusy} style={{marginTop:14}}>{createBusy?"Enregistrement…":"Enregistrer la règle"}</button>
 </form>}
 {taskCreateOpen&&canManageTasks&&<form onSubmit={submitTask} className="data-card" style={{marginBottom:16}}>
  <h3>Créer une tâche</h3><div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(180px,1fr))",gap:12,marginTop:14}}>
   <label className="muted">Projet<select required value={taskProjectId} onChange={event=>setTaskProjectId(event.target.value)} style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}><option value="">Sélectionner un projet</option>{projects.map(project=><option key={project.id} value={project.id}>{project.code} — {project.name}</option>)}</select></label>
   <label className="muted">Titre<input required maxLength={240} value={taskTitle} onChange={event=>setTaskTitle(event.target.value)} placeholder="Préparer le dossier d'architecture" style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>
   <label className="muted">Priorité<select value={taskPriority} onChange={event=>setTaskPriority(event.target.value)} style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}>{["low","medium","high","urgent"].map(value=><option key={value} value={value}>{value}</option>)}</select></label>
   <label className="muted">Échéance<input type="datetime-local" value={taskDueAt} onChange={event=>setTaskDueAt(event.target.value)} style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>
  </div>
  <label className="muted" style={{display:"block",marginTop:12}}>Description<textarea value={taskDescription} onChange={event=>setTaskDescription(event.target.value)} rows={3} placeholder="Détails et critères d'acceptation" style={{display:"block",width:"100%",marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>
  <button className="btn btn-primary" disabled={createBusy||!projects.length} style={{marginTop:14}}>{createBusy?"Enregistrement…":"Créer la tâche"}</button>
 </form>}
 {canDecideAI&&<label className="muted" style={{display:"block",margin:"0 0 14px"}}>Motif de décision (facultatif)<input value={decisionReason} onChange={event=>setDecisionReason(event.target.value)} maxLength={2000} placeholder="Contexte ou justification de la décision" style={{display:"block",width:"100%",maxWidth:620,marginTop:6,padding:10,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></label>}
 {busy?<div className="loading">Chargement…</div>:!orgId?<div className="empty">Aucune organisation n'est associée à ce compte.</div>:rows.length===0?<div className="empty">Aucun enregistrement disponible.</div>:<div style={{overflowX:"auto"}}><table style={{width:"100%",borderCollapse:"collapse",fontSize:13,minWidth:650}}><thead><tr style={{textAlign:"left",color:"var(--muted)",borderBottom:"1px solid var(--line)"}}>{columns.map(column=><th key={column} style={{padding:12}}>{labels[column]??column}</th>)}{(canUpdateIncidents||canDecideAI||canUpdateTasks)&&<th style={{padding:12}}>Action</th>}</tr></thead><tbody>{rows.map((row,index)=><tr key={String(row.id??index)} style={{borderBottom:"1px solid rgba(145,162,186,.1)"}}>{columns.map(column=><td key={column} style={{padding:12,maxWidth:300,overflowWrap:"anywhere"}}>{format(row[column])}</td>)}{canUpdateIncidents&&<td style={{padding:12}}><select aria-label="Mettre à jour le statut de l’incident" value={String(row.status??"open")} disabled={updatingIncidentId===String(row.id)} onChange={event=>void updateIncidentStatus(String(row.id),event.target.value)} style={{padding:8,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}>{["open","investigating","mitigating","resolved","closed"].map(value=><option key={value} value={value}>{value}</option>)}</select></td>}{canUpdateTasks&&<td style={{padding:12}}><select aria-label="Mettre à jour le statut de la tâche" value={String(row.status??"todo")} disabled={updatingTaskId===String(row.id)} onChange={event=>void updateTaskStatus(String(row.id),event.target.value)} style={{padding:8,borderRadius:8,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}>{["todo","in_progress","blocked","done","cancelled"].map(value=><option key={value} value={value}>{value}</option>)}</select></td>}{canDecideAI&&<td style={{padding:12,display:"flex",gap:6}}><button className="btn btn-primary" disabled={updatingApprovalId===String(row.id)||row.status!=="pending"} onClick={()=>void decideAIApproval(String(row.id),"approved")}>Approuver</button><button className="btn btn-ghost" disabled={updatingApprovalId===String(row.id)||row.status!=="pending"} onClick={()=>void decideAIApproval(String(row.id),"rejected")}>Rejeter</button></td>}</tr>)}</tbody></table></div>}
 <p className="muted" style={{marginTop:15}}>Maximum 100 enregistrements renvoyés par l'API. Les actions d’écriture passent par l’API backend et sont soumises aux contrôles de rôle.</p></section>
 </main></div>;
}
