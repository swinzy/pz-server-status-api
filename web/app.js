"use strict";

const STATUS_SECONDS = 10;
const SERVER_SECONDS = 60;
const API_URL = document.querySelector('meta[name="api-url"]').content.replace(/\/$/, "");
const byId = id => document.getElementById(id);

let language = chooseLanguage();
let status = null; // The last answers of the API.
let server = null;
let failed = false;
let shown = {}; // What each list was drawn from, so that it is only redrawn on a change.

function chooseLanguage() {
  let saved = null;
  try {
    saved = localStorage.getItem("language");
  } catch {
    // Storage can be blocked. Then the choice lasts until the page is closed.
  }
  if (saved in TEXTS) return saved;
  const wanted = navigator.languages.map(tag => tag.split("-")[0]);
  return wanted.find(tag => tag in TEXTS) ?? "en";
}

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function setText(id, text) {
  if (byId(id).textContent !== text) byId(id).textContent = text;
}

// Shows a section if it has data, and redraws it only if the data changed.
function section(id, data, draw) {
  const visible = data !== undefined && data !== null;
  byId(id).hidden = !visible;
  const key = JSON.stringify([language, data]);
  if (visible && shown[id] !== key) {
    shown[id] = key;
    draw(byId(id));
  }
}

/* The scene */

// Hour, top of the sky, bottom of the sky.
const SKY = [
  [0, [13, 22, 46], [35, 50, 84]],
  [4.5, [17, 28, 56], [46, 62, 98]],
  [6.5, [72, 92, 142], [236, 168, 118]],
  [9, [74, 143, 194], [189, 219, 232]],
  [16.5, [74, 143, 194], [189, 219, 232]],
  [19.5, [70, 74, 124], [222, 122, 84]],
  [21.5, [20, 31, 62], [54, 62, 104]],
  [24, [13, 22, 46], [35, 50, 84]],
];
const mix = (a, b, share) => a.map((value, i) => value + (b[i] - value) * share);
const color = rgb => `rgb(${rgb.map(Math.round).join(" ")})`;

function drawScene(online, time, weather) {
  const scene = byId("scene");
  const knownTime = online && time?.hour !== undefined;
  const hour = knownTime ? time.hour + (time.minute ?? 0) / 60 : 12;
  const next = Math.max(1, SKY.findIndex(([at]) => at > hour));
  const [from, to] = [SKY[next - 1], SKY[next]];
  const share = (hour - from[0]) / (to[0] - from[0]);
  let top = mix(from[1], to[1], share);
  let bottom = mix(from[2], to[2], share);

  const wet = Boolean(weather?.raining || weather?.snowing);
  const gloom = online ? Math.min(0.8, Math.max(wet ? 0.6 : 0, (weather?.clouds ?? 0) * 0.8)) : 0.9;
  const grey = sky => mix(sky, Array(3).fill((sky[0] + sky[1] + sky[2]) / 3 * 0.92), gloom);
  top = grey(top);
  bottom = grey(bottom);
  const style = scene.style;
  style.setProperty("--sky-top", color(top));
  style.setProperty("--sky-bottom", color(bottom));
  style.setProperty("--land-far", color(mix(bottom, [38, 58, 50], 0.62)));
  style.setProperty("--land-near", color(mix(mix(top, bottom, 0.5), [20, 30, 26], 0.86)));

  const day = hour >= 6 && hour < 20;
  const path = day ? (hour - 6) / 14 : ((hour + 4) % 24) / 10;
  byId("orb").style.left = `${6 + 88 * path}%`;
  byId("orb").style.top = `${62 - 46 * Math.sin(Math.PI * path)}%`;
  scene.classList.toggle("night", knownTime && !day);
  scene.classList.toggle("no-orb", !knownTime || gloom > 0.5);
  scene.classList.toggle("raining", online && Boolean(weather?.raining));
  scene.classList.toggle("snowing", online && Boolean(weather?.snowing));
  scene.querySelector(".fog").style.opacity = online ? weather?.fog ?? 0 : 0;
}

/* The signs */

function describeTime(time, texts) {
  const parts = [];
  if (time?.hour !== undefined) {
    const clock = new Date(Date.UTC(2000, 0, 1, time.hour, time.minute ?? 0));
    parts.push(clock.toLocaleTimeString(texts.locale, { timeZone: "UTC", hour: "numeric", minute: "2-digit" }));
  }
  if (time?.year !== undefined && time.month !== undefined && time.day !== undefined) {
    const date = new Date(Date.UTC(time.year, time.month - 1, time.day));
    parts.push(date.toLocaleDateString(texts.locale, { timeZone: "UTC", dateStyle: "long" }));
  }
  return parts.join(texts.separator);
}

function describeWeather(weather, texts) {
  if (!weather) return "";
  const parts = [];
  if (weather.temperature !== undefined) parts.push(texts.temperature(weather.temperature));
  let condition = null;
  if (weather.snowing) condition = "snow";
  else if (weather.raining) condition = "rain";
  else if (weather.fog > 0.3) condition = "fog";
  else if (weather.clouds > 0.5) condition = "cloudy";
  else if (weather.clouds !== undefined) condition = "clear";
  if (condition) parts.push(texts.conditions[condition]);
  if (weather.windKph !== undefined) parts.push(texts.wind(weather.windKph));
  return parts.join(texts.separator);
}

// Nothing at normal speed, nor while nobody is online, when the clock usually stands still.
function describeSpeed(data, texts) {
  const speed = data.time?.speed;
  if (typeof speed !== "number" || speed === 1 || data.players?.count === 0) return "";
  return texts.speed(Math.round(speed * 100));
}

function describeAge(since, texts) {
  const seconds = Math.max(0, (Date.now() - since) / 1000);
  const format = new Intl.RelativeTimeFormat(texts.locale);
  for (const [unit, size] of [["day", 86400], ["hour", 3600], ["minute", 60]]) {
    if (seconds >= size) return format.format(-Math.floor(seconds / size), unit);
  }
  return format.format(-Math.floor(seconds), "second");
}

/* The details */

function describePlayer(player, texts) {
  const parts = [];
  for (const [field, text] of Object.entries(texts.states)) {
    if (player[field] === true) parts.push(text);
  }
  if (player.hoursSurvived !== undefined) {
    const hours = Math.floor(player.hoursSurvived);
    parts.push(texts.survived(Math.floor(hours / 24), hours % 24));
  }
  if (player.zombieKills !== undefined) parts.push(texts.kills(player.zombieKills));
  return parts.join(texts.separator);
}

function drawPlayers(node, players, texts) {
  const name = player => String(player.displayName ?? player.username ?? player.forename ?? "?");
  node.querySelector("h2").textContent = texts.players;
  const items = [...players].sort((a, b) => name(a).localeCompare(name(b))).map(player => {
    const item = element("li");
    item.append(element("strong", name(player)), element("span", describePlayer(player, texts)));
    return item;
  });
  node.querySelector("ul").replaceChildren(...(items.length ? items : [element("li", texts.nobody)]));
}

// Minutes for the values of DayLength, from 1.
const DAY_LENGTHS = [15, 30, 60, 90, ...Array.from({ length: 23 }, (_, i) => (i + 2) * 60), 1, 2, 5];

function describeRule(name, value, texts) {
  if (name === "DayLength") return DAY_LENGTHS[value - 1] && texts.duration(DAY_LENGTHS[value - 1]);
  if (name === "ElecShutModifier" || name === "WaterShutModifier") return texts.days(value);
  if (name === "MultiplierConfig.Global") return `×${value}`;
  if (typeof value === "boolean") return value ? texts.yes : texts.no;
  return texts.ruleValues[name]?.[value - 1];
}

function rulesFrom(data, texts) {
  const values = { ...data?.settings, ...data?.sandbox };
  if (values["MultiplierConfig.GlobalToggle"] === false) delete values["MultiplierConfig.Global"];
  const rules = Object.entries(texts.ruleNames)
    .filter(([name]) => name in values)
    .map(([name, label]) => [label, describeRule(name, values[name], texts) ?? String(values[name])]);
  return rules.length ? rules : null;
}

function drawRules(node, rules, texts) {
  node.querySelector("h2").textContent = texts.rules;
  node.querySelector("dl").replaceChildren(...rules.map(([label, value]) => {
    const row = element("div");
    row.append(element("dt", label), element("dd", value));
    return row;
  }));
}

function drawMods(node, mods, texts) {
  node.querySelector("h2").textContent = `${texts.mods} (${mods.length})`;
  node.querySelector("ul").replaceChildren(...mods.map(mod => {
    const item = element("li");
    const name = String(mod.name || mod.id || "?");
    if (/^\d+$/.test(mod.workshopId ?? "")) {
      const link = element("a", name);
      link.href = `https://steamcommunity.com/sharedfiles/filedetails/?id=${mod.workshopId}`;
      item.append(link);
    } else {
      item.textContent = name;
    }
    return item;
  }));
}

function settingsFrom(data) {
  const rows = [...Object.entries(data?.settings ?? {}), ...Object.entries(data?.sandbox ?? {})];
  return rows.length ? rows : null;
}

function drawSettings(node, rows, texts) {
  node.querySelector("summary").textContent = `${texts.settings} (${rows.length})`;
  node.querySelector("label span").textContent = texts.filter;
  node.querySelector("tbody").replaceChildren(...rows.map(([name, value]) => {
    const row = element("tr");
    const head = element("th", name);
    head.scope = "row";
    row.append(head, element("td", typeof value === "boolean" ? (value ? texts.yes : texts.no) : String(value ?? "")));
    return row;
  }));
  filterSettings();
}

function filterSettings() {
  const wanted = document.querySelector("#settings input").value.trim().toLowerCase();
  for (const row of document.querySelectorAll("#settings tbody tr")) {
    row.hidden = !row.firstChild.textContent.toLowerCase().includes(wanted);
  }
}

/* The page */

function draw() {
  const texts = TEXTS[language];
  const online = !failed && Boolean(status?.online);
  const data = online ? status.data : {};
  const info = server?.data;

  document.documentElement.lang = texts.locale;
  const name = info?.publicName || info?.name || texts.title;
  document.title = name;
  setText("name", name);
  setText("footer", texts.footer);
  byId("language").value = language;
  byId("language").setAttribute("aria-label", texts.language);

  let state = texts.loading;
  if (failed) state = texts.unknown;
  else if (online) state = data.players?.count === undefined ? texts.online : texts.population(data.players.count, data.players.max);
  else if (status) state = texts.offline;
  setText("state", state);

  let notice = "";
  if (failed) notice = texts.unavailable;
  else if (status && !online) notice = status.updatedAt ? texts.lastSeen(describeAge(status.updatedAt, texts)) : texts.neverSeen;
  setText("notice", notice);
  byId("notice").hidden = !notice;

  const plaque = {
    time: describeTime(data.time, texts),
    weather: describeWeather(data.weather, texts),
    speed: describeSpeed(data, texts),
    nights: data.time?.nightsSurvived === undefined ? "" : texts.nights(data.time.nightsSurvived),
  };
  for (const [id, text] of Object.entries(plaque)) {
    setText(id, text);
    byId(id).hidden = !text;
  }
  byId("plaque").hidden = !Object.values(plaque).some(Boolean);
  drawScene(online, data.time, data.weather);

  const rules = rulesFrom(info, texts);
  const settings = settingsFrom(info);
  section("players", data.players?.list, node => drawPlayers(node, data.players.list, texts));
  section("rules", rules, node => drawRules(node, rules, texts));
  section("mods", info?.mods, node => drawMods(node, info.mods, texts));
  section("settings", settings, node => drawSettings(node, settings, texts));
  byId("players").classList.toggle("alone", byId("rules").hidden);
  byId("rules").classList.toggle("alone", byId("players").hidden);
}

async function load(path) {
  const response = await fetch(`${API_URL}/api/v1/${path}`, { signal: AbortSignal.timeout(8000) });
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.json();
}

let nextServerLoad = 0;

async function update() {
  try {
    if (Date.now() >= nextServerLoad) {
      server = await load("server");
      nextServerLoad = Date.now() + SERVER_SECONDS * 1000;
    }
    status = await load("status");
    failed = false;
  } catch (error) {
    console.warn(error);
    failed = true;
  }
  draw();
}

// Asks only while the page is visible.
async function run() {
  if (!document.hidden) await update();
  setTimeout(run, STATUS_SECONDS * 1000);
}

for (const [tag, texts] of Object.entries(TEXTS)) {
  const option = element("option", texts.languageName);
  option.value = tag;
  option.lang = texts.locale;
  byId("language").append(option);
}
byId("language").addEventListener("change", event => {
  language = event.target.value;
  try {
    localStorage.setItem("language", language);
  } catch {
    // See chooseLanguage.
  }
  draw();
});
document.querySelector("#settings input").addEventListener("input", filterSettings);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) update();
});

draw();
run();
