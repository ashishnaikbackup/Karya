import { checkApp } from "./appcheck.js";
const LIB = "https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.89/+esm";
const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; return e; };
const load = (k) => { try { return JSON.parse(localStorage.getItem(k)) || []; } catch { return []; } };
const store = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { $("status").textContent = "This browser would not save that."; } };
let engine = null, mode = "chat", last = null, history = [], strategy = "";
let notes = load("karya-notes"), apps = load("karya-apps");

fetch("data/status.json", { cache: "no-store" }).then((r) => r.json()).then((s) => (strategy = s.strategy || "")).catch(() => {});

async function setup() {
  const adapter = navigator.gpu && (await navigator.gpu.requestAdapter().catch(() => null));
  if (!adapter) {
    $("load").disabled = true;
    $("status").textContent = "This browser can't run AI on the device (WebGPU is missing). Try a recent Chrome on a newer phone or laptop, or use the Agent page.";
    return;
  }
  const f16 = adapter.features.has("shader-f16");
  const list = f16
    ? [["Qwen3.5-0.8B-q4f16_1-MLC", "Light (phones)"], ["Qwen3.5-2B-q4f16_1-MLC", "Better"], ["Qwen3.5-4B-q4f16_1-MLC", "Best (strong laptop)"]]
    : [["Qwen3-0.6B-q4f32_1-MLC", "Light"], ["Qwen3-1.7B-q4f32_1-MLC", "Better"]];
  for (const [id, name] of list) { const o = el("option", `${name}: ${id.split("-q")[0]}`); o.value = id; $("model").append(o); }
}

$("load").onclick = async () => {
  $("load").disabled = true; $("go").disabled = true;
  try {
    const webllm = await import(LIB);
    engine = await webllm.CreateMLCEngine($("model").value, { initProgressCallback: (p) => ($("status").textContent = p.text) });
    $("status").textContent = "Ready. Runs fully on this device.";
    $("go").disabled = false;
  } catch (e) {
    $("status").textContent = "Could not load: " + e.message + ". Try the lighter model.";
  }
  $("load").disabled = false;
};

function setMode(m) {
  mode = m;
  $("mchat").setAttribute("aria-pressed", m === "chat");
  $("mbuild").setAttribute("aria-pressed", m === "build");
  $("q").placeholder = m === "chat" ? "Explain Ohm's law with an example" : "A tip splitter for a group";
}
$("mchat").onclick = () => setMode("chat");
$("mbuild").onclick = () => setMode("build");

async function generate(messages, out) {
  let text = "";
  const stream = await engine.chat.completions.create({ messages, stream: true, temperature: 0.4, max_tokens: 4000, extra_body: { enable_thinking: false } });
  for await (const part of stream) {
    text += part.choices[0]?.delta?.content || "";
    out.textContent = text;
  }
  return text;
}

$("go").onclick = async () => {
  const q = $("q").value.trim();
  if (!q || !engine) return;
  $("go").disabled = true; $("load").disabled = true; $("q").value = "";
  $("log").append(el("div", q, "msg me"));
  const out = el("div", "…", "msg");
  $("log").append(out);
  const about = `You are Karya, a study assistant running in the user's browser. Be honest; say when unsure.\n${strategy}\nThings the user told you:\n${notes.join("\n")}`;
  try {
    if (mode === "chat") {
      history.push({ role: "user", content: q });
      const a = await generate([{ role: "system", content: about }, ...history.slice(-8)], out);
      history.push({ role: "assistant", content: a });
    } else {
      const a = await generate([{ role: "system", content: "Output only one complete HTML file starting with <!doctype html>, with <head>, <title> and a mobile viewport. Inline CSS and JavaScript only. No links, libraries, images, storage or network calls." }, { role: "user", content: q }], out);
      const r = checkApp(a);
      if (r.problem) out.textContent = "That attempt failed the safety check (" + r.problem + "). Try describing it more simply.";
      else { last = r; $("frame").srcdoc = r.page; $("preview").hidden = false; out.textContent = "Built: " + r.title; }
    }
  } catch (e) {
    out.textContent = "Something went wrong: " + e.message;
  }
  $("go").disabled = false; $("load").disabled = false;
};

function drawApps() {
  $("mine").textContent = apps.length ? "" : "None yet.";
  apps.forEach((a, i) => {
    const box = el("div", "", "card"), open = el("button", "Open"), del = el("button", "Delete");
    open.onclick = () => { last = a; $("frame").srcdoc = a.page; $("preview").hidden = false; $("preview").scrollIntoView(); };
    del.onclick = () => { apps.splice(i, 1); store("karya-apps", apps); drawApps(); };
    box.append(el("strong", a.title), open, del);
    $("mine").append(box);
  });
}
$("save").onclick = () => { if (last && !apps.includes(last)) { apps.push(last); store("karya-apps", apps); drawApps(); } };
$("dl").onclick = () => {
  if (!last) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([last.page], { type: "text/html" }));
  a.download = "karya-app.html";
  a.click();
};
function drawNotes() {
  $("notes").textContent = "";
  notes.forEach((n, i) => {
    const b = el("button", "✕ " + n);
    b.onclick = () => { notes.splice(i, 1); store("karya-notes", notes); drawNotes(); };
    $("notes").append(b);
  });
}
$("add").onclick = () => { const n = $("note").value.trim(); if (n) { notes = [...notes, n.slice(0, 300)].slice(-20); store("karya-notes", notes); $("note").value = ""; drawNotes(); } };

drawApps(); drawNotes(); setup();
