"use client";

import type { Evidence } from "@/lib/sar-types";

/** Evidence attachment chips — file downloads, external links, optional remove. */
export function EvidenceChips({ items, canManage, onRemove }: {
  items?: Evidence[];
  canManage?: boolean;
  onRemove?: (linkId: string) => void;
}) {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 4, alignItems: "center" }}>
      {(items ?? []).map((ev, i) => (
        <span key={ev.id ?? i} style={{ display: "inline-flex", alignItems: "center", gap: 2 }}>
          {ev.url ? (
            <a className="uaf-status"
              style={{ fontSize: 10.5, padding: "1px 7px", lineHeight: 1.6, textDecoration: "none", maxWidth: 140, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
              href={ev.url} target="_blank" rel="noopener noreferrer"
              title={ev.url}>
              🔗 {(ev.label || ev.url)!.length > 16 ? (ev.label || ev.url)!.slice(0, 14) + "…" : (ev.label || ev.url)}
            </a>
          ) : (
            <a className="uaf-status uaf-status-verified"
              style={{ fontSize: 10.5, padding: "1px 7px", lineHeight: 1.6, textDecoration: "none", maxWidth: 140, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
              href={`/api/v1/evidence/files/${ev.file_id}/download`}
              title={`sha256 ${ev.sha256 ?? ""}`}>
              ⤓ {(ev.name ?? "").length > 16 ? ev.name!.slice(0, 14) + "…" : ev.name}
            </a>
          )}
          {canManage && ev.id && onRemove && (
            <button type="button" title="Remove evidence"
              onClick={() => onRemove(ev.id!)}
              style={{
                border: "none", background: "none", cursor: "pointer",
                fontSize: 11, lineHeight: 1, padding: 1, opacity: 0.55,
                color: "inherit",
              }}>✕</button>
          )}
        </span>
      ))}
    </div>
  );
}
