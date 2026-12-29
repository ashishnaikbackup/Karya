const R = "ashishnaikbackup/Karya", API = "https://api.github.com/repos/" + R, OWNER = "ashishnaikbackup";
const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; return e; };
let token = "", thread = null, waiting = 0;
try { token = sessionStorage.getItem("karya-token") || localStorage.getItem("karya-token") || ""; } catch {}

async function gh(path, body) {
  const headers = { Accept: "application/vnd.github+json" };
  if (token) headers.Authorization = "Bearer " + token;
  const r = await fetch(API + path, { headers, cache: "no-store", method: body ? "POST" : "GET", body: body && JSON.stringify(body) });
  if (!r.ok) throw new Error(r.status === 401 ? "the token was rejected" : r.status === 403 ? "not allowed, or GitHub's hourly limit was reached" : "GitHub error " + r.status);
  return r.json();
}
function bubble(text, mine) {
  const d = el("div", "", "msg" + (mine ? " me" : ""));
  for (const part of String(text).split(/(https:\/\/github\.com\/[^\s)]+)/)) {
    if (part.startsWith("https://github.com/")) { const a = el("a", part); a.href = part; a.target = "_blank"; a.rel = "noopener"; d.append(a); }
    else d.append(part);
  }
  $("log").append(d);
}
const show = () => ($("state").textContent = token ? "Connected. Messages send from this page." : "Not connected. Send opens GitHub, where you tap Submit.");

async function wait(number, after) {
  const mine = ++waiting;
  for (let i = 0; i < 100 && mine === waiting; i++) {
    await new Promise((ok) => setTimeout(ok, 15000));
    try {
      const all = await gh(`/issues/${number}/comments?per_page=100`);
      const reply = all.find((c) => c.id > after && c.user.login === "github-actions[bot]");
      if (reply && mine === waiting) { bubble(reply.body); show(); return; }
    } catch (e) { $("state").textContent = "Still waiting: " + e.message; }
  }
  if (mine === waiting) $("state").textContent = "No reply yet. Check Recent conversations later.";
}

$("send").onclick = async () => {
  const m = $("q").value.trim();
  if (!m) return;
  if (!token) { location.href = "https://github.com/" + R + "/issues/new?" + new URLSearchParams({ title: m.slice(0, 60), body: m }); return; }
  $("send").disabled = true;
  try {
    let after = 0;
    if (thread) after = (await gh(`/issues/${thread}/comments`, { body: m })).id;
    else thread = (await gh("/issues", { title: m.slice(0, 60), body: m })).number;
    bubble(m, true); $("q").value = "";
    $("state").textContent = "Sent. Karya is thinking; this takes a few minutes.";
    wait(thread, after);
  } catch (e) { $("state").textContent = "Could not send: " + e.message; }
  $("send").disabled = false;
};
$("new").onclick = () => { thread = null; waiting++; $("log").textContent = ""; show(); };
$("save").onclick = () => {
  token = $("tok").value.trim(); $("tok").value = "";
  try {
    localStorage.removeItem("karya-token"); sessionStorage.removeItem("karya-token");
    if (token) ($("keep").checked ? localStorage : sessionStorage).setItem("karya-token", token);
  } catch {}
  $("conn").open = false; show();
};
$("off").onclick = () => { token = ""; try { localStorage.removeItem("karya-token"); sessionStorage.removeItem("karya-token"); } catch {} show(); };

for (const c of ["/status", "/autopilot on", "/autopilot off", "/teach What is the site? => Karya", "/research who invented the transistor", "/guide ", "/support ", "/model qwen3.5:9b", "/upgrade "]) {
  const b = el("button", c.trim()); b.type = "button";
  b.onclick = () => { $("q").value = c; $("q").focus(); };
  $("chips").append(b);
}
$("q").value = new URLSearchParams(location.search).get("q") || "";

(async () => {
  try {
    const list = (await gh(`/issues?state=all&per_page=15&creator=${OWNER}`)).filter((i) => !i.pull_request).slice(0, 5);
    $("recent").textContent = list.length ? "" : "Nothing yet.";
    for (const i of list) {
      const b = el("button", i.title);
      b.onclick = async () => {
        thread = i.number; waiting++; $("log").textContent = "";
        try {
          bubble(i.body || i.title, true);
          for (const c of await gh(`/issues/${i.number}/comments?per_page=100`))
            if (c.user.login === OWNER || c.user.login === "github-actions[bot]") bubble(c.body, c.user.login === OWNER);
        } catch (e) { $("state").textContent = e.message; }
      };
      $("recent").append(b);
    }
  } catch (e) { $("recent").textContent = "Could not load: " + e.message; }
})();
show();
