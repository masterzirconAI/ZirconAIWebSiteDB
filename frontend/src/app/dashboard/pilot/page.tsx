"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Activity, ArrowLeft, Building2, RefreshCw, ShieldCheck, Users } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

type Organization = {
  id: string; name: string; slug: string; status: string;
  created_at: string; member_count: number;
};
type AuditEvent = {
  id: number; organization_id: string | null; actor_user_id: string | null;
  action: string; entity_type: string; entity_id: string | null; created_at: string;
};
type Overview = {
  summary: { organizations: number; active_organizations: number; suspended_organizations: number; memberships: number };
  organizations: Organization[];
  recent_audit: AuditEvent[];
  limits: { organizations: number; memberships: number; audit_events: number };
};

const date = (value: string) => {
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString("fr-FR");
};

export default function PilotControlCenterPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [overview, setOverview] = useState<Overview | null>(null);
  const [busy, setBusy] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  async function load(showSpinner = true) {
    if (showSpinner) setBusy(true);
    else setRefreshing(true);
    setError("");
    try {
      const supabase = createClient();
      const { data: { session }, error: authError } = await supabase.auth.getSession();
      if (authError || !session) { router.replace("/login"); return; }
      setEmail(session.user.email ?? "");
      const response = await fetch("/api/backend/api/v1/platform/pilot/overview/", {
        headers: { Authorization: `Bearer ${session.access_token}`, Accept: "application/json" },
        cache: "no-store"
      });
      if (response.status === 401) { router.replace("/login"); return; }
      if (response.status === 403) throw new Error("Accès refusé : ce compte ne dispose pas du rôle Pilot de plateforme.");
      if (response.status === 503) throw new Error("Le service d'administration de plateforme n'est pas encore configuré. Vérifiez la migration et le registre Pilot.");
      if (!response.ok) throw new Error(`Chargement du Pilot Control Center impossible (${response.status}).`);
      setOverview(await response.json());
    } catch (e) {
      setOverview(null);
      setError(e instanceof Error ? e.message : "Impossible de charger le centre de pilotage.");
    } finally {
      setBusy(false);
      setRefreshing(false);
    }
  }

  useEffect(() => { void load(); }, []);

  async function signOut() {
    await createClient().auth.signOut();
    router.replace("/login");
    router.refresh();
  }

  return <div className="shell">
    <header className="topbar">
      <Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link>
      <div style={{display:"flex",alignItems:"center",gap:12}}><span className="user-pill">{email || "Session utilisateur"}</span><button className="btn btn-ghost" onClick={signOut}>Déconnexion</button></div>
    </header>
    <main className="main" style={{maxWidth:1400,margin:"0 auto",width:"100%"}}>
      <div className="main-head">
        <div><Link href="/dashboard" className="muted" style={{display:"inline-flex",alignItems:"center",gap:7,marginBottom:12}}><ArrowLeft size={14}/> Retour au workspace</Link><div className="eyebrow">Platform / Administration</div><h1>Pilot Control Center</h1><p>Vue globale et sécurisée des organisations de la plateforme ZirconAI.</p></div>
        <span className="tag"><ShieldCheck size={12} style={{display:"inline",verticalAlign:"middle",marginRight:5}}/> Accès Pilot</span>
      </div>
      {error && <div className="message error">{error}</div>}
      {busy ? <div className="loading">Vérification du rôle Pilot et chargement des données…</div> : overview ? <>
        <section className="stats">
          <div className="stat-card"><small>Organisations</small><strong>{overview.summary.organizations}</strong><span>Maximum {overview.limits.organizations} affichées</span></div>
          <div className="stat-card"><small>Actives</small><strong>{overview.summary.active_organizations}</strong><span>Organisations en service</span></div>
          <div className="stat-card"><small>Suspendues</small><strong>{overview.summary.suspended_organizations}</strong><span>À examiner</span></div>
          <div className="stat-card"><small>Adhésions</small><strong>{overview.summary.memberships}</strong><span>Maximum {overview.limits.memberships} lues</span></div>
        </section>
        <section className="data-card" style={{marginTop:18}}>
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",gap:12,marginBottom:16,flexWrap:"wrap"}}><div><h3>Organisations de la plateforme</h3><p className="muted">Vue globale en lecture seule. Aucune action destructive n'est disponible ici.</p></div><button className="btn btn-ghost" onClick={()=>load(false)} disabled={refreshing}><RefreshCw size={15}/> Actualiser</button></div>
          {overview.organizations.length===0 ? <div className="empty">Aucune organisation à afficher.</div> : <div style={{overflowX:"auto"}}><table style={{width:"100%",borderCollapse:"collapse",fontSize:13,minWidth:720}}><thead><tr style={{textAlign:"left",color:"var(--muted)",borderBottom:"1px solid var(--line)"}}>{["Organisation","Slug","Statut","Membres","Créée le"].map(label=><th key={label} style={{padding:12}}>{label}</th>)}</tr></thead><tbody>{overview.organizations.map(org=><tr key={org.id} style={{borderBottom:"1px solid rgba(145,162,186,.1)"}}><td style={{padding:12,fontWeight:700}}><Building2 size={14} style={{display:"inline",verticalAlign:"middle",marginRight:7,color:"var(--cyan)"}}/>{org.name}</td><td style={{padding:12}}>{org.slug}</td><td style={{padding:12}}><span className="tag">{org.status}</span></td><td style={{padding:12}}><Users size={13} style={{display:"inline",verticalAlign:"middle",marginRight:6}}/>{org.member_count}</td><td style={{padding:12,whiteSpace:"nowrap"}}>{date(org.created_at)}</td></tr>)}</tbody></table></div>}
          <p className="muted" style={{marginTop:14}}>Résultats limités à {overview.limits.organizations} organisations et {overview.limits.memberships} adhésions. La pagination sera ajoutée avant les volumes de production.</p>
        </section>
        <section className="data-card" style={{marginTop:18}}>
          <div style={{display:"flex",alignItems:"center",gap:9,marginBottom:16}}><Activity size={17} color="var(--cyan)"/><div><h3>Journal d'audit récent</h3><p className="muted">Derniers événements enregistrés.</p></div></div>
          {overview.recent_audit.length===0 ? <div className="empty">Aucun événement d'audit.</div> : <div style={{overflowX:"auto"}}><table style={{width:"100%",borderCollapse:"collapse",fontSize:13,minWidth:650}}><thead><tr style={{textAlign:"left",color:"var(--muted)",borderBottom:"1px solid var(--line)"}}>{["Action","Entité","Organisation","Date"].map(label=><th key={label} style={{padding:12}}>{label}</th>)}</tr></thead><tbody>{overview.recent_audit.map(event=><tr key={event.id} style={{borderBottom:"1px solid rgba(145,162,186,.1)"}}><td style={{padding:12,fontWeight:600}}>{event.action}</td><td style={{padding:12}}>{event.entity_type} · {event.entity_id ?? "—"}</td><td style={{padding:12}}>{event.organization_id ?? "Plateforme"}</td><td style={{padding:12,whiteSpace:"nowrap"}}>{date(event.created_at)}</td></tr>)}</tbody></table></div>}
        </section>
      </> : <section className="data-card"><h3>Centre de pilotage indisponible</h3><p className="muted">Le rôle Pilot est vérifié côté serveur. Si l'accès est refusé, aucun détail global des organisations n'est exposé.</p><button className="btn btn-ghost" onClick={()=>load()} disabled={refreshing}><RefreshCw size={15}/> Réessayer</button></section>}
    </main>
  </div>;
}
