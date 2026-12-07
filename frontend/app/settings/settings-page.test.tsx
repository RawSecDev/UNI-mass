import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import SettingsPage from "./page";
import { api } from "@/lib/api";

vi.mock("@/lib/api", () => ({
  api: vi.fn(),
  clearTokens: vi.fn(),
}));

function mockApi(roles: string[]) {
  vi.mocked(api).mockImplementation((path: string) => {
    if (path === "/v1/accounts/me") {
      return Promise.resolve({ email: "admin@north.test", first_name: "North Admin", username: "north.admin", roles: roles.map((role) => ({ role })) });
    }
    if (path === "/v1/notifications/preferences") {
      return Promise.resolve({ in_app: true, email: true, sms: false });
    }
    if (path.startsWith("/v1/settings/tenant")) {
      return Promise.resolve({
        tenant: { name: "North Test University", code: "north-test", contact_email: "admin@north.test" },
        settings: {
          branding: { portal_title: "North Portal", primary_color: "#ffae00", footer_note: "Footer" },
          security: { require_evidence_for_verification: true, strict_profile_verification: true, allow_test_provisioning: false },
          reports: { default_period_kind: "ACADEMIC_YEAR", show_quality_warnings: true },
        },
        email_templates: [],
      });
    }
    return Promise.resolve({});
  });
}

describe("SettingsPage", () => {
  beforeEach(() => vi.clearAllMocks());

  it("renders user settings and admin tenant controls for tenant administrators", async () => {
    mockApi(["ADMIN"]);
    render(<SettingsPage />);
    expect(await screen.findByText("Control center")).toBeInTheDocument();
    expect(screen.getByText("In-app notifications")).toBeInTheDocument();
    expect(screen.getByText("Tenant configuration")).toBeInTheDocument();
    expect(screen.getByText("Email templates")).toBeInTheDocument();
  });

  it("hides tenant administration from ordinary faculty users", async () => {
    mockApi(["FACULTY"]);
    render(<SettingsPage />);
    expect(await screen.findByText("Control center")).toBeInTheDocument();
    expect(screen.getByText("Appearance")).toBeInTheDocument();
    expect(screen.queryByText("Tenant configuration")).not.toBeInTheDocument();
  });

  it("updates notification toggles locally before saving", async () => {
    mockApi(["FACULTY"]);
    render(<SettingsPage />);
    const sms = await screen.findByRole("button", { name: /SMS notifications/i });
    expect(sms).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(sms);
    await waitFor(() => expect(sms).toHaveAttribute("aria-pressed", "true"));
  });
});
