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
Output: assets/<slug>/screen-app-<page>.jpg (viewport 1100x1650, or 600x900 at 2x for phone-first apps, resized to 1000x1500).
"""
import os, re, sys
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


def shot(pg, path):
    pg.add_style_tag(content=HIDE)
    pg.evaluate(CLEAN)
    pg.wait_for_timeout(350)
    tmp = path + ".png"
    pg.screenshot(path=tmp)
    Image.open(tmp).convert("RGB").resize((1000, 1500), Image.LANCZOS).save(path, quality=87)
    os.remove(tmp)


def run_job(b, job):
    slug, f, q, kind, sel, pages, theme = job
    if not f.startswith("http") and not os.path.exists(f):
        print("skip", slug, "(no source)", f); return 0
    d = os.path.join(OUT, slug); os.makedirs(d, exist_ok=True)
    if theme and theme[0] == "phone":  # phone layout fills a portrait pin better
        pg = b.new_page(viewport={"width": 600, "height": 900}, device_scale_factor=2)
    else:
        pg = b.new_page(viewport={"width": 1100, "height": 1650})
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
    for key, label in pages:
        if kind == "hash":
            pg.evaluate(f"()=>{{location.hash={sel.format(k=key)!r}}}")
        else:
            ok = pg.evaluate(f"()=>{{const e=[...document.querySelectorAll({sel.format(k=key)!r})].find(x=>x.offsetParent!==null)||document.querySelector({sel.format(k=key)!r});if(!e)return false;e.click();return true}}")
            if not ok:
                print("  missing page", slug, key); continue
        pg.wait_for_timeout(1300)
        shot(pg, os.path.join(d, f"screen-app-{slugify(label)}.jpg"))
        n += 1
    pg.close()
    print(slug, n, "screens")
    return n


def run(only=None):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for job in JOBS:
            if only and job[0] not in only:
                continue
            run_job(b, job)
        b.close()


if __name__ == "__main__":
    run(sys.argv[1:] or None)
