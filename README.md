# Wind Turbine Geospatial Analytics Dashboard

A 3D geospatial analytics application built with Python Shiny, PyDeck, and H3 hexagonal indexing for visualizing US wind turbine data.

## Features

- **Interactive 3D Map**: Hexagonal H3 grid visualization with 3D extrusion
- **Multiple Metrics**: Turbine count, capacity, hub height, rotor diameter, swept area
- **Dynamic Filtering**: Filter by installation year range
- **Floating UI Panels**: Draggable control panels using `panel_absolute`
- **Responsive Design**: Full-page map with overlay controls

## Project Structure

```
shiny_geopy_2/
├── app.py                    # Main Shiny application
├── PLAN.md                   # Implementation plan
├── requirements.txt          # Python dependencies
├── data/
│   └── uswtdb_V8_2_20251210.csv  # Wind turbine dataset
└── modules/
    ├── data_loader.py        # Data loading & preprocessing
    ├── h3_processor.py       # H3 indexing & aggregation
    └── map_renderer.py       # PyDeck map generation
```

## Installation

```bash
# Install dependencies (already done with uv)
uv pip install -r requirements.txt
```

## Running the Application

```bash
# Run the application
.venv/bin/shiny run app.py

# Or with auto-reload for development
.venv/bin/shiny run --reload app.py

# Run on specific host/port
.venv/bin/shiny run --host 0.0.0.0 --port 8080 app.py
```

## Usage

1. Open the application in your browser (default: http://localhost:8000)
2. Use the **control panel** (top-left, draggable) to:
   - Select visualization metric
   - Adjust H3 resolution (4-7)
   - Filter by installation year
   - Change color scheme
   - Toggle 3D extrusion
3. View **summary statistics** in the top-right panel
4. Check the **legend** in the bottom-right
5. See current **filter info** in the bottom-left

## Data

The application uses the US Wind Turbine Database containing:
- **74,454 turbines**
- **13.8 GW total capacity**
- Installation years: 1982-2025
- Location data: Latitude & longitude for each turbine

## H3 Resolution Levels

- **Resolution 4**: ~11,000 km² per hexagon (National overview)
- **Resolution 5**: ~1,500 km² per hexagon (State level)
- **Resolution 6**: ~200 km² per hexagon (County level)
- **Resolution 7**: ~30 km² per hexagon (Local level)

## Technologies

- **Shiny for Python**: Reactive web framework
- **PyDeck**: deck.gl bindings for 3D visualization
- **H3**: Hexagonal hierarchical geospatial indexing
- **Pandas**: Data manipulation
- **uv**: Fast Python package manager
