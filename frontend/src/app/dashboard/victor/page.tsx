"use client";

import Link from "next/link";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, Bot, Send, Sparkles } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

type ChatMessage = { role: "user" | "assistant"; content: string };
type Organization = { id: string; name: string; role: string };

export default function VictorPage() {
  const router = useRouter();
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const supabase = createClient();
        const { data: { session }, error: authError } = await supabase.auth.getSession();
        if (authError || !session) { router.replace("/login"); return; }
        const response = await fetch("/api/backend/api/v1/organizations/", {
          headers: { Authorization: `Bearer ${session.access_token}`, Accept: "application/json" },
          cache: "no-store"
        });
        if (!response.ok) throw new Error("Impossible de charger votre organisation.");
        const payload = await response.json();
        if (!active) return;
        setOrganization(payload.items?.[0] ?? null);
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Erreur de chargement.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, [router]);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text || busy || !organization) return;
    const nextMessages: ChatMessage[] = [...messages, { role: "user", content: text }];
    setMessages(nextMessages);
    setInput("");
    setBusy(true);
    setError("");
    try {
      const { data: { session } } = await createClient().auth.getSession();
      if (!session) { router.replace("/login"); return; }
      const response = await fetch(`/api/backend/api/v1/organizations/${encodeURIComponent(organization.id)}/victor/chat/`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${session.access_token}`,
          "Content-Type": "application/json",
          Accept: "application/json"
        },
        body: JSON.stringify({ messages: nextMessages })
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Victor n'a pas pu répondre.");
      setMessages(current => [...current, payload.message]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Une erreur est survenue.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="shell">
    <header className="topbar">
      <Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link>
      <Link href="/dashboard" className="btn btn-ghost"><ArrowLeft size={15}/> Portail client</Link>
    </header>
    <main className="main" style={{ maxWidth: 1050, margin: "0 auto", width: "100%" }}>
      <div className="main-head">
        <div><div className="eyebrow">ZirconAI / Assistant client</div><h1>Victor AI</h1><p>Votre assistant pour piloter les projets, analyser les risques et structurer vos décisions.</p></div>
        <span className="tag"><Sparkles size={13}/> Assistant IA</span>
      </div>
      <section className="data-card" style={{ minHeight: "65vh", display: "flex", flexDirection: "column", padding: 0, overflow: "hidden" }}>
        <div style={{ padding: 20, borderBottom: "1px solid var(--line)", display: "flex", alignItems: "center", gap: 12 }}>
          <div className="brandmark"><Bot size={19}/></div>
          <div><strong>Victor</strong><div className="muted" style={{ fontSize: 12 }}>{organization?.name ?? (loading ? "Chargement…" : "Aucune organisation")}</div></div>
          <span className="tag" style={{ marginLeft: "auto" }}>Validation humaine requise pour les actions</span>
        </div>
        <div style={{ flex: 1, padding: 22, display: "flex", flexDirection: "column", gap: 14, minHeight: 340 }}>
          {messages.length === 0 && <div style={{ margin: "auto", maxWidth: 580, textAlign: "center" }}>
            <div className="brandmark" style={{ margin: "0 auto 16px", width: 52, height: 52 }}><Bot size={26}/></div>
            <h2 style={{ fontSize: 25, margin: "0 0 10px" }}>Bonjour, je suis Victor.</h2>
            <p className="muted">Je peux vous aider à préparer un plan projet, analyser un risque, clarifier une exigence ou rédiger un compte rendu. Je ne déclenche aucune action sans validation humaine.</p>
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 8, marginTop: 18 }}>
              {["Aide-moi à structurer un projet","Prépare une matrice des risques","Analyse une situation de blocage"].map(prompt => <button key={prompt} className="btn btn-ghost" type="button" onClick={() => setInput(prompt)}>{prompt}</button>)}
            </div>
          </div>}
          {messages.map((message, index) => <div key={index} style={{ display: "flex", justifyContent: message.role === "user" ? "flex-end" : "flex-start" }}>
            <div style={{ maxWidth: "85%", whiteSpace: "pre-wrap", lineHeight: 1.65, padding: "13px 16px", borderRadius: 14, background: message.role === "user" ? "rgba(81,213,232,.13)" : "var(--panel2)", border: "1px solid var(--line)" }}>
              <div className="muted" style={{ fontSize: 11, marginBottom: 5 }}>{message.role === "user" ? "Vous" : "Victor"}</div>{message.content}
            </div>
          </div>)}
          {busy && <div className="muted">Victor prépare sa réponse…</div>}
          <div ref={bottomRef}/>
        </div>
        {error && <div className="message error" style={{ margin: "0 18px 12px" }}>{error}</div>}
        <form onSubmit={sendMessage} style={{ padding: 16, borderTop: "1px solid var(--line)", display: "flex", gap: 10, alignItems: "end" }}>
          <textarea value={input} onChange={event => setInput(event.target.value)} onKeyDown={event => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); event.currentTarget.form?.requestSubmit(); } }} placeholder="Écrivez votre message à Victor…" rows={2} maxLength={8000} disabled={busy || !organization} style={{ flex: 1, resize: "vertical", minHeight: 52, maxHeight: 180, padding: 13, borderRadius: 10, border: "1px solid var(--line)", background: "#0b1422", color: "var(--text)" }}/>
          <button className="btn btn-primary" type="submit" disabled={busy || !input.trim() || !organization}><Send size={15}/> Envoyer</button>
        </form>
      </section>
      <p className="muted" style={{ fontSize: 12, marginTop: 12 }}>Les réponses de Victor sont générées par le fournisseur IA configuré côté serveur. Ne partagez aucun mot de passe ni secret. Les propositions d'action doivent être validées par un utilisateur habilité.</p>
    </main>
  </div>;
}
