"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { useRouter } from "next/navigation";

export default function SignupPage() {
  const router=useRouter();
  const [name,setName]=useState(""); const [email,setEmail]=useState(""); const [password,setPassword]=useState("");
  const [busy,setBusy]=useState(false); const [error,setError]=useState(""); const [success,setSuccess]=useState("");
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();setBusy(true);setError("");setSuccess("");
    try {
      const supabase=createClient();
      const {data,error}=await supabase.auth.signUp({email,password,options:{data:{full_name:name}}});
      if(error) throw error;
      if(data.session){router.replace("/dashboard");router.refresh();}
      else setSuccess("Votre compte a été créé. Vérifiez votre boîte e-mail pour confirmer votre adresse avant de vous connecter.");
    } catch(e){setError(e instanceof Error?e.message:"Création du compte impossible.");}
    finally{setBusy(false);}
  }
  return <div className="shell"><header className="topbar"><Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link><Link href="/login" className="navlinks">Déjà inscrit ? Connexion</Link></header><main className="auth-wrap"><section className="auth-card"><div className="eyebrow">Commencer avec ZirconAI</div><h1>Créer votre espace.</h1><p>Votre compte sera géré par Supabase Auth. L'accès aux organisations dépendra de vos adhésions et des règles de sécurité.</p><form onSubmit={submit}>
    <div className="field"><label htmlFor="name">Nom complet</label><input id="name" required value={name} onChange={e=>setName(e.target.value)} placeholder="Votre nom"/></div>
    <div className="field"><label htmlFor="email">Adresse e-mail</label><input id="email" type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="vous@entreprise.com"/></div>
    <div className="field"><label htmlFor="password">Mot de passe (8 caractères minimum)</label><input id="password" type="password" minLength={8} autoComplete="new-password" required value={password} onChange={e=>setPassword(e.target.value)} placeholder="Créer un mot de passe"/></div>
    {error&&<div className="message error">{error}</div>}{success&&<div className="message">{success}</div>}
    <button className="btn btn-primary full" disabled={busy}>{busy?"Création…":"Créer mon compte"}</button>
    <div className="auth-foot">En créant un compte, vous acceptez les conditions d'utilisation de la plateforme.</div>
  </form></section></main></div>;
}
