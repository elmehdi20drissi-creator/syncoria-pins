"""Make a "filled" version of each PDF planner page: handwriting in blue, red and green ink,
ticked boxes and the planner's own stickers, about 80% full.

  python3 tools/fill_planner_pages.py <asset-slug> [page numbers...]   # e.g. calm-planner 8 12
  python3 tools/fill_planner_pages.py all

Reads  assets/<slug>/screen-page-NNNN.jpg
Writes assets/<slug>/screen-page-NNNN-filled.jpg  (the empty page stays; pins can use either)
Stickers: PNG folder per planner in STICKERS_DIR/<slug>/ (from the planner's bonus sticker pack;
the PNGs are never committed). Pages with too little room (covers, art pages) are skipped.
"""
import os, sys, glob, random, re, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import pytesseract

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
FONTS = os.path.join(ROOT, "tools", "fonts", "hand")
STK = os.environ.get("STICKERS_DIR", "/tmp/stk")
INK = {"blue": (29, 78, 168), "red": (198, 47, 58), "green": (47, 125, 59)}
FONT_SCALE = {"caveat": 1.0, "kalam": 0.82, "patrick": 0.95, "gochi": 0.9, "nanum": 1.3, "shadows": 0.95}

POOLS = {
 "time": ["Gym", "Team call", "Coffee w/ Sam", "Deep work", "Lunch break", "School run", "Groceries", "Yoga", "Dentist",
          "Emails", "Walk outside", "Pick up kids", "Laundry", "Meal prep", "Read 20 min", "Call mom", "Pilates", "Nap!",
          "Doctor 2:30", "Study block", "Client meeting", "Errands", "Cook dinner", "Plan tomorrow", "Stretch"],
 "work": ["Finish Q1 report", "Reply to Anna", "Update slides", "Send invoice", "Prep 1:1 notes", "Review budget",
          "Book flights", "Plan launch", "Email the team", "Fix website bug", "Call supplier", "Draft proposal"],
 "home": ["Laundry", "Water plants", "Book vet", "Clean fridge", "Pay rent", "Order groceries", "Fix shelf",
          "Change sheets", "Take out trash", "Return parcel", "Wash car", "Tidy desk"],
 "clean": ["Wipe counters", "Vacuum living room", "Clean the sink", "Mop kitchen", "Dust shelves", "Fold laundry",
           "Empty dishwasher", "Clean mirrors", "Wash towels", "Declutter 1 drawer", "Wipe stove", "Clean bathroom",
           "Change bed sheets", "Sort the mail", "Water the plants", "15 min reset"],
 "meal": ["Pasta + salad", "Tacos", "Soup & bread", "Oats & berries", "Stir fry", "Leftovers", "Pizza night",
          "Salmon & rice", "Avocado toast", "Curry", "Smoothie", "Chicken wraps", "Greek yogurt"],
 "goal": ["Run a 5K", "Save $2,000", "Read 12 books", "Drink more water", "Learn French", "Sleep by 11pm",
          "Walk 8k steps", "No spend weekends", "Journal daily", "Finish my course", "Yoga 3x / week", "Visit Lisbon"],
 "note": ["Felt calm today", "Great chat with Lea!", "Remember to breathe", "Proud of myself", "Small steps count",
          "Slept so well", "Need more sun", "Grateful for coffee", "Made it to the gym!", "Rainy & cozy day",
          "Finished the book", "Tired but happy", "Called grandma", "Long walk = better mood", "Try again tomorrow",
          "Best pasta ever", "Said no to overtime", "Took a real break"],
 "money": ["$24 groceries", "$12 lunch", "$60 gas", "$9.99 Netflix", "$35 gift", "$150 saved!", "$18 books",
           "$40 dinner out", "$7 coffee x2", "Rent paid"],
 "study": ["Read ch. 4", "Essay outline", "Revise notes", "Lab report", "Flashcards", "Practice exam", "Office hours",
           "Group project", "History quiz", "Library 2-4pm", "Email professor", "Problem set 3"],
 "care": ["Skincare night", "Face mask", "Bubble bath", "8h sleep", "Hair oil", "Paint nails", "Stretch 10 min",
          "Walk + podcast", "Drink 2L water", "No phone after 10", "Journal", "Early night"],
 "subject": ["History", "Latin", "Chem lab", "Seminar", "Literature", "Biology", "Library", "Calculus", "Philosophy",
             "Art history", "French", "Tutorial", "Study group", "Physics", "Lecture"],
 "event": ["Dentist", "Lea's bday", "Payday!", "Trip", "Gym", "Date night", "Meeting", "Exam", "Brunch", "Vet",
           "Concert", "Day off", "Book club", "Rent", "Haircut", "Party", "Yoga", "Call mom", "Deadline", "Movie"],
}
DEFAULT = {"clean-home": ["clean", "home", "note"], "academia": ["study", "note", "time"], "glow-up": ["care", "goal", "note"],
           "balance": ["work", "home", "note"], "calm": ["note", "home", "time"], "room": ["note", "care", "home"]}
KEYS = [(r"^(\d{1,2}(am|pm|:00)?|am|pm|schedule|time|blocks?|morning|afternoon|evening|hour)$", "time"),
        (r"^(work|meetings?|projects?|clients?|office|agenda|deadline)", "work"),
        (r"^(home|house|chores?|errands|family|share)", "home"),
        (r"^(clean|cleaning|zone|zones|laundry|kitchen|bathroom|tidy|declutter|reset|routines?)", "clean"),
        (r"^(meals?|breakfast|lunch|dinner|snack|grocer|recipe|shopping)", "meal"),
        (r"^(goals?|top|priorit|focus|intention|plan|one|non-negotiable|big|medium|small|tasks?|to-?do|don)", "goal"),
        (r"^(notes?|journal|gratitude|grateful|thoughts|reflect|wins?|good|proud|pattern|change|energy|drained|gave|why|word|remember|tonight)", "note"),
        (r"^(money|budget|spend|spent|bills?|savings?|expenses?|income|pay)", "money"),
        (r"^(study|class|exam|homework|course|gpa|assignment|lecture|reading|term|subject|office)", "study"),
        (r"^(self|care|skin|glow|beauty|sleep|water|mood|habits?|health|mind)", "care")]


def family(slug):
    for k in DEFAULT:
        if k in slug:
            return k
    return "calm"


def ink_masks(gray):
    bg = cv2.medianBlur(gray, 41)
    diff = cv2.subtract(bg, gray)
    return (diff > 12).astype(np.uint8), (diff > 30).astype(np.uint8)


def faint_mask(gray):
    bg = cv2.medianBlur(gray, 41)
    diff = cv2.absdiff(bg, gray)
    raw = (diff > 7).astype(np.uint8)
    ln = np.maximum(cv2.morphologyEx(raw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))),
                    cv2.morphologyEx(raw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))))
    raw = raw * (1 - cv2.dilate(ln, np.ones((3, 3), np.uint8)))
    m = cv2.morphologyEx(raw, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    return cv2.dilate(m, np.ones((3, 3), np.uint8))


def segments(mask, kernel, horizontal=True, minlen=70):
    k = cv2.getStructuringElement(cv2.MORPH_RECT, kernel)
    m = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if horizontal and w >= minlen and h <= 8:
            out.append((x, y, w, h))
        if not horizontal and h >= minlen and w <= 8:
            out.append((x, y, w, h))
    return out, m


def ocr_words(img):
    d = pytesseract.image_to_data(img, config="--psm 11", output_type=pytesseract.Output.DICT)
    out = []
    for i, t in enumerate(d["text"]):
        t = (t or "").strip().lower()
        if t and float(d["conf"][i]) > 40 and re.search(r"[a-z0-9]", t):
            out.append((t, d["left"][i], d["top"][i], d["width"][i], d["height"][i]))
    return out


def category(words, x, y, w, fam):
    best, bd = None, 1e9
    for t, wx, wy, ww, wh in words:
        if wy > y + 4 or wy < y - 260:
            continue
        if wx > x + w or wx + ww < x - 220:
            continue
        dist = (y - wy) + 0.6 * max(0, x - (wx + ww))
        for pat, cat in KEYS:
            if re.search(pat, t):
                if dist < bd:
                    best, bd = cat, dist
                break
    return best or random.choice(DEFAULT[fam])


class Writer:
    def __init__(self, img, rng, font):
        self.img = img.convert("RGBA")
        self.layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        self.rng = rng
        self.font = font
        self.used = np.zeros((img.height, img.width), np.uint8)

    def free(self, x0, y0, x1, y1):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        return self.used[y0:int(y1), x0:int(x1)].sum() == 0

    def clear(self, x0, y0, x1, y1):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        return self.page[y0:int(y1), x0:int(x1)].sum() <= 6 and self.free(x0, y0, x1, y1)

    def mark(self, x0, y0, x1, y1):
        self.used[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)] = 1

    def text(self, s, x, baseline, size, color):
        f = ImageFont.truetype(os.path.join(FONTS, self.font + ".ttf"), max(19, int(size * FONT_SCALE[self.font])))
        asc, desc = f.getmetrics()
        w = int(f.getlength(s))
        tile = Image.new("RGBA", (w + 24, asc + desc + 24), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((12, 12 + asc), s, font=f, fill=color + (235,), anchor="ls")
        tile = tile.rotate(self.rng.uniform(-1.4, 1.4), resample=Image.BICUBIC, expand=False)
        self.layer.alpha_composite(tile, (int(x - 12), max(0, int(baseline - asc - 12 + self.rng.uniform(-1.5, 1.5)))))
        self.mark(x, baseline - size * 1.1, x + w, baseline + 5)
        return w

    def width(self, s, size):
        f = ImageFont.truetype(os.path.join(FONTS, self.font + ".ttf"), max(19, int(size * FONT_SCALE[self.font])))
        l, t, r, b = f.getbbox(s)
        return r - l

    def tick(self, x, y, w, h, color):
        d = ImageDraw.Draw(self.layer)
        j = self.rng.uniform
        pts = [(x + w * 0.15 + j(-1, 1), y + h * 0.55), (x + w * 0.42, y + h * 0.85 + j(-1, 1)), (x + w * 1.05 + j(-2, 2), y - h * 0.15 + j(-2, 2))]
        d.line(pts, fill=color + (240,), width=max(3, int(w / 7)), joint="curve")

    def fillbox(self, x, y, w, h, color):
        d = ImageDraw.Draw(self.layer)
        j = self.rng.uniform
        d.rounded_rectangle([x + 2 + j(-1, 1), y + 2 + j(-1, 1), x + w - 2 + j(-1, 1), y + h - 2 + j(-1, 1)],
                            radius=max(2, w // 5), fill=color + (150,))

    def sticker(self, path, cx, cy, size):
        s = Image.open(path).convert("RGBA")
        sc = size / max(s.size)
        s = s.resize((max(1, int(s.width * sc)), max(1, int(s.height * sc))), Image.LANCZOS)
        s = s.rotate(self.rng.uniform(-9, 9), resample=Image.BICUBIC, expand=True)
        sh = Image.new("RGBA", s.size, (0, 0, 0, 0))
        sh.putalpha(s.getchannel("A").point(lambda a: int(a * 0.22)).filter(ImageFilter.GaussianBlur(4)))
        x, y = int(cx - s.width / 2), int(cy - s.height / 2)
        self.layer.alpha_composite(sh, (x + 3, y + 5)) if x >= 0 and y >= 0 else None
        self.layer.alpha_composite(s, (max(0, x), max(0, y)))
        self.mark(x, y, x + s.width, y + s.height)

    def result(self):
        return Image.alpha_composite(self.img, self.layer).convert("RGB")


def pick_text(rng, cat, maxw, size, wr, x=None, baseline=None, ytop=None):
    pool = [p for p in POOLS[cat] if p not in wr.seen] or POOLS[cat][:]
    rng.shuffle(pool)
    for s in pool + sorted(pool, key=len):
        w = wr.width(s, size)
        if w <= maxw and (x is None or wr.clear(x - 4, ytop if ytop is not None else baseline - size * 1.25, x + w + 4, baseline - 1)):
            wr.seen.add(s)
            return s
    return None


def ink_color(rng):
    r = rng.random()
    return INK["blue"] if r < 0.55 else INK["red"] if r < 0.75 else INK["green"]


def fill_page(slug, path, out, fill=0.9):
    seed = int(hashlib.md5(path.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    img = Image.open(path).convert("RGB")
    W, H = img.size
    gray = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
    anyink, strong = ink_masks(gray)
    dotted = cv2.morphologyEx(anyink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 1)))
    hsegs, hm = segments(dotted, (60, 1), True)
    hsegs = [sg for sg in hsegs if sg[3] <= 4]
    bgm = cv2.medianBlur(gray, 41)
    medium = (cv2.subtract(bgm, gray) > 20).astype(np.uint8)
    vsegs, vm = segments(medium, (1, 45), False, minlen=45)
    lines_any = np.maximum(cv2.morphologyEx(dotted, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (60, 1))),
                           cv2.morphologyEx(anyink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 45))))
    lines_d = cv2.dilate(lines_any, np.ones((3, 3), np.uint8))
    textink = anyink * (1 - lines_d)
    words = ocr_words(img)
    if len(words) > 200:  # instruction or overview page: leave it as it is
        return False
    fam = family(slug)
    font = rng.choice(["caveat", "caveat", "kalam", "patrick", "gochi", "nanum", "shadows"])
    wr = Writer(img, rng, font)
    occ = cv2.dilate(cv2.morphologyEx(textink, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), np.ones((3, 3), np.uint8))
    hline = cv2.morphologyEx(dotted, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (60, 1)))
    for t, wx, wy, ww, wh in words:  # printed labels count as taken, even faint ones
        if wh < 60 and ww < W * 0.6:
            occ[max(0, wy - 3):wy + wh + 3, max(0, wx - 3):wx + ww + 3] = 1
    wr.page = np.maximum(occ, faint_mask(gray) * (1 - lines_d))
    scan = np.maximum(occ, hline)
    wr.seen = set()
    placed = 0
    # 1. writing on lines and inside boxes
    for (x, y, w, h) in sorted(hsegs, key=lambda s: (s[1], s[0])):
        cuts = sorted(set([x] + [vx for vx, vy, vw, vh in vsegs if x + 8 < vx < x + w - 8 and vy < y - 6 and vy + vh >= y - 2] + [x + w]))
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 60 or b < W * 0.08 or a > W * 0.95:
                continue
            a = max(a, int(W * 0.05))
            band = scan[max(0, y - 500):y - 2, a + 3:b - 3]
            prof = band.sum(axis=1)
            gap = 0
            for v in prof[::-1]:
                if v > 3:
                    break
                gap += 1
            if gap < 18 or y < H * 0.12 or (gap <= 70 and y < H * 0.2) or gap >= band.shape[0] or (y - gap) < H * 0.1:
                continue
            top = y - 2 - gap
            if gap <= 70:  # a writing line
                size = min(46, max(19, gap * 1.0 if gap <= 40 else gap * 0.68))
                bandl = scan[y - int(size) - 2:y - 2, a:b]
                cols = bandl.max(axis=0)
                runs, start = [], None
                for i, c in enumerate(list(cols) + [1]):
                    if c == 0 and start is None:
                        start = i
                    if c and start is not None:
                        runs.append((start, i)); start = None
                if not runs:
                    continue
                s0, s1 = max(runs, key=lambda r: r[1] - r[0])
                if s1 - s0 < 90 or rng.random() > fill:
                    continue
                x0, maxw = a + s0 + 8, (s1 - s0) - 16
                if not wr.free(x0, y - size, x0 + maxw, y):
                    continue
                cat = category(words, x0, y, maxw, fam)
                s = pick_text(rng, cat, maxw * rng.uniform(0.55, 0.95), size, wr, x0, y - 4, y - gap + 3)
                if s:
                    wr.text(s, x0, y - 4, size, ink_color(rng)); placed += 1
            else:  # an empty box above this border
                bw = b - a
                if bw < 110 or rng.random() > fill * 0.85:
                    continue
                size = 30 if bw < 260 else 36
                n = int(min(3, (gap - 16) // (size * 1.3)))
                if bw < 260:
                    n = min(n, 2)
                cat = ("subject" if fam == "academia" else "event") if bw < 260 else category(words, a, top + gap // 2, bw, fam)
                yy = top + 14 + int(size * 1.15)
                for k in range(max(1, n) if n > 0 else 0):
                    if not wr.free(a + 10, yy - size, b - 10, yy + 4):
                        break
                    s = pick_text(rng, cat, (bw - 24) * 0.9, size, wr, a + 14, yy)
                    if not s:
                        break
                    wr.text(s, a + 12 + rng.uniform(0, 6), yy, size, ink_color(rng)); placed += 1
                    yy += int(size * 1.3)
    # 2. checkboxes, circles and tracker cells
    cnts, _ = cv2.findContours(anyink, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        if 12 <= w <= 42 and 12 <= h <= 42 and 0.75 <= w / h <= 1.33:
            inner = anyink[y + 3:y + h - 3, x + 3:x + w - 3]
            side = np.concatenate([anyink[y + 2:y + h - 2, max(0, x - 4):x - 1].ravel(), anyink[y + 2:y + h - 2, x + w + 1:x + w + 4].ravel()])
            if inner.size and inner.mean() < 0.12 and anyink[y:y + h, x:x + w].mean() > 0.12 and side.sum() == 0:
                boxes.append((x, y, w, h))
    boxes = list({(round(x / 4), round(y / 4)): (x, y, w, h) for x, y, w, h in boxes}.values())
    rows = {}
    for b in boxes:
        rows.setdefault(round(b[1] / 10), []).append(b)
    marks = 0
    for r, bs in rows.items():
        grid = len(bs) >= 8
        col = ink_color(rng)
        for (x, y, w, h) in bs:
            if not wr.free(x, y, x + w, y + h):
                continue
            if rng.random() < (0.7 if grid else 0.6):
                (wr.fillbox if grid else wr.tick)(x, y, w, h, col if grid else ink_color(rng))
                wr.mark(x, y, x + w, y + h); marks += 1
    if placed < 3 and marks < 6:
        return False
    # 3. stickers from the planner's own pack
    pack = sorted(glob.glob(os.path.join(STK, slug, "*.png")))
    if pack:
        busy = cv2.dilate(np.maximum(strong, wr.used), np.ones((15, 15), np.uint8))
        free = (busy == 0).astype(np.uint8)
        dist = cv2.distanceTransform(free, cv2.DIST_L2, 5)
        want = rng.randint(3, 5)
        size_max = int(min(W, H) * 0.16)
        done = 0
        for _ in range(want):
            yx = np.unravel_index(np.argmax(dist), dist.shape)
            r = dist[yx]
            if r < size_max * 0.32:
                break
            size = int(min(size_max, r * 2.1))
            cy, cx = yx
            wr.sticker(rng.choice(pack), cx, cy, size)
            cv2.circle(dist, (int(cx), int(cy)), int(size * 1.4), 0, -1)
            done += 1
    wr.result().save(out, quality=86)
    return True


def main(args):
    slugs = [s for s in sorted(os.listdir(A)) if glob.glob(os.path.join(A, s, "screen-page-*.jpg"))] if args[:1] == ["all"] else args[:1]
    pages = [int(p) for p in args[1:]]
    for slug in slugs:
        n = 0
        for p in sorted(glob.glob(os.path.join(A, slug, "screen-page-[0-9][0-9][0-9][0-9].jpg"))):
            num = int(re.search(r"(\d{4})", os.path.basename(p)).group(1))
            if (pages and num not in pages) or num == 1:  # page 1 is the cover
                continue
            out = p.replace(".jpg", "-filled.jpg")
            if fill_page(slug, p, out):
                n += 1
            elif os.path.exists(out):
                os.remove(out)
        print(slug, n, "filled pages")


if __name__ == "__main__":
    main(sys.argv[1:])
