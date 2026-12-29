import { expect, test, type Page } from "@playwright/test";
import type { Plan, Trip } from "../src/types";

async function stops(page: Page) {
  for (const [field, query] of [
    ["Origin", "Heidelberg"],
    ["Destination", "Mannheim"],
  ]) {
    const input = page.getByRole("combobox", { name: field, exact: true });
    await input.fill(query);
    await expect(page.getByRole("option").first()).toContainText(query);
    await input.press("Enter");
  }
}
const submit = (page: Page) =>
  page.getByRole("button", { name: "Compare routes" }).click();

test("load editing, regional conversion, validation and keyboard search", async ({
  page,
}) => {
  await page.goto("/");
  await submit(page);
  await expect(page.getByRole("alert")).toContainText("Select an origin");
  const load = page.locator("#load");
  await load.fill("1000");
  await expect(load).toHaveValue("1,000");
  await load.press("Home");
  await load.press("ArrowRight");
  await load.press("2");
  await expect(load).toHaveValue("12,000");
  await expect
    .poll(() => load.evaluate((node: HTMLInputElement) => node.selectionStart))
    .toBe(2);
  await load.fill("125000.25");
  await expect(load).toHaveValue("125,000.25");
  await page.getByText("Metric", { exact: true }).click();
  await expect(load).toHaveValue("56,699.16");
  await expect(page.getByText("16.1 km")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.getByText("US", { exact: true }).click();
  await expect(load).toHaveValue("125,000.25");
  await stops(page);
  for (const invalid of ["", "-40", "200001", "bad", "30.001", "1,2"]) {
    await load.fill(invalid);
    await submit(page);
    await expect(page.getByRole("alert")).toContainText("Enter a load");
  }
  await page.getByTitle("Swap origin and destination").click();
  await expect(page.locator("#Origin")).toHaveValue(/Mannheim/);
  await page.getByTitle("Reset trip").click();
  await expect(page.locator("#Origin")).toHaveValue("");
});

test("live HGV alternatives, corridor, forecasts and responsive trip review", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await stops(page);
  await page.locator("#load").fill("30000.05");
  let count = 0;
  page.on("request", (r) => {
    if (r.url().includes("/routes/plan/")) count++;
  });
  const pending = page.waitForResponse((r) =>
    r.url().includes("/routes/plan/"),
  );
  await submit(page);
  const response = await pending;
  expect(response.ok()).toBeTruthy();
  const request: Trip = response.request().postDataJSON();
  expect(request.load_weight).toBe("30000.05");
  expect(request.checkpoint_interval).toBe(10);
  const data: Plan = await response.json();
  expect(data.scenarios).toHaveLength(49);
  expect(data.routes).toHaveLength(3);
  expect(new Set(data.routes.map((r) => JSON.stringify(r.geometry))).size).toBe(
    3,
  );
  const cards = page.locator(".route-card");
  await expect(cards).toHaveCount(3);
  await expect(page.locator(".heat-segment")).toHaveCount(
    data.routes[0].checkpoints.length - 1,
  );
  await expect(page.locator(".checkpoint")).toHaveCount(
    data.routes[0].checkpoints.length,
  );
  await cards.nth(1).click();
  await expect(cards.nth(1)).toHaveAttribute("aria-pressed", "true");
  await expect
    .poll(
      () =>
        page
          .locator("img.leaflet-tile")
          .evaluateAll(
            (tiles) =>
              tiles.filter(
                (t) =>
                  t instanceof HTMLImageElement &&
                  t.complete &&
                  t.naturalWidth === 256 &&
                  t.classList.contains("leaflet-tile-loaded"),
              ).length,
          ),
      { timeout: 30000 },
    )
    .toBeGreaterThan(0);
  await expect(page.locator(".heat-segment").first()).toBeAttached();
  await page.getByTitle("Show route lines").click();
  await expect(page.locator(".heat-segment")).toHaveCount(0);
  await page.getByTitle("Show weather risk along the selected route").click();
  const marker = page.locator(".checkpoint").first();
  await marker.click();
  const popup = page.locator(".leaflet-popup-content");
  await expect(popup).toContainText("mph");
  const before = await popup.innerText();
  const slider = page.getByRole("slider");
  await slider.press("End");
  await expect(page.locator("output")).toContainText("+48 hr");
  expect(await popup.innerText()).not.toEqual(before);
  await slider.press("Home");
  expect(await popup.innerText()).toEqual(before);
  expect(count).toBe(1);
  await page.locator(".leaflet-popup-close-button").click();
  for (const width of [360, 375, 390, 430, 768, 1024, 1280, 1440, 1600]) {
    await page.setViewportSize({ width, height: 900 });
    await page.getByTitle("Fit map to trip").click();
    await expect
      .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
      .toBe(width);
    await expect
      .poll(() =>
        marker.evaluate((el) => {
          const rect = el.getBoundingClientRect(),
            map = el.closest(".route-map")!.getBoundingClientRect();
          return (
            rect.width >= 14 &&
            rect.x >= map.x &&
            rect.right <= map.right &&
            rect.top >= map.top &&
            rect.bottom <= map.bottom
          );
        }),
      )
      .toBe(true);
    await page.screenshot({
      path: info.outputPath("planner-" + width + ".png"),
      fullPage: true,
    });
  }
  expect(errors).toEqual([]);
  await page.getByText("25 mi", { exact: true }).click();
  await expect(cards).toHaveCount(0);
});

test("plan error, retry, loading and unavailable future forecast", async ({
  page,
}) => {
  await page.goto("/");
  await stops(page);
  await page.locator("input[type=date]").fill("2035-01-10");
  let failed = false;
  await page.route("**/routes/plan/", async (route) => {
    if (failed) return route.continue();
    failed = true;
    await route.fulfill({
      status: 502,
      json: { detail: "Service unavailable" },
    });
  });
  await submit(page);
  await expect(page.getByRole("alert")).toContainText("Service unavailable");
  await page.getByText("Retry", { exact: true }).click();
  await expect(page.locator(".cards .skeleton").first()).toBeVisible();
  await expect(page.getByRole("alert")).toContainText("No recommendation");
  await expect(page.getByText("Recommended", { exact: true })).toHaveCount(0);
  await expect(page.locator("tbody tr").first()).toContainText("Unavailable");
});

// The HTTP response is changed only in this isolated browser context. The
// Django suite separately exercises the decision using threshold inputs.
test("mobile: no recommendation for a blocked destination", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await stops(page);
  await page.route("**/routes/plan/", async (route) => {
    const res = await route.fetch();
    const data: Plan = await res.json();
    for (const r of data.routes) {
      const last = r.checkpoints.at(-1)!;
      last.forecast[0] = { at: last.eta, wind: 60, rain: 0, snow: 0, risk: 4 };
      r.metrics[0].blocked = true;
      r.metrics[0].affected_checkpoints++;
    }
    data.scenarios[0].route_id = null;
    data.scenarios[0].explanation =
      "No safe option was identified because every available route contains a No Travel checkpoint.";
    await route.fulfill({ response: res, json: data });
  });
  await submit(page);
  await expect(page.getByRole("alert")).toContainText("No safe option");
  await expect(page.locator(".route-card .danger")).toHaveCount(3);
  await expect(page.locator(".reason")).toHaveCount(0);
  await expect(page.locator("tbody tr").last()).toContainText("No Travel");
  await expect(page.locator(".map-tabs")).not.toContainText("Best");
});
