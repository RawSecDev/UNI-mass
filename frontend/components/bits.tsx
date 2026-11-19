import React from "react";

export function StatusPill({ status }: { status?: string }) {
  const key = (status || "unknown").toLowerCase().replace(/[\s_]+/g, "-");
  return <span className={`uaf-status uaf-status-${key}`}>{status || "—"}</span>;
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
    <div className="uaf-card">
      <span className="uaf-card-label">{label}</span>
      <span className="uaf-card-value">{value}</span>
      {detail && <span className="uaf-card-detail">{detail}</span>}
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
    <div className="uaf-panel">
      <div className="uaf-panel-header">
        <h3 className="uaf-panel-title">{title}</h3>
        {badge}
      </div>
      {padded ? <div className="uaf-panel-body">{children}</div> : children}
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
    <header className={`uaf-hero${compact ? " uaf-hero-compact" : ""}`}>
      <span className="uaf-eyebrow">{eyebrow}</span>
      <h1>{title}</h1>
      {lede && <p className="uaf-lede">{lede}</p>}
      {actions && <div className="uaf-actions">{actions}</div>}
    </header>
  );
}
