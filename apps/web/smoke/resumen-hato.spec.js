import { expect, test } from "./fixtures.js";

const org = "rancho-norte";
const session = { id: "hato-local", api_key: "token-local", user: {
  org, email: "ganadera@example.test", full_name: "Ana", is_superuser: false,
} };
const peso = { event_id: "ultimo", captured_at: "2026-12-17T12:00:00Z", weight_kg: 405, device_id: "norte" };

async function simulate(page, { superuser = false, fail = false } = {}) {
  const user = { ...session.user, is_superuser: superuser, org: superuser ? null : org };
  await page.addInitScript((s) => localStorage.setItem("fierro.session", JSON.stringify(s)), { ...session, user });
  await page.route("/v1/auth/me", (route) => route.fulfill({ json: { ...user, demo_org: null } }));
  await page.route("/v1/devices", (route) => route.fulfill({ json: { devices: [] } }));
  await page.route(/\/v1\/readings\?/, (route) => route.fulfill({ json: { readings: [], next_cursor: null } }));
  await page.route("/v1/orgs", (route) => route.fulfill({ json: { orgs: [
    { slug: org, name: "Rancho Norte" }, { slug: "otro-rancho", name: "Otro Rancho" },
  ] } }));
  const requests = { summaries: [], readings: [] };
  let first = fail;
  requests.recover = () => { first = false; };
  await page.route("/v1/hato/resumen?*", (route) => {
    const url = new URL(route.request().url());
    requests.summaries.push(url);
    if (first) return route.fulfill({ status: 500, json: { detail: "Error de prueba" } });
    const scope = url.searchParams.get("org");
    return route.fulfill({ json: {
      org: scope, desde: url.searchParams.get("desde"), hasta: url.searchParams.get("hasta"),
      corte: "2026-12-18T12:00:00Z", incluye_pruebas: url.searchParams.get("incluir_pruebas") === "true",
      animales_con_lecturas: 2, lecturas: 7, ultima_captura: { ...peso, tag_id: "A-001" },
      animales: [{ tag_id: "A-001", lecturas: 5, pesos_validos: 2, ultimo: peso,
        anterior: { ...peso, event_id: "anterior", weight_kg: 400 }, variacion_kg: 5 },
      { tag_id: "B-002", lecturas: 2, pesos_validos: 0, ultimo: null, anterior: null, variacion_kg: null }],
      regla: "Variación entre los dos últimos pesos estables válidos del periodo.",
    } });
  });
  await page.route("/v1/animals", (route) => route.fulfill({ json: { animals: [
    { org, tag_id: "A-001", alias: "La Norteña", readings: 2, has_photo: false },
    { org: "otro-rancho", tag_id: "A-001", alias: "La Ajena", readings: 2, has_photo: false },
  ] } }));
  await page.route(/\/v1\/animals\/A-001\/readings\?/, (route) => {
    requests.readings.push(new URL(route.request().url()));
    return route.fulfill({ json: { readings: [], next_cursor: null } });
  });
  await page.route(/\/v1\/animals\/A-001\/journal\?/, (route) => route.fulfill({ json: { entries: [], next_cursor: null } }));
  const missing = { mxn: null, motivo: "falta_precio", fuente: {} };
  await page.route(/\/v1\/animals\/A-001\/dinero\?/, (route) => route.fulfill({ json: {
    tag_id: "A-001", dia: "2026-12-18", estado: "activa", precio: null,
    valor_hoy: missing, resultado: missing, ganancia_dia_mxn: missing, efecto_mercado_mxn: missing,
    costo_acumulado: { mxn: "0.00", por_categoria: {}, fuente: { movimientos: [] } },
    precio_minimo_kg: { mxn: null, motivo: "faltan_pesajes", fuente: {} }, roi: { valor: null, motivo: "falta_precio", fuente: {} },
  } }));
  await page.route(/\/v1\/dinero\/movimientos\?/, (route) => route.fulfill({ json: { movements: [] } }));
  return requests;
}

for (const width of [375, 1440]) {
  test(`resumen trazable y sin variaciones ficticias a ${width}px`, async ({ page }, info) => {
    await page.setViewportSize({ width, height: 1000 });
    await simulate(page);
    await page.goto("/");
    const summary = page.getByRole("region", { name: "Resumen del hato", exact: true });
    await expect(summary.getByText("+5 kg", { exact: true })).toBeVisible();
    await expect(summary.getByText("Faltan dos pesos válidos")).toBeVisible();
    await expect(summary.getByText(/Corte de la consulta/)).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    const path = info.outputPath(`resumen-${width}.png`);
    await summary.screenshot({ path, style: ".dashboard-sidebar { visibility: hidden !important; }" });
    await info.attach(`resumen-${width}`, { path, contentType: "image/png" });
  });
}

test("filtros explícitos y aviso de pruebas; error recuperable", async ({ page }) => {
  const requests = await simulate(page, { fail: true });
  await page.goto("/");
  const summary = page.getByRole("region", { name: "Resumen del hato", exact: true });
  await expect(summary.getByRole("alert")).toContainText("No se pudo actualizar");
  requests.recover();
  await summary.getByRole("button", { name: "Reintentar" }).click();
  await expect(summary.getByText("+5 kg", { exact: true })).toBeVisible();
  await summary.getByLabel("Desde", { exact: true }).fill("2026-12-01");
  await summary.getByLabel("Hasta", { exact: true }).fill("2026-12-17");
  await summary.getByRole("checkbox", { name: "Incluir pesajes de prueba" }).check();
  await expect(summary.getByText("Este resumen incluye pesajes de prueba.")).toHaveCount(0);
  await summary.getByRole("button", { name: "Consultar resumen" }).click();
  await expect(summary.getByText("Este resumen incluye pesajes de prueba.")).toBeVisible();
  const params = requests.summaries.at(-1).searchParams;
  expect(params.get("desde")).toBe("2026-12-01T00:00:00.000Z");
  expect(params.get("hasta")).toBe("2026-12-17T23:59:59.999Z");
});

test("superusuario elige organización y abre ficha del arete repetido correcto", async ({ page }) => {
  const requests = await simulate(page, { superuser: true });
  await page.goto("/");
  const summary = page.getByRole("region", { name: "Resumen del hato", exact: true });
  await expect(summary.getByLabel("Organización del resumen")).toBeVisible();
  expect(requests.summaries).toHaveLength(0);
  await summary.getByLabel("Organización del resumen").selectOption("otro-rancho");
  await summary.getByRole("button", { name: /A-001.*Abrir ficha/ }).click();
  const ficha = page.getByRole("region", { name: "Ficha de A-001", exact: true });
  await expect(ficha.getByRole("textbox", { name: "Nombre", exact: true })).toHaveValue("La Ajena");
  await expect.poll(() => requests.readings.length).toBeGreaterThan(0);
  expect(requests.readings.every((url) => url.searchParams.get("org") === "otro-rancho")).toBe(true);
});
