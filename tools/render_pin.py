"""Render a 1000x1500 Pinterest pin from a JSON spec.

Usage: python tools/render_pin.py spec.json [spec2.json ...]

Spec keys:
  slug      product folder in assets/ (theme comes from tools/products.json)
  layout    screen | card | zoom | collage | tips
            (screen = one real app screen or planner page, full bleed, small label only)
  images    list of image paths relative to assets/ (1 for card/zoom/tips, 2 for collage)
  kicker    short label above the headline
  headline  2 lines max; wrap words in *stars* for the italic accent color
  chips     up to 3 short benefits (card, zoom, collage)
  tips      3 to 5 short tips (tips layout)
  cta       optional, overrides the product's default call to action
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
    if spec["layout"] == "screen":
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


def build_screen(spec, p):
    """Full-bleed real screen: the page fills the pin, with only a small label."""
    from PIL import Image as _I
    src = spec["images"][0]
    w, h = _I.open(os.path.join(ROOT, "assets", src)).size
    portrait = h / w >= 1.45  # real 2:3 app screens fill the pin; 3:4 or landscape pages are shown whole
    label = spec.get("label") or p["name"]
    css = f"""{FONTS}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{p['bg']}}}
.bgimg{{position:absolute;inset:-40px;background:url('{img_uri(src)}') center/cover;filter:blur(28px) saturate(1.1);opacity:.55}}
.full{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:top center}}
.page{{position:absolute;left:50%;top:47%;transform:translate(-50%,-50%);max-width:920px;max-height:1330px;border-radius:18px;box-shadow:0 30px 70px rgba(0,0,0,.25)}}
.tag{{position:absolute;left:50%;transform:translateX(-50%);bottom:34px;background:rgba(255,255,255,.92);color:#2a2a2a;font:800 24px 'NU';padding:12px 26px;border-radius:40px;box-shadow:0 8px 24px rgba(0,0,0,.18);white-space:nowrap}}
.tag b{{color:{p['accent'] if not p.get('dark') else '#8A6A1F'}}}
"""
    if portrait:
        media = f'<img class="full" src="{img_uri(src)}">'
    else:
        media = f'<div class="bgimg"></div><img class="page" src="{img_uri(src)}">'
    tag = f'<div class="tag"><b>{html.escape(label)}</b> · © Syncoria</div>'
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{media}{tag}<script>window.layoutPin=function(){{}}</script></body></html>'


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
            print("rendered", spec["out"])
        b.close()


if __name__ == "__main__":
    specs = []
    for f in sys.argv[1:]:
        d = json.load(open(f))
        specs.extend(d if isinstance(d, list) else [d])
    render(specs)
