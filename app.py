"""Main Shiny application for 3D wind turbine geospatial analytics."""

from shiny import App, Inputs, Outputs, Session, ui, reactive, render
import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules.data_loader import load_wind_turbine_data, get_data_summary
from modules.h3_processor import aggregate_by_h3
from modules.map_renderer import create_deck, deck_to_html

# Load data at startup
print("Loading wind turbine data...")
DATA = load_wind_turbine_data()
SUMMARY = get_data_summary(DATA)
print(f"Loaded {SUMMARY['total_turbines']:,} turbines")

# UI Definition
app_ui = ui.page_fillable(
    # Full-page map output
    ui.output_ui("map_container", fill=True, fillable=True),
    # Floating Control Panel (Top Left)
    ui.panel_absolute(
        ui.card(
            ui.card_header(
                ui.tags.strong("🌪️ Wind Turbine Analytics"),
                class_="bg-primary text-white",
            ),
            ui.accordion(
                ui.accordion_panel(
                    "Visualization Controls",
                    ui.input_select(
                        "metric",
                        "Select Metric",
                        choices={
                            "count": "Turbine Count",
                            "capacity": "Total Capacity (MW)",
                            "hub_height": "Avg Hub Height (m)",
                            "rotor_diameter": "Avg Rotor Diameter (m)",
                            "swept_area": "Total Swept Area (m²)",
                        },
                        selected="count",
                    ),
                    ui.input_slider(
                        "resolution",
                        "H3 Resolution",
                        min=4,
                        max=7,
                        value=5,
                        step=1,
                        ticks=True,
                    ),
                    ui.input_slider(
                        "year_range",
                        "Installation Year",
                        min=SUMMARY["year_range"][0],
                        max=SUMMARY["year_range"][1],
                        value=SUMMARY["year_range"],
                    ),
                    ui.input_select(
                        "color_map",
                        "Color Scheme",
                        choices={
                            "viridis": "Viridis (Blue-Yellow)",
                            "plasma": "Plasma (Purple-Orange)",
                            "magma": "Magma (Black-Pink)",
                            "inferno": "Inferno (Black-Yellow)",
                        },
                        selected="viridis",
                    ),
                    ui.input_switch("extruded", "3D Extrusion", value=True),
                    ui.input_slider(
                        "elevation_scale",
                        "Elevation Scale",
                        min=100,
                        max=5000,
                        value=1000,
                        step=100,
                    ),
                ),
                ui.accordion_panel(
                    "Summary Statistics",
                    ui.tags.div(
                        ui.tags.strong("Total Turbines: "),
                        f"{SUMMARY['total_turbines']:,}",
                        ui.tags.br(),
                        ui.tags.strong("Total Capacity: "),
                        f"{SUMMARY['total_capacity_mw']:,.0f} MW",
                        ui.tags.br(),
                        ui.tags.strong("Avg Hub Height: "),
                        f"{SUMMARY['avg_hub_height']:.1f} m",
                        ui.tags.br(),
                        ui.tags.strong("Avg Rotor Diameter: "),
                        f"{SUMMARY['avg_rotor_diameter']:.1f} m",
                        ui.tags.br(),
                        ui.tags.strong("Unique Projects: "),
                        f"{SUMMARY['unique_projects']:,}",
                        ui.tags.br(),
                        ui.tags.strong("Unique Manufacturers: "),
                        f"{SUMMARY['unique_manufacturers']:,}",
                        ui.tags.br(),
                        ui.tags.strong("Year Range: "),
                        f"{SUMMARY['year_range'][0]} - {SUMMARY['year_range'][1]}",
                        ui.tags.br(),
                        ui.tags.small(
                            "Data source: US Wind Turbine Database",
                            class_="text-muted d-block mt-2",
                        ),
                    ),
                ),
                ui.accordion_panel(
                    "Legend",
                    ui.tags.div(
                        ui.tags.p("Color scale represents the selected metric value:"),
                        ui.tags.div(
                            style="""
                                background: linear-gradient(to right, #440154, #31688e, #35b779, #fde725);
                                height: 20px;
                                border-radius: 4px;
                                margin: 10px 0;
                            """
                        ),
                        ui.tags.div(
                            ui.tags.span("Low", class_="float-start"),
                            ui.tags.span("High", class_="float-end"),
                            style="font-size: 0.8rem;",
                            class_="clearfix",
                        ),
                        ui.tags.p(
                            "Higher hexagons represent larger values (3D view).",
                            class_="text-muted mt-2 small",
                        ),
                    ),
                ),
                open=False,
            ),
        ),
        top="10px",
        left="10px",
        width="350px",
        draggable=True,
        class_="shadow-lg panel-absolute",
    ),
    # CSS for proper styling
    ui.tags.style("""
        * { margin: 0; padding: 0; box-sizing: border-box; }
        html, body { width: 100%; height: 100%; overflow: hidden; }
        .bslib-page-fillable { width: 100vw; height: 100vh; padding: 0 !important; }
        #map_container { position: fixed; top: 0; left: 0; width: 100vw !important; height: 100vh !important; z-index: 1; }
        #map_container iframe { width: 100%; height: 100%; border: none; display: block; }
        
        /* Panel transparency - transparent by default, opaque on hover */
        .panel-absolute {
            opacity: 0.3 !important;
            transition: opacity 0.3s ease !important;
            z-index: 1000 !important;
        }
        .panel-absolute:hover {
            opacity: 1 !important;
        }
        
        /* Ensure card content is visible when hovered */
        .panel-absolute .card {
            background-color: rgba(255, 255, 255, 0.95) !important;
            backdrop-filter: blur(10px);
        }
        
        .shadow-lg { box-shadow: 0 1rem 3rem rgba(0,0,0,.175) !important; }
    """),
    fillable=True,
    fill=True,
)


def server(input: Inputs, output: Outputs, session: Session):
    """Server logic for the application."""

    # Reactive data filtering
    @reactive.calc
    def filtered_data():
        """Filter data based on user selections."""
        df = DATA.copy()
        year_min, year_max = input.year_range()

        # Filter by year
        mask = (df["p_year"] >= year_min) & (df["p_year"] <= year_max)
        df = df[mask]

        return df.reset_index(drop=True)

    # Reactive H3 aggregation
    @reactive.calc
    def h3_aggregated():
        """Aggregate data by H3 hexagons."""
        df = filtered_data()

        if len(df) == 0:
            return None

        return aggregate_by_h3(df, resolution=input.resolution(), metric=input.metric())

    # Map rendering
    @render.ui
    @reactive.event(
        input.metric,
        input.resolution,
        input.year_range,
        input.color_map,
        input.extruded,
        input.elevation_scale,
    )
    def map_container():
        """Render the PyDeck map."""
        agg_data = h3_aggregated()

        if agg_data is None or len(agg_data) == 0:
            return ui.card(
                ui.card_header("No Data"),
                "No turbines match the selected filters.",
                class_="text-center p-5",
            )

        # Create the deck
        deck = create_deck(
            df=agg_data,
            metric=input.metric(),
            color_map=input.color_map(),
            elevation_scale=input.elevation_scale(),
            zoom=4,
            pitch=45 if input.extruded() else 0,
            extruded=input.extruded(),
        )

        # Convert to HTML and wrap in iframe for isolation
        html_content = deck_to_html(deck)

        return ui.tags.iframe(
            srcdoc=html_content,
            style="width: 100%; height: 100vh; border: none;",
            scrolling="no",
        )


# Create the app
app = App(app_ui, server)

if __name__ == "__main__":
    app.run()
