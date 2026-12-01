import os, subprocess, json
ROOT=os.path.expanduser("~/mnt/etsy"); OUT=os.path.join(ROOT,"syncoria-pins","assets")
V="vintage note/"
PDFS={
 "calm-adhd-planner": V+"Calm_ADHD_Planner_Etsy_Upload/3_Etsy_Digital_Files_upload_these_5/3_Calm_ADHD_Planner_2027_Monday_Start_Jan-Dec.pdf",
 "calm-planner": V+"Calm_Planner_Etsy_Upload/3_Etsy_Digital_Files_upload_these_5/3_Calm_Planner_2027_Monday_Start_Jan-Dec.pdf",
 "academia-planner": V+"Academia_Planner_Etsy_Upload/3_Etsy_Digital_Files_upload_these_5/1_Academia_Planner_2027_Monday_Start.pdf",
 "glow-up-planner": V+"Glow_Up_Planner_2027_FINAL/Glow_Up_Planner_2027_Rose_Monday_Start.pdf",
 "clean-home-fresh-linen": V+"Clean/Clean_Home_in_15_Etsy/3_Etsy_Digital_Files_upload_these/1_Clean_Home_in_15_Monday_Start_Portrait.pdf",
 "clean-home-matcha": V+"Clean_Home_in_15_Matcha_Etsy/3_Etsy_Digital_Files_upload_these/Clean_Home_in_15_Monday_Start_Portrait_Matcha.pdf",
 "clean-home-lavender-notebook": V+"Clean_Home_in_15_Lavender_Notebook_Etsy/3_Etsy_Digital_Files_upload_these/Clean_Home_in_15_Monday_Start_Portrait_Lavender_Notebook.pdf",
 "clean-home-lavender-linen": V+"Clean_Home_in_15_Lavender_Linen_Etsy/3_Etsy_Digital_Files_upload_these/Clean_Home_in_15_Monday_Start_Portrait_Lavender_Linen.pdf",
 "matcha-room": V+"Matcha_Room_Etsy/3_Etsy_Digital_Files_upload_these/1_Matcha_Room_Monday_Start.pdf",
 "lavender-room": V+"Lavender_Room_Etsy/3_Etsy_Digital_Files_upload_these/1_Lavender_Room_Monday_Start.pdf",
}
for slug,f in PDFS.items():
    f=os.path.join(ROOT,f)
    n=int([l for l in subprocess.check_output(["pdfinfo",f]).decode().splitlines() if l.startswith("Pages")][0].split()[1])
    pages=list(range(1,min(n,18)+1))
    step=max(1,(n-18)//14)
    pages+= [p for p in range(19,n+1,step)][:14]
    d=os.path.join(OUT,slug); os.makedirs(d,exist_ok=True)
    for p in pages:
        out=os.path.join(d,f"screen-page-{p:04d}")
        if os.path.exists(out+".jpg"): continue
        subprocess.run(["pdftoppm","-f",str(p),"-l",str(p),"-jpeg","-jpegopt","quality=86","-scale-to","1500","-singlefile",f,out],check=True)
    print(slug, n, "pages ->", len(pages), "screens")
