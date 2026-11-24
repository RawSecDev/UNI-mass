"use client";

import { useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";

const DUTY_SECONDS = 8 * 3600;

export function useDutyToday() {
  const [record, setRecord] = useState<any>(null);
  const [loaded, setLoaded] = useState(false);

  async function refresh() {
    try {
      const d = await api<any>("/v1/accounts/attendance/today/");
      setRecord(d.record);
    } catch {
      setRecord(null);
    } finally {
      setLoaded(true);
    }
  }

  useEffect(() => { refresh(); }, []);
  return { record, loaded, refresh };
}

export function fmtHMS(totalSec: number) {
  const neg = totalSec < 0;
  const s = Math.abs(Math.floor(totalSec));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${neg ? "-" : ""}${h}:${pad(m)}:${pad(sec)}`;
}

/** Live 8-hour duty countdown chip for the topbar. */
export function DutyClock() {
  const { record, loaded } = useDutyToday();
  const [left, setLeft] = useState<number | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!record) { setLeft(null); return; }
    const end = new Date(record.check_in).getTime() + DUTY_SECONDS * 1000;
    const tick = () => setLeft(Math.round((end - Date.now()) / 1000));
    tick();
    timer.current = setInterval(tick, 1000);
    return () => { if (timer.current) clearInterval(timer.current); };
  }, [record]);

  if (!loaded || !record || left === null) return null;

  const over = left <= 0;
  return (
    <span
      title={over ? "Duty time complete" : `Duty ends at ${new Date(record.duty_end).toLocaleTimeString()}`}
      style={{
        display: "inline-flex", alignItems: "center", gap: 6,
        padding: "5px 11px", borderRadius: 999,
        fontFamily: "Geist Mono, monospace", fontSize: 12.5, fontWeight: 700,
        letterSpacing: 0.4, flexShrink: 0,
        background: over ? "var(--uaf-gray-200, rgba(128,128,128,.15))" : "linear-gradient(180deg, rgba(255,200,80,.32), rgba(255,174,0,.24))",
        border: over ? "1.5px solid var(--uaf-gray-400, rgba(128,128,128,.4))" : "1.5px solid #e6a700",
        color: "inherit",
        boxShadow: over ? "none" : "0 0 10px rgba(255,190,60,.3)",
      }}>
      ◷ {over ? "duty over" : fmtHMS(left)}
    </span>
  );
}
