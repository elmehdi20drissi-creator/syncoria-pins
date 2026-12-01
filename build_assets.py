import os, json, glob
from PIL import Image
ROOT = os.path.expanduser("~/mnt/etsy")
OUT = os.path.join(ROOT, "syncoria-pins", "assets")
# slug: (product, edition, [(src_glob, kind)])
P = {
 "glow-era-blush": ("Glow Era 2027","Blush (original)",[("Girls app/Glow Era delivery/Listing/*.jpg","listing"),("Girls app/Glow-Era-Pinterest/*.jpg","pin"),("Girls app/Glow-Era-Pinterest-Demo/*.jpg","pin")]),
 "glow-era-sage": ("Glow Era 2027","Sage Edition",[("Girls app/Glow-Era-2027-Sage-Edition/Images/*.jpg","listing"),("Girls app/Glow-Era-2027-Sage-Edition/Glow-Era-Sage-Pins/*.jpg","pin")]),
 "second-brain-quest": ("Second Brain Quest 2.0","Lavender Cloud (default)",[("ADHD second brain/V02/Etsy-Listing-Images-Videos-2.0/Images/*.jpg","listing"),("ADHD second brain/Second-Brain-Quest-Pinterest/*.jpg","pin-v1")]),
 "classly": ("Classly","Coral Sunrise (default)",[("teacher web app/etsy listing/*.png","listing"),("teacher web app/Classly-Pinterest/*/*.png","pin")]),
 "life-money-os": ("Life & Money OS","",[("Finance web app/Life-Money-OS-Etsy-Images/*.jpg","listing"),("Finance web app/Life-Money-OS-Pinterest-Pins/*.jpg","pin")]),
 "life-planner-sheets": ("Life Planner 2027","",[("spreasheet/Syncoria_Pinterest_set2/*.jpg","pin")]),
 "calm-adhd-planner": ("Calm ADHD Planner 2027","Brown leather vintage",[("vintage note/Calm_ADHD_Planner_Etsy_Upload/1_Etsy_Listing_Images/*.jpg","listing"),("vintage note/Calm_ADHD_Planner_Etsy_Upload/4_Pinterest/*","pin"),("vintage note/Pinterest_10_Pins/Pins_ADHD_Planner/*","pin")]),
 "calm-planner": ("Calm Planner 2027","Brown leather vintage",[("vintage note/Calm_Planner_Etsy_Upload/1_Etsy_Listing_Images/*.jpg","listing"),("vintage note/Calm_Planner_Etsy_Upload/4_Pinterest/*","pin"),("vintage note/Pinterest_10_Pins/Pins_Calm_Planner/*","pin")]),
 "academia-planner": ("Academia Planner 2027","Dark green leather",[("vintage note/Academia_Planner_Etsy_Upload/1_Etsy_Listing_Images/*.jpg","listing"),("vintage note/Academia_Planner_Etsy_Upload/4_Pinterest/*.jpg","pin")]),
 "glow-up-planner": ("Glow Up Planner 2027","Lipstick swatches cover",[("vintage note/Glow_Up_Planner_2027_ETSY/2_Listing_photos/*.jpg","listing"),("vintage note/Glow_Up_Planner_2027_PINS/*.jpg","pin")]),
 "clean-home-fresh-linen": ("Clean Home in 15","Fresh Linen",[("vintage note/Clean/Clean_Home_in_15_Etsy/1_Etsy_Listing_Images/[0-9][0-9].jpg","listing")]),
 "clean-home-matcha": ("Clean Home in 15","Matcha (notebook look)",[("vintage note/Clean_Home_in_15_Matcha_Etsy/1_Etsy_Listing_Images/*.jpg","listing")]),
 "clean-home-lavender-notebook": ("Clean Home in 15","Lavender (notebook look)",[("vintage note/Clean_Home_in_15_Lavender_Notebook_Etsy/1_Etsy_Listing_Images/*.jpg","listing")]),
 "clean-home-lavender-linen": ("Clean Home in 15","Lavender (Fresh Linen look)",[("vintage note/Clean_Home_in_15_Lavender_Linen_Etsy/1_Etsy_Listing_Images/*.jpg","listing")]),
 "matcha-room": ("Matcha Room","Matcha",[("vintage note/Matcha_Room_Etsy/1_Etsy_Listing_Images/*.jpg","listing"),("vintage note/Matcha_Room_Etsy/P*.jpg","pin")]),
 "lavender-room": ("Matcha Room","Lavender Room",[("vintage note/Lavender_Room_Etsy/1_Etsy_Listing_Images/*.jpg","listing"),("vintage note/Lavender_Room_Etsy/4_Pinterest/*.jpg","pin")]),
 "stoneme": ("Stoneme","",[("stoneme/Stoneme-listing-images-v2/*.jpg","listing")]),
 "inventory-tracker": ("Inventory tracker","Stocksmith",[("warehouse/Stocksmith-Etsy-listing/*.jpg","listing")]),
 "classly-berry": ("Classly","Berry Edition",[("teacher web app/V2/Classly-Berry-Edition/Images/*.jpg","listing")]),
 "second-brain-quest-blossom": ("Second Brain Quest","Blossom Edition",[("ADHD second brain/v2/Second-Brain-Quest-Blossom-Edition/Images/*.jpg","listing")]),
}
manifest = {}
total = 0; size = 0
for slug,(prod,ed,srcs) in P.items():
    d = os.path.join(OUT, slug); os.makedirs(d, exist_ok=True)
    items = []
    for pattern, kind in srcs:
        for i, f in enumerate(sorted(glob.glob(os.path.join(ROOT, pattern)))):
            if not f.lower().endswith((".jpg",".jpeg",".png")): continue
            base = os.path.splitext(os.path.basename(f))[0].lower().replace(" ","-")
            name = f"{kind}-{base}.jpg"
            dst = os.path.join(d, name)
            if not os.path.exists(dst):
                im = Image.open(f).convert("RGB"); im.thumbnail((1500,1500)); im.save(dst, "JPEG", quality=84, optimize=True)
            w,h = Image.open(dst).size
            items.append({"file": f"{slug}/{name}", "kind": kind, "w": w, "h": h, "source": os.path.relpath(f, ROOT)})
            total += 1; size += os.path.getsize(dst)
    manifest[slug] = {"product": prod, "edition": ed, "images": items}
    print(f"{slug:30s} {len(items):3d} images")
json.dump(manifest, open(os.path.join(OUT, "manifest.json"),"w"), indent=1)
print("TOTAL", total, "images,", round(size/1e6,1), "MB")
