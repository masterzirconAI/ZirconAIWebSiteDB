"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { Suspense } from "react";

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [email,setEmail] = useState("");
  const [password,setPassword] = useState("");
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const supabase = createClient();
      const {error} = await supabase.auth.signInWithPassword({email,password});
      if(error) throw error;
      const nextPath = params.get("next");
      const destination = nextPath && nextPath.startsWith("/") && !nextPath.startsWith("//") && !nextPath.includes("\\")
        ? nextPath
        : "/dashboard";
      router.replace(destination);
      router.refresh();
    } catch(e) { setError(e instanceof Error ? e.message : "Connexion impossible."); }
    finally { setBusy(false); }
  }
  return <form onSubmit={submit}>
    <div className="field"><label htmlFor="email">Adresse e-mail</label><input id="email" type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="vous@entreprise.com"/></div>
    <div className="field"><label htmlFor="password">Mot de passe</label><input id="password" type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)} placeholder="Votre mot de passe"/></div>
    {error&&<div className="message error">{error}</div>}
    <button className="btn btn-primary full" disabled={busy}>{busy?"Connexion…":"Se connecter"}</button>
    <div className="auth-foot">Pas encore de compte ? <Link href="/signup">Créer un compte</Link></div>
  </form>;
}
export default function LoginPage() {
  return <div className="shell"><header className="topbar"><Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link><Link href="/" className="navlinks">Retour au site</Link></header><main className="auth-wrap"><section className="auth-card"><div className="eyebrow">Espace sécurisé</div><h1>Bon retour.</h1><p>Connectez-vous pour accéder à votre environnement ZirconAI.</p><Suspense fallback={<div className="loading">Chargement…</div>}><LoginForm/></Suspense></section></main></div>;
}
