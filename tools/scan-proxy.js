/* ============================================================
   I Saw That — scan proxy for the public sandbox
   Deploy as a Cloudflare Worker. See tools/scan-proxy-setup.md.

   The sandbox has to be able to read a programme, which means an
   Anthropic key, and a key in a public page is a key somebody else
   is spending within the week. So the key stays here, the browser
   never sees it, and this decides how much of it strangers may use.

   Three things keep the bill bounded:
     - only requests from the sandbox's own address are served
     - each visitor gets a few scans a day
     - everybody together gets a few dozen a day, after which it
       politely stops until tomorrow
   The caller does not get to choose the model or the token ceiling.
   ============================================================ */

const ALLOWED   = ["https://letzgometz.github.io"];
const PER_IP    = 5;                  // scans per visitor per day
const PER_DAY   = 50;                 // scans for everyone, per day
const MAX_BODY  = 6 * 1024 * 1024;    // a handful of programme photos
const MAX_TOK   = 8000;
const KEEP      = 172800;             // counters expire after two days

export default {
  async fetch(req, env) {
    const origin = req.headers.get("Origin") || "";
    const allowed = ALLOWED.includes(origin);
    const cors = {
      "Access-Control-Allow-Origin": allowed ? origin : ALLOWED[0],
      "Access-Control-Allow-Headers": "content-type",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Max-Age": "86400",
      "Vary": "Origin"
    };

    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
    if (req.method !== "POST")    return say("Send a POST.", 405, cors);
    if (!allowed)                 return say("This reader only serves the sandbox.", 403, cors);

    const day = new Date().toISOString().slice(0, 10);
    const ip  = req.headers.get("CF-Connecting-IP") || "unknown";
    const dayKey = "total:" + day;
    const ipKey  = "ip:" + day + ":" + ip;

    const total = Number(await env.LIMITS.get(dayKey)) || 0;
    if (total >= PER_DAY)
      return say("The demo's reading allowance for today has run out — it resets at midnight UTC. "
               + "You can keep going right away by putting your own Anthropic key in under Season.", 429, cors);

    const mine = Number(await env.LIMITS.get(ipKey)) || 0;
    if (mine >= PER_IP)
      return say("That's " + PER_IP + " programmes today, which is the demo's limit per person. "
               + "Put your own Anthropic key in under Season to carry on.", 429, cors);

    const raw = await req.text();
    if (raw.length > MAX_BODY) return say("Those photographs are too large to send at once. Try fewer pages.", 413, cors);

    let sent;
    try { sent = JSON.parse(raw); } catch { return say("That request made no sense.", 400, cors); }
    if (!Array.isArray(sent.messages)) return say("That request made no sense.", 400, cors);

    // the model and the ceiling are ours to set, not the caller's
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-api-key": env.ANTHROPIC_KEY,
        "anthropic-version": "2023-06-01"
      },
      body: JSON.stringify({
        model: env.MODEL || "claude-sonnet-5",
        max_tokens: Math.min(Number(sent.max_tokens) || MAX_TOK, MAX_TOK),
        messages: sent.messages
      })
    });

    // counted once it has actually cost something
    if (r.ok) {
      await env.LIMITS.put(dayKey, String(total + 1), { expirationTtl: KEEP });
      await env.LIMITS.put(ipKey,  String(mine  + 1), { expirationTtl: KEEP });
    }

    return new Response(await r.text(), {
      status: r.status,
      headers: Object.assign({}, cors, { "content-type": "application/json" })
    });
  }
};

function say(message, status, cors) {
  return new Response(JSON.stringify({ error: { message } }), {
    status,
    headers: Object.assign({}, cors, { "content-type": "application/json" })
  });
}
