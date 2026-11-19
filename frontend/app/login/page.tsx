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
    setBusy(false);
    if (!res.ok) {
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
    if (!me.ok) {
      setBusy(false);
      setError(`Signed in but session check failed (${me.status}). Try again.`);
      return;
    }
    location.href = "/";
  }

  return (
    <>
      <nav className="uaf-topbar">
        <Link className="uaf-brand" href="/login">
          <span className="uaf-brand-mark" />
          <span>UNI-MASS</span>
        </Link>
        <ThemeSwitch />
      </nav>
      <div className="uaf-auth-wrap">
        <div className="uaf-panel uaf-auth-card">
          <div className="uaf-panel-header">
            <h3 className="uaf-panel-title">Sign in</h3>
            <span className="uaf-status">verified accounts only</span>
          </div>
          <div className="uaf-panel-body">
            <form onSubmit={submit}>
              <div className="uaf-field">
                <label htmlFor="email">Official email</label>
                <input
                  id="email" className="uaf-input" type="email" required
                  value={email} onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@university.edu"
                />
              </div>
              <div className="uaf-field">
                <label htmlFor="pw">Password</label>
                <input
                  id="pw" className="uaf-input" type="password" required
                  value={password} onChange={(e) => setPassword(e.target.value)}
                />
              </div>
              {error && <div className="uaf-alert uaf-alert-error" style={{ marginBottom: 14 }}>{error}</div>}
              <button className="uaf-button uaf-button-primary" style={{ width: "100%" }} disabled={busy}>
                {busy ? "Signing in…" : "Sign in"}
              </button>
            </form>
            <p className="uaf-muted" style={{ marginTop: 16, fontSize: 13 }}>
              First time? <Link href="/claim" style={{ color: "var(--uaf-accent-600)" }}>Claim your account</Link> against your employee record (P.No + CNIC).
            </p>
          </div>
        </div>
      </div>
    </>
  );
}
