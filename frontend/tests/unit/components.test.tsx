import React from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProvenanceBadge, RiskBadge } from "@/components/common/RiskBadge";
import { TRANSLATIONS } from "@/lib/i18n/translations";

describe("DISASTERO UI Components", () => {
  it("renders accessible RiskBadge with label and score", () => {
    render(<RiskBadge category="High" score={72.4} />);
    expect(screen.getByText("High")).toBeDefined();
    expect(screen.getByText("(72.4/100)")).toBeDefined();
  });

  it("clearly distinguishes verified real vs synthetic records", () => {
    const { rerender } = render(<ProvenanceBadge isSynthetic={false} />);
    expect(screen.getByText("Verified Real Record")).toBeDefined();

    rerender(<ProvenanceBadge isSynthetic={true} />);
    expect(screen.getByText("Synthetic (Seed 42)")).toBeDefined();
  });

  it("provides full multilingual translation dictionaries for en, hi, or, te", () => {
    expect(TRANSLATIONS.en.brand).toBe("DISASTERO");
    expect(TRANSLATIONS.hi.brand.length).toBeGreaterThan(0);
    expect(TRANSLATIONS.or.brand.length).toBeGreaterThan(0);
    expect(TRANSLATIONS.te.brand.length).toBeGreaterThan(0);
  });
});
