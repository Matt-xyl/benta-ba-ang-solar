# Design and production checks

The private institutional review edition replaces the four-slide landscape brief with a **six-page A4 dossier**: executive finding, monthly range, tariff discontinuity, chronological settlement, audited evidence, and methods/citations. The existing research outputs and source names are retained. No product affiliation or endorsement is asserted.

| Decision | Why it is visible |
|---|---|
| A4 portrait, 54-point left and right margins, common short rule and folio | Designed as a report that can be read in sequence and printed, not a dashboard split into disconnected cards. |
| STIX General display serif; DejaVu Sans running text; right-aligned DejaVu Sans Mono data | A measured prose/data hierarchy and stable decimal alignment. Fonts embedded in the A4 PDF; SVG lettering outlined for portability. |
| Warm white, charcoal, single dark rust selection/emphasis | Contrast and status do not depend on color. April has a shaded row and bold month label; attained and limit-only endpoints differ by marker fill. |
| Direct labeling suitable at page scale | The savings cliff shows a real discontinuity, not an interpolation. Mirrored hatch bars are labeled as unused credit magnitudes, not negative payments. |
| Companion committed as offline HTML with self-contained vector images | Semantic headings/navigation, source links, table headers, scrollable table regions, three text alternatives, print styles and a mobile reflow. |

## Reproduction

```sh
python -m pip install -r requirements-review.txt
python -m solar --out my_figures
python -m solar.review_pdf --out my_figures
python -m solar.companion --out my_figures
```

Using the downloaded archive’s unchanged directory structure, open the HTML in a local browser to use the relative link to its adjacent PDF. Standalone image sizes are **2530 × 1650**; SVGs and PDF charts contain no flattened image data. HTML embeds the three generated SVGs.

## Render and content acceptance

- **All six final PDF pages** were rendered with MuPDF and inspected in full: no clipped main text, table marks through text, missing peso signs, hidden figures, collision or glyph substitution. The primary-source links are live PDF link annotations. Body content uses warm-toned paper and the original data; no generic neon fills, gradients, pills, decorative icons or raster stock.
- **All three standalone plates** visually checked against the dossier and verified for native vector paths and no embedded raster image. Matplotlib shares the same chart code for the standalone assets and the PDF.
- **HTML** inspected in actual Edge viewports at **1,280 px** and **393 px**; chart decode, all chapter anchors and no viewport overflow checked. Wide technical tables may scroll within their own labeled regions on small screens.
- **Static acceptance:** run `python tools/verify_design.py artifacts` with PyMuPDF and Beautiful Soup available. It checks page size/count, selected figures and source link counts, text-block bounds/overlap, no embedded raster objects, SVG paths, unique HTML IDs and alternative text. `tools/proof_browser.py` optionally reproduces desktop/mobile proof using a temporary Edge/Chromium profile and websocket-client; it does not open a published site.
- **Numerical retention:** base 2025 source values, original rates, month figures, witnesses, and ledger artifacts are unchanged by the visual redesign. External-to-build source re-extraction and exact derivation checks are reported separately, not inferred from the render.

The independent results, research assumptions and remaining release gates take precedence over polish. A publication-grade layout is not a certificate of household invoice accuracy or license to publish.
