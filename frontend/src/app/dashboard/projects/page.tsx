"use client";

import Link from "next/link";
import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, Plus, RefreshCw, Search, X } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

type Organization = { id: string; name: string; slug: string; status: string; role: string };
type Project = {
  id: string; organization_id: string; code: string; name: string;
  description: string | null; lifecycle_stage: string; status: string;
  created_at: string; updated_at: string;
};
const stages: Record<string,string> = {
  request: "Demande", discovery: "Découverte", analysis: "Analyse", architecture: "Architecture",
  planning: "Planification", development: "Développement", testing: "Tests",
  deployment: "Déploiement", hypercare: "Hypercare", maintenance: "Maintenance",
  improvement: "Amélioration", closed: "Clôturé"
};
const statuses: Record<string,string> = {
  draft: "Brouillon", active: "Actif", on_hold: "En pause", completed: "Terminé", cancelled: "Annulé"
};

export default function ProjectsPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [organizationId, setOrganizationId] = useState("");
  const [projects, setProjects] = useState<Project[]>([]);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [createBusy, setCreateBusy] = useState(false);
  const [projectCode, setProjectCode] = useState("");
  const [projectName, setProjectName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");

  const load = useCallback(async (orgId: string, token: string) => {
    setBusy(true); setError("");
    try {
      const response = await fetch(`/api/backend/api/v1/organizations/${encodeURIComponent(orgId)}/projects/?limit=100`, {
        headers: { Authorization: `Bearer ${token}`, Accept: "application/json" }, cache: "no-store"
      });
      if (!response.ok) throw new Error(response.status === 503 ? "Le service de données est indisponible." : `Chargement impossible (${response.status}).`);
      const payload = await response.json();
      setProjects(Array.isArray(payload.items) ? payload.items : []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Impossible de charger les projets.");
      setProjects([]);
    } finally { setBusy(false); }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const supabase = createClient();
        const { data: { session }, error: authError } = await supabase.auth.getSession();
        if (authError || !session) { router.replace("/login"); return; }
        if (!active) return;
        setEmail(session.user.email ?? "");
        const response = await fetch("/api/backend/api/v1/organizations/", {
          headers: { Authorization: `Bearer ${session.access_token}`, Accept: "application/json" }, cache: "no-store"
        });
        if (!response.ok) throw new Error(`Chargement des organisations impossible (${response.status}).`);
        const payload = await response.json();
        const orgs: Organization[] = Array.isArray(payload.items) ? payload.items : [];
        if (!active) return;
        setOrganizations(orgs);
        const firstId = orgs[0]?.id ?? "";
        setOrganizationId(firstId);
        if (firstId) await load(firstId, session.access_token);
        else setBusy(false);
      } catch (e) {
        if (active) { setError(e instanceof Error ? e.message : "Erreur inattendue."); setBusy(false); }
      }
    })();
    return () => { active = false; };
  }, [router, load]);

  const canCreate = ["owner", "pilot", "admin", "project_manager", "tech_lead"].includes(organizations.find(org => org.id === organizationId)?.role ?? "");

  const filtered = useMemo(() => projects.filter(project => {
    const term = query.trim().toLocaleLowerCase();
    const matchesText = !term || [project.name, project.code, project.description ?? ""].some(value => value.toLocaleLowerCase().includes(term));
    return matchesText && (status === "all" || project.status === status);
  }), [projects, query, status]);

  async function submitProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!organizationId) return;
    setCreateBusy(true); setError("");
    try {
      const { data: { session } } = await createClient().auth.getSession();
      if (!session) { router.replace("/login"); return; }
      const response = await fetch("/api/backend/api/v1/organizations/" + encodeURIComponent(organizationId) + "/projects/", {
        method: "POST",
        headers: { Authorization: "Bearer " + session.access_token, "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ code: projectCode, name: projectName, description: projectDescription })
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || payload.fields || "Création impossible (" + response.status + ").");
      setProjects(current => [payload as Project, ...current]);
      setProjectCode(""); setProjectName(""); setProjectDescription(""); setCreateOpen(false);
    } catch (e) { setError(e instanceof Error ? e.message : "Création du projet impossible."); }
    finally { setCreateBusy(false); }
  }

  async function changeOrganization(nextId: string) {
    setOrganizationId(nextId);
    const { data: { session } } = await createClient().auth.getSession();
    if (session && nextId) await load(nextId, session.access_token);
    else setProjects([]);
  }

  return <div className="shell">
    <header className="topbar">
      <Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link>
      <div style={{display:"flex",alignItems:"center",gap:12}}><span className="user-pill">{email || "Session utilisateur"}</span><button className="btn btn-ghost" onClick={async()=>{await createClient().auth.signOut();router.replace("/login");}}>Déconnexion</button></div>
    </header>
    <main className="main" style={{maxWidth:1250,margin:"0 auto",width:"100%"}}>
      <div className="main-head">
        <div><Link href="/dashboard" className="muted" style={{display:"inline-flex",alignItems:"center",gap:7,marginBottom:12}}><ArrowLeft size={14}/> Retour au dashboard</Link><div className="eyebrow">Workspace / Delivery</div><h1>Projets</h1><p>Consultez les projets accessibles dans l'organisation sélectionnée.</p></div>
        <span className="tag">Lecture seule · RLS activé</span>
      </div>
      {organizations.length > 1 && <div className="data-card" style={{marginBottom:16,maxWidth:520}}><label htmlFor="org-select" className="muted">Organisation</label><select id="org-select" value={organizationId} onChange={e=>changeOrganization(e.target.value)} style={{display:"block",width:"100%",marginTop:8,padding:12,borderRadius:9,background:"#0b1422",color:"var(--text)",border:"1px solid var(--line)"}}>{organizations.map(org=><option key={org.id} value={org.id}>{org.name ?? org.id}</option>)}</select></div>}
      <section className="stats" style={{gridTemplateColumns:"repeat(2,minmax(0,1fr))",maxWidth:520}}>
        <div className="stat-card"><small>Projets visibles</small><strong>{projects.length}</strong><span>Selon vos droits d'organisation</span></div>
        <div className="stat-card"><small>Résultats filtrés</small><strong>{filtered.length}</strong><span>Sur la page chargée</span></div>
      </section>
      <section className="data-card" style={{marginTop:18}}>
        <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",gap:12,flexWrap:"wrap",marginBottom:18}}>
          <div><h3 style={{margin:0}}>Liste des projets</h3><p className="muted">Recherche par nom, code ou description.</p></div>
          <div style={{display:"flex",gap:8}}>{canCreate && <button className="btn btn-primary" onClick={()=>setCreateOpen(value=>!value)}><Plus size={15}/> Nouveau projet</button>}<button className="btn btn-ghost" disabled={!organizationId || busy} onClick={async()=>{const {data:{session}}=await createClient().auth.getSession();if(session&&organizationId)await load(organizationId,session.access_token);}}><RefreshCw size={15}/> Actualiser</button></div>
        </div>
        {createOpen && <form onSubmit={submitProject} style={{padding:16,marginBottom:18,border:"1px solid var(--line)",borderRadius:12,background:"#0b1422"}}>
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:12}}><strong>Nouveau projet</strong><button type="button" className="btn btn-ghost" onClick={()=>setCreateOpen(false)} aria-label="Fermer"><X size={15}/></button></div>
          <div style={{display:"grid",gridTemplateColumns:"minmax(120px,1fr) minmax(200px,2fr)",gap:12}}>
            <label className="muted">Code<input required maxLength={40} value={projectCode} onChange={e=>setProjectCode(e.target.value)} placeholder="ZAI-001" style={{display:"block",width:"100%",marginTop:6,padding:11,borderRadius:9,border:"1px solid var(--line)",background:"#101827",color:"var(--text)"}}/></label>
            <label className="muted">Nom du projet<input required maxLength={180} value={projectName} onChange={e=>setProjectName(e.target.value)} placeholder="Déploiement GED intelligent" style={{display:"block",width:"100%",marginTop:6,padding:11,borderRadius:9,border:"1px solid var(--line)",background:"#101827",color:"var(--text)"}}/></label>
          </div>
          <label className="muted" style={{display:"block",marginTop:12}}>Description<input value={projectDescription} onChange={e=>setProjectDescription(e.target.value)} placeholder="Objectifs et périmètre (facultatif)" style={{display:"block",width:"100%",marginTop:6,padding:11,borderRadius:9,border:"1px solid var(--line)",background:"#101827",color:"var(--text)"}}/></label>
          <button className="btn btn-primary" disabled={createBusy} style={{marginTop:14}}>{createBusy?"Création…":"Créer le projet"}</button>
        </form>}
        <div style={{display:"flex",gap:10,flexWrap:"wrap",marginBottom:16}}>
          <div style={{position:"relative",flex:"1 1 240px"}}><Search size={16} style={{position:"absolute",left:12,top:13,color:"var(--muted)"}}/><input aria-label="Rechercher un projet" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Rechercher un projet…" style={{width:"100%",padding:"11px 12px 11px 36px",borderRadius:9,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}/></div>
          <select aria-label="Filtrer par statut" value={status} onChange={e=>setStatus(e.target.value)} style={{padding:11,borderRadius:9,border:"1px solid var(--line)",background:"#0b1422",color:"var(--text)"}}><option value="all">Tous les statuts</option>{Object.entries(statuses).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select>
        </div>
        {error && <div className="message error">{error}</div>}
        {busy ? <div className="loading">Chargement des projets…</div> :
          !organizationId ? <div className="empty">Aucune organisation n'est associée à ce compte. Demandez à un administrateur de vous ajouter à une organisation.</div> :
          filtered.length === 0 ? <div className="empty">{projects.length ? "Aucun projet ne correspond à vos filtres." : "Aucun projet n'est encore disponible dans cette organisation."}</div> :
          <div style={{overflowX:"auto"}}><table style={{width:"100%",borderCollapse:"collapse",fontSize:13,minWidth:650}}>
            <thead><tr style={{textAlign:"left",color:"var(--muted)",borderBottom:"1px solid var(--line)"}}>{["Code","Projet","Étape","Statut","Créé le"].map(label=><th key={label} style={{padding:"12px 10px",fontWeight:600}}>{label}</th>)}</tr></thead>
            <tbody>{filtered.map(project=><tr key={project.id} style={{borderBottom:"1px solid rgba(145,162,186,.1)"}}>
              <td style={{padding:"14px 10px",whiteSpace:"nowrap"}}>{project.code || "—"}</td>
              <td style={{padding:"14px 10px",minWidth:220}}><strong>{project.name}</strong>{project.description&&<div className="muted" style={{marginTop:5,maxWidth:400}}>{project.description}</div>}</td>
              <td style={{padding:"14px 10px"}}>{stages[project.lifecycle_stage] ?? project.lifecycle_stage}</td>
              <td style={{padding:"14px 10px"}}><span className="tag">{statuses[project.status] ?? project.status}</span></td>
              <td style={{padding:"14px 10px",whiteSpace:"nowrap"}}>{project.created_at ? new Date(project.created_at).toLocaleDateString("fr-FR") : "—"}</td>
            </tr>)}</tbody>
          </table></div>}
        <p className="muted" style={{marginTop:15}}>La liste est limitée à 100 lignes par l'API. La création est réservée aux rôles autorisés par le backend ; les modifications restent désactivées.</p>
      </section>
    </main>
  </div>;
}
