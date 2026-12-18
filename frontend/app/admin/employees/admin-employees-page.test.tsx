import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AdminEmployees from "./page";
import { api } from "@/lib/api";

vi.mock("@/lib/api", () => ({ api: vi.fn() }));

function mock(roles:string[]) {
  vi.mocked(api).mockImplementation((path:string) => {
    if (path === "/v1/accounts/me") return Promise.resolve({ roles: roles.map((role) => ({ role })) });
    if (path.startsWith("/v1/people/employees/")) return Promise.resolve({ results: [] });
    if (path.startsWith("/v1/people/change-requests/")) return Promise.resolve({ results: [] });
    return Promise.resolve({});
  });
}

describe("AdminEmployees", () => {
  beforeEach(() => vi.clearAllMocks());
  it("shows employee master-profile administration to university admins", async () => {
    mock(["ADMIN"]);
    render(<AdminEmployees />);
    expect(await screen.findByText(/Employee search/)).toBeInTheDocument();
    expect(screen.getByText(/Pending profile-change requests/)).toBeInTheDocument();
  });
  it("blocks ordinary users in the interface", async () => {
    mock(["FACULTY"]);
    render(<AdminEmployees />);
    expect(await screen.findByText("Access restricted")).toBeInTheDocument();
  });
});
