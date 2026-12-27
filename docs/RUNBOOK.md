# Syncoria Pinterest system: runbook for the scheduled runs

Everything a run needs is here, in the Google Sheet and in Buffer. Each run starts fresh.

## Fixed references
- Google Sheet "Syncoria Pinterest Product Library": `1xMO6miZOXlsrYEAZtyaiU5UF4gYZ6bGEq-PcP9YUwH4`
  - `Products` tab: one row per product. Use only rows with Status = `Live`. Columns: Product, Edition, Type, Status, Etsy listing link, Public demo link, Pinterest boards, Pin angles and keywords, Theme, Priority (1 high to 3 low), Notes, Asset folder, Syncoria store page (column M, the pin link).
  - `Boards` tab: board name -> Buffer board ID (`boardServiceId`). Never use a board marked No (Cars).
  - `Pin log` tab: one row per pin. Columns A-S: Date, Pin ID, Product, Asset folder, Format, Layout, Angle / keyword, Source image, Board, Title, Description, Link, Image URL, Buffer post ID, Status, Impressions, Saves, Outbound clicks, Notes.
  - `Strategy` tab: settings (publishing mode, daily mix, focus) and the weekly notes. Follow it.
  - `Dashboard`, `Weekly KPIs`, `PDCA`, `Action plan` tabs: weekly visual management, filled by the Sunday run (see "Dashboard tabs").
- Buffer: organization `6b0ee6842d70584da3f3f9d3`, Pinterest channel `6b0ee6ce8541f09ecb0a98e7` ("Syncoria").
- Repository: `elmehdi20drissi-creator/syncoria-pins` (public). Image URL pattern:
  `https://raw.githubusercontent.com/elmehdi20drissi-creator/syncoria-pins/main/<path>`

## Setup at the start of every run
1. Attach the repository with push access (add_repo owner `elmehdi20drissi-creator`, repo `syncoria-pins`, access push), clone it with `--depth 1`, work inside it.
2. Read `tools/products.json` (themes) and `assets/manifest.json` (images per product and kind).

## Daily run (pins)
1. Read the Sheet: `Products` (Live rows), `Boards`, `Strategy`, and the last 60 rows of `Pin log`.
2. Plan today's pins (changed 2026-12-14 at El Mehdi's request). Default (unless `Strategy` says otherwise): 10 pins a day, ALL full screen (one real app screen or planner page filling the whole pin): 5 with a call to action (layout `screen-cta`) + 5 without (layout `screen`, small label only). No designed pins (card/zoom/collage/tips) unless `Strategy` asks again.
   - Touch many products: every Live product that has `screen-app` or `screen-page` images is a candidate, web apps AND PDF planners (Calm ADHD, Calm, Academia, Glow Up, Clean Home editions, Matcha Room, Lavender Room). Aim for 8 to 10 different products a day. Focus products (Strategy) may get 2 pins a day, only as 2 different editions or themes (Glow Era Blush + Sage, Classly + Berry, Second Brain Quest + Blossom, Clean Home Fresh Linen + Lavender...). Otherwise one pin per product per day.
   - No repetition: never reuse a source image used in the last 30 days (Pin log column H); never the same product + edition on two days in a row when another edition exists; never the same screen type (habits, budget, week, home...) twice on the same day; rotate editions/themes across days.
   - Weight by Priority (1 > 2 > 3) and the Strategy focus list, then prefer products with the fewest pins in the last 7 days.
   - Screens exist (14 Dec 2026 demo tour) for every web app, page and theme: Glow Era (`glow-era-blush`, `-sage`, `-lilac`, `-mocha-cream`, `-midnight`, `-cherry`), Second Brain Quest (`second-brain-quest`, `-blossom`), Classly (`classly`, `classly-berry`), `life-money-os`, Penny Garden (`penny-garden`, `-ocean`, `-blush`, `-lavender`, `-clay`, `-ink`), Lamplit (`lamplit`, `lamplit-night`), Little Magnets (`little-magnets`, 8 screens incl. the look editor; its demo only runs on syncoria.store or localhost, so serve syncoria-store with `python3 -m http.server 8766` before capturing), Vanity Hour (`vanity-hour`, 10 laptop screens + 8 `phone-` screens taken at 760x1140 so they show more content: El Mehdi finds shorter phone screens too empty, use this size for new phone captures when the app keeps its phone layout; do not capture its Memories page, one sample photo shows a person), `pastel-pop-planner`, `little-reset`, `inventory-tracker`, `stoneme`; PDF pages for every planner including Balance Planner (`balance-planner`, `balance-planner-notebook`). An edition folder without its own Products row (for example `glow-era-lilac`, `penny-garden-ocean`, `lamplit-night`) belongs to the product's Live row (same store link, same boards): use it to rotate themes.
   - If a Live product still has no screens: capture them first. Clone `elmehdi20drissi-creator/syncoria-demos` and `elmehdi20drissi-creator/syncoria-store` (depth 1) next to this repository and run `python3 tools/capture_demo_tour.py <slug>` (add a job for a new demo in that file; it hides the demo banners and the SYNCOTEST popup). Demos live in `syncoria-demos/<app>/` and `syncoria-store/demo/<app>/`; the live demos are also on https://www.syncoria.store/demo/. Never open or capture `syncoria-store/app/` (paid full apps), never copy HTML into this repository, LOOK at every new screen, rebuild `assets/manifest.json` with `tools/make_manifest.py`, and add a `tools/products.json` entry for a new slug. If capture is not possible, skip the product and list it in the final message.
   - PDF planners have two versions of each page: `screen-page-NNNN.jpg` (empty) and `screen-page-NNNN-filled.jpg` (handwriting in blue, red and green, ticked boxes and the planner's own stickers, made by `tools/fill_planner_pages.py`). Use the filled version for about 2 of every 3 planner pins, the empty one for the rest, and never the same page number twice in 30 days in either version. Covers and instruction pages have no filled version.
   - Split between the two layouts: 5 `screen-cta` + 5 `screen`. ALL are FULL SCREEN, apps and PDF planners alike (changed 2026-12-14 at El Mehdi's request): the screen or page always fills the whole pin and is never shrunk. Portrait planner pages fill the pin with a small side crop (the renderer cuts the side with the least content). Landscape pages (room planners) show the clearest part of the page at full height, cut at a gap. Check that the crop still shows what the pin is about.
   - Full screens (2026-12-26, El Mehdi): a pin must be FULL of content, from top to bottom, like the first pins that worked. Use only images with kind `screen-app` or `screen-page` in `assets/manifest.json`; never kind `short` (listed in `assets/skip.json`, half-empty or badly cut pages). All web-app screens were taken again that day with `tools/capture_demo_tour.py`, which picks for each page the widest screen where the content still reaches the bottom. Use this tool for any new app (add a job), and never a phone screen that shows only two or three cards.
3. LOOK at each candidate source image before using it (open the file). Skip images that show a popup or demo banner, or are a cover with little content (one cover per product per month is fine).
4. Write a JSON spec per pin and render: `python3 tools/render_pin.py spec.json`. Output: `pins/YYYY-MM-DD/<slug>-<layout>-<n>.jpg`.
   - `screen-cta`: the button text comes from `screen_cta` in `tools/products.json` (web apps with a demo "Try the free demo", PDF planners "See every page inside", others "See how it works"); you may override it with `cta`, but NEVER mention Etsy (the renderer refuses it). The button is a compact sticker: the renderer puts it on a truly empty area of the screen if there is one ("sticker on empty area"), otherwise on a soft fade over the bottom of the screen ("sticker on bottom fade"). Both are fine. Look at the pin: if the fade hides the one thing the pin is about (for example the screen's key feature sits at the very bottom), pick another screen of that product for the call to action.
   - Then LOOK at every rendered pin. The button must be fully visible and cover no text, chart, photo or button of the screen; nothing may be cut. Fix (another screen, or `cta` text) and re-render if not.
5. Commit and push (`git -c push.negotiate=true push`). Check each image URL returns 200 with curl before sending it to Buffer.
6. Write the copy (English):
   - Title: max 100 characters, main keyword first, taken from the product's "Pin angles and keywords".
   - Keywords (updated 2026-12-19 from real Pinterest searches, see `docs/KEYWORDS.md`): the phrases in "Pin angles and keywords" are real Pinterest search suggestions. Use them word for word: one as the title's opening phrase, one or two more inside the description. Rotate through the list so each product's phrases all get used over the week. Planner titles always contain "2027" when the product is dated. Never use "budget app" or "planner app" alone (those searches are app designers); say "budget planner app" / "daily planner app". Only say "free" as "free demo", and only for products with a demo link.
   - Description: 2 or 3 natural sentences, a clear benefit, a call to action ("Try the free demo" only if the product has a demo link; otherwise "See every page" / "Instant download"), then 4 to 6 hashtags. Max 450 characters in total.
   - Alt text: what the image shows, plainly.
   - ADHD products: planning and organisation wording only. Never "treat", "cure", "symptoms", "therapy", or medical claims.
   - Vary wording: do not reuse a title from the last 30 days.
7. Board: from the product's "Pinterest boards" list, pick the board least used for that product in the last 10 pins. Get its Buffer board ID from the `Boards` tab.
8. Link (changed 2026-12-26 at El Mehdi's request): MIX THREE links every day: demo, Etsy listing and Syncoria store page.
   - DEMO: at least 3 of the day's pins link straight to the free demo (`Products` column F). Only web apps with a link in column F, 3 different products, rotated from day to day. Give the demo link first to the web-app `screen-cta` pins, because their button says "Try the free demo". A theme link (`?theme=...`) is used when the row has one.
   - The other pins are split about half and half between the Etsy listing (column E) and the store page (column M), alternating, so each product gets all its link types over time. PDF planners have no demo: Etsy or store only.
   - Etsy links (changed 2026-12-16, Etsy Share & Save) are always `https://syncoria.etsy.com/listing/<id>`, exactly as column E has them: no slug, no `www.etsy.com`, no tag. Etsy credits sales from these links and shows their clicks and orders. If an older row still has a `www.etsy.com/listing/<id>/...` link, convert it to this format.
   - Store AND demo links get UTM tags in the pin only (changed 2026-12-19, so Google Analytics counts every Pinterest visit and shows which pin sent it): `?utm_source=pinterest&utm_medium=social&utm_campaign=daily_pins&utm_content=<Pin ID>` (Pin ID = Pin log column B, e.g. `2026-12-20-penny-garden-screen-3`; use `&` instead of the first `?` if the link already has one). The sheet keeps the plain link. Etsy links stay plain (no tag: Etsy Share & Save tracks them). Never edit links of pins already published.
   - If column M is empty (for example Lavender Room), use the Etsy link for that pin and say so in the final message. If column E is empty, use the store link.
   - Write the link type in `Pin log` Notes: `link: demo`, `link: etsy` or `link: store`. The weekly report compares outbound clicks (and Etsy visits from Pinterest) by link type.
   - Never link a pin to an app link (`syncoria.store/app/...` or a netlify app): those are for buyers. Demo links are allowed since 2026-12-26 (rule above). All demo links were opened and work with the UTM tags (2026-12-26). The shell cannot reach vercel.app, so do not drop a demo link because curl fails there. Never add `src=pinterest` to a demo link: it changes the popup code from SYNCOTEST to SYNCOPIN. Glow Era: the demo always opens in Blush (it ignores `?theme=`), so only Blush pins link to the Glow Era demo; Sage and the other themes link to Etsy or the store. `?theme=blossom` (Second Brain Quest) and `?theme=berry` (Classly) work.
   - Titles and descriptions can still promise the free demo for products that have one. For demo-link pins end with "Try the free demo, no sign-up". For store-link pins end the call to action with "See it on Syncoria" or "Try the free demo"; for Etsy-link pins use "Instant download" or "See every page". Never write "Etsy" on the image (the renderer refuses it).
9. Send to Buffer with create_post: channelId above, schedulingType `automatic`, metadata.pinterest {boardServiceId, title, url}, assets [{image: {url, metadata: {altText}}}], text = description.
   - If `Strategy` publishing mode is `draft`: saveToDraft true.
   - If it is `auto`: no saveToDraft, mode `addToQueue` (Buffer's daily times; with 10 pins a day Buffer needs 10 daily times, or the queue grows: if `get_channel` shows fewer than 10 times a day, say so in the final message).
10. Append one row per pin to `Pin log` (Date written as text 'YYYY-MM-DD, Status Draft or Queued).
11. Final message (it is emailed): one line per pin (product, format/layout, title, image URL), anything skipped or failed, and what the person has to do (approve drafts in Buffer if in draft mode).

## Weekly run (Sunday report)
Buffer and Pinterest data arrive with about 3 days of delay, and a new pin keeps growing for days. So the report never judges the current week.

- **Analysis week** = pins sent from Monday to Sunday of the PREVIOUS week (for a run on Sunday D: sent between D-13 and D-7, inclusive). Example: the run on Sunday 13 Dec analyses pins sent Monday 30 Nov to Sunday 6 Dec.
- **Trend** = all pins sent at least 7 days before the run, over the last 5 weeks.
- Pins sent in the current week (less than 7 days old) are only counted ("N pins this week, results in next report"), never ranked or judged.
- First report (Sunday 6 Dec 2026) only: there is no full previous week yet, so use the pins sent at least 3 days before the run, and say clearly that the data is early and partial.

### Pinterest export (all pins, including the ~300 posted by hand before 30 Nov 2026)
Buffer only knows the pins it published. For the full picture, El Mehdi drops 2 files into the Google Drive folder "Pinterest exports" (folder ID `1N8QawSzQdfrlFhpm6Ev0u1IH6HLtSS-v`) before the Sunday run:
1. **CSV export**, Analytics > Overview, date range "Last 30 days". It holds daily impressions only, plus 30-day totals per board (impressions, engagement, pin clicks, outbound clicks, saves) and the top pins created in the last 30 days (impressions only, pins with 4+ impressions).
2. **Screenshot of Analytics > Overview with Date range = Custom, Monday to Sunday of the analysis week.** Its "Overall performance" boxes (impressions, engagements, outbound clicks, saves) are the only exact weekly source for engagements, saves and outbound clicks.

Data rules (they caused wrong numbers in the first report):
- Never use Pinterest's "Last 7 days": it covers 8 days (for example 29 Nov-6 Dec).
- Weekly impressions = sum of the daily CSV rows from Monday to Sunday of the analysis week. Engagements, saves, outbound clicks = the Monday-Sunday screenshot. Never put 30-day board totals or an 8-day figure in a weekly row.
- If there is no Monday-Sunday screenshot, leave Weekly KPIs E-G empty for that week and say so in W and in the email. If a number is approximate, write how it was obtained in W.
- Days marked as estimates in the CSV (usually the last 2) and the day of the run are not final: refresh that week the next Sunday.
- Buffer per-pin metrics lag (check `metricsUpdatedAt`) and have no outbound clicks: in the Pin log, prefer the CSV top-pins impressions when the pin is listed (match by the pin ID in Buffer's `externalLink`, get_post), and write the source in Notes.
- Read the most recent files in that folder (Drive search by parent folder, newest modified first; images are read with read_file_content). If the CSV is older than 8 days, say so and use it only as context.
- Use it as the main source of numbers when present: it covers old pins and Buffer pins. Pins that are not in the Pin log are "pre-system pins": analyse them by topic, product, format (full screenshot vs mockup vs text pin) and board, judging from the pin title, and list the top 10.
- Compare pre-system pins with system pins, and say what the old winners teach (angles and formats to reuse).
- Keep a running "Best pins ever" list (top 10 by impressions and by outbound clicks) in the `Strategy` tab, updated each week.
- No export this week: do the report from Buffer data only and remind El Mehdi in one line to add the CSV and the Monday-Sunday screenshot next time.

**Two analyses every Sunday (El Mehdi, 27 Dec 2026):**
- **Report week = the Drive export.** Account numbers, top pins, boards and the Weekly KPIs row come ONLY from El Mehdi's Drive export (its "Last 7 days" Overview and Top pins screenshots, the daily CSV), the way the 20 and 27 Dec reports did it. Put the export window in Weekly KPIs C and W (for example "Partial: Drive export 19-26 Dec (8 days)") in the row of the week that holds most of those days. Never judge pins or a week from Buffer's weekly numbers: Buffer only shows pins published in that week and misses most impressions. In the Pin log, a pin listed in the Drive export gets the Drive number when it is higher (note "DRIVE <window>").
- **Plus a Buffer 30-day pin analysis.** Separately, take every pin Buffer sent in the last 30 days with its LIFETIME metrics (impressions, saves, pin clicks), so each pin is judged on its whole life once it has taken its place. Split system vs hand-posted and by age (14+ days, 7-13, 0-6); compare only pins at least 7 days old, by format, layout, product, board, link type and planner page version, and compare layouts and links only between pins of the same age. Write it as a separate "BUFFER 30-DAY PIN ANALYSIS" block in Strategy.

1. Buffer list_posts for the channel, status sent, last 42 days, includeMetrics true. Match posts to `Pin log` rows by Buffer post ID (column N); also match drafts that were published by hand, by image URL or title. Update Status, Impressions, Saves, Outbound clicks for every matched pin (use the closest metrics Buffer returns; note which in Notes, with the date the metrics were read).
2. Analyse the analysis week, then the trend: by Format (Full screen vs Designed), Layout, Product, Board, Angle, link type (demo vs Etsy vs store, from Pin log Notes) and planner page version (filled vs empty). Use averages per pin, and say when samples are too small to conclude.
3. Append a dated block to the `Strategy` tab: which week was analysed, top 3 pins (title + metric), what worked, what to do more and less, recommended mix for next week, focus products. Update the settings rows only if the data clearly supports it, and say so in the report.
4. Fill the dashboard tabs (section below).
5. Final message (it is emailed): the weekly report, short, in plain words, with the numbers, starting with the dates of the analysis week. Then: PDCA decision for next week, actions closed this week, new actions, and every LATE action (deadline passed, not Done) with its owner, at the top of the list.

### Dashboard tabs (Weekly KPIs, PDCA, Action plan, Dashboard)
Sheet IDs: `Dashboard` 5, `Weekly KPIs` 4, `PDCA` 6, `Action plan` 7. Rows are 1-based in A1 notation below.

**Weekly KPIs** (one row per week, Monday start; columns A-W):
- A Week start, B Week end (formula), C Data status, D Impressions, E Engagements, F Saves, G Outbound clicks (D-G = whole Pinterest account), H-S formulas (rates, pins counted from Pin log, full-screen vs designed impressions/clicks summed from Pin log), T Etsy visits from Pinterest, U Etsy orders, V SYNCOPIN uses (T-V typed by El Mehdi, never overwrite them), W Notes.
- Never type into B or H-S: they are formulas, pre-filled down to row 60.
- Each Sunday: make sure there is a row for the analysis week and for the current week (add the next Monday in column A if missing). Fill D-G for the analysis week following the data rules above (D from the daily CSV rows Monday-Sunday, E-G from the Monday-Sunday screenshot); if there is no export, use Buffer aggregated metrics for the channel and write "Buffer only, system pins" in W. Set C to `Final` for the analysis week, `Partial` for a week still maturing. A week can be refreshed the next Sunday (data keeps arriving); say so in W.
- Row 2 (23-29 Nov) is the baseline before the system: fill D-G from the export if it covers those days.
- X Total audience, Y Engaged audience (from the Drive Overview screenshot), added 27 Dec 2026.
- Charts 1266621249 (Impressions per week) and 1471961795 (Outbound clicks per week) read the chart data block `Dashboard!B106:D165` (moved 27 Dec 2026 when section B was added). Google drops a chart series while its column has no number; if a chart shows no line, re-apply the series with `updateChartSpec` (same spec, series on that block, headerCount 1). Check with get_spreadsheet that both charts have a series.

**PDCA** (one row per week; columns A-H: Week start, Week end, Plan, Do, Check, Act, Actions, Cycle status Open/Closed):
- Close the analysis week's row: complete Check with the final numbers vs the weekly targets in `Dashboard!F8:F17` (Plan was the goal and hypothesis), write Act (the decision: keep, change, stop), list the action numbers in G, set H to `Closed`.
- Add a new row for the coming week: Plan = goal + hypothesis + mix and focus from the Act decision; Do = filled the next Sunday (what actually ran: pins created/sent, tests); H `Open`.

**Action plan** (columns A-J: No., Action, Created, Owner `Me`/`Claude`, Deadline, Status `Not started`/`In progress`/`Done`/`Blocked`/`Cancelled`, Comment, PDCA week (Monday date), Result, Days late = formula):
- Update the status of every Claude action you did this run (Done + Result with the number or link). Do not change El Mehdi's statuses, except: if you can see from the data that his action is done (for example the export file is in Drive, the drafts are published, the coupon is used), set it to Done and say so in Comment.
- New actions from the Act decision: next number, Created = today, owner, realistic deadline, PDCA week. Copy the J formula from the row above if J is empty. Keep each action concrete (one verb, one result).
- Never delete rows; use `Cancelled`.
- Late = deadline before today and status not Done/Cancelled (red in the sheet). List them in the email.

**Dashboard** (two sections, 27 Dec 2026, El Mehdi): formulas only, nothing to type, except the weekly targets in `F8:F19` (inputs). Change a target only if El Mehdi asks, or propose a new one in the email.
- Section A (rows 6-21) = ACCOUNT, from Weekly KPIs = the Drive export only.
- Section B (rows 32-100) = PINS, from the `Buffer 30d` tab only (sheetId 8): KPI table system vs hand-posted vs system 7+ days vs under 7 days, by age, then system pins 7+ days old by format, product, board, layout, link type and page version.

**Buffer 30d tab** (refresh every Sunday, before writing the report): replace rows 2+ with one row per pin Buffer sent in the last 30 days (sent date <= the metrics date), columns A-M: Pin (Pin log title, or the first 55 characters of the text for hand-posted pins), Sent (date serial), Age (days from Sent to the metrics date), Source (`System` if the Buffer post ID is in Pin log column N, else `Hand-posted`), Product (Pin log C without the edition in brackets; 'Second Brain Quest 2.0' -> 'Second Brain Quest'), Format, Layout, Board (Pin log E, F, I), Link (`link: x` in Pin log Notes; older pins `etsy`), Page (`Filled page` / `Empty page` from Notes, else `App screen / other`), Impressions, Saves, Pin clicks (Buffer lifetime). Hand-posted rows leave E-J empty. Clear leftover rows below the new data (values only, never delete the tab). Update P1 (metrics time) and P2 (window).

## Safety
- Never put paid PDFs or full apps in this public repository; images only.
- Never delete Buffer posts or Pin log rows. Never publish with shareNow.
- If Buffer, the Sheet or GitHub fails, stop that step, report it in the final message, and do not retry in a loop.
