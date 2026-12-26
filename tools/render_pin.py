"""Render a 1000x1500 Pinterest pin from a JSON spec.

Usage: python tools/render_pin.py spec.json [spec2.json ...]

Spec keys:
  slug      product folder in assets/ (theme comes from tools/products.json)
  layout    screen | screen-cta | card | zoom | collage | tips
            (screen = one real app screen or planner page filling the pin, small label on an empty area;
             screen-cta = the same full screen plus a compact call-to-action sticker: on a truly empty area, else on a soft
                         fade at the bottom of the screen; the screen is never shrunk)
  images    list of image paths relative to assets/ (1 for card/zoom/tips, 2 for collage)
  kicker    short label above the headline
  headline  2 lines max; wrap words in *stars* for the italic accent color
  chips     up to 3 short benefits (card, zoom, collage)
  tips      3 to 5 short tips (tips layout)
  cta       optional, overrides the product's default call to action (screen-cta: never mention Etsy)
  cta_sub   screen-cta only: small line under the button (default: product name and subtitle)
  place     screen-cta only, optional: "bottom" = always use the soft fade at the bottom of the screen
  label     screen only: small label text (default: product name)
  out       output path for the .jpg
"""
import base64, json, os, sys, html, re
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
PRODUCTS = json.load(open(os.path.join(TOOLS, "products.json")))
W, H = 1000, 1500


def font_face(name, file, weight, style="normal"):
    data = base64.b64encode(open(os.path.join(TOOLS, "fonts", file), "rb").read()).decode()
    return f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{data}) format('woff2');font-weight:{weight};font-style:{style}}}"


FONTS = "".join([
    font_face("PF", "playfair-display-latin-700-normal.woff2", 700),
    font_face("PF", "playfair-display-latin-600-italic.woff2", 700, "italic"),
    font_face("NU", "nunito-latin-600-normal.woff2", 600),
    font_face("NU", "nunito-latin-800-normal.woff2", 800),
])


def img_uri(rel):
    return "file://" + os.path.join(ROOT, "assets", rel)


def headline_html(text):
    t = html.escape(text)
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)


def build(spec):
    p = PRODUCTS[spec["slug"]]
    if spec["layout"] in ("screen", "screen-cta"):
        return build_screen(spec, p)
    dark = p.get("dark", False)
    card_bg = "#232B45" if dark else "#FFFFFF"
    chip_bg = "rgba(255,255,255,.08)" if dark else "rgba(255,255,255,.85)"
    cta = spec.get("cta") or p["cta"]
    css = f"""{FONTS}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden}}
body{{background:{p['bg']};color:{p['ink']};font-family:'NU',sans-serif;position:relative}}
.blob{{position:absolute;border-radius:50%;background:{p['bg2']};filter:blur(2px)}}
.top{{position:absolute;left:70px;right:70px;top:78px;text-align:center}}
.kick{{display:inline-block;background:{p['accent']};color:{'#1C2238' if dark else '#fff'};font:800 22px 'NU';letter-spacing:.14em;text-transform:uppercase;padding:11px 24px;border-radius:40px}}
h1{{font:700 84px/1.06 'PF';margin-top:26px;letter-spacing:-.01em}}
h1 em{{font-style:italic;color:{p['accent']}}}
.sub{{font:600 26px 'NU';opacity:.75;margin-top:16px}}
.frame{{position:absolute;border-radius:30px;overflow:hidden;background:{card_bg};border:10px solid {card_bg};box-shadow:0 30px 60px rgba(0,0,0,{'.45' if dark else '.16'})}}
.frame img{{display:block;width:100%;height:100%;object-fit:cover;border-radius:20px}}
.chips{{position:absolute;left:50px;right:50px;display:flex;justify-content:center;gap:14px;flex-wrap:wrap}}
.chip{{background:{chip_bg};border:2px solid {p['accent']}33;color:{p['ink']};font:800 23px 'NU';padding:13px 22px;border-radius:40px}}
.chip:before{{content:'✓';color:{p['accent']};margin-right:9px}}
.cta{{position:absolute;left:0;right:0;bottom:92px;text-align:center}}
.cta span{{display:inline-block;background:{p['ink']};color:{p['bg']};font:800 30px 'NU';padding:20px 46px;border-radius:50px}}
.foot{{position:absolute;left:60px;right:60px;bottom:34px;display:flex;justify-content:space-between;font:600 20px 'NU';opacity:.6}}
.tips{{position:absolute;left:70px;right:70px;background:{card_bg};border-radius:30px;padding:36px 44px;box-shadow:0 20px 50px rgba(0,0,0,{'.4' if dark else '.10'})}}
.tip{{display:flex;gap:22px;align-items:flex-start;padding:16px 0;border-bottom:2px dashed {p['accent']}40}}
.tip:last-child{{border-bottom:none}}
.num{{flex:none;width:54px;height:54px;border-radius:50%;background:{p['accent']};color:{'#1C2238' if dark else '#fff'};font:800 26px/54px 'NU';text-align:center}}
.tip p{{font:800 31px/1.25 'NU';padding-top:6px}}
"""
    blobs = (f'<div class="blob" style="width:520px;height:520px;left:-200px;top:-160px"></div>'
             f'<div class="blob" style="width:440px;height:440px;right:-170px;top:620px;opacity:.7"></div>'
             f'<div class="blob" style="width:380px;height:380px;left:-120px;bottom:-140px;opacity:.6"></div>')
    top = (f'<div class="top" id="top"><span class="kick">{html.escape(spec["kicker"])}</span>'
           f'<h1 id="h1">{headline_html(spec["headline"])}</h1>'
           + (f'<div class="sub">{html.escape(spec["sub"])}</div>' if spec.get("sub") else "") + "</div>")
    chips = "".join(f'<span class="chip">{html.escape(c)}</span>' for c in spec.get("chips", [])[:3])
    lay = spec["layout"]
    ims = spec["images"]
    pos = "right center" if p.get("focus") == "right" else "center center"
    if lay == "card":
        body = (f'<div class="frame" id="media" style="left:50px;width:900px;top:0;height:690px"><img src="{img_uri(ims[0])}" style="object-fit:contain;background:{card_bg}"></div>'
                f'<div class="chips" id="chips">{chips}</div>')
    elif lay == "zoom":
        zw = 680 if p.get("focus") == "right" else 840
        body = (f'<div class="frame" id="media" style="left:{(W-zw)//2}px;width:{zw}px;top:0;height:{900 if zw==680 else 760}px"><img src="{img_uri(ims[0])}" style="object-position:{pos}"></div>'
                f'<div class="chips" id="chips">{chips}</div>')
    elif lay == "collage":
        b = ims[1] if len(ims) > 1 else ims[0]
        body = (f'<div class="frame" id="media" style="left:40px;width:700px;top:0;height:525px;transform:rotate(-4deg)"><img src="{img_uri(ims[0])}"></div>'
                f'<div class="frame" id="media2" style="left:260px;width:700px;top:0;height:525px;transform:rotate(3deg)"><img src="{img_uri(b)}"></div>'
                f'<div class="chips" id="chips">{chips}</div>')
    elif lay == "tips":
        tips = "".join(f'<div class="tip"><div class="num">{i+1}</div><p>{html.escape(t)}</p></div>' for i, t in enumerate(spec["tips"][:5]))
        body = (f'<div class="tips" id="tipsbox" style="top:0">{tips}</div>'
                f'<div class="frame" id="media" style="left:120px;width:760px;top:0;height:300px"><img src="{img_uri(ims[0])}" style="object-position:{pos}"></div>')
    else:
        raise ValueError("unknown layout " + lay)
    foot = f'<div class="foot"><span>{html.escape(p["name"])} · {html.escape(p["sub"])}</span><span>© Syncoria</span></div>'
    cta_html = f'<div class="cta" id="cta"><span>{html.escape(cta)}</span></div>'
    # layout script: fit headline, then stack media, chips/tips between headline and CTA
    script = """window.layoutPin=function(){
const h1=document.getElementById('h1');let fs=84;
while(h1.scrollHeight>2.2*fs*1.06+4&&fs>52){fs-=2;h1.style.fontSize=fs+'px'}
const topEnd=document.getElementById('top').getBoundingClientRect().bottom+34;
const ctaTop=document.getElementById('cta').getBoundingClientRect().top-30;
const lay='%s';
const media=document.getElementById('media'),media2=document.getElementById('media2');
const chips=document.getElementById('chips'),tipsbox=document.getElementById('tipsbox');
if(lay==='tips'){
  tipsbox.style.top=topEnd+'px';
  let mTop=tipsbox.getBoundingClientRect().bottom+30;
  let mh=ctaTop-mTop; media.style.top=mTop+'px'; media.style.height=Math.max(mh,0)+'px';
  if(mh<160){media.style.display='none'}
}else{
  const chH=chips.children.length?chips.getBoundingClientRect().height+26:0;
  const avail=ctaTop-topEnd-chH;
  if(lay==='collage'){
    const h=Math.min(525,(avail-60)/1.45);
    media.style.height=h+'px';media.style.width=h*4/3+'px';media2.style.height=h+'px';media2.style.width=h*4/3+'px';
    media.style.top=topEnd+'px';media2.style.top=(topEnd+avail-h-10)+'px';
    media2.style.left=(1000-40-h*4/3)+'px';
  }else{
    let h=Math.min(parseFloat(media.style.height),avail);
    media.style.height=h+'px';media.style.top=(topEnd+(avail-h)/2)+'px';
  }
  chips.style.top=(ctaTop-chH+4)+'px';
}}
""" % lay
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{blobs}{top}{body}{cta_html}{foot}<script>{script}</script></body></html>'


SCREEN_CTA_DEFAULT = {"app": "Try the free demo", "page": "See every page inside"}


def screen_canvas(src):
    """Return (mode, pin-space grayscale image) for a screen image.
    Every screen fills the whole pin (mode fill):
    2:3 app screens  : scaled to cover, top aligned
    3:4 planner pages: scaled to the pin height, the side with the least content is cropped
    landscape pages  : the clearest part of the page at full height, cut at a gap"""
    from PIL import Image as _I
    im = _I.open(os.path.join(ROOT, "assets", src)).convert("L")
    w, h = im.size
    if 1.3 <= h / w < 1.45:
        # 3:4 planner page: fills the whole pin too (changed 2026-12-14). Scaled to the pin height, the page is
        # ~12% wider than the pin, so we crop the sides where the page has the least content (tabs, margins).
        import numpy as np
        from PIL import ImageFilter
        sc = H / h
        im = im.resize((round(w * sc), H))
        ex = im.width - W
        e = (np.asarray(im.filter(ImageFilter.FIND_EDGES)) > 30).sum(0)
        cs = np.concatenate([[0], e.cumsum()])
        best = min(range(0, ex + 1, 2), key=lambda l: cs[l] + (cs[-1] - cs[l + W]) + 0.001 * abs(l - ex / 2))
        screen_canvas.offset = (best, im.width)
        return "fill", im.crop((best, 0, best + W, H))
    if h / w >= 1.45:
        sc = max(W / w, H / h)
        im = im.resize((round(w * sc), round(h * sc)))
        l = (im.width - W) // 2
        screen_canvas.offset = None
        return "fill", im.crop((l, 0, l + W, H))
    # landscape page (room planners): fill the pin with the most detailed part of the page, at full height
    import numpy as np
    from PIL import ImageFilter
    sc = H / h
    im = im.resize((round(w * sc), H))
    ex = im.width - W
    e = (np.asarray(im.filter(ImageFilter.FIND_EDGES)) > 30).sum(0)
    cs = np.concatenate([[0], e.cumsum()])
    # cut where the page has a gap (no text cut in half), starting from the left (titles) when it is a tie
    def cut(c):
        return 0 if c <= 0 or c >= im.width else cs[min(c + 14, im.width)] - cs[max(c - 14, 0)]
    best = min(range(0, ex + 1, 4), key=lambda l: cut(l) + cut(l + W) + 0.02 * l)
    screen_canvas.offset = (best, im.width)
    return "fill", im.crop((best, 0, best + W, H))


def find_spot(gray, bw, bh, y_min=170, prefer_low=True, thr=38):
    """Find the emptiest bw x bh box in the pin (few edges = no text or icons to hide).
    Returns (x, y, busy) where busy is the share of edge pixels inside the box."""
    import numpy as np
    from PIL import ImageFilter
    e = np.asarray(gray.filter(ImageFilter.FIND_EDGES)) > thr
    ii = np.pad(e.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    best = None
    for y in range(y_min, H - bh - 16, 8):
        for x in range(16, W - bw - 16, 8):
            n = ii[y + bh, x + bw] - ii[y, x + bw] - ii[y + bh, x] + ii[y, x]
            busy = n / (bw * bh)
            score = busy - (0.004 * y / H if prefer_low else 0) + 0.004 * abs(x + bw / 2 - W / 2) / (W / 2)
            if best is None or score < best[0]:
                best = (score, x, y, busy)
    return best[1], best[2], best[3]


def build_screen(spec, p):
    """Full-bleed real screen.
    layout screen     : the screen fills the pin, small product label placed on an empty area.
    layout screen-cta : same, plus a call-to-action card placed on the emptiest area of the screen, so it hides
                        no content. If the screen has no empty area, the screen is shown slightly smaller on the
                        product colour and the card sits in the free band below it. Never the word Etsy."""
    src = spec["images"][0]
    mode, gray = screen_canvas(src)
    cta = spec["layout"] == "screen-cta"
    label = spec.get("label") or p["name"]
    accent = p["accent"] if not p.get("dark") else "#8A6A1F"
    is_app = "screen-app" in src
    cta_text = spec.get("cta") or p.get("screen_cta") or SCREEN_CTA_DEFAULT["app" if is_app else "page"]
    if "etsy" in cta_text.lower():
        raise ValueError("screen call to action must not mention Etsy: " + cta_text)
    cta_sub = spec.get("cta_sub") or (p["name"] + " · " + p["sub"])
    CW, CH = 660, 176   # call-to-action card
    LW, LH = 560, 64    # small label
    css = f"""{FONTS}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{p['bg']}}}
.bgimg{{position:absolute;inset:-40px;background:url('{img_uri(src)}') center/cover;filter:blur(28px) saturate(1.1);opacity:.55}}
.full{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:top center}}
.page{{position:absolute;left:50%;top:47%;transform:translate(-50%,-50%);max-width:920px;max-height:1330px;border-radius:18px;box-shadow:0 30px 70px rgba(0,0,0,.25)}}
.shrunk{{position:absolute;left:50%;top:26px;transform:translateX(-50%);height:{H-26-CH-52}px;border-radius:20px;box-shadow:0 20px 50px rgba(0,0,0,.18)}}
.tag{{position:absolute;background:rgba(255,255,255,.94);color:#2a2a2a;font:800 24px/1 'NU';height:{LH}px;display:flex;align-items:center;justify-content:center;border-radius:40px;box-shadow:0 8px 24px rgba(0,0,0,.16);white-space:nowrap;padding:0 26px}}
.tag b{{color:{accent};margin-right:8px}}
.cta{{position:absolute;width:{CW}px;height:{CH}px;background:#fff;border-radius:30px;box-shadow:0 18px 44px rgba(0,0,0,.22);border:3px solid {p['accent']};display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px}}
.cta .btn{{background:{p['accent'] if not p.get('dark') else p['bg']};color:{'#fff' if not p.get('dark') else p['accent']};font:800 38px/1 'NU';padding:20px 40px;border-radius:50px;white-space:nowrap}}
.cta .sub{{font:800 21px/1 'NU';color:{p['ink'] if not p.get('dark') else p['bg']};opacity:.8;letter-spacing:.02em;white-space:nowrap}}
"""
    over = ""
    if mode == "page":
        ph = round(W * 4 / 3)   # 1333
        band = H - ph
        media = f'<img src="{img_uri(src)}" style="position:absolute;left:0;top:0;width:{W}px;height:{ph}px;object-fit:cover;object-position:top center;box-shadow:0 10px 30px rgba(0,0,0,.12)">'
        if cta:
            ch = 136
            over = (f'<div class="cta" style="left:{(W-CW)//2}px;top:{ph + (band-ch)//2}px;height:{ch}px;gap:9px"><span class="btn" style="font-size:33px;padding:15px 36px">{html.escape(cta_text)} →</span>'
                    f'<span class="sub" style="font-size:19px">{html.escape(cta_sub)}</span></div>')
            spec["_placement"] = "page: call to action in the band below the page"
        else:
            over = f'<div class="tag" style="left:50%;transform:translateX(-50%);top:{ph + (band-LH)//2}px"><b>{html.escape(label)}</b>· © Syncoria</div>'
            spec["_placement"] = "page: label in the band below the page"
    elif mode == "frame":
        media = f'<div class="bgimg"></div><img class="page" src="{img_uri(src)}">'
        over = f'<div class="tag" style="left:50%;transform:translateX(-50%);bottom:34px"><b>{html.escape(label)}</b>· © Syncoria</div>'
        if cta:
            over = (f'<div class="cta" style="left:{(W-CW)//2}px;bottom:28px"><span class="btn">{html.escape(cta_text)} →</span>'
                    f'<span class="sub">{html.escape(cta_sub)}</span></div>')
        spec["_placement"] = "frame"
    else:
        off = getattr(screen_canvas, "offset", None)
        if off:
            media = f'<img src="{img_uri(src)}" style="position:absolute;top:0;left:{-off[0]}px;width:{off[1]}px;height:{H}px">'
        else:
            media = f'<img class="full" src="{img_uri(src)}">'
        if cta:
            # The screen always fills the whole pin. The call to action is a compact sticker:
            # 1) on a truly empty area (faint edges count, 20 px clear margin), else
            # 2) on a soft fade at the bottom of the screen (the screen stays full-bleed, only its last
            #    ~16% fades into the product colour), so it never hides a title or a number.
            SW, SH, M = 500, 128, 20
            sticker = (f'<span class="btn" style="font-size:31px;padding:15px 34px">{html.escape(cta_text)} →</span>'
                       f'<span class="sub" style="font-size:18px">{html.escape(cta_sub)}</span>')
            x, y, busy = find_spot(gray, SW + 2 * M, SH + 2 * M, y_min=380, thr=18)
            x, y = x + M, y + M
            if busy <= 0.004 and spec.get("place") != "bottom":
                over = f'<div class="cta" style="left:{x}px;top:{y}px;width:{SW}px;height:{SH}px;gap:9px;border-radius:26px">{sticker}</div>'
                spec["_placement"] = f"sticker on empty area x{x} y{y} ({busy:.3f})"
            else:
                over = (f'<div style="position:absolute;left:0;right:0;bottom:0;height:300px;'
                        f'background:linear-gradient(to bottom,{p["bg"]}00 0%,{p["bg"]}b8 45%,{p["bg"]}d9 75%)"></div>'
                        f'<div class="cta" style="left:{(W-SW)//2}px;bottom:34px;width:{SW}px;height:{SH}px;gap:9px;border-radius:26px">{sticker}</div>')
                spec["_placement"] = f"sticker on bottom fade (busy {busy:.3f})"
        else:
            x, y, busy = find_spot(gray, LW + 40, LH + 40, y_min=900, thr=18)
            x, y = x + 20, y + 20
            if busy <= 0.004:
                over = f'<div class="tag" style="left:{x + LW//2}px;top:{y}px;transform:translateX(-50%)"><b>{html.escape(label)}</b>· © Syncoria</div>'
                spec["_placement"] = f"label on empty area x{x} y{y} ({busy:.3f})"
            else:
                over = (f'<div style="position:absolute;left:0;right:0;bottom:0;height:170px;'
                        f'background:linear-gradient(to bottom,{p["bg"]}00 0%,{p["bg"]}e6 55%,{p["bg"]} 85%)"></div>'
                        f'<div class="tag" style="left:50%;transform:translateX(-50%);bottom:30px"><b>{html.escape(label)}</b>· © Syncoria</div>')
                spec["_placement"] = f"label on bottom fade (busy {busy:.3f})"
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{media}{over}<script>window.layoutPin=function(){{}}</script></body></html>'


def render(specs):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1.5)
        for spec in specs:
            tmp = os.path.join(os.path.dirname(os.path.abspath(spec["out"])), "_pin.html")
            os.makedirs(os.path.dirname(tmp), exist_ok=True)
            open(tmp, "w").write(build(spec))
            pg.goto("file://" + tmp)
            pg.wait_for_load_state("networkidle")
            pg.evaluate("document.fonts.ready.then(()=>layoutPin())")
            pg.wait_for_timeout(150)
            pg.screenshot(path=spec["out"], type="jpeg", quality=88)
            os.remove(tmp)
            print("rendered", spec["out"], spec.get("_placement", ""))
        b.close()


if __name__ == "__main__":
    specs = []
    for f in sys.argv[1:]:
        d = json.load(open(f))
        specs.extend(d if isinstance(d, list) else [d])
    render(specs)
