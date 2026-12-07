import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import DirectoryPage from "./page";
import { api } from "@/lib/api";

vi.mock("@/lib/api", () => ({ api: vi.fn() }));

describe("Directory quick test account provisioning", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api).mockImplementation((path: string, init?: RequestInit) => {
      if (path.includes("create_with_account")) {
        return Promise.resolve({
          id: "emp-new", p_no: "EMP-099", full_name: "Quick Test User", designation: "LECTURER",
          appointment_type: "BPS_REGULAR", bps_grade: 18, org_unit_name: "Computer Science",
          faculty_name: "Computing", official_email: "quick@north.test", is_active: true,
          login: { email: "quick@north.test", username: "quick", password: "Quick@12345" },
          temporary_testing_account: true,
        });
      }
      if (path.startsWith("/v1/org/faculties")) return Promise.resolve({ results: [{ id: "fac-1", name: "Computing" }] });
      if (path.startsWith("/v1/org/units")) return Promise.resolve({ results: [{ id: "unit-1", name: "Computer Science", faculty: "fac-1" }] });
      return Promise.resolve({ results: [] });
    });
  });

  it("shows the temporary provisioning workflow and creates an immediate login", async () => {
    render(<DirectoryPage />);
    fireEvent.click(screen.getByRole("button", { name: /quick test user/i }));
    expect(screen.getByText("Temporary test account provisioning")).toBeInTheDocument();
    expect(screen.getByText(/no signup, invitation, claim, or OTP step/i)).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText("Test Faculty One"), { target: { value: "Quick Test User" } });
    fireEvent.change(screen.getByPlaceholderText("blank = auto-generate"), { target: { value: "quick@north.test" } });
    fireEvent.change(screen.getByPlaceholderText("blank = Test@12345"), { target: { value: "Quick@12345" } });
    fireEvent.click(screen.getByRole("button", { name: /create test account/i }));

    expect(await screen.findByText(/Account ready — sign in immediately/i)).toBeInTheDocument();
    expect(screen.getByText("quick@north.test / Quick@12345")).toBeInTheDocument();
    await waitFor(() => expect(api).toHaveBeenCalledWith(
      expect.stringContaining("create_with_account"),
      expect.objectContaining({ method: "POST" }),
    ));
  });
});
