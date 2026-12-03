# Turning on scanning in the sandbox

The sandbox needs to read programmes or there's not much to try. That needs an
Anthropic key, and a key written into a public page is a key somebody else is
spending by the end of the week — people run scrapers that do nothing but look
for them.

So the key goes on a small server of your own instead. The sandbox sends it the
photographs, the server adds the key and passes them to Anthropic, and the
browser never sees the key at all. The server also decides how much of it
strangers may use, which is the part that keeps the bill bounded.

About fifteen minutes. No credit card, no terminal.

---

## What it costs

With the limits set as they ship — **5 scans per person per day, 50 a day in
total** — the worst case is roughly **50¢ a day** if the demo is hammered, and
near nothing in normal use. Both numbers are one line each to change.

Cloudflare's free tier covers 100,000 requests a day, far beyond anything this
will see.

---

## 1. Make the Worker

1. Sign up at **dash.cloudflare.com** if you don't have an account. It's free
   and doesn't ask for a card.
2. In the left menu choose **Compute (Workers)** → **Create** → **Start with
   Hello World!** → **Create Worker**.
3. Name it `i-saw-that-scan` and click **Deploy**. It deploys a placeholder;
   that's fine.
4. Click **Edit code**. Delete everything in the editor, paste in the whole of
   `tools/scan-proxy.js`, and click **Deploy**.
5. Go back to the Worker's overview and copy its address. It looks like
   `https://i-saw-that-scan.yourname.workers.dev`. You need it in step 4.

---

## 2. Give it somewhere to count

The Worker needs to remember how many scans have happened today.

1. In the left menu: **Storage & Databases** → **KV** → **Create a namespace**.
2. Name it `i-saw-that-limits` and create it.
3. Back in your Worker: **Settings** → **Bindings** → **Add** → **KV
   namespace**.
4. Variable name **`LIMITS`** — exactly that, capitals included — and choose the
   namespace you just made. Save.

---

## 3. Give it the key

1. Get a key at **console.anthropic.com** → **Settings → API keys → Create
   Key**. Copy it; it's only shown once.
2. While you're there, **Settings → Billing** → set a monthly spend limit. Even
   with the Worker's own limits, this is the backstop that cannot be argued
   with. $10 is generous.
3. In your Worker: **Settings** → **Variables and Secrets** → **Add**.
   - Type: **Secret**
   - Name: **`ANTHROPIC_KEY`**
   - Value: the key
   - Save, then **Deploy** so it takes effect.

Being a Secret rather than a plain variable means it isn't shown again in the
dashboard and isn't visible to anyone you give read access to.

---

## 4. Point the sandbox at it

In `demo/index.html`, find this line near the top of the script:

```js
const SCAN_PROXY = "PASTE-YOUR-WORKER-URL-HERE";
```

Replace it with your Worker's address, keeping the quotes:

```js
const SCAN_PROXY = "https://i-saw-that-scan.yourname.workers.dev";
```

Commit that and GitHub Pages picks it up in a minute.

(If the sandbox is ever rebuilt from the live app, pass the URL as a third
argument and it's filled in automatically:
`python3 tools/make-sandbox.py index.html demo/index.html https://...workers.dev`)

---

## Checking it

Open the sandbox, go to **Add a show**, photograph or upload any program page,
and press **Read**. If the fields fill in, it's working.

In the Worker's dashboard, **Logs** → **Begin log stream** shows each request as
it arrives, which is the quickest way to see what went wrong.

---

## If something goes wrong

**"Reading programmes is not switched on in this sandbox yet."** Step 4 — the
address is still the placeholder.

**"This reader only serves the sandbox."** The Worker only answers requests from
`https://letzgometz.github.io`. If you move the sandbox anywhere else, add that
address to the `ALLOWED` list at the top of the Worker and redeploy.

**Scans fail with a 500.** Almost always the KV binding. The variable name has
to be exactly `LIMITS`, and the Worker has to be deployed again after adding it.

**"The demo's reading allowance for today has run out."** Working as intended —
it resets at midnight UTC. To raise it, change `PER_DAY` at the top of the
Worker and redeploy.

---

## Turning it off

Delete the Worker, or just delete the `ANTHROPIC_KEY` secret. The sandbox keeps
working for everything except reading programmes, and says so. Deleting the key
at console.anthropic.com stops it instantly and everywhere, which is the one to
reach for if a key is ever exposed.
