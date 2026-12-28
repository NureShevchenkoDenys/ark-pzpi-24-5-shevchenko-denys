// Веб-клієнт CoolBench: усі дані отримує лише через Web API.
import { drawChart } from "./chart.js";
import { TEXTS } from "./texts.js";

const REFRESH_INTERVAL_MS = 3000;
const MAX_POINTS = 500;
const VISIBLE_RUNS = 15;
const METRIC_NAMES = [
  "energy_wh", "average_power", "mean_temperature", "tracking_error",
  "peak_temperature", "settling_seconds", "time_constant_seconds",
  "min_condensation_margin",
];
const ROLES = ["operator", "engineer", "administrator"];
const CONTROL_MODES = ["pid", "hysteresis", "fixed"];

const state = { token: null, user: null, locale: "uk", selectedRunId: null };
const byId = (id) => document.getElementById(id);
const text = (key) => TEXTS[state.locale][key] ?? key;

async function api(path, { method = "GET", body } = {}) {
  const headers = { "Accept-Language": state.locale };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(`/api/v1${path}`, { method, headers, body: JSON.stringify(body) });
  } catch {
    throw new Error(text("networkError"));
  }
  const data = response.status === 204 ? null : await response.json();
  if (!response.ok) throw new Error(data.error.message);
  return data;
}

// Показує користувачеві повідомлення про помилку замість її приховування.
function guarded(action) {
  return async (event) => {
    event?.preventDefault?.();
    byId("message").textContent = "";
    try {
      await action(event);
    } catch (error) {
      byId("message").textContent = error.message;
    }
  };
}

function element(tag, content = "", properties = {}) {
  const node = Object.assign(document.createElement(tag), properties);
  // Вузол тексту не дає виконати розмітку, введену користувачем.
  node.append(content);
  return node;
}

function actionButton(label, action) {
  const button = element("button", label, { type: "button" });
  button.addEventListener("click", guarded(action));
  return button;
}

function tableRow(...cells) {
  const row = element("tr");
  row.append(...cells.map((cell) => element("td", cell)));
  return row;
}

function formatMoment(moment) {
  if (!moment) return "—";
  return new Intl.DateTimeFormat(state.locale, {
    dateStyle: "short", timeStyle: "medium", timeZone: state.user.time_zone,
  }).format(new Date(moment));
}

function formatNumber(value, digits = 2) {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat(state.locale, { maximumFractionDigits: digits }).format(value);
}

function applyTexts() {
  document.documentElement.lang = state.locale;
  document.querySelectorAll("[data-text]").forEach((node) => {
    node.textContent = text(node.dataset.text);
  });
  byId("locale").textContent = state.locale === "uk" ? "EN" : "УКР";
}

async function login(event) {
  const session = await api("/auth/login", {
    method: "POST", body: Object.fromEntries(new FormData(event.target)),
  });
  state.token = session.token;
  event.target.reset();
  await showWorkspace(session.user);
}

async function showWorkspace(user) {
  state.user = user;
  state.locale = user.locale;
  applyTexts();
  byId("user-name").textContent = `${user.full_name} (${user.role})`;
  byId("login").hidden = true;
  for (const id of ["workspace", "logout", "units", "my-data"]) byId(id).hidden = false;
  byId("admin").hidden = user.role !== "administrator";
  byId("profile-editor").hidden = user.role === "operator";
  renderControlModes();
  await Promise.all([loadChoices(), refresh()]);
  if (user.role === "administrator") await refreshAdministration();
}

function logout() {
  Object.assign(state, { token: null, user: null, selectedRunId: null });
  byId("user-name").textContent = "";
  byId("login").hidden = false;
  for (const id of ["workspace", "logout", "units", "my-data"]) byId(id).hidden = true;
}

async function changeProfile(changes) {
  if (!state.token) {
    state.locale = changes.locale ?? state.locale;
    applyTexts();
    return;
  }
  await showWorkspace(await api("/auth/me", { method: "PATCH", body: changes }));
}

async function loadChoices() {
  const [stands, profiles] = await Promise.all([
    api("/stands"), api("/profiles"),
  ]);
  const form = byId("plan").elements;
  const toOption = (item) => element("option", item.name, { value: item.id });
  form.stand_id.replaceChildren(...stands.items.map(toOption));
  const approved = profiles.items.filter((profile) => profile.status === "approved");
  form.profile_id.replaceChildren(...approved.map(toOption));
  byId("profiles").replaceChildren(...profiles.items.map(renderProfile));
}

function renderProfile(profile) {
  const actions = element("span");
  const addAction = (label, method, suffix = "") => {
    actions.append(actionButton(text(label), async () => {
      await api(`/profiles/${profile.id}${suffix}`, { method });
      await loadChoices();
    }));
  };
  if (state.user.role !== "operator") {
    if (profile.status === "draft") {
      addAction("approve", "POST", "/approve");
      addAction("remove", "DELETE");
    }
    if (profile.status === "approved") addAction("archive", "POST", "/archive");
  }
  return tableRow(profile.name, text(profile.mode),
    `${formatNumber(profile.target_temperature)} ${state.user.unit_system === "imperial" ? "°F" : "°C"}`,
    text(profile.status), actions);
}

function renderControlModes() {
  const mode = byId("profile-editor").elements.mode;
  const selected = mode.value || CONTROL_MODES[0];
  mode.replaceChildren(...CONTROL_MODES.map(
    (value) => element("option", text(value), { value })));
  mode.value = selected;
  showModeFields();
}

// Показує лише параметри обраного способу керування.
function showModeFields() {
  const form = byId("profile-editor");
  form.querySelectorAll("[data-mode]").forEach((label) => {
    label.hidden = label.dataset.mode !== form.elements.mode.value;
  });
}

async function createProfile(event) {
  const { name, mode, ...parameters } = Object.fromEntries(new FormData(event.target));
  const body = { name, mode };
  for (const [key, value] of Object.entries(parameters)) body[key] = Number(value);
  await api("/profiles", { method: "POST", body });
  event.target.reset();
  showModeFields();
  await loadChoices();
}

async function downloadMyData() {
  const content = JSON.stringify(await api("/privacy/export"), null, 2);
  const url = URL.createObjectURL(new Blob([content], { type: "application/json" }));
  element("a", "", { href: url, download: "coolbench-my-data.json" }).click();
  URL.revokeObjectURL(url);
}

async function refresh() {
  if (!state.token) return;
  const [runs, alerts] = await Promise.all([
    api(`/runs?page_size=${VISIBLE_RUNS}`), api("/alerts?open=true"),
  ]);
  renderRuns(runs.items);
  renderAlerts(alerts.items);
  state.selectedRunId ??= runs.items[0]?.id ?? null;
  if (state.selectedRunId) await showRun(state.selectedRunId);
}

function renderRuns(runs) {
  byId("runs").replaceChildren(...runs.map((run) => {
    const actions = element("span");
    actions.append(actionButton(text("show"), () => showRun(run.id)));
    if (["planned", "running"].includes(run.status)) {
      actions.append(actionButton(text("stop"), async () => {
        await api(`/runs/${run.id}/stop`, { method: "POST" });
        await refresh();
      }));
    }
    return tableRow(String(run.id), run.stand_name, run.profile_name,
      text(run.status), formatMoment(run.created_at), actions);
  }));
}

function renderAlerts(alerts) {
  const items = alerts.map((alert) => {
    const summary = `№ ${alert.run_id}: ${alert.message} (${formatNumber(alert.value)}) `;
    const item = element("li", summary);
    item.append(actionButton(text("acknowledge"), async () => {
      await api(`/alerts/${alert.id}/acknowledge`, { method: "POST" });
      await refresh();
    }));
    return item;
  });
  byId("alerts").replaceChildren(...(items.length ? items : [element("li", text("noAlerts"))]));
}

async function showRun(runId) {
  state.selectedRunId = runId;
  const measurements = await api(`/runs/${runId}/measurements?page_size=${MAX_POINTS}`);
  byId("chart-title").textContent = `${text("chart")} № ${runId}`;
  drawChart(byId("chart"), measurements.items,
    { temperature: text("temperature"), duty: text("duty") });
  await showMetrics(runId);
}

async function showMetrics(runId) {
  let metrics;
  try {
    metrics = await api(`/runs/${runId}/metrics`);
  } catch {
    // Для щойно запланованого випробування показників ще немає.
    byId("metrics").replaceChildren(element("dt", text("noData")));
    return;
  }
  byId("metrics").replaceChildren(...METRIC_NAMES.map((name) => {
    const group = element("div");
    group.append(element("dt", text(name)), element("dd", formatNumber(metrics[name])));
    return group;
  }));
}

async function recommend() {
  const standId = byId("plan").elements.stand_id.value;
  const result = await api(`/analytics/stands/${standId}/recommendation`);
  byId("explanation").replaceChildren(
    ...result.explanation.map((sentence) => element("li", sentence)));
  byId("ranking").replaceChildren(...result.ranking.map((item) => tableRow(
    `${item.profile_name} (${item.run_count})`, formatNumber(item.score),
    formatNumber(item.average_power, 3), formatNumber(item.tracking_error),
    formatNumber(item.settling_seconds, 0), formatNumber(item.saving_percent, 1),
    text(item.is_pareto_optimal ? "yes" : "no"))));
}

async function planRun(event) {
  const values = Object.fromEntries(new FormData(event.target));
  const body = Object.fromEntries(
    Object.entries(values).map(([key, value]) => [key, Number(value)]));
  const run = await api("/runs", { method: "POST", body });
  state.selectedRunId = run.id;
  await refresh();
}

async function refreshAdministration() {
  const [users, settings, backups, audit, certificate] = await Promise.all([
    api("/admin/users"), api("/admin/settings"), api("/admin/backups"),
    api("/admin/audit?page_size=10"), readCertificate(),
  ]);
  byId("users").replaceChildren(...users.items.map(renderUser));
  renderSettings(settings);
  byId("certificate").textContent = certificate;
  byId("backups").replaceChildren(...backups.items.map((backup) => tableRow(
    backup.name, `${formatNumber(backup.size_bytes / 1024, 0)} KB`,
    actionButton(text("restore"), () => restoreBackup(backup.name)))));
  byId("audit").replaceChildren(...audit.items.map((record) => tableRow(
    formatMoment(record.created_at), String(record.user_id ?? "—"), record.action,
    `${record.entity} ${record.entity_id}`)));
}

async function readCertificate() {
  const certificate = await api("/admin/certificate");
  if (!certificate.installed) return text("noCertificate");
  return `${certificate.subject}. ${text("validUntil")}: ${formatMoment(certificate.valid_to)}`;
}

function renderUser(user) {
  const path = `/admin/users/${user.id}`;
  const update = async (body) => {
    await api(path, { method: "PATCH", body });
    await refreshAdministration();
  };
  const roles = element("select");
  roles.append(...ROLES.map((role) => element("option", role, { value: role })));
  roles.value = user.role;
  roles.addEventListener("change", guarded(async () => {
    try {
      await update({ role: roles.value });
    } catch (error) {
      roles.value = user.role;
      throw error;
    }
  }));
  const label = text(user.is_active ? "block" : "unblock");
  return tableRow(user.full_name, user.email, roles,
    actionButton(label, () => update({ is_active: !user.is_active })));
}

function renderSettings(settings) {
  const fields = Object.entries(settings).map(([key, value]) => {
    const label = element("label", text(key));
    label.append(element("input", "", { name: key, type: "number", step: "any", value }));
    return label;
  });
  byId("settings").replaceChildren(...fields, element("button", text("save")));
}

async function saveSettings(event) {
  const entries = [...new FormData(event.target)].map(([key, value]) => [key, Number(value)]);
  await api("/admin/settings", { method: "PATCH", body: Object.fromEntries(entries) });
  await refreshAdministration();
}

async function restoreBackup(name) {
  if (!window.confirm(text("confirmRestore"))) return;
  await api(`/admin/backups/${name}/restore`, { method: "POST" });
  await Promise.all([refresh(), refreshAdministration()]);
}

byId("login").addEventListener("submit", guarded(login));
byId("logout").addEventListener("click", logout);
byId("my-data").addEventListener("click", guarded(downloadMyData));
byId("profile-editor").addEventListener("submit", guarded(createProfile));
byId("profile-editor").elements.mode.addEventListener("change", showModeFields);
byId("plan").addEventListener("submit", guarded(planRun));
byId("recommend").addEventListener("click", guarded(recommend));
byId("settings").addEventListener("submit", guarded(saveSettings));
byId("backup").addEventListener("click", guarded(async () => {
  await api("/admin/backups", { method: "POST" });
  await refreshAdministration();
}));
byId("locale").addEventListener("click", guarded(() =>
  changeProfile({ locale: state.locale === "uk" ? "en" : "uk" })));
byId("units").addEventListener("click", guarded(() =>
  changeProfile({ unit_system: state.user.unit_system === "metric" ? "imperial" : "metric" })));

applyTexts();
setInterval(guarded(refresh), REFRESH_INTERVAL_MS);
