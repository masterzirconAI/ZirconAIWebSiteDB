import Link from "next/link";
import { Activity, ArrowRight, Bot, Boxes, BriefcaseBusiness, ShieldCheck, Workflow } from "lucide-react";

const features = [
  { icon: BriefcaseBusiness, title: "Pilotage des projets", text: "Centralisez vos projets, tâches, jalons et équipes dans une vue opérationnelle unique." },
  { icon: Activity, title: "Supervision & incidents", text: "Suivez les événements, les applications et les incidents depuis un espace unifié." },
  { icon: Bot, title: "Victor AI", text: "Préparez une orchestration intelligente des opérations avec validation humaine." },
  { icon: Boxes, title: "Multi-organisations", text: "Une plateforme conçue pour isoler les espaces et les données de chaque organisation." },
  { icon: Workflow, title: "Delivery & support", text: "Reliez demandes de service, tâches, maintenance et exécution." },
  { icon: ShieldCheck, title: "Sécurité par conception", text: "Authentification Supabase et contrôle d'accès appliqué par la base de données." }
];

export default function Home() {
  return <div className="shell">
    <header className="topbar">
      <Link href="/" className="brand"><div className="brandmark">Z</div><span>ZIRCON<em>AI</em></span></Link>
      <nav className="navlinks"><a href="#platform">Plateforme</a><a href="#capabilities">Fonctionnalités</a><Link className="btn btn-ghost" href="/login">Connexion</Link><Link className="btn btn-primary" href="/signup">Créer un compte <ArrowRight size={15}/></Link></nav>
    </header>
    <main>
      <section className="hero" id="platform">
        <div>
          <div className="eyebrow">Technology operations platform</div>
          <h1>Transformez la complexité en <span className="gradient">maîtrise opérationnelle.</span></h1>
          <p className="lead">ZirconAI réunit le pilotage des projets, les applications, le support, la supervision et l'intelligence artificielle dans un environnement sécurisé et unifié.</p>
          <div className="actions"><Link className="btn btn-primary" href="/signup">Accéder à la plateforme <ArrowRight size={16}/></Link><Link className="btn btn-ghost" href="/login">J'ai déjà un compte</Link></div>
          <div className="hero-note">Une plateforme multi-organisations · Authentification sécurisée · Données protégées par RLS</div>
        </div>
        <div className="preview">
          <div className="preview-head"><span>PLATFORM OVERVIEW / LIVE CONCEPT</span><span className="status"><i className="dot"/> Interface de démonstration</span></div>
          <div className="metric-grid">
            <div className="metric"><small>Projets suivis</small><strong>—</strong><small>Connecté à votre espace</small></div>
            <div className="metric"><small>Applications</small><strong>—</strong><small>Visibilité centralisée</small></div>
            <div className="metric"><small>Incidents ouverts</small><strong>—</strong><small>Suivi opérationnel</small></div>
            <div className="metric"><small>Organisations</small><strong>—</strong><small>Accès selon vos droits</small></div>
          </div>
          <div className="mini-chart"><i style={{height:"35%"}}/><i style={{height:"54%"}}/><i style={{height:"45%"}}/><i style={{height:"78%"}}/><i style={{height:"62%"}}/><i style={{height:"91%"}}/><i style={{height:"72%"}}/><i style={{height:"100%"}}/></div>
        </div>
      </section>
      <section className="section" id="capabilities">
        <div className="eyebrow">Un espace de travail connecté</div><h2>Une vision globale. Une exécution maîtrisée.</h2>
        <p className="section-sub">Les modules sont organisés autour de vos organisations et de vos activités. Les données affichées dans l'espace connecté proviennent de votre environnement.</p>
        <div className="feature-grid">{features.map(({icon:Icon,title,text})=><article className="feature" key={title}><div className="feature-icon"><Icon size={19}/></div><h3>{title}</h3><p>{text}</p></article>)}</div>
      </section>
    </main>
    <footer className="footer"><span>© {new Date().getFullYear()} ZirconAI. Tous droits réservés.</span><span>Secure by design · Powered by ZirconAI</span></footer>
  </div>;
}
