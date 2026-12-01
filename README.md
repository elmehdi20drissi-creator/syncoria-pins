# Syncoria Pins

Source images and published pin images for the daily Pinterest system.

- `assets/<product>/` : per product: real app screens (`screen-app-*`, from the public demos), planner pages (`screen-page-*`, sample pages only), listing images (`listing-*`) and earlier pins (`pin-*`).
- `assets/manifest.json` : list of every image per product.
- `pins/<date>/` : pin images created by the daily task (published through Buffer).
- `tools/render_pin.py` : renders a pin from a JSON spec. Layouts: `screen` (full real screen), `card`, `zoom`, `collage`, `tips`.
- `tools/products.json` : name, colors and default call to action per product.
- `tools/make_manifest.py` : rebuilds `assets/manifest.json`.
- `tools/capture_app_screens.py`, `tools/render_pdf_pages.py`, `build_assets.py` : rebuild the asset library from the source files.

Only images go in this public repository, never the paid PDFs or full apps.

Products and links live in the Google Sheet "Syncoria Pinterest Product Library".
