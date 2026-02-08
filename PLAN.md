# Geospatial Analytics Application Plan

## Project Overview

**Goal**: Build an interactive 3D geospatial analytics dashboard for the US Wind Turbine Database using Python Shiny, PyDeck, and H3 hexagonal indexing.

**Dataset**: 75,417 wind turbines with attributes including location (lat/lon), capacity, hub height, rotor diameter, manufacturer, and installation year.

## Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Framework** | Shiny for Python | Reactive web application framework |
| **Package Manager** | uv | Fast Python package management |
| **Map Engine** | PyDeck | deck.gl bindings for 3D visualization |
| **Geospatial Index** | H3 (h3-py) | Hexagonal hierarchical geospatial indexing |
| **Data Processing** | pandas, numpy | Data manipulation and aggregation |
| **UI Overlay** | `ui.panel_absolute` | Floating control panels on map |

## Key Metrics to Visualize

Based on the data columns, these metrics will be available:

1. **Turbine Count** - Number of turbines per H3 hexagon
2. **Total Capacity** (MW) - Sum of `p_cap` per hexagon  
3. **Average Hub Height** (m) - Mean of `t_hh`
4. **Average Rotor Diameter** (m) - Mean of `t_rd`
5. **Total Swept Area** - Aggregated rotor swept area (`t_rsa`)
6. **Installation Timeline** - Filter by `p_year` (project year)

## Application Architecture

```
shiny_geopy_2/
├── app.py                 # Main Shiny application
├── requirements.txt       # Python dependencies
├── data/
│   └── uswtdb_V8_2_20251210.csv  # Raw dataset
├── modules/
│   ├── data_loader.py     # CSV loading & preprocessing
│   ├── h3_processor.py    # H3 indexing & aggregation
│   └── map_renderer.py    # PyDeck map generation
└── components/
    ├── control_panel.py   # UI controls (panel_absolute)
    └── metrics_cards.py   # Summary statistics display
```

## Implementation Steps

### Phase 1: Setup & Data Loading

```bash
# Activate uv environment
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install dependencies
uv pip install shiny pydeck h3 pandas numpy
```

**Data Preprocessing** (`modules/data_loader.py`):
- Load CSV using pandas
- Validate coordinates (xlong, ylat)
- Clean missing values
- Compute derived metrics (total swept area, capacity per turbine)

### Phase 2: H3 Integration (`modules/h3_processor.py`)

```python
# Core functions:
- lat_lon_to_h3(lat, lon, resolution) → h3_index
- aggregate_by_h3(df, resolution, metric) → aggregated_df
- h3_to_polygon(h3_index) → hexagon boundaries
```

**Resolution Levels**:
- Res 4: ~1,000 km² (national overview)
- Res 5: ~150 km² (state level)
- Res 6: ~25 km² (county level)
- Res 7: ~4 km² (local level)

### Phase 3: PyDeck Map Renderer (`modules/map_renderer.py`)

```python
# 3D Hexagon Layer Configuration:
layer = pdk.Layer(
    "H3HexagonLayer",
    data=aggregated_df,
    get_hexagon="h3_index",
    get_elevation="metric_value",  # 3D height
    get_fill_color="[r, g, b]",    # Color scale
    elevation_scale=elevation_scale,
    extruded=True,                 # Enable 3D
    pickable=True,                 # Enable tooltips
    coverage=0.9,                  # Hexagon coverage
)
```

### Phase 4: Shiny UI with panel_absolute

**Key UI Pattern**:
```python
# Main map fills the entire page
ui.page_fillable(
    # Map output (full page background)
    ui.output_ui("map_container"),
    
    # Floating control panel (top-left)
    ui.panel_absolute(
        ui.card(
            ui.card_header("Controls"),
            ui.input_select("metric", "Select Metric", choices=[...]),
            ui.input_slider("resolution", "H3 Resolution", min=4, max=7, value=5),
            ui.input_slider("year_range", "Installation Year", min=1981, max=2024, value=[1981, 2024]),
        ),
        top="10px",
        left="10px",
        width="300px",
        draggable=True,  # User can move the panel
    ),
    
    # Metrics panel (top-right)
    ui.panel_absolute(
        ui.value_box("Total Turbines", ui.output_text("total_turbines")),
        top="10px",
        right="10px",
    ),
    
    # Legend panel (bottom-right)
    ui.panel_absolute(
        ui.card(ui.card_header("Legend"), ...),
        bottom="30px",
        right="10px",
    ),
)
```

### Phase 5: Reactive Server Logic

**Core Reactive Flow**:
1. **Input filters** → Subset data by year, state, capacity
2. **H3 aggregation** → Group by hexagon at selected resolution
3. **Color scaling** → Map metric values to color gradient (e.g., viridis)
4. **Elevation scaling** → Normalize for 3D visualization
5. **Map update** → Render PyDeck deck with `render.ui`

**Reactive Components**:
```python
@reactive.calc
def filtered_data():
    df = raw_data()
    mask = (df['p_year'] >= input.year_range()[0]) & 
           (df['p_year'] <= input.year_range()[1])
    return df[mask]

@reactive.calc  
def h3_aggregated():
    return aggregate_by_h3(filtered_data(), input.resolution(), input.metric())

@render.ui
def map_container():
    deck = create_pydeck(h3_aggregated(), input.metric())
    return ui.HTML(deck.to_html())
```

## Interactive Features

| Feature | Implementation |
|---------|---------------|
| **Metric Selector** | Dropdown to switch between count, capacity, hub height, etc. |
| **Resolution Slider** | Real-time H3 resolution adjustment (4-7) |
| **Year Range Filter** | Dual-handle slider for installation year |
| **Draggable Panels** | `draggable=True` on panel_absolute |
| **Hover Tooltips** | PyDeck tooltip showing hexagon value |
| **Zoom to Bounds** | Auto-center map on filtered data |
| **Color Scales** | Multiple color palettes (viridis, plasma, magma) |
| **3D Toggle** | Switch between flat/elevated hexagons |

## Performance Considerations

- **Data caching**: Cache aggregated H3 data by resolution
- **Lazy loading**: Load map only after filter changes
- **Binary transfer**: Use PyDeck's binary data transfer for speed
- **Resolution limits**: Cap max resolution to prevent browser crash
- **Debouncing**: Add debounce to slider inputs (300ms)

## Required Dependencies

```txt
shiny>=0.10.0
pydeck>=0.8.0
h3>=3.7.0
pandas>=2.0.0
numpy>=1.24.0
```

## Execution Commands

```bash
# Development
shiny run --reload app.py

# Production
shiny run --host 0.0.0.0 --port 8080 app.py
```
