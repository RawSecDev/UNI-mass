import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CvActions } from "@/components/cv-actions";
import { downloadApi, textApi } from "@/lib/api";

vi.mock("@/lib/api", () => ({
  textApi: vi.fn(() => Promise.resolve("<html><body>CV preview</body></html>")),
  downloadApi: vi.fn(() => Promise.resolve()),
}));

describe("CvActions", () => {
  beforeEach(() => vi.clearAllMocks());

  it("previews a faculty CV before offering PDF and Word downloads", async () => {
    render(<CvActions />);
    fireEvent.click(screen.getByRole("button", { name: "Full CV" }));
    await waitFor(() => expect(textApi).toHaveBeenCalledWith("/v1/people/employees/me/cv?cv_format=academic&output=html"));
    expect(screen.getByText("Full CV preview")).toBeInTheDocument();
    expect(screen.getByTitle("CV preview")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /download pdf/i }));
    await waitFor(() => expect(downloadApi).toHaveBeenCalledWith("/v1/people/employees/me/cv?cv_format=academic&output=pdf", "faculty-cv-academic.pdf"));
    fireEvent.click(screen.getByRole("button", { name: /download word/i }));
    await waitFor(() => expect(downloadApi).toHaveBeenCalledWith("/v1/people/employees/me/cv?cv_format=academic&output=docx", "faculty-cv-academic.docx"));
  });

  it("uses the platform report endpoint when an employee id is supplied", async () => {
    render(<CvActions employeeId="emp-1" compact />);
    fireEvent.click(screen.getByRole("button", { name: "CV-C" }));
    await waitFor(() => expect(textApi).toHaveBeenCalledWith("/v1/platform/reports/cv/emp-1/?cv_format=compact&output=html"));
  });
});
