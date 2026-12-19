import { expect, test } from "./fixtures.js";

const org = "rancho-norte";
const user = { org, email: "ana@example.test", full_name: "Ana", is_superuser: false, demo_org: null };

async function simulate(page, { failSave = false, available = true, superuser = false } = {}) {
  const account = { ...user, org: superuser ? null : org, is_superuser: superuser };
  await page.addInitScript((value) => localStorage.setItem("fierro.session", JSON.stringify(value)), {
    id: "avisos-local", api_key: "token-local", user: account,
  });
  await page.route("/v1/auth/me", (route) => route.fulfill({ json: account }));
  await page.route(/\/v1\/readings\?/, (route) => route.fulfill({ json: { readings: [], next_cursor: null } }));
  await page.route("/v1/orgs", (route) => route.fulfill({ json: { orgs: [
    { slug: org, name: "Rancho Norte" }, { slug: "otro-rancho", name: "Otro Rancho" },
  ] } }));
  let saved = { enabled: false, silence_minutes: 10 };
  const requests = [];
  await page.route(/\/v1\/devices(?:\?|$)/, (route) => route.fulfill({ json: {
    silence_minutes: saved.silence_minutes, checked_at: "2026-12-18T12:00:00Z", devices: [
      { device_id: "norte", last_seen: "2026-12-18T11:45:00Z", pending_count: 7, agent_version: "1.0" },
      { device_id: "sur", last_seen: "2026-12-18T11:59:00Z", pending_count: 0, agent_version: "1.0" },
      { device_id: "sin-fecha", last_seen: null, pending_count: null },
    ],
  } }));
  await page.route("/v1/station-alerts/preferences?*", (route) => {
    const request = route.request();
    const scope = new URL(request.url()).searchParams.get("org");
    if (request.method() === "PUT") {
      expect(request.headers()["content-type"]).toBe("application/json");
      expect(request.headers().authorization).toBe("Bearer token-local");
      const body = request.postDataJSON();
      requests.push({ org: scope, ...body });
      if (failSave) return route.fulfill({ status: 503, json: { detail: "Servicio de prueba no disponible" } });
      saved = body;
    }
    return route.fulfill({ json: { ...saved, org: scope, email: user.email, available, demo: false } });
  });
  return requests;
}

async function openStations(page) {
  const nav = page.getByRole("navigation", { name: "Secciones del panel" });
  if (!(await nav.getByRole("button", { name: "Estaciones", exact: true }).isVisible())) await nav.locator("summary").click();
  await nav.getByRole("button", { name: "Estaciones", exact: true }).click();
}

for (const width of [375, 1440]) {
  test(`avisos optativos y estados honestos a ${width}px`, async ({ page }, info) => {
    await page.setViewportSize({ width, height: 1000 });
    const requests = await simulate(page);
    await page.goto("/");
    await openStations(page);
    const stations = page.getByRole("region", { name: "Estaciones", exact: true });
    await expect(stations.getByText("Sin reporte", { exact: true })).toBeVisible();
    await expect(stations.getByText("Reportando", { exact: true })).toBeVisible();
    await expect(stations.getByText("Sin fecha de reporte válida", { exact: true })).toBeVisible();
    await expect(stations.getByText("Por enviar, en su último reporte")).toHaveCount(3);
    const form = page.getByRole("form", { name: "Preferencias de avisos" });
    const toggle = form.getByRole("checkbox", { name: "Recibir avisos por correo" });
    await expect(toggle).not.toBeChecked();
    await toggle.check();
    await form.getByLabel("Marcar Sin reporte después de (minutos)").fill("20");
    await form.getByRole("button", { name: "Guardar avisos" }).click();
    await expect(form.getByRole("status")).toHaveText("Avisos por correo activados.");
    await expect(stations.getByText("Sin reporte", { exact: true })).toHaveCount(0);
    expect(requests).toEqual([{ org, enabled: true, silence_minutes: 20 }]);
    await expect(form.getByText(user.email, { exact: true })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    const path = info.outputPath(`avisos-${width}.png`);
    await page.screenshot({ path, fullPage: true, style: ".dashboard-skip { visibility: hidden !important; }" });
    await info.attach(`avisos-${width}`, { path, contentType: "image/png" });
    await toggle.uncheck();
    await form.getByRole("button", { name: "Guardar avisos" }).click();
    await expect(form.getByRole("status")).toHaveText("Avisos por correo desactivados.");
  });
}

test("error al guardar conserva preferencias para reintentar", async ({ page }) => {
  await simulate(page, { failSave: true });
  await page.goto("/");
  await openStations(page);
  const form = page.getByRole("form", { name: "Preferencias de avisos" });
  await form.getByRole("checkbox").check();
  await form.getByLabel("Marcar Sin reporte después de (minutos)").fill("30");
  await form.getByRole("button", { name: "Guardar avisos" }).click();
  await expect(form.getByRole("alert")).toContainText("No se pudieron guardar");
  await expect(form.getByRole("checkbox")).toBeChecked();
  await expect(form.getByRole("spinbutton")).toHaveValue("30");
  await expect(form.getByText("Avisos por correo activados.")).toHaveCount(0);
});

test("sin servicio de correo se explica la falta de disponibilidad", async ({ page }) => {
  await simulate(page, { available: false });
  await page.goto("/");
  await openStations(page);
  const form = page.getByRole("form", { name: "Preferencias de avisos" });
  await expect(form.getByRole("checkbox")).toBeDisabled();
  await expect(form.getByRole("status")).toContainText("El servicio de correo aún no está disponible");
});

test("superusuario configura únicamente la organización elegida", async ({ page }) => {
  const requests = await simulate(page, { superuser: true });
  await page.goto("/");
  await openStations(page);
  await page.getByLabel("Organización de las estaciones").selectOption("otro-rancho");
  const form = page.getByRole("form", { name: "Preferencias de avisos" });
  await expect(form.getByText("otro-rancho", { exact: true })).toBeVisible();
  await form.getByRole("checkbox").check();
  await form.getByRole("button", { name: "Guardar avisos" }).click();
  await expect(form.getByRole("status")).toHaveText("Avisos por correo activados.");
  expect(requests[0].org).toBe("otro-rancho");
  await page.getByLabel("Organización de las estaciones").selectOption(org);
  await expect(page.getByRole("form", { name: "Preferencias de avisos" }).getByText(org, { exact: true })).toBeVisible();
  await expect(page.getByRole("form", { name: "Preferencias de avisos" }).getByText("otro-rancho", { exact: true })).toHaveCount(0);
});
