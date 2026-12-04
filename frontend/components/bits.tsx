import React from "react";

export function StatusPill({ status }: { status?: string }) {
  const key = (status || "unknown").toLowerCase().replace(/[\s_]+/g, "-");
  return <span className={`um-status um-status-${key}`}>{status || "—"}</span>;
}

export function Kpi({
  label,
  value,
  detail,
}: {
  label: string;
  value: React.ReactNode;
  detail?: string;
}) {
  return (
    <div className="um-card">
      <span className="um-card-label">{label}</span>
      <span className="um-card-value">{value}</span>
      {detail && <span className="um-card-detail">{detail}</span>}
    </div>
  );
}

export function Panel({
  title,
  badge,
  children,
  padded = false,
}: {
  title: string;
  badge?: React.ReactNode;
  children: React.ReactNode;
  padded?: boolean;
}) {
  return (
    <div className="um-panel">
      <div className="um-panel-header">
        <h3 className="um-panel-title">{title}</h3>
        {badge}
      </div>
      {padded ? <div className="um-panel-body">{children}</div> : children}
    </div>
  );
}

export function Hero({
  eyebrow,
  title,
  lede,
  compact = false,
  actions,
}: {
  eyebrow: string;
  title: React.ReactNode;
  lede?: React.ReactNode;
  compact?: boolean;
  actions?: React.ReactNode;
}) {
  return (
    <header className={`um-hero${compact ? " um-hero-compact" : ""}`}>
      <span className="um-eyebrow">{eyebrow}</span>
      <h1>{title}</h1>
      {lede && <p className="um-lede">{lede}</p>}
      {actions && <div className="um-actions">{actions}</div>}
    </header>
  );
}
