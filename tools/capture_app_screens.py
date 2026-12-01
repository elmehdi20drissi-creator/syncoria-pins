import os, re, sys
from playwright.sync_api import sync_playwright
from PIL import Image

OUT = "/home/claude/syncoria-pins/assets"
GLOW = ["Home", "Today", "Tasks", "Notes", "Week", "Month", "Year", "Habits", "Routines", "Glow Up", "Wellness & Cycle",
        "Fitness", "Money", "Meals & Groceries", "Goals & Vision", "Journal", "Reading & Watchlist", "Style",
        "Travel & Bucket List", "Insights & Wrapped"]
SBQ = ["Home", "Quests", "Calendar", "Habits", "Budget", "Goals", "Vision board", "Meals", "Routines", "Journal",
       "Cleaning", "Self-care", "Focus", "Toolkit", "Stats"]
CLASSLY = ["home", "insights", "planner", "calendar", "tasks", "classes", "students", "attendance", "grades",
           "lessons", "library", "seating", "toolkit"]
LMOS = ["home", "calendar", "transactions", "recurring", "budget", "year", "savings", "debt", "networth", "habits",
        "tasks", "goals"]
STOCK = ["Dashboard", "Products", "Stock in and out", "Materials and recipes", "Production planner", "Purchase orders",
         "Suppliers", "Profit and pricing", "Reports", "Barcode labels", "Stock-take"]

JOBS = [
    ("glow-era-blush", "glow-era.html", "", None, "click", GLOW),
    ("glow-era-sage", "glow-era.html", "", "try{S.settings.theme='sage';applyTheme();render()}catch(e){}", "click", GLOW),
    ("second-brain-quest", "sbq.html", "", None, "click", SBQ),
    ("second-brain-quest-blossom", "sbq.html", "?theme=blossom", None, "click", SBQ),
    ("classly", "classly.html", "", None, "hash", CLASSLY),
    ("classly-berry", "classly.html", "", "berry", "hash", CLASSLY),
    ("life-money-os", "lmos.html", "", None, "hash/", LMOS),
    ("inventory-tracker", "stocksmith.html", "", None, "click", STOCK),
]

CLEAN = """()=>{document.querySelectorAll('body *').forEach(e=>{const s=getComputedStyle(e);const t=(e.innerText||'');
 const r=e.getBoundingClientRect();
 if((s.position==='fixed'||s.position==='sticky')&&/SYNCOTEST|full version|full app|Get the full|demo|nothing is saved|exploring/i.test(t)&&r.height<200&&!/^(nav|aside)$/i.test(e.tagName))e.remove();
 else if(r.height<90&&r.width>600&&/exploring the demo|nothing is saved|Get the full/i.test(t)&&e.children.length<12)e.remove()});
 [...document.querySelectorAll('body *')].filter(e=>/nothing is saved/i.test(e.innerText||'')).sort((a,b)=>a.getBoundingClientRect().width*a.getBoundingClientRect().height-b.getBoundingClientRect().width*b.getBoundingClientRect().height).slice(0,1).forEach(e=>{let x=e;while(x.parentElement&&x.parentElement.getBoundingClientRect().width<520)x=x.parentElement;x.remove()});
 window.scrollTo(0,0);document.querySelectorAll('main,.main,#main,.content,#app').forEach(m=>m.scrollTop=0)}"""


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def run(only=None):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for slug, f, q, theme, mode, pages in JOBS:
            if only and slug not in only:
                continue
            d = os.path.join(OUT, slug)
            os.makedirs(d, exist_ok=True)
            n = 0
            for p in pages:
                pg = b.new_page(viewport={"width": 1100, "height": 1650})
                pg.on("pageerror", lambda e: None)
                url = f"file:///home/claude/demos/{f}{q}"
                if mode == "hash":
                    url += "#" + p
                elif mode == "hash/":
                    url += "#/" + p
                pg.goto(url)
                pg.wait_for_timeout(1800)
                if theme == "berry":
                    pg.goto(f"file:///home/claude/demos/{f}#setup"); pg.wait_for_timeout(800)
                    try:
                        pg.click('[data-act=skin][data-id=berry]', timeout=2000)
                    except Exception:
                        pass
                    pg.wait_for_timeout(500)
                    pg.goto(f"file:///home/claude/demos/{f}#{p}"); pg.wait_for_timeout(1200)
                elif theme:
                    pg.evaluate("()=>{" + theme + "}"); pg.wait_for_timeout(600)
                if mode == "click":
                    try:
                        pg.get_by_role("button", name=p, exact=False).first.click(timeout=3000)
                    except Exception as e:
                        print("  skip", slug, p, str(e)[:60]); pg.close(); continue
                    pg.wait_for_timeout(1300)
                pg.add_style_tag(content='[id^=gx-]{display:none!important}')
                pg.evaluate(CLEAN)
                pg.wait_for_timeout(300)
                tmp = os.path.join(d, "_tmp.png")
                pg.screenshot(path=tmp)
                Image.open(tmp).convert("RGB").resize((1000, 1500), Image.LANCZOS).save(
                    os.path.join(d, f"screen-app-{slugify(p)}.jpg"), quality=87)
                os.remove(tmp)
                n += 1
                pg.close()
            print(slug, n, "screens")
        b.close()


if __name__ == "__main__":
    run(sys.argv[1:] or None)
