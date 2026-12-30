"""Capture fresh 1000x1500 screens of every Syncoria demo, every page, every theme.

Images only: the demo HTML stays in syncoria-demos / syncoria-store, never in this repository.

Usage:
  python3 tools/capture_demo_tour.py                  # every job
  python3 tools/capture_demo_tour.py glow-era-lilac   # only these asset folders

Demo sources (clone the repositories next to syncoria-pins):
  /home/claude/syncoria-demos/<app>/index.html
  /home/claude/syncoria-store/demo/<app>/index.html
Inventory tracker (Stocksmith) and Stoneme have no public demo: set STOCK_HTML / STONEME_HTML
to a local copy if you have one, otherwise those jobs are skipped.
Output: assets/<slug>/screen-app-<page>.jpg (2:3, 1200x1800, at the widest screen where the page fills the frame: see fit()).
"""
import datetime, json, os, re, sys
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
DEMOS = os.environ.get("DEMOS_DIR", "/home/claude/syncoria-demos")
STORE = os.environ.get("STORE_DIR", "/home/claude/syncoria-store")
STOCK = os.environ.get("STOCK_HTML", "/tmp/tour/src/stocksmith.html")
STONE = os.environ.get("STONEME_HTML", "/tmp/tour/src/stoneme.html")

GLOW = [("home", "Home"), ("today", "Today"), ("tasks", "Tasks"), ("notes", "Notes"), ("week", "Week"), ("month", "Month"),
        ("year", "Year"), ("habits", "Habits"), ("routines", "Routines"), ("glowup", "Glow Up"), ("wellness", "Wellness & Cycle"),
        ("fitness", "Fitness"), ("money", "Money"), ("meals", "Meals & Groceries"), ("goals", "Goals & Vision"),
        ("journal", "Journal"), ("reading", "Reading & Watchlist"), ("style", "Style"), ("travel", "Travel & Bucket List"),
        ("insights", "Insights & Wrapped")]
QUEST = [("home", "Home"), ("quests", "Quests"), ("calendar", "Calendar"), ("habits", "Habits"), ("budget", "Budget"),
         ("goals", "Goals"), ("vision", "Vision board"), ("meals", "Meals"), ("routines", "Routines"), ("journal", "Journal"),
         ("cleaning", "Cleaning"), ("care", "Self-care"), ("focus", "Focus"), ("toolkit", "Toolkit"), ("stats", "Stats"),
         ("reminders", "Reminders"), ("customize", "Customize")]
PASTEL = [("home", "Home"), ("quests", "Quests"), ("calendar", "Calendar"), ("habits", "Habits"), ("focus", "Focus"),
          ("budget", "Budget"), ("goals", "Goals"), ("routines", "Routines"), ("reminders", "Reminders"), ("meals", "Meals"),
          ("cleaning", "Cleaning"), ("care", "Self-care"), ("vision", "Vision board"), ("journal", "Journal"),
          ("toolkit", "Toolkit"), ("stats", "Stats"), ("customize", "Customize")]
CLASSLY = [(p, p) for p in ["home", "insights", "planner", "calendar", "tasks", "classes", "students", "attendance", "grades",
                            "lessons", "library", "seating", "toolkit"]]
LMOS = [(p, p) for p in ["home", "calendar", "transactions", "recurring", "budget", "year", "savings", "debt", "networth",
                         "habits", "tasks", "goals"]]
PENNY = [("home", "today"), ("spend", "spending"), ("bills", "bills"), ("goals", "goals"), ("money", "money")]
LAMP = [("home", "home"), ("today", "today"), ("planner", "planner"), ("habits", "habits"), ("meals", "meals"),
        ("money", "money"), ("house", "home-chores"), ("care", "self-care"), ("goals", "goals"), ("journal", "journal"),
        ("books", "books"), ("people", "people"), ("sync", "the-sync")]
RESET = [(p, p) for p in ["today", "week", "rooms", "tools", "progress"]]
MAGNETS = [("home", "home"), ("today", "today"), ("calendar", "calendar"), ("chores", "chores-stars"), ("meals", "meals-groceries"),
           ("family", "our-family"), ("sunday", "sunday-plan")]
# Little Magnets demo only runs on syncoria.store, *.vercel.app or localhost: serve syncoria-store on localhost first
#   (cd /home/claude/syncoria-store && python3 -m http.server 8766)
MILES = [("home", "home"), ("plan", "plan"), ("tasks", "work"), ("tools", "toolbox"), ("setup", "this-project")]
# MileStop demo (28 Dec 2026) also only runs on syncoria.store or localhost: same local server as Little Magnets
MILES_URL = os.environ.get("MILES_URL", "http://localhost:8766/demo/milestop/index.html")
MAGNETS_URL = os.environ.get("MAGNETS_URL", "http://localhost:8766/demo/little-magnets/index.html")
STOCKP = [("dash", "Dashboard"), ("products", "Products"), ("moves", "Stock in and out"), ("reorder", "Reorder"),
          ("materials", "Materials and recipes"), ("planner", "Production planner"), ("pos", "Purchase orders"),
          ("suppliers", "Suppliers"), ("profit", "Profit and pricing"), ("reports", "Reports"), ("import", "Sales import"),
          ("labels", "Barcode labels"), ("count", "Stock-take")]

GLOW_THEME = "try{const [t,m]='%s'.split('-');S.settings.theme=t;S.settings.mode=m||'light';applyTheme();render()}catch(e){}"

# slug, file, query, nav kind, nav selector or hash prefix, pages, theme setup (js / penny palette)
JOBS = []
for slug, th in [("glow-era-blush", "blush"), ("glow-era-sage", "sage"), ("glow-era-lilac", "lilac"),
                 ("glow-era-mocha-cream", "mocha"), ("glow-era-midnight", "midnight-dark"), ("glow-era-cherry", "cherry")]:
    JOBS.append((slug, f"{DEMOS}/glow-era/index.html", "", "click", "[data-act=go][data-p='{k}']", GLOW, ("js", GLOW_THEME % th)))
JOBS += [
    ("second-brain-quest", f"{DEMOS}/second-brain-quest/index.html", "", "click", "[data-act=go][data-v='{k}']", QUEST, None),
    ("second-brain-quest-blossom", f"{DEMOS}/second-brain-quest/index.html", "?theme=blossom", "click", "[data-act=go][data-v='{k}']", QUEST, None),
    ("classly", f"{DEMOS}/classly/index.html", "?theme=coral", "hash", "#{k}", CLASSLY, None),
    ("classly-berry", f"{DEMOS}/classly/index.html", "?theme=berry", "hash", "#{k}", CLASSLY, None),
    ("life-money-os", f"{DEMOS}/life-money-os/index.html", "", "hash", "#/{k}", LMOS, None),
    ("pastel-pop-planner", f"{DEMOS}/pastel-pop-planner/index.html", "", "click", "[data-act=go][data-v='{k}']", PASTEL, None),
    ("lamplit", f"{STORE}/demo/lamplit/index.html", "?theme=light", "hash", "#/{k}", LAMP, None),
    ("lamplit-night", f"{STORE}/demo/lamplit/index.html", "?theme=night", "hash", "#/{k}", LAMP, None),
    ("little-reset", f"{STORE}/demo/little-reset/index.html", "", "click", "[data-k='{k}']", RESET, ("phone", None)),
    ("little-magnets", MAGNETS_URL, "?lang=en", "hash", "#{k}", MAGNETS, ("phone", None)),
    ("milestop", MILES_URL, "?lang=en", "hash", "#{k}", MILES, None),
    ("inventory-tracker", STOCK, "", "click", "[data-a=go][data-v='{k}']", STOCKP, None),
]
for slug, pal in [("penny-garden", "sage"), ("penny-garden-ocean", "ocean"), ("penny-garden-blush", "blush"),
                  ("penny-garden-lavender", "lavender"), ("penny-garden-clay", "clay"), ("penny-garden-ink", "ink")]:
    JOBS.append((slug, f"{DEMOS}/penny-garden/index.html", "", "click", "[data-go='{k}']", PENNY, ("penny", pal)))

HIDE = "[id^=gx-],.lrpop,#toast,.toast{display:none!important}"
CLEAN = r"""()=>{
 const bad=/nothing is saved|Get it [−-]\s?\d|SYNCOTEST|exploring the demo|Get the full|tester gift/i;
 const len=e=>(e.innerText||'').length;
 // popups and overlays
 document.querySelectorAll('body *').forEach(e=>{const s=getComputedStyle(e);
  if((s.position==='fixed'||s.position==='sticky'||s.position==='absolute')&&bad.test(e.innerText||'')&&len(e)<900&&!/^(NAV|ASIDE)$/.test(e.tagName))e.remove()});
 // inline demo banners: outermost short block that holds the banner text
 for(let i=0;i<4;i++){const hit=[...document.querySelectorAll('body *')].find(e=>bad.test(e.innerText||'')&&len(e)<160&&e.children.length<14);
  if(!hit)break;let x=hit;while(x.parentElement&&x.parentElement!==document.body&&len(x.parentElement)<160)x=x.parentElement;x.remove()}
 window.scrollTo(0,0);document.querySelectorAll('*').forEach(m=>{if(m.scrollTop)m.scrollTop=0})}"""


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


# "Fit" capture (2026-12-26, El Mehdi: every screen must be full of content, no empty lower half).
# Each page is tried from the widest screen (most content) to the narrowest; we keep the widest one where the content
# still reaches the bottom of the 2:3 frame. A page that never fills it goes to assets/skip.json (kind "short", never used for pins).
WIDTHS = [1100, 1000, 900, 820, 760, 700, 640, 580, 520, 470]
FILL = 0.82          # the label or button sits in the free band at the bottom, and a wider screen shows more (charts, columns)
OUT_W, OUT_H = 1200, 1800
BOTTOM = r"""()=>{let b=0;const skip=e=>{for(let x=e;x&&x!==document.body;x=x.parentElement){const c=getComputedStyle(x);
  if(c.position==='fixed'||c.position==='sticky'||c.visibility==='hidden'||c.opacity==='0'||/^(NAV|ASIDE|FOOTER)$/.test(x.tagName))return true}return false};
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while(n=w.nextNode()){const t=n.nodeValue.trim();if(!t||/©/.test(t)||/^(SCRIPT|STYLE)$/.test(n.parentElement.tagName))continue;
  const r=document.createRange();r.selectNodeContents(n);const q=r.getBoundingClientRect();if(!q.width||!q.height||q.bottom<=b)continue;if(!skip(n.parentElement))b=q.bottom}
 return b}"""
# floating bars at the bottom (phone menu, + button) would cover content and look muddy under the call to action
BARS = r"""()=>{const H=innerHeight;document.querySelectorAll('body *').forEach(e=>{const c=getComputedStyle(e);if(c.position!=='fixed')return;
 const r=e.getBoundingClientRect();if(r.height&&r.height<H*.25&&r.top>H*.6){e.style.setProperty('display','none','important');e.dataset.pinhid=1}})}"""


def fit(pg, key, plan, app=""):
    """Resize until the page fills the frame. Returns (width, share of the frame filled)."""
    best = None
    for w in ([w for (a, k), w in FORCE.items() if a in app and k == key] or ([plan[key]] if key in plan else WIDTHS)):
        pg.set_viewport_size({"width": w, "height": round(w * 1.5)})
        pg.wait_for_timeout(260)
        pg.evaluate(CLEAN)
        b = pg.evaluate(BOTTOM) / (w * 1.5)
        if best is None or b > best[1]:
            best = (w, b)
        if b >= FILL:
            best = (w, b); break
    if pg.viewport_size["width"] != best[0]:
        pg.set_viewport_size({"width": best[0], "height": round(best[0] * 1.5)}); pg.wait_for_timeout(300)
    return best


def shot(pg, path):
    pg.add_style_tag(content=HIDE)
    pg.evaluate(CLEAN); pg.evaluate(BARS)
    pg.wait_for_timeout(450)
    tmp = path + ".png"
    pg.screenshot(path=tmp)
    Image.open(tmp).convert("RGB").resize((OUT_W, OUT_H), Image.LANCZOS).save(path, quality=86)
    os.remove(tmp)


def goto(pg, kind, sel, key):
    pg.evaluate("()=>document.querySelectorAll('[data-pinhid]').forEach(e=>{e.style.removeProperty('display');delete e.dataset.pinhid})")
    pg.set_viewport_size({"width": 1100, "height": 1650})
    if kind == "hash":
        pg.evaluate(f"()=>{{location.hash={sel.format(k=key)!r}}}"); ok = True
    else:
        ok = pg.evaluate(f"()=>{{const e=[...document.querySelectorAll({sel.format(k=key)!r})].find(x=>x.offsetParent!==null)||document.querySelector({sel.format(k=key)!r});if(!e)return false;e.click();return true}}")
    pg.wait_for_timeout(900)
    if key == "budget":  # Second Brain Quest, Pastel Pop: open a quiet day of the money calendar, as a buyer would
        pg.evaluate("()=>{const e=document.querySelector('[data-act=bday][data-d$=\"-28\"]');if(e)e.click()}"); pg.wait_for_timeout(500)
    return ok


# Sample data follows the day of the capture. Pages that show a whole year look empty in January, so they get a December date.
DAY = os.environ.get("CAPTURE_DATE", "2027-01-20T09:30:00")
YEAR_DAY = "2026-12-28T09:30:00"
YEAR_PAGES = {"year", "insights", "networth"}
# pages where the automatic width squeezes words or cuts a column: (part of the demo path, page) -> width
FORCE = {(a, k): w for a in ("second-brain-quest", "pastel-pop") for k, w in (("cleaning", 1100), ("budget", 1100), ("reminders", 900))}
FORCE[("classly", "calendar")] = 770
ONLY = set(filter(None, os.environ.get("ONLY_PAGES", "").split(",")))   # e.g. ONLY_PAGES=cleaning,networth


def run_job(b, job, plans, short):
    slug, f, q, kind, sel, pages, theme = job
    pages = [x for x in pages if not ONLY or x[0] in ONLY]
    late = [x for x in pages if x[0] in YEAR_PAGES and "classly" not in slug]
    rest = [x for x in pages if x not in late]
    return sum(run_pages(b, job, plans, short, part, day) for part, day in ((rest, DAY), (late, YEAR_DAY)) if part)


def run_pages(b, job, plans, short, pages, when):
    slug, f, q, kind, sel, _, theme = job
    if not f.startswith("http") and not os.path.exists(f):
        print("skip", slug, "(no source)", f); return 0
    d = os.path.join(OUT, slug); os.makedirs(d, exist_ok=True)
    pg = b.new_context(viewport={"width": 1100, "height": 1650}, device_scale_factor=2, locale="en-US").new_page()
    if when:
        pg.clock.set_fixed_time(datetime.datetime.fromisoformat(when))
    pg.on("pageerror", lambda e: None)
    pg.on("dialog", lambda dlg: dlg.dismiss())
    pg.goto((f if f.startswith("http") else "file://" + f) + q); pg.wait_for_timeout(2200)
    if theme and theme[0] == "js":
        pg.evaluate("()=>{" + theme[1] + "}"); pg.wait_for_timeout(700)
    elif theme and theme[0] == "penny":
        pg.evaluate("()=>document.querySelector('[data-go=more]').click()"); pg.wait_for_timeout(600)
        pg.evaluate(f"()=>{{const e=document.querySelector('[data-pal={theme[1]}]');if(e)e.click()}}"); pg.wait_for_timeout(500)
        pg.evaluate("()=>{const e=document.querySelector('[data-act=saveSettings]');if(e)e.click()}"); pg.wait_for_timeout(500)
    n = 0
    plan = plans.setdefault(f, {})      # same app, other theme: same widths
    for key, label in pages:
        if not goto(pg, kind, sel, key):
            print("  missing page", slug, key); continue
        w, share = fit(pg, key, plan, f); plan[key] = w
        name = f"screen-app-{slugify(label)}.jpg"
        shot(pg, os.path.join(d, name))
        if share < 0.77:
            short[f"{slug}/{name}"] = round(share, 2)
        else:
            short.pop(f"{slug}/{name}", None)
        print("  ", slug, key, w, round(share, 2), flush=True)
        n += 1
    pg.close()
    print(slug, n, "screens")
    return n


def run(only=None):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        skipf = os.path.join(OUT, "skip.json")
        plans = {}
        for job in JOBS:
            if only and job[0] not in only:
                continue
            short = json.load(open(skipf)) if os.path.exists(skipf) else {}
            run_job(b, job, plans, short)
            json.dump(short, open(skipf, "w"), indent=1, sort_keys=True)
        b.close()


if __name__ == "__main__":
    run(sys.argv[1:] or None)
