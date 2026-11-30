import { useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { createClient, type Session } from "@supabase/supabase-js";

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const supabaseKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY as string | undefined;
const apiBase = ((import.meta.env.VITE_API_BASE_URL as string | undefined) || "http://localhost:8000/api/v1").replace(/\/$/, "");
const supabase = supabaseUrl && supabaseKey ? createClient(supabaseUrl, supabaseKey) : null;

type Organization = { id: string; name: string; slug: string; role: string };
type Row = Record<string, unknown>;
const resources = [
  ["projects", "Projects"], ["applications", "Applications"], ["incidents", "Incidents"],
  ["service-requests", "Service requests"], ["maintenance-plans", "Maintenance"],
  ["crm-contacts", "Contacts"], ["crm-opportunities", "Opportunities"],
  ["monitoring-events", "Monitoring events"],
] as const;

async function api<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Content-Type", "application/json");
  headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${apiBase}${path}`, { ...init, headers });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || body.message || `Request failed (${response.status})`);
  return body as T;
}

function display(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [organizationId, setOrganizationId] = useState("");
  const [resource, setResource] = useState<string>("projects");
  const [items, setItems] = useState<Row[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [projectForm, setProjectForm] = useState(false);
  const [projectCode, setProjectCode] = useState("");
  const [projectName, setProjectName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data } = supabase.auth.onAuthStateChange((_event, nextSession) => setSession(nextSession));
    return () => data.subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if (!session) {
      setOrganizations([]);
      setOrganizationId("");
      setItems([]);
      return;
    }
    let cancelled = false;
    setLoading(true);
    api<{ items: Organization[] }>("/organizations/", session.access_token)
      .then(({ items: orgs }) => {
        if (cancelled) return;
        setOrganizations(orgs);
        setOrganizationId((current) => current || orgs[0]?.id || "");
      })
      .catch((err: Error) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => { cancelled = true; };
  }, [session]);

  const loadItems = useCallback(async () => {
    if (!session || !organizationId) { setItems([]); return; }
    setLoading(true);
    setError("");
    try {
      const result = await api<{ items: Row[] }>(`/organizations/${organizationId}/${resource}/?limit=50`, session.access_token);
      setItems(result.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load data.");
      setItems([]);
    } finally { setLoading(false); }
  }, [session, organizationId, resource]);

  useEffect(() => { void loadItems(); }, [loadItems]);

  const selectedOrg = useMemo(() => organizations.find((org) => org.id === organizationId), [organizations, organizationId]);

  async function signIn(event: FormEvent) {
    event.preventDefault();
    if (!supabase) return;
    setError("");
    const { error: authError } = await supabase.auth.signInWithPassword({ email, password });
    if (authError) setError(authError.message);
  }

  async function createProject(event: React.FormEvent) {
    event.preventDefault();
    if (!session || !organizationId) return;
    setError("");
    try {
      await api(`/organizations/${organizationId}/projects/`, session.access_token, {
        method: "POST",
        body: JSON.stringify({ code: projectCode, name: projectName, description: projectDescription }),
      });
      setProjectForm(false);
      setProjectCode(""); setProjectName(""); setProjectDescription("");
      await loadItems();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Project creation failed.");
    }
  }

  if (!supabase) return <main className="setup"><div className="login-card"><Brand /><h1>Configuration required</h1><p>Add the Supabase URL and publishable key to <code>frontend/.env</code>, then restart the frontend.</p></div></main>;

  if (!session) return (
    <main className="setup">
      <form className="login-card" onSubmit={signIn}>
        <Brand /><span className="eyebrow">YOUR OPERATIONS, CONNECTED</span><h1>Welcome back.</h1>
        <p>Sign in to your secure ZirconAI workspace.</p>
        <label>Email address<input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
        {error && <div className="error">{error}</div>}
        <button className="primary full">Sign in securely</button>
        <small>Authentication is managed by Supabase. Accounts are provisioned by your workspace administrator.</small>
      </form>
    </main>
  );

  return (
    <div className="shell">
      <aside className="sidebar">
        <Brand />
        <div className="side-label">WORKSPACE</div>
        <button className={resource === "projects" ? "nav active" : "nav"} onClick={() => setResource("projects")}>▦ <span>Overview</span></button>
        <div className="side-label">DELIVERY & OPERATIONS</div>
        {resources.map(([key, label]) => <button key={key} className={resource === key ? "nav active" : "nav"} onClick={() => setResource(key)}><span className="nav-dot" />{label}</button>)}
        <div className="sidebar-bottom"><span className="online-dot" /> Secure workspace <span className="version">v0.1</span></div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div><span className="eyebrow">ZIRCONAI CONTROL CENTER</span><h1>{resources.find(([key]) => key === resource)?.[1] || "Overview"}</h1></div>
          <div className="top-actions">
            <select aria-label="Organization" value={organizationId} onChange={(e) => setOrganizationId(e.target.value)}>
              {organizations.map((org) => <option key={org.id} value={org.id}>{org.name} · {org.role}</option>)}
            </select>
            <div className="avatar">{(session.user.email || "Z").slice(0, 1).toUpperCase()}</div>
            <button className="ghost" onClick={() => void supabase.auth.signOut()}>Sign out</button>
          </div>
        </header>
        <section className="content">
          <div className="welcome-row">
            <div><h2>{selectedOrg ? selectedOrg.name : "Your workspace"}</h2><p>Build. Connect. Transform. Maintain.</p></div>
            {resource === "projects" && <button className="primary" onClick={() => setProjectForm((v) => !v)}>＋ New project</button>}
          </div>
          {error && <div className="error banner">{error}</div>}
          {projectForm && <form className="project-form" onSubmit={createProject}>
            <div className="form-heading"><strong>Create a project</strong><button type="button" className="ghost" onClick={() => setProjectForm(false)}>Close</button></div>
            <div className="form-grid"><label>Project code<input value={projectCode} onChange={(e) => setProjectCode(e.target.value)} placeholder="ZAI-001" required /></label><label>Project name<input value={projectName} onChange={(e) => setProjectName(e.target.value)} placeholder="Client transformation" required /></label></div>
            <label>Description<input value={projectDescription} onChange={(e) => setProjectDescription(e.target.value)} placeholder="Objectives and scope (optional)" /></label>
            <button className="primary">Create project</button>
          </form>}
          <div className="metrics">
            <div className="metric"><span>WORKSPACE</span><strong>{selectedOrg?.name || "—"}</strong><small>Active organization</small></div>
            <div className="metric"><span>YOUR ROLE</span><strong>{selectedOrg?.role || "—"}</strong><small>Membership-based access</small></div>
            <div className="metric"><span>RECORDS</span><strong>{items.length}</strong><small>Items in this view</small></div>
          </div>
          <div className="section-head"><div><h3>{resources.find(([key]) => key === resource)?.[1]}</h3><p>Live data from your ZirconAI platform</p></div><button className="ghost" onClick={() => void loadItems()}>↻ Refresh</button></div>
          {loading ? <div className="empty">Loading workspace data…</div> : items.length === 0 ? <div className="empty"><div className="empty-icon">◇</div><strong>No records yet</strong><p>When your team adds {resource.replace("-", " ")}, they will appear here.</p></div> :
            <div className="data-grid">{items.map((item, index) => {
              const title = display(item.name || item.title || item.code || item.reference || item.id);
              const subtitle = display(item.description || item.lifecycle_stage || item.status || item.severity);
              return <article className="data-card" key={display(item.id) || index}><div className="card-mark">Z</div><div className="card-copy"><strong>{title}</strong><span>{subtitle}</span><small>{display(item.status || item.stage || item.created_at)}</small></div><span className="chevron">↗</span></article>;
            })}</div>}
          <footer>© {new Date().getFullYear()} ZirconAI · Secure by design · Powered by intelligent operations</footer>
        </section>
      </main>
    </div>
  );
}

function Brand() {
  return <div className="brand"><div className="brand-symbol">Z</div><div><strong>ZIRCON<span>AI</span></strong><small>TECHNOLOGY PARTNER</small></div></div>;
}
