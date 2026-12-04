import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { RegisterForm } from "@/components/register-form";
import type { Register } from "@/lib/registers";

vi.mock("@/lib/api", () => ({
  api: vi.fn(() => Promise.resolve({ results: [] })),
}));

const reg: Register = {
  key: "teaching",
  model: "teachingassignment",
  label: "Teaching",
  columns: ["course_code"],
  fields: [
    { name: "course_code", label: "Course code", type: "text" },
    { name: "credit_hours", label: "Credit hours", type: "number" },
  ],
};

describe("RegisterForm", () => {
  it("renders register fields and private evidence upload", () => {
    render(<RegisterForm reg={reg} form={{}} setForm={() => {}} onSave={() => {}} onCancel={() => {}} />);
    expect(screen.getByText("Course code")).toBeInTheDocument();
    expect(screen.getByText("Credit hours")).toBeInTheDocument();
    expect(screen.getByText(/Attach evidence file/i)).toBeInTheDocument();
  });

  it("passes entered values through the shared form state and save action", () => {
    const onSave = vi.fn();
    render(<RegisterForm reg={reg} form={{ course_code: "CS-101" }} setForm={() => {}} onSave={onSave} onCancel={() => {}} />);
    expect(screen.getByDisplayValue("CS-101")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /save draft/i }));
    expect(onSave).toHaveBeenCalledTimes(1);
  });
});
