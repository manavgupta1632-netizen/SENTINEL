import { test, expect } from "@playwright/test";
import { stamp } from "../src/services/api";
test("displayed time rolls over at minute boundaries", () => {
  expect(stamp(59.98)).toBe("01:00.0");
  expect(stamp(60.06)).toBe("01:00.1");
});
test("demo to reviewed evidence and upload", async ({ page, request }) => {
  await page.goto("/");
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Synthetic demo");
  await expect(page.getByLabel("Recording", { exact: true })).toContainText(
    "Synthetic",
  );
  await click("Zone Editor");
  await page.getByLabel("Name", { exact: true }).fill("East");
  await page.locator("video").evaluate(
    (v: HTMLVideoElement) =>
      new Promise<void>((r) => {
        if (v.readyState) r();
        else v.onloadedmetadata = () => r();
      }),
  );
  const canvas = page.locator(".drawing");
  const box = (await canvas.boundingBox())!;
  for (const [x, y] of [
    [0.21, 0.2],
    [0.68, 0.2],
    [0.68, 0.83],
    [0.21, 0.83],
  ])
    await canvas.click({ position: { x: x * box.width, y: y * box.height } });
  await click("Save region");
  await expect(page.getByText("East · zone", { exact: false })).toBeVisible();
  await click("Back to monitoring");
  await click("Start");
  await click("Pause");
  await expect(page.getByLabel("Recording progress")).toBeVisible();
  await click("Resume");
  await expect(page.getByText("completed", { exact: true })).toBeVisible({
    timeout: 30000,
  });
  await expect(page.getByText("entry", { exact: true })).toBeVisible();
  await click("Review history");
  await expect(page.getByAltText("Evidence snapshot")).toBeVisible();
  await click("confirmed");
  await expect(
    page.locator("button.chosen:not(.card)", { hasText: "confirmed" }),
  ).toBeVisible();
  await click("Analytics");
  await click("Demo sources");
  await expect(page.locator(".recharts-surface").first()).toBeVisible();
  await click("Model Evaluation");
  await expect(page.getByText("Imported test manifests")).toBeVisible();
  await click("Settings");
  await expect(page.getByText("Source files")).toBeVisible();
  await expect(page.getByText(/Weapon-like|Experimental knife/)).toHaveCount(0);
  await click("Monitoring");
  const v = (await (await request.get("/api/videos")).json())[0];
  const buffer = await (
    await request.get("/api/videos/" + v.id + "/media")
  ).body();
  await page
    .locator("input[type=file]")
    .setInputFiles({ name: "upload.mp4", mimeType: "video/mp4", buffer });
  await expect(page.getByLabel("Recording", { exact: true })).toContainText(
    "upload.mp4",
  );
  await page.setViewportSize({ width: 390, height: 800 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  page.on("dialog", (d) => d.accept());
  await click("Camera");
  await expect(page.getByText("Finish recording")).toBeVisible();
  await page.waitForFunction(
    () => document.querySelector("article video")!.currentTime > 4,
    undefined,
    { timeout: 10000 },
  );
  await click("Finish recording");
  await expect(page.getByLabel("Recording", { exact: true })).toContainText(
    "Camera test.mp4",
    { timeout: 12000 },
  );
});

test.afterAll(async ({ request }, info) => {
  if (info.status !== "passed") return;
  await request.post("/__finish");
});
test("unnamed regions, validation, editing and persistence", async ({
  page,
}) => {
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Synthetic demo").click();
  await expect(page.getByLabel("Recording", { exact: true })).toContainText(
    "Synthetic",
  );
  await button("Zone Editor").click();
  await expect(page.getByLabel("Recording", { exact: true })).toBeEnabled();
  await page.waitForFunction(() => document.querySelector("video")?.readyState);
  const canvas = page.locator(".drawing");
  const point = async (x: number, y: number) => {
    const b = (await canvas.boundingBox())!;
    await page.mouse.click(b.x + b.width * x, b.y + b.height * y);
  };
  for (const [x, y] of [
    [0.1, 0.2],
    [0.8, 0.2],
    [0.8, 0.95],
    [0.1, 0.95],
  ])
    await point(x, y);
  await expect(button("Save region")).toBeEnabled();
  await expect(canvas.locator("circle")).toHaveCount(4);
  await button("Save region").click();
  await expect(page.getByRole("status")).toContainText("Zone 1");
  await page.reload();
  await expect(page.getByText(/Zone 1 · zone/)).toBeVisible();
  await button("Edit").click();
  const name = page.getByLabel("Name", { exact: true });
  await name.fill("Revised");
  await button("Save region").click();
  await expect(page.getByText(/Revised · zone/)).toBeVisible();
  await page.getByLabel("Geometry").selectOption("line");
  await point(0.3, 0.2);
  await button("Save region").click();
  await expect(page.locator(".form [role=alert]")).toContainText("endpoint");
  await point(0.3, 0.85);
  await name.fill("Revised");
  await button("Save region").click();
  await expect(page.locator(".form [role=alert]")).toContainText("unique");
  await expect(canvas.locator("circle")).toHaveCount(2);
  await name.fill("Gate");
  await button("Save region").click();
  await expect(page.getByText(/Gate · line/)).toBeVisible();
  await page.getByTitle("Delete region", { exact: true }).last().click();
  await expect(page.getByText(/Gate · line/)).toHaveCount(0);
  await page.getByLabel("Geometry").selectOption("fence");
  const rect = (await canvas.boundingBox())!;
  await page.mouse.move(rect.x + rect.width * 0.2, rect.y + rect.height * 0.3);
  await page.mouse.down();
  await page.mouse.move(rect.x + rect.width * 0.6, rect.y + rect.height * 0.9, {
    steps: 6,
  });
  await page.mouse.up();
  await expect(canvas.locator("circle")).toHaveCount(4);
  await button("Save region").click();
  await expect(page.getByText(/Fence 1 · fence/)).toBeVisible();
  await button("Play video").click();
  await button("Pause video").click();
  await button("Back to monitoring").click();
  await button("Start").click();
  await expect(page.getByAltText("Tracked frame")).toBeVisible();
  await button("Stop").click();
  await expect(page.getByText("stopped", { exact: true })).toBeVisible();
  await button("Show source").click();
  await button("Show output").click();
  await button("Zone Editor").click();
  await page.getByTitle("Delete region", { exact: true }).last().click();
  await expect(page.getByText(/Fence 1 · fence/)).toHaveCount(0);
  await button("Back to monitoring").click();
  await expect(page.locator(".overlay polygon")).toHaveCount(1);
  await expect(page.getByText(/Regions have changed/)).toBeVisible();
  await button("Settings").click();
  await page.getByLabel(/Minimum confidence/).fill("0.52");
  await expect(page.getByLabel("CPU inference threads")).toHaveValue("2");
  await page.getByLabel("CPU inference threads").selectOption("1");
  await page.getByLabel(/Experimental zone filter/).check();
  await page.getByLabel(/Small-person detection/).selectOption("both");
  await page.getByLabel("Left edge (%)").fill("20");
  await button("Save settings").click();
  await expect(page.getByText("Saved for future runs.")).toBeVisible();
  await page.reload();
  await button("Settings").click();
  await expect(page.getByLabel(/Minimum confidence/)).toHaveValue("0.52");
  await expect(page.getByLabel("CPU inference threads")).toHaveValue("1");
  await expect(page.getByLabel(/Experimental zone filter/)).toBeChecked();
  await page.getByLabel(/Experimental zone filter/).uncheck();
  await expect(page.getByLabel(/Small-person detection/)).toHaveValue("both");
  await expect(page.getByLabel("Left edge (%)")).toHaveValue("20");
  await page.getByLabel(/Small-person detection/).selectOption("off");
  await button("Save settings").click();
  await expect(page.getByText("Saved for future runs.")).toBeVisible();
});

test("preset workflow across all available scenarios", async ({
  page,
  request,
}) => {
  test.setTimeout(150000);
  await page.goto("/");
  await expect(page.locator(".presets button")).toHaveCount(4);
  await expect(
    page.getByText(/knife candidate|experimental knife/i),
  ).toHaveCount(0);
  const scenarios = [
    ["Restricted movement", "repeated turns", "repeat visit"],
    ["Border crossing", "crossing"],
    ["Loitering", "presence", "stationary"],
    ["Fence region", "fence entry", "fence exit"],
  ];
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  for (const [name, ...events] of scenarios) {
    const button = page.locator(".presets button").filter({ hasText: name });
    await button.click();
    await expect(
      page.getByRole("button", { name: "Start", exact: true }),
    ).toBeEnabled({ timeout: 15000 });
    await click("Start");
    await expect(page.getByText("completed", { exact: true })).toBeVisible({
      timeout: 40000,
    });
    const feed = page.locator(".card b");
    if (name === "Restricted movement") {
      await expect(feed.filter({ hasText: /^re-entry$/ })).toHaveCount(1);
      await expect(feed.filter({ hasText: /^repeat visit$/ })).toHaveCount(0);
    }
    if (name === "Fence region") {
      await expect(feed).toHaveText(["fence entry", "fence exit"]);
      await feed.last().click();
      await expect(page.locator('.timeline button[aria-pressed="true"]')).toContainText("fence exit");
    } else {
      await click("Review history");
    }
    if (name !== "Restricted movement")
      await expect(page.locator(".card")).toHaveCount(1);
    if (name === "Restricted movement")
      await expect(page.locator(".card").first()).toContainText("entry");
    for (const kind of events) {
      if (name === "Restricted movement" && kind === "repeated turns")
        await page.locator(".card").nth(1).click();
      if (name === "Restricted movement" && kind === "repeat visit")
        await page.locator(".card").first().click();
      const item = page.locator(".timeline button").filter({ hasText: kind });
      await item.first().click();
      await expect(item.first()).toHaveAttribute("aria-pressed", "true");
      await expect(page.getByAltText("Evidence snapshot")).toBeVisible();
    }
    if (name === "Fence region") {
      await expect(page.locator(".timeline button")).toHaveCount(2);
      await click("dismissed");
      await expect(
        page.locator(".timeline small").filter({ hasText: "dismissed" }),
      ).toHaveCount(2);
    }
    await click("Monitoring");
  }
});

test("version comparison, filtering and local exports", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Model Evaluation", exact: true })
    .click();
  const data = await (await request.get("/api/comparison")).json();
  const models = await (await request.get("/api/benchmarks")).json();
  const visits = await (await request.get("/api/benchmarks/visits")).json();
  const density = await (await request.get("/api/benchmarks/density")).json();
  if (density.length) {
    const table = page.getByRole("table", { name: "Recording comparison" });
    await expect(table.locator("tbody tr")).toHaveCount(density.length);
    await expect(table.locator("tbody tr").first()).toContainText(
      density[0].scene,
    );
    const csv = page.waitForEvent("download");
    await page.getByText("Download comparison CSV").click();
    expect((await csv).suggestedFilename()).toBe("sentinel-density.csv");
  } else {
    await expect(
      page.getByText("No local recording comparison available."),
    ).toBeVisible();
  }
  if (visits.length) {
    const table = page.getByRole("table", { name: "Prolonged visit results" });
    await expect(table.locator("tbody tr")).toHaveCount(visits.length);
    for (const run of visits) {
      const row = table.getByRole("row").filter({ hasText: run.hz + " Hz" });
      await expect(row.locator("td").nth(4)).toHaveText(String(run.tp));
      if (run.switches !== undefined) {
        await expect(row.locator("td").nth(5)).toHaveText(
          `${run.previous_switches} → ${run.switches}`,
        );
      }
      await expect(row.locator("td").nth(2)).toHaveText(run.later.join(" / "));
    }
  }
  if (models.length) {
    await expect(page.getByText("Local detector comparison")).toBeVisible();
    await expect(page.locator("#benchmarks tbody tr")).toHaveCount(
      models.filter((m: { subset: string }) => m.subset === "development")
        .length,
    );
    await page.locator("#benchmarks select").selectOption("validation");
    await expect(page.locator("#benchmarks tbody tr")).toHaveCount(
      models.filter((m: { subset: string }) => m.subset === "validation")
        .length,
    );
  }
  if (!data) {
    await expect(page.getByText(/No local benchmark/)).toBeVisible();
    return;
  }
  const run = data.versions[data.versions.length - 1];
  await expect(page.locator(".comparison h2").first()).toHaveText(data.source);
  await page.getByLabel("Case outcome").selectOption("missed");
  await expect(page.locator(".cases tbody tr")).toHaveCount(run.fn);
  await page.locator(".inspectClip").first().click();
  const video = page.getByLabel("Benchmark source");
  await expect
    .poll(() => video.evaluate((v: HTMLVideoElement) => v.currentTime))
    .toBeCloseTo(
      data.cases.find((c: { status: string }) => c.status === "missed")
        .expected,
      1,
    );
  await page.getByText("Close clip").click();
  const downloaded = page.waitForEvent("download");
  await page.getByText("cases CSV", { exact: true }).click();
  expect((await downloaded).suggestedFilename()).toBe("sentinel-cases.csv");
  await page.getByLabel("Case outcome").selectOption("all");
  await expect(page.locator(".cases tbody tr")).toHaveCount(data.cases.length);
  await page.emulateMedia({ media: "print" });
  const pdf = await page.pdf({
    preferCSSPageSize: true,
    path:
      process.env.SENTINEL_EXPORT === "1"
        ? "../reports/v12/SENTINEL-evaluation.pdf"
        : undefined,
  });
  expect(pdf.subarray(0, 4).toString()).toBe("%PDF");
  await page.emulateMedia({ media: "screen" });
  await page.setViewportSize({ width: 390, height: 800 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});

test("slow refresh, live resources and stop while paused", async ({ page }) => {
  await page.goto("/");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await button("Synthetic demo").click();
  await button("Start").click();
  await expect(page.getByLabel("Recording progress")).toBeVisible();
  await page.route("**/api/sessions", async (route) => {
    const response = await route.fetch();
    await new Promise((resolve) => setTimeout(resolve, 800));
    await route.fulfill({ response });
  });
  await expect(page.locator(".progressBox")).toContainText(/[1-9][0-9]*%/, {
    timeout: 8000,
  });
  await expect(
    page.locator(".stats article").filter({ hasText: "Mean CPU" }),
  ).toContainText(/\d+\.\d%/);
  await expect(
    page.locator(".stats article").filter({ hasText: "Peak RAM" }),
  ).toContainText(/\d+ MiB/);
  await button("Pause").click();
  await expect(button("Resume")).toBeEnabled();
  await page.setViewportSize({ width: 390, height: 800 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await button("Stop").click();
  await expect(page.getByText("stopped", { exact: true })).toBeVisible({
    timeout: 10000,
  });
  await expect(button("Stop")).toBeDisabled();
  await expect(page.getByLabel("Recording progress")).toHaveCount(0);
});
test("retry preserves draft and keyboard points save", async ({ page }) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  await page.route(
    "**/api/videos/*/zones",
    (route) => route.fulfill({ status: 503, json: { detail: "Unavailable" } }),
    { times: 1 },
  );
  await button("Synthetic demo").click();
  await expect(button("Retry regions")).toBeVisible();
  await button("Zone Editor").click();
  const name = page.getByLabel("Name", { exact: true });
  await name.fill("Keyboard polygon");
  await expect(button("Save region")).toBeDisabled();
  await button("Retry regions").click();
  await expect(button("Save region")).toBeEnabled();
  await expect(name).toHaveValue("Keyboard polygon");
  await page.getByText("Enter coordinates by keyboard").press("Enter");
  for (const [x, y] of [
    [10, 10],
    [80, 10],
    [40, 80],
  ]) {
    await page.getByLabel("Horizontal (%)").fill(String(x));
    await page.getByLabel("Vertical (%)").fill(String(y));
    await page.getByLabel("Vertical (%)").press("Enter");
  }
  await button("Save region").press("Enter");
  await expect(
    page.getByText("Keyboard polygon · zone", { exact: false }),
  ).toBeVisible();
});
