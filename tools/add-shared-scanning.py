#!/usr/bin/env python3
"""Let a tester read a programme without first getting an Anthropic account.

Scanning is the thing worth testing, and "go to console.anthropic.com, add a
payment method, create a key, paste it in" is where a volunteer tester stops.
So the multi-user build gets the same arrangement as the sandbox: no key of
your own means the request goes through the proxy, which holds Eric's key and
rations it; a key of your own means you talk to Anthropic directly and are not
rationed.

The proxy already only answers requests from letzgometz.github.io, and /beta/
sits on that same address, so one Worker serves both without any change to it.

Until the Worker URL is filled in, scanning says so plainly and points at the
key field, rather than failing in a way nobody can act on.

Idempotent. Run against the multi-user build.
"""
import sys


def patch(path):
    s = open(path).read()
    if "SCAN_PROXY" in s:
        print(f"  {path}: already has it, nothing to do")
        return False
    n = 0

    old = '''async function readProgram(images){
  const key = apiKey();
  if(!key) throw new Error("Add a Claude API key in Season → Settings, or type the show in by hand.");'''
    assert old in s, "readProgram"
    s = s.replace(old, '''// A tester should be able to photograph a programme on the first evening, without
// an Anthropic account of their own. With no key of their own the request goes to
// a small proxy that holds one and rations it; with a key, straight to Anthropic
// and no rationing. See tools/scan-proxy-setup.md.
const SCAN_PROXY = "PASTE-YOUR-WORKER-URL-HERE";

async function readProgram(images){
  const key = apiKey();
  if(!key && SCAN_PROXY.startsWith("PASTE"))
    throw new Error("Shared reading is not switched on yet. Add your own Claude API key "
      + "in Season → Settings, or type the show in by hand.");'''); n += 1

    old = '''  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method:"POST",
    headers:{ "Content-Type":"application/json", "x-api-key":key, "anthropic-version":"2023-06-01",
      "anthropic-dangerous-direct-browser-access":"true" },
    body: JSON.stringify({ model:apiModel(), max_tokens:8000, messages:[{ role:"user", content }] })
  });'''
    assert old in s, "scan fetch"
    s = s.replace(old, '''  const res = key
    ? await fetch("https://api.anthropic.com/v1/messages", {
        method:"POST",
        headers:{ "Content-Type":"application/json", "x-api-key":key, "anthropic-version":"2023-06-01",
          "anthropic-dangerous-direct-browser-access":"true" },
        body: JSON.stringify({ model:apiModel(), max_tokens:8000, messages:[{ role:"user", content }] })
      })
    : await fetch(SCAN_PROXY, {
        method:"POST",
        headers:{ "Content-Type":"application/json" },
        body: JSON.stringify({ max_tokens:8000, messages:[{ role:"user", content }] })
      });'''); n += 1

    # the proxy answers in sentences ("that's five today"); show them
    old = '''    throw new Error(res.status===401 ? "That Claude API key was refused. Check it in Season → Settings."
      : res.status===402 ? "The Claude account needs credits — add them in the Claude Console."
      : "The reader could not reach Claude (" + res.status + "). " + t.slice(0,120));'''
    assert old in s, "scan errors"
    s = s.replace(old, '''    let said = "";
    try { said = (JSON.parse(t).error || {}).message || ""; } catch {}
    throw new Error(said ? said
      : res.status===401 ? "That Claude API key was refused. Check it in Season → Settings."
      : res.status===402 ? "The Claude account needs credits — add them in the Claude Console."
      : "The reader could not reach Claude (" + res.status + ").");'''); n += 1

    # and Settings should stop implying scanning is off without a key
    old = '''No key saved yet — scanning is off, but typing shows in works.'''
    assert old in s, "settings copy"
    s = s.replace(old, '''No key of your own — a few programme reads a day are shared between testers. '''
                       '''Add a key to read without limit.'''); n += 1

    open(path, 'w').write(s)
    print(f"  {path}: {n} edits applied")
    return True


for p in sys.argv[1:]:
    patch(p)
