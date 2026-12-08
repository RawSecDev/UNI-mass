"use client";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { Hero, Panel } from "@/components/bits";
import { api } from "@/lib/api";

type GuideResponse = {
  title: string;
  markdown: string;
};

export default function UserGuidePage() {
  const [guide, setGuide] = useState<GuideResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<GuideResponse>("/v1/user-guide")
      .then(setGuide)
      .catch((e: Error) => setError(e.message));
  }, []);

  const denied = error?.startsWith("403") ?? false;
  const markdown = guide?.markdown.replace(/^# [^\n]+\n+/, "") ?? "";

  return (
    <>
      <Hero
        compact
        eyebrow="Restricted tester guide"
        title="Demo user guide"
        lede="Accounts, roles, workflow chains, and safe testing paths for the local demonstration university."
      />
      <section className="um-section">
        {!guide && !error && (
          <Panel title="Loading guide" badge={<span className="um-status">restricted</span>}>
            <p className="um-muted" style={{ padding: 18 }}>Checking authorization and loading the guide…</p>
          </Panel>
        )}
        {denied && (
          <Panel title="Access restricted" badge={<span className="um-status um-status-rejected">owner/admin only</span>}>
            <div style={{ padding: 18 }}>
              <p>
                This guide contains local demonstration credentials. It is available only to the platform owner
                and the university system administrator.
              </p>
              <p className="um-muted">Use an authorized administrator account to view it.</p>
            </div>
          </Panel>
        )}
        {error && !denied && (
          <Panel title="Guide unavailable" badge={<span className="um-status um-status-overdue">error</span>}>
            <p style={{ padding: 18 }}>{error}</p>
          </Panel>
        )}
        {guide && (
          <Panel title={guide.title} badge={<span className="um-status um-status-verified">owner + university admin</span>} padded>
            <article className="um-guide-markdown">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  table: ({ node: _node, ...props }) => (
                    <div className="um-guide-table-wrap"><table {...props} /></div>
                  ),
                }}
              >
                {markdown}
              </ReactMarkdown>
            </article>
          </Panel>
        )}
      </section>
    </>
  );
}
