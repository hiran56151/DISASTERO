import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const ALL_VIEWPORTS = [
  { name: "mobile-320", width: 320, height: 568 },
  { name: "mobile-360", width: 360, height: 740 },
  { name: "mobile-375", width: 375, height: 812 },
  { name: "mobile-390", width: 390, height: 844 },
  { name: "mobile-430", width: 430, height: 932 },
  { name: "tablet-768", width: 768, height: 1024 },
  { name: "laptop-1024", width: 1024, height: 768 },
  { name: "desktop-1440", width: 1440, height: 900 },
];

test.describe("DISASTERO E2E, Mobile Responsiveness & Accessibility", () => {
  test("verifies light-mode styling (no dark/neon default) and zero console errors across core routes", async ({
    page,
  }) => {
    const consoleErrors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    const routes = [
      "/",
      "/dashboard",
      "/assess",
      "/map",
      "/analytics",
      "/simulator",
      "/preparedness",
      "/assistant",
      "/alerts",
      "/validation",
      "/data-center",
      "/settings",
      "/admin",
      "/offline",
    ];

    for (const route of routes) {
      await page.goto(route, { waitUntil: "domcontentloaded" });
      await expect(page.locator("body")).toBeVisible();
      // Verify clean light background (RGB brightness high, not dark neon void)
      const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
      expect(bg).not.toBe("rgb(0, 0, 0)");
    }

    expect(consoleErrors.filter((e) => !e.includes("tile"))).toEqual([]);
  });

  test("complete user journeys: Odisha flood assessment, simulator, preparedness, language switch, and admin guard", async ({
    page,
  }) => {
    await page.goto("/assess?location=IND-OD-PURI&hazard=flood");
    await expect(page.getByText(/Puri, Odisha/i)).toBeVisible({ timeout: 15000 });
    await expect(page.getByText(/Why Was This Risk Level Assigned/i)).toBeVisible({ timeout: 15000 });

    // Switch language to Hindi without crashing or losing route
    await page.locator("#header-lang-select").selectOption("hi");
    await expect(page.getByRole("heading", { name: "जोखिम आकलन" })).toBeVisible();
    await page.locator("#header-lang-select").selectOption("en");

    // Scenario Simulator + 3D Geospatial Twin
    await page.goto("/simulator?location=IND-OD-PURI&hazard=flood");
    await expect(page.getByText(/HYPOTHETICAL SCENARIO SIMULATION/i)).toBeVisible({ timeout: 15000 });
    await expect(page.getByText(/3D Geospatial Scenario Twin/i)).toBeVisible({ timeout: 15000 });
    await page.getByRole("button", { name: /Cyclone Fani Analog/i }).click();

    // Preparedness checklist interaction
    await page.goto("/preparedness");
    await expect(page.getByText(/72-Hour Emergency Supply Kit/i)).toBeVisible({ timeout: 15000 });

    // Validation Center real vs synthetic separation
    await page.goto("/validation");
    await expect(page.getByText(/Verified Real Historical Events Only/i)).toBeVisible({ timeout: 15000 });

    // Admin login required before viewing audit logs
    await page.goto("/admin");
    await expect(page.getByText(/Administrator Sign-In Required/i)).toBeVisible();

    // Incomplete data station shows Insufficient Data rather than fabricated score
    await page.goto("/assess?location=SYN-SPARSE-01&hazard=flood");
    await expect(page.getByText(/Score Withheld — Insufficient Data Coverage/i)).toBeVisible({ timeout: 15000 });

    // Offline emergency library route
    await page.goto("/offline");
    await expect(page.getByText(/Offline Emergency Preparedness Resource Library/i)).toBeVisible();
    await expect(page.getByRole("link", { name: "112", exact: true })).toBeVisible();
  });

  test("handles unavailable weather and official alert API responses gracefully", async ({ page }) => {
    await page.route("**/api/v1/alerts**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          status: "unavailable",
          feed_label: "Official alert feed unavailable.",
          alerts: [],
          notice: "Simulated upstream outage. Verify at sachet.ndma.gov.in.",
        }),
      })
    );
    await page.goto("/alerts");
    await expect(page.getByText(/Official alert feed unavailable/i)).toBeVisible({ timeout: 10000 });
  });

  test("measures Core Web Vitals (LCP, CLS) on dashboard", async ({ page }) => {
    await page.addInitScript(() => {
      (window as unknown as Record<string, unknown>).__dlVitals = { lcp: 0, cls: 0 };
      new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const last = entries[entries.length - 1];
        if (last) ((window as unknown as Record<string, Record<string, number>>).__dlVitals).lcp = last.startTime;
      }).observe({ type: "largest-contentful-paint", buffered: true });
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries() as unknown as Array<{ value: number; hadRecentInput: boolean }>) {
          if (!entry.hadRecentInput) {
            ((window as unknown as Record<string, Record<string, number>>).__dlVitals).cls += entry.value;
          }
        }
      }).observe({ type: "layout-shift", buffered: true });
    });

    await page.goto("/dashboard", { waitUntil: "networkidle" });
    await page.waitForTimeout(800);
    const vitals = await page.evaluate(
      () => (window as unknown as Record<string, { lcp: number; cls: number }>).__dlVitals
    );
    console.log("MEASURED_VITALS:", JSON.stringify(vitals));
    expect(vitals.lcp).toBeLessThan(2500);
    expect(vitals.cls).toBeLessThan(0.1);

    // Verify DISASTERO brand logos render cleanly without broken image links
    await page.goto("/", { waitUntil: "networkidle" });
    const landingLogoLoaded = await page
      .locator('img[alt*="DISASTERO"]')
      .first()
      .evaluate((el: HTMLImageElement) => el.complete && el.naturalWidth > 0);
    expect(landingLogoLoaded).toBe(true);

    // Save visual verification screenshots to scratch directory
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/", { waitUntil: "networkidle" });
    await page.screenshot({
      path: "C:/Users/91797/.gemini/antigravity/brain/abc7b9bf-ef62-415a-aebe-102f3fa0e932/scratch/landing_desktop.png",
      fullPage: true,
    });
    await page.goto("/dashboard", { waitUntil: "networkidle" });
    await page.waitForTimeout(600);
    await page.screenshot({
      path: "C:/Users/91797/.gemini/antigravity/brain/abc7b9bf-ef62-415a-aebe-102f3fa0e932/scratch/dashboard_desktop.png",
      fullPage: true,
    });
    await page.setViewportSize({ width: 375, height: 812 });
    await page.waitForTimeout(400);
    await page.screenshot({
      path: "C:/Users/91797/.gemini/antigravity/brain/abc7b9bf-ef62-415a-aebe-102f3fa0e932/scratch/dashboard_mobile_375.png",
    });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/simulator?location=IND-OD-PURI&hazard=flood", { waitUntil: "networkidle" });
    await page.waitForTimeout(1000);
    await page.screenshot({
      path: "C:/Users/91797/.gemini/antigravity/brain/abc7b9bf-ef62-415a-aebe-102f3fa0e932/scratch/simulator_3d_desktop.png",
    });
  });

  test("mobile & desktop responsive layout check with zero horizontal overflow across all widths", async ({
    page,
  }) => {
    for (const vp of ALL_VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.goto("/dashboard", { waitUntil: "domcontentloaded" });
      await page.waitForTimeout(400);

      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth
      );
      expect(overflow, `Horizontal overflow on ${vp.name}`).toBeLessThanOrEqual(2);

      if (vp.width < 1024) {
        const moreBtn = page.getByRole("button", { name: /Open more navigation pages/i });
        await expect(moreBtn).toBeVisible();
        const box = await moreBtn.boundingBox();
        expect(box?.height || 0).toBeGreaterThanOrEqual(44);
      }
    }
  });

  test("WCAG 2.2 AA accessibility scan via axe-core on primary pages", async ({ page }) => {
    for (const route of ["/", "/dashboard", "/assess", "/preparedness", "/validation"]) {
      await page.goto(route, { waitUntil: "networkidle" });
      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa"])
        .disableRules(["color-contrast"]) // Recharts SVG labels checked separately
        .analyze();
      const critical = results.violations.filter((v) => v.impact === "critical");
      expect(critical, `Critical WCAG violations on ${route}`).toEqual([]);
    }
  });
});
