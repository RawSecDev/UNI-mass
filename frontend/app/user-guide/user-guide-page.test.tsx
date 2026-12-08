import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import UserGuidePage from "./page";
import { api } from "@/lib/api";

vi.mock("@/lib/api", () => ({ api: vi.fn() }));

describe("UserGuidePage", () => {
  beforeEach(() => vi.clearAllMocks());

  it("renders the protected markdown guide for an authorized user", async () => {
    vi.mocked(api).mockResolvedValue({
      title: "UNI-MASS demo user guide",
      markdown: "# UNI-MASS local demo user guide\n\n## Demo passwords\n\nAll account passwords are `Test@12345`.\n\n| Login | Role |\n|---|---|\n| admin@uaf.test | ADMIN |",
    });
    render(<UserGuidePage />);
    expect(await screen.findByText("Demo passwords")).toBeInTheDocument();
    expect(screen.getByText("admin@uaf.test")).toBeInTheDocument();
    expect(screen.getByText("owner + university admin")).toBeInTheDocument();
  });

  it("shows an access-restricted state when the API denies the user", async () => {
    vi.mocked(api).mockRejectedValue(new Error("403: forbidden"));
    render(<UserGuidePage />);
    expect(await screen.findByText("Access restricted")).toBeInTheDocument();
    expect(screen.getByText(/platform owner and the university system administrator/)).toBeInTheDocument();
  });
});
