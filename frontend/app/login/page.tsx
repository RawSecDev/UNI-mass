"use client";

import { useState } from "react";

import { ThemeSwitch } from "@/components/theme";
import { saveTokens } from "@/lib/api";

const FEATURES = [
  { icon: "▣", title: "Faculty datapool", body: "Every publication, grant, supervision, patent and outreach activity — entered once, verified once, reused forever." },
  { icon: "◉", title: "Verified records", body: "Office-routed verification chains mean reports are built on evidence, not claims. Every row carries provenance." },
  { icon: "▤", title: "Reports on demand", body: "SAR, HEC, QEC, PEC proformas are generated outputs of the pool — no more January panic spreadsheets." },
  { icon: "⚙", title: "Your workflows", body: "Approval chains, org structure, templates and verification offices are configurable per university — no code changes." },
  { icon: "◆", title: "Multi-campus ready", body: "Faculties, departments, institutes, sub-campuses — the org model mirrors how Pakistani universities actually work." },
  { icon: "☁", title: "Hosted & managed", body: "No servers to run, no backups to worry about. Your data is isolated per university and exportable." },
];

export default function Landing() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [quote, setQuote] = useState({ university_name: "", contact_name: "", email: "", phone: "", faculty_count: "", message: "" });
  const [quoteDone, setQuoteDone] = useState("");
  const [quoteErr, setQuoteErr] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const res = await fetch("/api/v1/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    setBusy(false);
    if (!res.ok) {
      setError(res.status === 429
        ? "Too many sign-in attempts — please wait a minute and try again."
        : "Invalid credentials.");
      return;
    }
    const data = await res.json();
    saveTokens(data.access, data.refresh);
    location.href = "/";
  }

  async function submitQuote(e: React.FormEvent) {
    e.preventDefault();
    setQuoteErr("");
    setQuoteDone("");
    const res = await fetch("/api/v1/quote", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...quote, faculty_count: quote.faculty_count ? Number(quote.faculty_count) : null }),
    });
    if (res.ok) {
      setQuoteDone("Request received — we'll contact you within two working days.");
      setQuote({ university_name: "", contact_name: "", email: "", phone: "", faculty_count: "", message: "" });
    } else {
      setQuoteErr("Could not submit — check the required fields.");
    }
  }

  const qi = (k: keyof typeof quote, ph: string, type = "text", req = false) => (
    <input className="um-input" type={type} placeholder={ph} required={req} value={quote[k]}
      onChange={(e) => setQuote({ ...quote, [k]: e.target.value })} />
  );

  return (
    <div className="um-landing">
      <nav className="um-topbar">
        <a className="um-brand" href="#top">
          <span className="um-brand-mark" />
          <span>UNI-MASS</span>
        </a>
        <div style={{ marginLeft: "auto", display: "flex", gap: 14, alignItems: "center" }}>
          <a href="#features" className="um-landing-navlink">Features</a>
          <a href="#quote" className="um-landing-navlink">Request a quote</a>
          <a href="#signin" className="um-btn um-btn-primary">Sign in</a>
          <ThemeSwitch />
        </div>
      </nav>

      <header className="um-hero" id="top">
        <div className="um-hero-inner">
          <div className="um-hero-badge">The faculty datapool for universities</div>
          <h1 className="um-hero-h1">
            One verified record pool.<br />Every report your university needs.
          </h1>
          <p className="um-hero-sub">
            UNI-MASS is the multi-tenant SaaS where university staff build their verified
            academic record pool — publications, grants, supervision, teaching, outreach —
            and the institution generates SAR, HEC, QEC and accreditation outputs from
            trusted data instead of chasing spreadsheets.
          </p>
          <div className="um-hero-cta">
            <a href="#quote" className="um-btn um-btn-primary um-btn-lg">Request a quote</a>
            <a href="#signin" className="um-btn um-btn-lg">Sign in</a>
          </div>
          <div className="um-hero-stats">
            <div><strong>12</strong><span>record domains</span></div>
            <div><strong>9+</strong><span>report formats</span></div>
            <div><strong>100%</strong><span>verified provenance</span></div>
            <div><strong>~3h</strong><span>per faculty per year</span></div>
          </div>
        </div>
      </header>

      <section className="um-landing-section" id="features">
        <h2 className="um-h2" style={{ textAlign: "center" }}>Built for how universities actually work</h2>
        <div className="um-feature-grid">
          {FEATURES.map((f) => (
            <div className="um-card um-feature-card" key={f.title}>
              <div className="um-feature-ico" aria-hidden="true">{f.icon}</div>
              <h3 className="um-h3">{f.title}</h3>
              <p>{f.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="um-landing-section um-landing-split" id="signin">
        <div className="um-card" style={{ maxWidth: 420, margin: "0 auto", width: "100%" }}>
          <h2 className="um-h2">Sign in</h2>
          <p className="um-sub">Staff accounts are issued by your university. There is no self-service signup — access is provisioned.</p>
          <form onSubmit={submit} style={{ display: "grid", gap: 10 }}>
            <input className="um-input" type="email" placeholder="University email" value={email}
              onChange={(e) => setEmail(e.target.value)} required autoComplete="username" />
            <input className="um-input" type="password" placeholder="Password" value={password}
              onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />
            {error && <div style={{ color: "var(--um-danger)" }}>{error}</div>}
            <button className="um-btn um-btn-primary" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          </form>
        </div>
      </section>

      <section className="um-landing-section" id="quote">
        <div className="um-card" style={{ maxWidth: 640, margin: "0 auto" }}>
          <h2 className="um-h2">Request a quote</h2>
          <p className="um-sub">Tell us about your university — we provision every tenant personally, with onboarding and data migration included.</p>
          {quoteDone
            ? <div style={{ color: "var(--um-ok)", padding: "12px 0" }}>{quoteDone}</div>
            : (
              <form onSubmit={submitQuote} style={{ display: "grid", gap: 10 }}>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                  {qi("university_name", "University name *", "text", true)}
                  {qi("contact_name", "Contact person *", "text", true)}
                  {qi("email", "Official email *", "email", true)}
                  {qi("phone", "Phone")}
                  {qi("faculty_count", "Approx. faculty count", "number")}
                </div>
                <textarea className="um-input" rows={3} placeholder="Anything we should know — campuses, current systems, timelines…"
                  value={quote.message} onChange={(e) => setQuote({ ...quote, message: e.target.value })} />
                {quoteErr && <div style={{ color: "var(--um-danger)" }}>{quoteErr}</div>}
                <button className="um-btn um-btn-primary">Send request</button>
              </form>
            )}
        </div>
      </section>

      <footer className="um-landing-footer">
        <span className="um-brand"><span className="um-brand-mark" /> UNI-MASS</span>
        <span>University Management, Appraisal &amp; Services Suite</span>
      </footer>
    </div>
  );
}
