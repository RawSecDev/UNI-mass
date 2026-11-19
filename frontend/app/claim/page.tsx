"use client";

import Link from "next/link";
import { useState } from "react";

import { ThemeSwitch } from "@/components/theme";

export default function Claim() {
  const [step, setStep] = useState<"start" | "verify" | "done">("start");
  const [form, setForm] = useState({ p_no: "", cnic: "", email: "", code: "", password: "" });
  const [claimId, setClaimId] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  async function start(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const res = await fetch("/api/v1/accounts/claim/start/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ p_no: form.p_no, cnic: form.cnic, email: form.email }),
    });
    const data = await res.json();
    if (!res.ok) {
      setError(data.detail || "Claim failed.");
      return;
    }
    setClaimId(data.claim_id);
    setMsg(`Verification code sent to ${data.sent_to}`);
    setStep("verify");
  }

  async function verify(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const res = await fetch("/api/v1/accounts/claim/verify/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ claim_id: claimId, code: form.code, password: form.password }),
    });
    const data = await res.json();
    if (!res.ok) {
      setError(data.detail || "Verification failed.");
      return;
    }
    setStep("done");
  }

  const set = (k: string) => (e: any) => setForm({ ...form, [k]: e.target.value });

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
            <h3 className="uaf-panel-title">Claim your account</h3>
            <span className="uaf-status">{step === "start" ? "step 1/2" : step === "verify" ? "step 2/2" : "done"}</span>
          </div>
          <div className="uaf-panel-body">
            {step === "start" && (
              <form onSubmit={start}>
                <div className="uaf-field"><label>P.No (employee number)</label><input className="uaf-input" required value={form.p_no} onChange={set("p_no")} placeholder="e.g. 36395" /></div>
                <div className="uaf-field"><label>CNIC</label><input className="uaf-input" required value={form.cnic} onChange={set("cnic")} placeholder="#####-#######-#" /></div>
                <div className="uaf-field"><label>Email</label><input className="uaf-input" type="email" required value={form.email} onChange={set("email")} /></div>
                {error && <div className="uaf-alert uaf-alert-error" style={{ marginBottom: 14 }}>{error}</div>}
                <button className="uaf-button uaf-button-primary" style={{ width: "100%" }}>Send verification code</button>
              </form>
            )}
            {step === "verify" && (
              <form onSubmit={verify}>
                <div className="uaf-alert uaf-alert-success" style={{ marginBottom: 14 }}>{msg}</div>
                <div className="uaf-field"><label>Verification code</label><input className="uaf-input" required value={form.code} onChange={set("code")} placeholder="6-digit code" /></div>
                <div className="uaf-field"><label>Set password</label><input className="uaf-input" type="password" required minLength={8} value={form.password} onChange={set("password")} /></div>
                {error && <div className="uaf-alert uaf-alert-error" style={{ marginBottom: 14 }}>{error}</div>}
                <button className="uaf-button uaf-button-primary" style={{ width: "100%" }}>Create account</button>
              </form>
            )}
            {step === "done" && (
              <>
                <div className="uaf-alert uaf-alert-success" style={{ marginBottom: 14 }}>Account created and linked to your employee record.</div>
                <Link className="uaf-button uaf-button-primary" style={{ width: "100%" }} href="/login">Sign in</Link>
              </>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
