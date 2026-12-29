// Same rules as agent/safety.py: one self-contained page, no network.
const BLOCKED = /https?:\/\/|fetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon|<iframe|<base|http-equiv|window\.open|location\s*(\.href)?\s*=(?!=)/i;
const CSP = `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; form-action 'none'">`;
export function checkApp(text) {
  const m = (text || "").match(/<!doctype html>[\s\S]*<\/html>/i);
  if (!m) return { problem: "no complete HTML page" };
  const page = m[0], head = page.match(/<head[^>]*>/i);
  if (!head || page.slice(0, head.index).toLowerCase().includes("<script")) return { problem: "no proper <head>" };
  const bad = page.match(BLOCKED);
  if (bad) return { problem: "not allowed: " + bad[0] };
  const at = head.index + head[0].length;
  return { page: page.slice(0, at) + CSP + page.slice(at), title: (page.match(/<title>([\s\S]*?)<\/title>/i) || [0, "My app"])[1].trim().slice(0, 60) };
}
