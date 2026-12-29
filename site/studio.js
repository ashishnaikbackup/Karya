import { checkApp } from "./appcheck.js";
const LIB = "https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.89/+esm";
const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; return e; };
const load = (k) => { try { return JSON.parse(localStorage.getItem(k)) || []; } catch { return []; } };
const store = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { $("status").textContent = "This browser would not save that."; } };
// Phones and low-memory devices get smaller models and shorter answers, to limit heat and freezing.
const phone = matchMedia("(pointer: coarse)").matches || (navigator.deviceMemory || 8) <= 4;
const IDLE_MS = 3 * 60 * 1000;
let worker = null, idle = 0, busy = false, engine = null, mode = "chat", last = null, history = [], strategy = "";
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
  const tiny = [f16 ? "SmolLM2-360M-Instruct-q4f16_1-MLC" : "SmolLM2-360M-Instruct-q4f32_1-MLC", "Coolest, basic answers"];
  const light = [f16 ? "Qwen3.5-0.8B-q4f16_1-MLC" : "Qwen3-0.6B-q4f32_1-MLC", "Smarter, warmer"];
  const better = [f16 ? "Qwen3.5-2B-q4f16_1-MLC" : "Qwen3-1.7B-q4f32_1-MLC", "Better, laptop"];
  const list = phone ? [tiny, light] : [light, better, tiny, ...(f16 ? [["Qwen3.5-4B-q4f16_1-MLC", "Best, strong laptop"]] : [])];
  for (const [id, name] of list) { const o = el("option", `${name}: ${id.split("-q")[0]}`); o.value = id; $("model").append(o); }
  if (phone) $("status").textContent = "On a phone this can warm the device and use battery. For building apps, the Agent page is better: it runs on GitHub.";
}

// Free the memory and stop the GPU. The download stays cached.
function release(message) {
  clearTimeout(idle);
  if (!worker) return;
  worker.terminate();
  worker = engine = null; busy = false;
  $("go").disabled = true; $("stop").hidden = true; $("free").hidden = true; $("load").disabled = false;
  $("status").textContent = message;
}
function rest() {
  clearTimeout(idle);
  idle = setTimeout(() => { if (!busy) release("AI unloaded after a few idle minutes to save battery. Tap Load AI to resume."); }, IDLE_MS);
}
$("free").onclick = () => release("AI unloaded.");
$("stop").onclick = () => engine && engine.interruptGenerate();
document.addEventListener("visibilitychange", () => { if (document.hidden && busy) engine.interruptGenerate(); });

$("load").onclick = async () => {
  $("load").disabled = true; $("go").disabled = true;
  try {
    const webllm = await import(LIB);
    release("");
    $("load").disabled = true;
    worker = new Worker("worker.js", { type: "module" });
    const failed = new Promise((_, no) => (worker.onerror = () => no(new Error("the AI worker did not start"))));
    engine = await Promise.race([failed, webllm.CreateWebWorkerMLCEngine(worker, $("model").value,
      { initProgressCallback: (p) => ($("status").textContent = p.text) }, { context_window_size: phone ? 2048 : 4096 })]);
    $("free").hidden = false;
    rest();
    $("status").textContent = "Ready. Runs fully on this device.";
    $("go").disabled = false;
  } catch (e) {
    release("Could not load: " + e.message + ". Try the first model, or use the Agent page.");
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

async function generate(messages, out, limit) {
  let text = "", drawn = 0;
  const stream = await engine.chat.completions.create({ messages, stream: true, temperature: 0.4, max_tokens: limit, extra_body: { enable_thinking: false } });
  for await (const part of stream) {
    text += part.choices[0]?.delta?.content || "";
    if (Date.now() - drawn > 200) { out.textContent = text; drawn = Date.now(); } // redraw at most 5 times a second
  }
  out.textContent = text;
  return text;
}

$("go").onclick = async () => {
  const q = $("q").value.trim();
  if (!q || !engine) return;
  clearTimeout(idle); busy = true;
  $("go").disabled = true; $("load").disabled = true; $("stop").hidden = false; $("q").value = "";
  $("log").append(el("div", q, "msg me"));
  const out = el("div", "…", "msg");
  $("log").append(out);
  const about = `You are Karya, a study assistant running in the user's browser. Be honest; say when unsure.\n${strategy.slice(0, 600)}\nThings the user told you:\n${notes.slice(-6).join("\n").slice(0, 600)}`;
  try {
    if (mode === "chat") {
      history.push({ role: "user", content: q });
      const a = await generate([{ role: "system", content: about }, ...history.slice(phone ? -3 : -7)], out, phone ? 300 : 700);
      history.push({ role: "assistant", content: a });
    } else {
      const a = await generate([{ role: "system", content: "Output only one complete HTML file starting with <!doctype html>, with <head>, <title> and a mobile viewport. Inline CSS and JavaScript only. No links, libraries, images, storage or network calls." }, { role: "user", content: q }], out, phone ? 1500 : 3000);
      const r = checkApp(a);
      if (r.problem) out.textContent = "That attempt failed the safety check (" + r.problem + "). Try describing it more simply.";
      else { last = r; $("frame").srcdoc = r.page; $("preview").hidden = false; out.textContent = "Built: " + r.title; }
    }
  } catch (e) {
    out.textContent = "Something went wrong: " + e.message;
  }
  busy = false; $("stop").hidden = true; $("load").disabled = false;
  if (engine) { $("go").disabled = false; rest(); }
  if ($("log").children.length > 40) $("log").firstChild.remove();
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
