# Code Screenshots for Thesis Appendices

This directory contains code screenshots generated for thesis appendices.

## Generated Screenshots

### Thesis Code Screenshots (2-Column Layout)

1. **thesis_code_screenshot_1.png**
   - Left Column: User Management (`apps/admin_system/views.py`)
   - Right Column: Census Management (`apps/locations/models.py`)

2. **thesis_code_screenshot_2.png**
   - Left Column: Site Management (`apps/locations/models.py`)
   - Right Column: Species Management (`apps/fauna/models.py`)

3. **thesis_code_screenshot_3.png**
   - Left Column: Analytics Dashboard (`apps/analytics_new/views.py`)
   - Right Column: Weather Forecasting (`apps/weather/models.py`)

## Specifications

- **Font**: Times New Roman (with fallback fonts if not available)
- **Font Size**: 10pt (readable when zoomed in)
- **Layout**: 2-column format to reduce page space
- **Resolution**: 2400px width, variable height (high DPI for print quality)
- **Format**: PNG with 300 DPI

## Usage

These screenshots are optimized for thesis appendices:
- Compact 2-column layout minimizes blank space
- Times New Roman font matches academic document standards
- Font size is readable when zoomed in for detailed review
- High resolution ensures quality when printed

## Regeneration

To regenerate these screenshots, run:

```bash
python scripts/create_thesis_code_screenshots.py
```

The script will create new screenshots in this directory with the latest code from the codebase.
