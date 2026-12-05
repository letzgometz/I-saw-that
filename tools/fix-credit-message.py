#!/usr/bin/env python3
"""Say "you are out of credits" when that is what happened.

Eric's scan failed with a wall of raw JSON, cut off mid-word at 120 characters:

    The reader could not reach Claude (400). {"type":"error","error":
    {"type":"invalid_request_error","message":"Your credit balance is too low
    to access the Anthropi

The app had friendly wording for 401 and 402 and dumped the raw body for
everything else. But Anthropic answers an empty balance with 400, not 402, so
the single most likely and most fixable failure was the one that got the
unreadable treatment.

Now the body is parsed, the out-of-credit case is recognised by what it says
rather than by its status code, and the message names the page to go to. In
the builds that can scan through the shared proxy, a tester is told the shared
account ran dry rather than being sent to a billing page that isn't theirs.

Idempotent. Run against either build.
"""
import sys

MAIN_OLD = '''  if(!res.ok){
    const t = await res.text();
    throw new Error(res.status===401 ? "That Claude API key was refused. Check it in Season → Settings."
      : res.status===402 ? "The Claude account needs credits — add them in the Claude Console."
      : "The reader could not reach Claude (" + res.status + "). " + t.slice(0,120));
  }'''

MAIN_NEW = '''  if(!res.ok){
    const t = await res.text();
    let said = "";
    try { said = (JSON.parse(t).error || {}).message || ""; } catch {}
    // An empty account answers 400, not 402, so the status alone does not pick out
    // the one failure with an obvious remedy. Go by what it says.
    if(res.status === 402 || /credit balance is too low/i.test(said))
      throw new Error("The Claude account has run out of credits, so programmes cannot be read "
        + "until it is topped up — console.anthropic.com, under Settings → Billing. "
        + "Everything else in the log works as normal, and you can still type this one in.");
    throw new Error(res.status===401 ? "That Claude API key was refused. Check it in Season → Settings."
      : said || "The reader could not reach Claude (" + res.status + ").");
  }'''

# the multi-user build already parses the body; it just has nothing useful to say
MU_OLD = '''    let said = "";
    try { said = (JSON.parse(t).error || {}).message || ""; } catch {}
    throw new Error(said ? said
      : res.status===401 ? "That Claude API key was refused. Check it in Season → Settings."
      : res.status===402 ? "The Claude account needs credits — add them in the Claude Console."
      : "The reader could not reach Claude (" + res.status + ").");'''

MU_NEW = '''    let said = "";
    try { said = (JSON.parse(t).error || {}).message || ""; } catch {}
    // An empty account answers 400, not 402. Which account it is depends on whose
    // key was used: a tester on the shared pot should not be sent to a billing
    // page that is not theirs.
    if(res.status === 402 || /credit balance is too low/i.test(said))
      throw new Error(key
        ? "Your Claude account has run out of credits, so programmes cannot be read until it is "
          + "topped up — console.anthropic.com, under Settings → Billing. You can still type this one in."
        : "The shared reading account has run out of credit. Let Eric know, and in the meantime "
          + "type this one in, or add your own Claude API key under Season.");
    throw new Error(res.status===401 ? "That Claude API key was refused. Check it in Season → Settings."
      : said || "The reader could not reach Claude (" + res.status + ").");'''


def patch(path):
    s = open(path).read()
    if "credit balance is too low" in s:
        print(f"  {path}: already has it, nothing to do")
        return False

    if MAIN_OLD in s:
        s = s.replace(MAIN_OLD, MAIN_NEW); which = "live build"
    elif MU_OLD in s:
        s = s.replace(MU_OLD, MU_NEW); which = "multi-user build"
    else:
        raise AssertionError("neither error block found in " + path)

    open(path, 'w').write(s)
    print(f"  {path}: patched ({which})")
    return True


for p in sys.argv[1:]:
    patch(p)
