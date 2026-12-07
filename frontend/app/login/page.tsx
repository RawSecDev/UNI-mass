"use client";

import Link from "next/link";
import { useState } from "react";

import { ThemeSwitch } from "@/components/theme";
import { saveTokens } from "@/lib/api";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const res = await fetch("/api/v1/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      setBusy(false);
      setError(res.status === 429
        ? "Too many sign-in attempts — please wait a minute and try again."
        : "Invalid credentials.");
      return;
    }
    const data = await res.json();
    saveTokens(data.access, data.refresh);
    const me = await fetch("/api/v1/accounts/me", {
      headers: { Authorization: `Bearer ${data.access}` },
      credentials: "same-origin",
    });
    setBusy(false);
    if (!me.ok) {
      setError(`Signed in but session check failed (${me.status}). Try again.`);
      return;
    }
    location.href = "/";
  }

  return (
    <div className="um-auth-page">
      <nav className="um-topbar">
        <Link className="um-brand" href="/landing">
          <span className="um-brand-mark" />
          <span>UNI-MASS</span>
        </Link>
        <div style={{ marginLeft: "auto", display: "flex", gap: 12, alignItems: "center" }}>
          <Link href="/landing#quote" className="um-landing-navlink">Request access</Link>
          <ThemeSwitch />
        </div>
      </nav>
      <div className="um-auth-wrap">
        <div className="um-panel um-auth-card">
          <div className="um-panel-header">
            <h3 className="um-panel-title">Sign in</h3>
            <span className="um-status">verified accounts only</span>
          </div>
          <div className="um-panel-body">
            <form onSubmit={submit}>
              <div className="um-field">
                <label htmlFor="email">Official email</label>
                <input
                  id="email" className="um-input" type="email" required
                  value={email} onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@university.edu"
                  autoComplete="username"
                />
              </div>
              <div className="um-field">
                <label htmlFor="pw">Password</label>
                <input
                  id="pw" className="um-input" type="password" required
                  value={password} onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                />
              </div>
              {error && <div className="um-alert um-alert-error" style={{ marginBottom: 14 }}>{error}</div>}
              <button className="um-button um-button-primary" style={{ width: "100%" }} disabled={busy}>
                {busy ? "Signing in…" : "Sign in"}
              </button>
            </form>
            <p className="um-muted" style={{ marginTop: 16, fontSize: 13 }}>
              First time? <Link href="/claim" style={{ color: "var(--um-accent-600)" }}>Claim your account</Link> against your employee record.
            </p>
            <p className="um-muted" style={{ marginTop: 8, fontSize: 13 }}>
              New university? <Link href="/landing#quote" style={{ color: "var(--um-accent-600)" }}>Request onboarding</Link>.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
