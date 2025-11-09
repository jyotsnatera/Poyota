"""
Style Constants for the Car Selector Application

This module contains all color and style constants used throughout the application.
Centralized styling ensures consistency and easy theme updates.
"""

# ========== Color Constants ==========
# Toyota red theme with supporting colors
COLORS = {
    "red": "#EB0A1E",           # Primary Toyota red (#EB0A1E)
    "red_dark": "#C50919",      # Darker red for hover states
    "red_light": "#D32F2F",      # Lighter red for accents
    "red_darker": "#B71C1C",     # Darkest red for active states
    "red_bg": "#FFF5F5",         # Light red background for selected items
    "red_chip_bg": "#FEF2F2",    # Light red background for chips
    "red_chip_border": "#FECACA", # Light red border for chips
    "white": "#FFFFFF",          # White background
    "black": "#000000",          # Black text
    "gray": "#666666",           # Medium gray for secondary text
    "gray_800": "#1F2937",       # Dark gray for text
    "gray_light": "#E0E0E0",    # Light gray for borders
    "gray_bg": "#F5F5F5",        # Light gray background
    "gray_100": "#F3F4F6",       # Very light gray for buttons
    "gray_200": "#E5E7EB",       # Light gray for button hover
    "error": "#FF6B6B",         # Error message color
    "placeholder": "#999999",    # Placeholder text color
}

# ========== Style Constants ==========
# Reusable style dictionaries for consistent component styling
STYLES = {
    # Heading style for question titles
    "heading": {
        "font_size": "48px",
        "line_height": "56px",
        "font_weight": "600",
        "color": COLORS["black"],
        "margin_bottom": "8"
    },
    
    # Subtext style for question instructions
    "subtext": {
        "font_size": "16px",
        "color": COLORS["gray"],
        "margin_bottom": "32"
    },
    
    # Option card base style
    "option_card": {
        "border_radius": "16px",
        "padding": "16px 18px",
        "width": "100%",
        "min_height": "48px",
        "transition": "all 0.25s ease-out",
        "cursor": "pointer",
    },
    
    # Option card hover state
    "option_card_hover": {
        "bg": COLORS["red_bg"],
        "border": f"2px solid {COLORS['red_light']}",
        "box_shadow": "0 2px 8px rgba(211,47,47,0.2)",
        "transform": "translateY(-2px)"
    },
    
    # Text area style for custom inputs
    "text_area": {
        "max_length": 120,
        "bg": COLORS["white"],
        "border": f"1px solid {COLORS['gray_light']}",
        "border_radius": "12px",
        "padding": "20px 16px",
        "color": COLORS["black"],
        "min_height": "100px",
        "_focus": {
            "border": f"2px solid {COLORS['red_light']}",
            "outline": "none"
        },
        "width": "100%",
    },
}
