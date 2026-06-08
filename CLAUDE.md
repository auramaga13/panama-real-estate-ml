# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Web scraping pipeline for Panama real estate listings from Encuentra24.com, producing a cleaned CSV dataset for ML price prediction models. The project is Python-only, no tests or build steps.

## Commands

```bash
# Activate virtual environment (always do this first)
source venv/bin/activate

# Run the full scraper (opens Chrome, takes 15–30+ min, saves to data/raw/)
python3 scripts/scraper_encuentra24.py

# Clean raw data into ML-ready format (saves to data/processed/)
python3 scripts/limpiar_datos.py

# Debug pagination selectors against saved HTML snapshots
python3 scripts/investigar_paginacion.py
```

## Architecture & Data Flow

```
Encuentra24.com
    ↓
scripts/scraper_encuentra24.py   ← Selenium scraper (Chrome)
    ↓
data/raw/encuentra24.csv         ← Raw, potentially duplicated rows
    ↓
scripts/limpiar_datos.py         ← Dedup + feature extraction + type classification
    ↓
data/processed/propiedades_limpias.csv  ← ML-ready dataset
```

## Key Design Decisions

**Scraper (`scraper_encuentra24.py`)**
- Uses `webdriver-manager` to auto-manage ChromeDriver; Chrome must be installed.
- Anti-bot: disables automation flags, masks `navigator.webdriver`, random delays (1.5–3 s between listings).
- Pagination strategy: after scraping a page, reloads the category URL from scratch and clicks "Next" N times to reach page N+1. This is intentional — JS click via `execute_script` is used instead of native Selenium `.click()` to avoid overlay interference.
- Stops a category after 2 consecutive empty pages (`empty_pages` counter).
- Deduplicates in-memory via `seen_urls` set; appends to CSV on every page save.
- Price valid range: $5k–$50M. m² valid range: 10–50,000. Bedrooms: 0–20. Bathrooms: 0–15. Parking: 0–20.
- 4 categories scraped: `for-sale-apartments-condos`, `for-sale-houses-homes`, `for-sale-lots-land`, `for-sale-offices`.

**Data Cleaner (`limpiar_datos.py`)**
- Removes rows whose title matches navigation page labels ("Apartments", "Houses", etc.).
- Re-extracts m² from `descripcion` via regex when the field is missing.
- Classifies `tipo_propiedad` from the listing URL path segment.

**Pagination debugger (`investigar_paginacion.py`)**
- Reads `data/raw/debug_*.html` snapshots (saved manually or by the scraper on failures).
- Used when CSS selectors for pagination need to be updated after site changes.

## Data Schema

| Column | Type | Notes |
|---|---|---|
| `url` | str | Unique key |
| `titulo` | str | |
| `precio` | float | USD |
| `ubicacion` | str | Panama neighborhood |
| `descripcion` | str | Full listing text |
| `fecha_scraping` | str | ISO timestamp |
| `metros_cuadrados` | int | Optional |
| `habitaciones` | int | Optional |
| `banos` | int | Optional |
| `estacionamientos` | int | Optional |
| `tipo_propiedad` | str | Added by cleaner: Apartamento, Casa, Comercial, Terreno, Oficina, Otro |

## Dependencies

No `requirements.txt` exists. Key packages: `selenium`, `webdriver-manager`, `beautifulsoup4`, `pandas`.

## Scraper Configuration

In `scraper_encuentra24.py`, `run(max_pages=10)` controls pages per category. The `base_url` is `https://www.encuentra24.com/panama-en/`. The `LOCATIONS` list (25 Panama neighborhoods) is hardcoded in the scraper for location extraction.
