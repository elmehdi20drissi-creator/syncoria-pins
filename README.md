# Syncoria Pins

Source images and published pin images for the daily Pinterest system.

- `assets/<product>/` : listing images (`listing-*`) and earlier pins (`pin-*`) per product, resized to 1500 px.
- `assets/manifest.json` : list of every image per product.
- `pins/<date>/` : pin images created by the daily task (published through Buffer).
- `build_assets.py` : rebuilds `assets/` from the product folders in the etsy folder.

Products and links live in the Google Sheet "Syncoria Pinterest Product Library".
