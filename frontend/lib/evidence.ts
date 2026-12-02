"use client";

import { api, getToken } from "@/lib/api";

// SAR evidence endpoints — shared by /sar (reviewer view) and /events (owner entry).

export async function uploadEvidenceFile(sarId: string, paramId: string, file: File) {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("parameter", paramId);
  const res = await fetch(`/api/v1/sar/sars/${sarId}/evidence`, {
    method: "POST",
    headers: { Authorization: `Bearer ${getToken() ?? ""}` },
    credentials: "same-origin",
    body: fd,
  });
  if (!res.ok) throw new Error(await res.text());
}

export async function attachEvidenceUrl(sarId: string, paramId: string, url: string) {
  await api(`/v1/sar/sars/${sarId}/evidence_url`, {
    method: "POST",
    body: JSON.stringify({ parameter: paramId, url }),
  });
}

export async function removeEvidenceLink(sarId: string, linkId: string) {
  await api(`/v1/sar/sars/${sarId}/remove_evidence`, {
    method: "POST",
    body: JSON.stringify({ link_id: linkId }),
  });
}
