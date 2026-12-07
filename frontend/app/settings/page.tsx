"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { applyTheme } from "@/components/theme";
import { api, clearTokens } from "@/lib/api";

type Prefs = { in_app: boolean; email: boolean; sms: boolean };
type TemplateDraft = { id?: string; key: string; subject: string; body: string };

const ROLE_ADMIN = new Set(["ADMIN", "REGISTRAR"]);

function readLocal(key: string): string | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage?.getItem(key) ?? null;
  } catch {
    return null;
  }
}

function writeLocal(key: string, value: string) {
  try {
    window.localStorage?.setItem(key, value);
  } catch {}
}

function roleNames(user: any): string[] {
  return (user?.roles ?? []).map((r: any) => r.role ?? r);
}

function Toggle({ label, detail, checked, onChange }: {
  label: string; detail: string; checked: boolean; onChange: (v: boolean) => void;
}) {
  return (
    <button type="button" className={`um-setting-toggle${checked ? " on" : ""}`}
      aria-pressed={checked} onClick={() => onChange(!checked)}>
      <span>
        <strong>{label}</strong>
        <small>{detail}</small>
      </span>
      <span className="um-switch" aria-hidden="true"><span /></span>
    </button>
  );
}

function Message({ text }: { text: string }) {
  if (!text) return null;
  const bad = /fail|error|incorrect|denied/i.test(text);
  return <div className={`um-alert ${bad ? "um-alert-danger" : "um-alert-success"}`} style={{ marginTop: 12 }}>{text}</div>;
}

export default function SettingsPage() {
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState<any>(null);
  const [prefs, setPrefs] = useState<Prefs>({ in_app: true, email: true, sms: false });
  const [theme, setTheme] = useState("dark");
  const [sidebar, setSidebar] = useState("1");
  const [passwords, setPasswords] = useState({ current_password: "", new_password: "", confirm: "" });
  const [sessions, setSessions] = useState<any[]>([]);
  const [adminData, setAdminData] = useState<any>(null);
  const [tenantForm, setTenantForm] = useState<any>(null);
  const [template, setTemplate] = useState<TemplateDraft>({ key: "", subject: "", body: "" });
  const [msg, setMsg] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState("");

  const isAdmin = useMemo(() => roleNames(user).some((r) => ROLE_ADMIN.has(r)), [user]);

  function say(key: string, text: string) {
    setMsg((m) => ({ ...m, [key]: text }));
    window.setTimeout(() => setMsg((m) => ({ ...m, [key]: "" })), 5000);
  }

  async function load() {
    setLoading(true);
    try {
      const [me, pref, sessionData] = await Promise.all([
        api<any>("/v1/accounts/me"),
        api<Prefs>("/v1/notifications/preferences"),
        api<any>("/v1/accounts/sessions").catch(() => ({ results: [] })),
      ]);
      setUser(me);
      setPrefs(pref);
      setSessions(sessionData.results ?? []);
      if (roleNames(me).some((r) => ROLE_ADMIN.has(r))) {
        try {
          const data = await api<any>("/v1/settings/tenant/");
          setAdminData(data);
          setTenantForm({
            name: data.tenant.name,
            contact_email: data.tenant.contact_email || "",
            portal_title: data.settings.branding.portal_title,
            primary_color: data.settings.branding.primary_color,
            footer_note: data.settings.branding.footer_note,
            require_evidence_for_verification: data.settings.security.require_evidence_for_verification,
            strict_profile_verification: data.settings.security.strict_profile_verification,
            allow_test_provisioning: data.settings.security.allow_test_provisioning,
            default_period_kind: data.settings.reports.default_period_kind,
            show_quality_warnings: data.settings.reports.show_quality_warnings,
          });
          const first = data.email_templates?.[0];
          if (first) setTemplate(first);
        } catch {
          setAdminData(null);
        }
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    setTheme(readLocal("unimass_theme") || "dark");
    setSidebar(readLocal("unimass_sidebar") ?? "1");
    load();
  }, []);

  async function savePrefs() {
    setSaving("prefs");
    try {
      const next = await api<Prefs>("/v1/notifications/preferences", { method: "PATCH", body: JSON.stringify(prefs) });
      setPrefs(next);
      say("prefs", "Notification preferences saved.");
    } catch (e: any) { say("prefs", `Could not save preferences: ${e.message}`); }
    finally { setSaving(""); }
  }

  async function changePassword() {
    if (passwords.new_password !== passwords.confirm) {
      say("password", "New password confirmation does not match.");
      return;
    }
    setSaving("password");
    try {
      await api("/v1/accounts/change-password", { method: "POST", body: JSON.stringify(passwords) });
      say("password", "Password changed. Signing you out for security…");
      window.setTimeout(() => { clearTokens(); location.href = "/login"; }, 1400);
    } catch (e: any) { say("password", `Password change failed: ${e.message}`); }
    finally { setSaving(""); }
  }

  async function saveTenant() {
    setSaving("tenant");
    try {
      const payload = {
        name: tenantForm.name,
        contact_email: tenantForm.contact_email,
        settings: {
          branding: {
            portal_title: tenantForm.portal_title,
            primary_color: tenantForm.primary_color,
            footer_note: tenantForm.footer_note,
          },
          security: {
            require_evidence_for_verification: tenantForm.require_evidence_for_verification,
            strict_profile_verification: tenantForm.strict_profile_verification,
            allow_test_provisioning: tenantForm.allow_test_provisioning,
          },
          reports: {
            default_period_kind: tenantForm.default_period_kind,
            show_quality_warnings: tenantForm.show_quality_warnings,
          },
        },
      };
      const data = await api<any>("/v1/settings/tenant", { method: "PATCH", body: JSON.stringify(payload) });
      setAdminData(data);
      say("tenant", "University configuration saved.");
    } catch (e: any) { say("tenant", `Could not save university settings: ${e.message}`); }
    finally { setSaving(""); }
  }

  async function saveTemplate() {
    setSaving("template");
    try {
      const path = template.id ? `/v1/settings/email-templates/${template.id}` : "/v1/settings/email-templates";
      const saved = await api<any>(path, { method: template.id ? "PATCH" : "POST", body: JSON.stringify(template) });
      setTemplate(saved);
      const data = await api<any>("/v1/settings/tenant/");
      setAdminData(data);
      say("template", "Email template saved.");
    } catch (e: any) { say("template", `Could not save template: ${e.message}`); }
    finally { setSaving(""); }
  }

  async function revokeAllSessions() {
    setSaving("sessions");
    try {
      await api("/v1/accounts/sessions/revoke-all", { method: "POST", body: "{}" });
      say("sessions", "All sessions signed out. Returning to sign in…");
      window.setTimeout(() => { clearTokens(); location.href = "/login"; }, 1000);
    } catch (e: any) { say("sessions", `Could not revoke sessions: ${e.message}`); }
    finally { setSaving(""); }
  }

  function chooseTheme(next: string) {
    setTheme(next);
    applyTheme(next);
  }

  function chooseSidebar(next: string) {
    setSidebar(next);
    writeLocal("unimass_sidebar", next);
    document.documentElement.style.setProperty("--sidenav-w", next === "1" ? "224px" : "66px");
    say("appearance", "Sidebar preference saved.");
  }

  if (loading) {
    return <div className="um-panel um-panel-body"><span className="um-spinner" /> Loading settings…</div>;
  }

  return (
    <>
      <Hero
        compact
        eyebrow="Settings"
        title="Control center"
        lede="Account security, notifications, appearance, and role-aware university configuration — all in one place."
        actions={<>
          <Link href="/profile" className="um-button um-button-secondary um-btn--compact">Open profile</Link>
          <button className="um-button um-button-secondary um-btn--compact" type="button"
            onClick={() => { clearTokens(); location.href = "/login"; }}>Sign out</button>
        </>}
      />

      <div className="um-settings-grid">
        <Panel title="Account" badge={<span className="um-badge">{user?.email}</span>} padded>
          <div className="um-settings-account">
            <div className="um-settings-avatar">{(user?.first_name || user?.email || "U").slice(0, 1).toUpperCase()}</div>
            <div>
              <h4>{user?.first_name || user?.username || "UNI-MASS user"}</h4>
              <p className="um-muted">Signed in as {user?.email}</p>
              <div className="um-settings-role-list">
                {roleNames(user).map((r) => <span key={r} className="um-badge">{r}</span>)}
              </div>
            </div>
          </div>
          <div className="um-actions" style={{ marginTop: 18 }}>
            <Link href="/profile" className="um-button um-button-primary um-btn--compact">Complete faculty profile</Link>
          </div>
        </Panel>

        <Panel title="Security" padded>
          <div className="um-field">
            <label htmlFor="current-password">Current password</label>
            <input id="current-password" className="um-input" type="password" autoComplete="current-password"
              value={passwords.current_password}
              onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })} />
          </div>
          <div className="um-field">
            <label htmlFor="new-password">New password</label>
            <input id="new-password" className="um-input" type="password" autoComplete="new-password"
              value={passwords.new_password}
              onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })} />
          </div>
          <div className="um-field">
            <label htmlFor="confirm-password">Confirm new password</label>
            <input id="confirm-password" className="um-input" type="password" autoComplete="new-password"
              value={passwords.confirm}
              onChange={(e) => setPasswords({ ...passwords, confirm: e.target.value })} />
          </div>
          <button className="um-button um-button-primary" type="button" disabled={saving === "password"} onClick={changePassword}>
            {saving === "password" ? "Updating…" : "Change password"}
          </button>
          <p className="um-muted" style={{ marginTop: 10, fontSize: 13 }}>
            For security, all active refresh sessions are revoked after a password change.
          </p>
          <Message text={msg.password || ""} />

          <div className="um-session-box">
            <div className="um-session-head">
              <strong>Active sessions</strong>
              <span className="um-badge">{sessions.length}</span>
            </div>
            {sessions.length === 0 && <p className="um-muted">Only the current browser session is active.</p>}
            {sessions.slice(0, 4).map((session) => (
              <div className="um-session-row" key={session.id}>
                <span>{session.current ? "This device" : "Browser session"}</span>
                <small>expires {session.expires_at ? new Date(session.expires_at).toLocaleDateString() : "soon"}</small>
              </div>
            ))}
            <button className="um-button um-button-secondary um-btn--compact" type="button"
              disabled={saving === "sessions"} onClick={revokeAllSessions}>
              {saving === "sessions" ? "Signing out…" : "Sign out everywhere"}
            </button>
            <Message text={msg.sessions || ""} />
          </div>
        </Panel>

        <Panel title="Notifications" padded>
          <div className="um-settings-toggle-list">
            <Toggle label="In-app notifications" detail="Workflow, verification, report and datapool alerts inside the portal."
              checked={prefs.in_app} onChange={(v) => setPrefs({ ...prefs, in_app: v })} />
            <Toggle label="Email notifications" detail="Receive important workflow and verification updates by email."
              checked={prefs.email} onChange={(v) => setPrefs({ ...prefs, email: v })} />
            <Toggle label="SMS notifications" detail="Reserved for urgent alerts where SMS is configured by the university."
              checked={prefs.sms} onChange={(v) => setPrefs({ ...prefs, sms: v })} />
          </div>
          <button className="um-button um-button-primary" type="button" disabled={saving === "prefs"} onClick={savePrefs}>
            {saving === "prefs" ? "Saving…" : "Save notification preferences"}
          </button>
          <Message text={msg.prefs || ""} />
        </Panel>

        <Panel title="Appearance" padded>
          <div className="um-field">
            <label>Theme</label>
            <div className="um-segmented">
              {[
                ["dark", "Dark"],
                ["light", "Light"],
                ["system", "Auto"],
              ].map(([key, label]) => (
                <button key={key} type="button" className={theme === key ? "active" : ""} onClick={() => chooseTheme(key)}>{label}</button>
              ))}
            </div>
          </div>
          <div className="um-field">
            <label>Default sidebar</label>
            <div className="um-segmented">
              <button type="button" className={sidebar === "1" ? "active" : ""} onClick={() => chooseSidebar("1")}>Expanded</button>
              <button type="button" className={sidebar === "0" ? "active" : ""} onClick={() => chooseSidebar("0")}>Collapsed</button>
            </div>
          </div>
          <p className="um-muted" style={{ fontSize: 13 }}>Theme and layout preferences are stored locally on this device.</p>
          <Message text={msg.appearance || ""} />
        </Panel>
      </div>

      {isAdmin && tenantForm && (
        <section className="um-section" style={{ marginTop: 18 }}>
          <div className="um-section-header">
            <div>
              <span className="um-eyebrow">University administration</span>
              <h2>Tenant configuration</h2>
              <p className="um-muted">Visible only to ADMIN and REGISTRAR roles.</p>
            </div>
          </div>

          <div className="um-settings-grid">
            <Panel title="Branding & portal" padded>
              <div className="um-field"><label>University name</label>
                <input className="um-input" value={tenantForm.name} onChange={(e) => setTenantForm({ ...tenantForm, name: e.target.value })} /></div>
              <div className="um-field"><label>Contact email</label>
                <input className="um-input" type="email" value={tenantForm.contact_email} onChange={(e) => setTenantForm({ ...tenantForm, contact_email: e.target.value })} /></div>
              <div className="um-field"><label>Portal title</label>
                <input className="um-input" value={tenantForm.portal_title} onChange={(e) => setTenantForm({ ...tenantForm, portal_title: e.target.value })} /></div>
              <div className="um-field"><label>Primary accent</label>
                <input className="um-input" type="color" value={tenantForm.primary_color} onChange={(e) => setTenantForm({ ...tenantForm, primary_color: e.target.value })} /></div>
              <div className="um-field"><label>Footer note</label>
                <textarea className="um-textarea" value={tenantForm.footer_note} onChange={(e) => setTenantForm({ ...tenantForm, footer_note: e.target.value })} /></div>
            </Panel>

            <Panel title="Operational defaults" padded>
              <div className="um-settings-toggle-list">
                <Toggle label="Require evidence" detail="Encourage evidence-backed verification decisions."
                  checked={tenantForm.require_evidence_for_verification}
                  onChange={(v) => setTenantForm({ ...tenantForm, require_evidence_for_verification: v })} />
                <Toggle label="Strict profile verification" detail="Use controlled verification lifecycle for profile records."
                  checked={tenantForm.strict_profile_verification}
                  onChange={(v) => setTenantForm({ ...tenantForm, strict_profile_verification: v })} />
                <Toggle label="Test provisioning" detail="Keep disabled in production; development-only flexible account creation."
                  checked={tenantForm.allow_test_provisioning}
                  onChange={(v) => setTenantForm({ ...tenantForm, allow_test_provisioning: v })} />
                <Toggle label="Quality warnings" detail="Show datapool readiness and quality findings in report screens."
                  checked={tenantForm.show_quality_warnings}
                  onChange={(v) => setTenantForm({ ...tenantForm, show_quality_warnings: v })} />
              </div>
              <div className="um-field" style={{ marginTop: 14 }}>
                <label>Default report period</label>
                <select className="um-select" value={tenantForm.default_period_kind}
                  onChange={(e) => setTenantForm({ ...tenantForm, default_period_kind: e.target.value })}>
                  <option value="ACADEMIC_YEAR">Academic year</option>
                  <option value="FISCAL_YEAR">Fiscal year</option>
                  <option value="CALENDAR_YEAR">Calendar year</option>
                  <option value="SEMESTER">Semester</option>
                </select>
              </div>
              <button className="um-button um-button-primary" type="button" disabled={saving === "tenant"} onClick={saveTenant}>
                {saving === "tenant" ? "Saving…" : "Save university settings"}
              </button>
              <Message text={msg.tenant || ""} />
            </Panel>

            <div style={{ gridColumn: "1 / -1" }}><Panel title="Email templates" badge={<span className="um-badge">{adminData?.email_templates?.length || 0}</span>} padded>
              <div className="um-template-layout">
                <div className="um-template-list">
                  {(adminData?.email_templates ?? []).map((t: any) => (
                    <button key={t.id} type="button" className={template.id === t.id ? "active" : ""}
                      onClick={() => setTemplate(t)}>{t.key}</button>
                  ))}
                  <button type="button" onClick={() => setTemplate({ key: "", subject: "", body: "" })}>+ New template</button>
                </div>
                <div>
                  {!template.id && (
                    <div className="um-field"><label>Template key</label>
                      <input className="um-input" value={template.key} placeholder="verification_notice"
                        onChange={(e) => setTemplate({ ...template, key: e.target.value })} /></div>
                  )}
                  {template.id && <p className="um-muted" style={{ marginTop: 0 }}>Template key: <strong>{template.key}</strong></p>}
                  <div className="um-field"><label>Subject</label>
                    <input className="um-input" value={template.subject}
                      onChange={(e) => setTemplate({ ...template, subject: e.target.value })} /></div>
                  <div className="um-field"><label>Body</label>
                    <textarea className="um-textarea" rows={7} value={template.body}
                      onChange={(e) => setTemplate({ ...template, body: e.target.value })} /></div>
                  <button className="um-button um-button-primary" type="button" disabled={saving === "template"} onClick={saveTemplate}>
                    {saving === "template" ? "Saving…" : template.id ? "Update template" : "Create template"}
                  </button>
                  <Message text={msg.template || ""} />
                </div>
              </div>
            </Panel></div>
          </div>
        </section>
      )}
    </>
  );
}
