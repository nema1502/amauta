"use strict";
// The seal check, again, in the browser. It mirrors seal/seal.py: the same
// canonical JSON, the same line-ending rule and SHA-256. The verdict about
// publishing comes from seal.py, which CI ran to build data.json.

const TEXT_SUFFIXES = [".py", ".md", ".json", ".txt", ".yml", ".yaml", ".svg",
  ".csv", ".html", ".css", ".js", ".toml"];

function canonical(value) {
  if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
  if (value && typeof value === "object") {
    return "{" + Object.keys(value).sort()
      .map((k) => JSON.stringify(k) + ":" + canonical(value[k])).join(",") + "}";
  }
  return JSON.stringify(value);
}

async function sha256(text) {
  const bytes = new TextEncoder().encode(text);
  const hash = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(hash), (b) => b.toString(16).padStart(2, "0")).join("");
}

// keep a byte-order mark if the file has one: seal.py hashes the bytes as they
// are, and the browser's own text() would silently drop it
function decode(buffer) {
  return new TextDecoder("utf-8", { ignoreBOM: true }).decode(buffer);
}

async function fetchText(url) {
  return decode(await (await fetch(url)).arrayBuffer());
}

function normalize(path, text) {
  const suffix = path.slice(path.lastIndexOf(".")).toLowerCase();
  return TEXT_SUFFIXES.includes(suffix) ? text.replace(/\r\n/g, "\n") : text;
}

function without(object, ...keys) {
  return Object.fromEntries(Object.entries(object).filter(([k]) => !keys.includes(k)));
}

// contents: { "seal.json": text, "<path as sealed>": text, ... }
async function inspect(contents) {
  let seal;
  try {
    seal = JSON.parse(contents["seal.json"]);
  } catch (error) {
    return { intact: false, lines: [[false, "seal.json is not valid JSON"]] };
  }
  const lines = [];
  const record = await sha256(canonical(without(seal, "record_sha256")));
  lines.push([record === seal.record_sha256, "seal record"]);
  const approval = seal.approval || {};
  if (approval.status === "approved") {
    const content = await sha256(canonical(without(seal, "approval", "record_sha256")));
    lines.push([content === approval.digest, "approval matches the record"]);
  }
  const files = seal.lesson && Array.isArray(seal.lesson.files) ? seal.lesson.files : [];
  if (!files.length || !seal.cultural_profile) lines.push([false, "the seal lost its files or profile"]);
  const sealed = seal.cultural_profile ? [...files, seal.cultural_profile] : files;
  for (const entry of sealed) {
    const text = contents[entry.path];
    const hash = text === undefined ? "" : await sha256(normalize(entry.path, text));
    lines.push([hash === entry.sha256, entry.path + " " + String(entry.sha256).slice(0, 12)]);
  }
  return { intact: lines.every(([ok]) => ok), lines };
}

function item(list, className, text) {
  const li = document.createElement("li");
  li.className = className;
  li.textContent = text;
  list.appendChild(li);
}

async function setUp() {
  const data = await (await fetch("data.json")).json();
  const built = document.getElementById("built");
  if (data.commit) built.textContent = " (commit " + data.commit.slice(0, 7) + ")";

  for (const lesson of data.lessons) {
    const video = document.querySelector(`video[data-video="${lesson.id}"]`);
    if (video && lesson.video) {
      video.src = lesson.video;
      if (lesson.poster) video.poster = lesson.poster;
    }
    const list = document.querySelector(`ul[data-blockers="${lesson.id}"]`);
    if (list) for (const reason of lesson.blockers) item(list, "", reason);
  }

  const lesson = data.lessons[0];
  const sealUrl = new URL(lesson.seal, location.href);
  const original = { "seal.json": await fetchText(sealUrl) };
  const seal = JSON.parse(original["seal.json"]);
  for (const entry of [...seal.lesson.files, seal.cultural_profile]) {
    original[entry.path] = await fetchText(new URL(entry.path, sealUrl));
  }
  const current = { ...original };

  const select = document.getElementById("file");
  const editor = document.getElementById("editor");
  for (const path of Object.keys(original)) {
    const option = document.createElement("option");
    option.value = path;
    option.textContent = path.replace(/^(\.\.\/)+/, "");
    select.appendChild(option);
  }
  select.value = "script.md";
  editor.value = current[select.value];

  async function refresh() {
    const result = await inspect(current);
    const integrity = document.getElementById("integrity");
    integrity.textContent = result.intact ? "intact" : "BROKEN";
    integrity.className = result.intact ? "good" : "bad";
    const publishable = document.getElementById("publishable");
    const yes = result.intact && lesson.publishable;
    publishable.textContent = yes ? "yes" : "no";
    publishable.className = yes ? "good" : "bad";
    const checks = document.getElementById("checks");
    checks.replaceChildren();
    for (const [ok, text] of result.lines) {
      item(checks, ok ? "good" : "bad", (ok ? "✓ " : "✗ ") + text);
    }
    const reasons = document.getElementById("reasons");
    reasons.replaceChildren();
    const why = result.intact ? lesson.blockers
      : ["something no longer matches what was sealed", ...lesson.blockers];
    for (const reason of why) item(reasons, "", reason);
  }

  select.addEventListener("change", () => { editor.value = current[select.value]; });
  editor.addEventListener("input", () => { current[select.value] = editor.value; refresh(); });
  document.getElementById("one-letter").addEventListener("click", () => {
    const text = current[select.value];
    const at = Math.max(0, text.search(/[aeo]/));
    current[select.value] = text.slice(0, at) + "x" + text.slice(at + 1);
    editor.value = current[select.value];
    editor.focus();
    editor.setSelectionRange(at, at + 1);   // show which letter changed
    refresh();
  });
  document.getElementById("fake").addEventListener("click", () => {
    select.value = "seal.json";
    current["seal.json"] = current["seal.json"].replace(
      /"role": "[^"]*"/, '"role": "Ministry of Education"');
    editor.value = current["seal.json"];
    refresh();
  });
  document.getElementById("reset").addEventListener("click", () => {
    Object.assign(current, original);
    editor.value = current[select.value];
    refresh();
  });
  await refresh();
}

function setLanguage(lang) {
  document.documentElement.dataset.lang = lang;
  document.documentElement.lang = lang;
  document.getElementById("lang").textContent = lang === "en" ? "ES" : "EN";
}

if (typeof document !== "undefined") {
  setLanguage((navigator.language || "en").startsWith("es") ? "es" : "en");
  document.getElementById("lang").addEventListener("click", () => {
    setLanguage(document.documentElement.dataset.lang === "en" ? "es" : "en");
  });
  setUp().catch((error) => {
    document.getElementById("integrity").textContent = "not checked here";
    console.error(error);
  });
}

if (typeof module !== "undefined") module.exports = { canonical, sha256, decode, normalize, inspect };
