"""Découvrir two-tap French prompts (desktop + mobile) + default-unlock checks."""
import os, time, re
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8765/index.html")
SHOTS = "/workspace/appli-enfant/screenshots/"
errors, bad_audio = [], []

EXPECTED = {
    4: "listen:1,balloon:1,paint:0,feed:0,plural:0,sizes:0,repeat:0",
    6: "listen:1,balloon:1,paint:0,feed:0,plural:0,sizes:0,repeat:0,memory:0,dress:0,simon:0,count:0,phrases:0,who:0,answer:0",
    8: "listen:1,balloon:1,paint:0,feed:0,plural:0,sizes:0,repeat:0,memory:0,dress:0,simon:0,count:0,phrases:0,who:0,answer:0,build:0,where:0,story:0,shop:0,speak:0,gap:0,talk:0",
}

def hook_audio(pg):
    pg.evaluate("""() => {
      window.__plays = [];
      if (window.__playHooked) return;
      window.__playHooked = true;
      const orig = Audio.prototype.play;
      Audio.prototype.play = function () {
        const src = this.currentSrc || this.src || "";
        const name = src.split("/").pop();
        if (name) window.__plays.push(name);
        return orig.apply(this, arguments);
      };
    }""")

def plays(pg):
    return pg.evaluate("() => (window.__plays || []).slice()")

def reset_plays(pg):
    pg.evaluate("() => { window.__plays = []; }")

def open_fresh(pg, age=5):
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until="load")
    pg.wait_for_timeout(2500)
    pg.mouse.click(5, 5)
    pg.evaluate("() => { if (window.__englishStars) __englishStars.unlockAudio(); }")
    hook_audio(pg)

def wait_plays(pg, pred, timeout=14):
    deadline = time.time() + timeout
    got = []
    while time.time() < deadline:
        got = plays(pg)
        if pred(got):
            return got
        pg.wait_for_timeout(250)
    return got

def is_fr(n): return n.startswith("fr-")
def is_en(n): return n.startswith("en-")

def run(pw, name, vp, mobile):
    browser = pw.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, device_scale_factor=2 if mobile else 1)
    pg = ctx.new_page()
    pg.on("console", lambda m: m.type == "error" and errors.append("%s console: %s" % (name, m.text)))
    pg.on("pageerror", lambda e: errors.append("%s pageerror: %s" % (name, e)))
    def on_resp(r):
        if "/storage/v1/object/public/audio/" in r.url and r.status not in (200, 206, 304):
            bad_audio.append((r.status, r.url.rsplit("/", 1)[-1]))
    pg.on("response", on_resp)

    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(2000)
    open_fresh(pg, 5)

    # --- Discover: pets / dog, two-tap ---
    reset_plays(pg)
    pg.evaluate("() => __englishStars.openDiscover('pets', 5)")
    pg.wait_for_selector(".fr-flag-btn")
    first_plays = wait_plays(pg, lambda p: any(is_fr(x) and "appuie-sur-l-image" not in x for x in p) and any(is_en(x) for x in p))
    item = pg.evaluate("""() => {
      const word = document.querySelector('.big-card .word');
      const fr = document.querySelector('.word-fr');
      const line = document.querySelector('.word-line');
      const lineFr = document.querySelector('.word-line-fr');
      const btn = document.querySelector('.fr-flag-btn');
      const wrap = document.querySelector('.big-card-wrap');
      const wr = wrap.getBoundingClientRect(), br = btn.getBoundingClientRect();
      const overflow = br.right > wr.right + 2 || br.left < wr.left - 2 || br.top < wr.top - 2 || br.bottom > wr.bottom + 2;
      const offscreen = br.right > window.innerWidth + 1 || br.left < -1 || br.bottom > window.innerHeight + 1 || br.top < -1;
      return {
        en: word && word.textContent,
        wordOn: word && word.classList.contains('is-on'),
        fr: fr && fr.textContent,
        line: line && line.textContent,
        lineOn: line && line.classList.contains('is-on'),
        lineFr: lineFr && lineFr.textContent,
        aria: btn.getAttribute('aria-label'),
        overflow, offscreen,
        btn: {w: Math.round(br.width), h: Math.round(br.height)}
      };
    }""")
    leads = pg.evaluate("""() => {
      const h = __englishStars;
      const it = {id:'dog', en:'dog', fr:'chien', phrase:'I see a dog'};
      // use current item from DOM + helpers
      return {
        wordLead: h.discoverWordLead && h.discoverFr ? null : null
      };
    }""")
    leads = pg.evaluate("""() => {
      const h = __englishStars;
      // current discover item is first of pets after openDiscover
      const theme = window.HT_CONTENT.themes.find(t => t.id === 'pets');
      const it = theme.items[0];
      return {
        fr: h.discoverFr(it),
        wordLead: h.discoverWordLead(it),
        phraseFr: h.discoverPhraseFr(it),
        phraseLead: h.discoverPhraseLead(it),
        line: h.discoverLine(it)
      };
    }""")
    pg.screenshot(path=SHOTS + "discover-2tap-%s-word.png" % name)
    print(name, "item", item)
    print(name, "leads", leads)
    print(name, "first plays", first_plays)

    assert item["aria"] == "Écouter le mot en français", item
    assert item["overflow"] is False, item
    assert item["offscreen"] is False, item
    assert item["btn"]["w"] >= 44 and item["btn"]["h"] >= 44, item
    assert item["fr"] and item["fr"] != item["en"]
    assert item["wordOn"] is True, "word should be highlighted on first show: %s" % item
    assert item["line"], "phrase should be visible for all ages: %s" % item
    assert item["lineFr"], "French phrase should be on the card: %s" % item
    assert item["lineOn"] is False
    assert leads["wordLead"].endswith("se dit"), leads
    assert leads["phraseLead"].startswith("Pour dire ") and "on dit" in leads["phraseLead"], leads

    # first sequence: intro (optional) + FR word lead + EN word. No English phrase yet.
    assert any(is_fr(x) for x in first_plays), first_plays
    assert any(is_en(x) for x in first_plays), first_plays
    assert is_en(first_plays[-1]), "last clip on first show should be the English word: %s" % first_plays
    # should include the word lead slug fragment
    assert any("en-anglais-se-dit" in x for x in first_plays), first_plays

    # Flag: French word only
    reset_plays(pg)
    pg.locator(".fr-flag-btn").click()
    pg.wait_for_timeout(1800)
    flag_plays = plays(pg)
    pg.screenshot(path=SHOTS + "discover-2tap-%s-flag.png" % name)
    print(name, "flag plays", flag_plays)
    assert flag_plays, "flag should play French audio"
    assert all(is_fr(x) for x in flag_plays), "flag triggered non-French audio: %s" % flag_plays
    assert not any("en-anglais-se-dit" in x or "pour-dire" in x for x in flag_plays), flag_plays

    # Tap 1 (after auto-play): French word lead + English word again
    reset_plays(pg)
    pg.locator(".big-card").click()
    tap1 = wait_plays(pg, lambda p: any(is_en(x) for x in p), timeout=10)
    print(name, "tap1 plays", tap1)
    assert any("en-anglais-se-dit" in x for x in tap1) and is_en(tap1[-1]) and not any("pour-dire" in x for x in tap1), tap1

    # Tap 2: French phrase lead + English phrase, highlight phrase
    reset_plays(pg)
    pg.locator(".big-card").click()
    phrase_plays = wait_plays(pg, lambda p: any(is_en(x) for x in p) and any("pour-dire" in x or is_fr(x) for x in p), timeout=12)
    state = pg.evaluate("""() => ({
      wordOn: document.querySelector('.big-card .word').classList.contains('is-on'),
      lineOn: document.querySelector('.word-line').classList.contains('is-on'),
      line: document.querySelector('.word-line').textContent,
      lineFr: document.querySelector('.word-line-fr').textContent
    })""")
    pg.screenshot(path=SHOTS + "discover-2tap-%s-phrase.png" % name)
    print(name, "phrase plays", phrase_plays, "state", state)
    assert state["wordOn"] is False and state["lineOn"] is True, state
    assert any(is_fr(x) for x in phrase_plays), phrase_plays
    assert any("pour-dire" in x for x in phrase_plays), phrase_plays
    assert is_en(phrase_plays[-1]), phrase_plays

    # Second card tap: back to word lead + English word
    reset_plays(pg)
    pg.locator(".big-card").click()
    word2 = wait_plays(pg, lambda p: any(is_en(x) for x in p), timeout=10)
    state2 = pg.evaluate("""() => ({
      wordOn: document.querySelector('.big-card .word').classList.contains('is-on'),
      lineOn: document.querySelector('.word-line').classList.contains('is-on')
    })""")
    print(name, "word2 plays", word2, "state", state2)
    assert state2["wordOn"] is True and state2["lineOn"] is False, state2
    assert any("en-anglais-se-dit" in x for x in word2), word2
    assert is_en(word2[-1]), word2

    # Tap to phrase, then next card: must reset to step 1 (word)
    pg.locator(".big-card").click()
    wait_plays(pg, lambda p: any("pour-dire" in x for x in p), timeout=10)
    reset_plays(pg)
    first_en = pg.evaluate("() => document.querySelector('.big-card .word').textContent")
    pg.locator('[data-act="next"]').first.click()
    nxt = wait_plays(pg, lambda p: any(is_en(x) for x in p), timeout=12)
    state3 = pg.evaluate("""() => ({
      en: document.querySelector('.big-card .word').textContent,
      wordOn: document.querySelector('.big-card .word').classList.contains('is-on'),
      lineOn: document.querySelector('.word-line').classList.contains('is-on')
    })""")
    pg.screenshot(path=SHOTS + "discover-2tap-%s-next.png" % name)
    print(name, "next plays", nxt, "state", state3)
    assert state3["en"] != first_en and state3["wordOn"] is True and state3["lineOn"] is False, state3
    assert any("en-anglais-se-dit" in x for x in nxt) and not any("pour-dire" in x for x in nxt), nxt
    reset_plays(pg)
    pg.locator(".big-card").click()
    nxt2 = wait_plays(pg, lambda p: any(is_en(x) for x in p), timeout=12)
    print(name, "next card tap1", nxt2)
    assert any("en-anglais-se-dit" in x for x in nxt2) and not any("pour-dire" in x for x in nxt2), "tap 1 on new card should be the word: %s" % nxt2
    reset_plays(pg)
    pg.locator(".big-card").click()
    nxt3 = wait_plays(pg, lambda p: any(is_en(x) for x in p), timeout=12)
    print(name, "next card tap2", nxt3)
    assert any("pour-dire" in x for x in nxt3), nxt3

    # Rescue pups theme (Pepper) — phrase translation on card
    reset_plays(pg)
    pg.evaluate("() => __englishStars.openDiscover('pups-team', 5)")
    pg.wait_for_selector(".fr-flag-btn")
    wait_plays(pg, lambda p: any(is_en(x) for x in p), timeout=12)
    pups = pg.evaluate("""() => ({
      en: document.querySelector('.big-card .word').textContent,
      fr: document.querySelector('.word-fr') && document.querySelector('.word-fr').textContent,
      line: document.querySelector('.word-line') && document.querySelector('.word-line').textContent,
      lineFr: document.querySelector('.word-line-fr') && document.querySelector('.word-line-fr').textContent
    })""")
    pg.screenshot(path=SHOTS + "discover-2tap-%s-pups.png" % name)
    print(name, "pups", pups)
    assert pups["en"] == "firefighter", pups
    assert pups["fr"] == "le pompier", pups
    assert "Pepper" in (pups["line"] or ""), pups
    assert "Pepper" in (pups["lineFr"] or "") and "pompier" in (pups["lineFr"] or ""), pups

    # --- Unlock hubs ---
    for age in (4, 6, 8):
        pg.evaluate("""(age) => {
          const h = __englishStars;
          h.seedDemo(1, age);
          const p = h.getState().store.profiles[0];
          p.age = age; p.games = {}; p.acc = []; p.wear = {}; p.review = {}; p.mil = [];
          p.gPlays = 0; p.revN = 0; p.gamesAll = false; p.gLvl = {}; p.gSeen = {};
          h.go('games');
        }""", age)
        pg.wait_for_timeout(600)
        got = pg.evaluate("() => __englishStars.games().unlocked()")
        print(name, "age", age, "unlocked:", got)
        assert got == EXPECTED[age], "age %s expected %s got %s" % (age, EXPECTED[age], got)
        open_n = pg.evaluate("() => document.querySelectorAll('.g-tile:not(.locked)').length")
        locked_n = pg.evaluate("() => document.querySelectorAll('.g-tile.locked').length")
        print(name, "age", age, "tiles open", open_n, "locked", locked_n)
        pg.screenshot(path=SHOTS + "unlock-%s-age%s.png" % (name, age))

    ctx.close(); browser.close()

def main():
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as pw:
        run(pw, "desktop", {"width": 1366, "height": 860}, False)
        run(pw, "mobile", {"width": 390, "height": 844}, True)
    print("bad audio", bad_audio[:15], "count", len(bad_audio))
    print("errors", errors[:20], "count", len(errors))
    if errors or bad_audio:
        raise SystemExit(1)
    print("ALL OK")

if __name__ == "__main__":
    main()
