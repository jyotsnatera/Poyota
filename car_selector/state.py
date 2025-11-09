"""
Application State Management

This module manages all application state including:
- Quiz question answers and validation
- Navigation between quiz steps
- Loading and recommendations popup states
- Data persistence to JSON files
- Integration with recommend.py for car recommendations
- Inventory data loading and feature lookup
- Dynamic APR calculation using FRED API
"""
import reflex as rx
import json
import os
import httpx
import math


# Load inventory data once at module level
_inventory_data = None
_trim_features_map = {}
_trim_name_map = {}
_trim_comparison_map = {}  # Full comparison data: {trim_id: {msrp, image, drive_type, fuel_type, features, model, year}}

# ========== FRED API Configuration for Dynamic APR ==========
FRED_API = "https://api.stlouisfed.org/fred/series/observations"
FRED_SERIES_NEW_48M = "TERMCBAUTO48NS"  # 48-month new auto loan rate (monthly)
FRED_KEY = os.getenv("FRED_API_KEY", "")

# Q2 2025 anchors (Bankrate/Experian). We'll convert these to "deltas" vs the quarter's overall avg.
BANDS = [
    (300, {"new": 15.97, "used": 21.58}),
    (500, {"new": 15.97, "used": 21.58}),
    (600, {"new": 13.38, "used": 18.90}),
    (660, {"new": 9.97,  "used": 13.95}),
    (780, {"new": 6.78,  "used": 9.39}),
    (850, {"new": 5.27,  "used": 7.15}),
]
AVG_Q_NEW = 6.80
AVG_Q_USED = 11.45   # Q2 2025 overall averages

# Precompute deltas (band rate minus overall average), then interpolate in real time.
DELTA_BANDS = [
    (score, {"new": b["new"] - AVG_Q_NEW, "used": b["used"] - AVG_Q_USED})
    for score, b in BANDS
]

USED_NEW_PREMIUM = AVG_Q_USED - AVG_Q_NEW  # ≈ 4.65pp in Q2 2025


def _load_inventory_data():
    """Load inventory data and build trim_id -> features and trim_id -> name lookup maps."""
    global _inventory_data, _trim_features_map, _trim_name_map
    
    if _inventory_data is None:
        root_dir = os.path.dirname(os.path.dirname(__file__))
        data_file = os.path.join(root_dir, "data.json")
        
        if os.path.exists(data_file):
            with open(data_file, "r", encoding="utf-8") as f:
                _inventory_data = json.load(f)
                
                # Build lookup maps: {trim_id: [all_features]} and {trim_id: name}
                _trim_features_map = {}
                _trim_name_map = {}
                for model in _inventory_data:
                    for trim in model.get("trims", []):
                        trim_id = trim.get("id", "")
                        if trim_id:
                            # Get trim name (preferred) or format from ID
                            trim_name = trim.get("name", "")
                            if not trim_name:
                                # Fallback: format trim_id
                                parts = trim_id.split("-")
                                filtered_parts = [p for p in parts if not p.isdigit()]
                                trim_name = " ".join(word.capitalize() for word in filtered_parts)
                            _trim_name_map[trim_id] = trim_name
                            
                            # Get base features
                            features = set(trim.get("features", []))
                            
                            # Add features from packages
                            for package in trim.get("packages", []):
                                features.update(package.get("adds", []))
                            
                            _trim_features_map[trim_id] = sorted(list(features))
    
    return _inventory_data, _trim_features_map, _trim_name_map


def _get_trim_features(trim_id: str) -> list:
    """Get all features for a trim_id from the lookup map."""
    _, trim_map, _ = _load_inventory_data()
    return trim_map.get(trim_id, [])


def _format_features_str(features: list) -> str:
    """Format a list of feature keys into a readable comma-separated string."""
    if not features:
        return ""
    # Replace underscores and dashes with spaces, capitalize each word
    formatted = [f.replace("_", " ").replace("-", " ").title() for f in features]
    return ", ".join(formatted)


def _get_trim_name(trim_id: str) -> str:
    """Get pretty name for trim_id from lookup map or format it."""
    _, _, name_map = _load_inventory_data()
    if trim_id in name_map:
        return name_map[trim_id]
    # Fallback formatting
    if not trim_id:
        return "Unknown"
    parts = trim_id.split("-")
    filtered_parts = [p for p in parts if not p.isdigit()]
    return " ".join(word.capitalize() for word in filtered_parts)


def _format_pretty_name(trim_id: str, model: str = "", year: int = 0, trim_name: str = "") -> str:
    """Format trim ID to pretty name: Model Trim (Year) format."""
    if trim_name and model and year:
        return f"{model} {trim_name} ({year})"
    
    # Parse from trim_id if needed
    if not trim_id:
        return "Unknown"
    
    parts = trim_id.split("-")
    # Extract model (first part, uppercase)
    model_part = parts[0].upper() if parts else ""
    # Extract year (numeric parts)
    year_part = next((p for p in parts if p.isdigit() and len(p) == 4), "")
    # Extract trim (remaining parts, capitalize)
    trim_parts = [p for p in parts[1:] if not p.isdigit() or len(p) != 4]
    trim_part = " ".join(word.capitalize() for word in trim_parts)
    
    if year_part:
        return f"{model_part} {trim_part} ({year_part})"
    return f"{model_part} {trim_part}"


def _normalize_feature(feature: str) -> str:
    """Normalize feature keys (e.g., adaptive_cruise -> adaptive_cruise_control)."""
    feature_lower = feature.lower().strip()
    # Normalize common aliases
    if feature_lower == "adaptive_cruise":
        return "adaptive_cruise_control"
    return feature_lower


def _get_trim_comparison_data(trim_id: str) -> dict:
    """Get full comparison data for a trim_id from data.json."""
    global _trim_comparison_map
    
    if trim_id in _trim_comparison_map:
        return _trim_comparison_map[trim_id]
    
    inventory, _, _ = _load_inventory_data()
    if not inventory:
        return {}
    
    # Find trim in inventory
    for model in inventory:
        model_features = set(model.get("features", []))
        for trim in model.get("trims", []):
            if trim.get("id") == trim_id:
                # Collect all features
                trim_features = set(trim.get("features", []))
                # Add package features
                for package in trim.get("packages", []):
                    trim_features.update(package.get("adds", []))
                # Add parent model features
                trim_features.update(model_features)
                
                # Normalize features
                normalized_features = {_normalize_feature(f) for f in trim_features}
                
                data = {
                    "msrp": trim.get("msrp_usd", 0),
                    "image": trim.get("image", ""),
                    "drive_type": trim.get("drive_type", model.get("drive_type", "")),
                    "fuel_type": trim.get("fuel_type", model.get("fuel_type", "")),
                    "features": sorted(list(normalized_features)),
                    "model": model.get("model", ""),
                    "year": model.get("year", trim.get("year", 0)),
                    "trim_name": trim.get("name", ""),
                }
                _trim_comparison_map[trim_id] = data
                return data
    
    return {}


def _get_trim_full_details(trim_id: str) -> dict:
    """Get full detailed information for a trim including MPG, colors, packages."""
    inventory, _, _ = _load_inventory_data()
    if not inventory:
        return {}
    
    # Find trim in inventory
    for model in inventory:
        for trim in model.get("trims", []):
            if trim.get("id") == trim_id:
                return {
                    "mpg": trim.get("mpg", {}),
                    "colors": trim.get("colors", []),
                    "packages": trim.get("packages", []),
                    "features": trim.get("features", []),
                    "drive_type": trim.get("drive_type", model.get("drive_type", "")),
                    "fuel_type": trim.get("fuel_type", model.get("fuel_type", "")),
                    "msrp": trim.get("msrp_usd", 0),
                    "image": trim.get("image", ""),
                    "model": model.get("model", ""),
                    "year": model.get("year", trim.get("year", 0)),
                    "trim_name": trim.get("name", ""),
                    "body_type": model.get("body_type", ""),
                }
    
    return {}


class State(rx.State):
    """
    Main application state class.
    Manages quiz answers, validation, navigation, and recommendation display.
    """
    
    # ========== Quiz Navigation State ==========
    current_step: int = 1  # Current quiz question (1-5)
    total_steps: int = 5  # Total number of quiz questions
    validation_error: str = ""  # Error message for current step validation
    
    # ========== Popup States ==========
    show_loading_popup: bool = False  # Show loading spinner while recommendations generate
    show_recommendations_popup: bool = False  # Show recommendations popup
    show_comparison_popup: bool = False  # Show comparison popup
    recommendations_error: str = ""  # Error message if recommendations fail
    recommendations_data: list = []  # Structured recommendations data (list of dicts)
    
    # ========== Comparison State ==========
    selected_for_comparison: list = []  # List of rank numbers (1-5) selected for comparison (max 2)
    show_differences_only: bool = False  # Toggle to show only differing rows
    
    # ========== Info Popup State ==========
    show_info_popup: bool = False  # Show detailed info popup
    info_rank: int = 0  # Rank of car to show info for (1-5)
    
    # ========== Payment Calculator State ==========
    show_calculator_popup: bool = False  # Show payment calculator popup
    calculator_rank: int = 0  # Rank of car for calculator (1-5)
    calculator_mode: str = "financing"  # "financing" or "leasing"
    credit_score: int = 700  # Credit score (300-850)
    down_payment: int = 0  # Down payment amount (financing) or cash down (leasing)
    loan_months: int = 60  # Loan period in months (financing)
    lease_months: int = 36  # Lease term in months (leasing)
    annual_mileage: int = 12000  # Annual mileage for lease (10000, 12000, 15000)
    trade_in_value: int = 0  # Trade-in value
    calculator_apr_value: float = 6.78  # Cached APR value (initialized to default)
    
    # ========== Question 1: Road Conditions ==========
    city_streets: bool = False
    highways: bool = False
    heavy_rain: bool = False
    rough_terrain: bool = False
    snowy_roads: bool = False
    custom_road_condition: str = ""
    
    # ========== Question 2: Car Usage ==========
    daily_commuting: bool = False
    weekend_getaways: bool = False
    family_activities: bool = False
    outdoor_hobby: bool = False
    business_delivery: bool = False
    custom_car_usage: str = ""
    
    # ========== Question 3: Vehicle Type ==========
    compact_modern: bool = False
    suv_adventurous: bool = False
    sedan_elegant: bool = False
    truck_bold: bool = False
    minivan_family: bool = False
    custom_vehicle_type: str = ""
    
    # ========== Question 4: Comfort & Features (Select up to 2) ==========
    heated_seats: bool = False
    blind_spot_monitor: bool = False
    panoramic_roof: bool = False
    wireless_carplay: bool = False
    adaptive_cruise: bool = False
    ventilated_seats: bool = False
    premium_seating: bool = False
    power_liftgate: bool = False
    custom_features: str = ""
    
    # ========== Question 5: MSRP Price Range (Select one) ==========
    msrp_under_25k: bool = False
    msrp_25k_35k: bool = False
    msrp_35k_45k: bool = False
    msrp_45k_55k: bool = False
    msrp_over_55k: bool = False
    msrp_no_preference: bool = False
    
    # ========== Custom Input Setters ==========
    def set_custom_road_condition(self, value: str): 
        """Set custom road condition answer."""
        self.custom_road_condition = value
    
    def set_custom_car_usage(self, value: str): 
        """Set custom car usage answer."""
        self.custom_car_usage = value
    
    def set_custom_vehicle_type(self, value: str): 
        """Set custom vehicle type answer."""
        self.custom_vehicle_type = value
    
    def set_custom_features(self, value: str): 
        """Set custom features answer."""
        self.custom_features = value
    
    # ========== MSRP Toggle Methods (Single Select) ==========
    def toggle_msrp_under_25k(self): 
        self._toggle_msrp_single("msrp_under_25k")
    def toggle_msrp_25k_35k(self): 
        self._toggle_msrp_single("msrp_25k_35k")
    def toggle_msrp_35k_45k(self): 
        self._toggle_msrp_single("msrp_35k_45k")
    def toggle_msrp_45k_55k(self): 
        self._toggle_msrp_single("msrp_45k_55k")
    def toggle_msrp_over_55k(self): 
        self._toggle_msrp_single("msrp_over_55k")
    def toggle_msrp_no_preference(self): 
        self._toggle_msrp_single("msrp_no_preference")
    
    def _toggle_msrp_single(self, selected_option: str):
        """
        Helper to ensure only one MSRP option is selected at a time.
        Implements radio button behavior for price range selection.
        """
        msrp_options = ["msrp_under_25k", "msrp_25k_35k", "msrp_35k_45k", 
                       "msrp_45k_55k", "msrp_over_55k", "msrp_no_preference"]
        current_value = getattr(self, selected_option)
        
        # If clicking the same option, toggle it off; otherwise, set only this one to True
        if current_value:
            setattr(self, selected_option, False)
        else:
            # Set all to False first (radio button behavior)
            for option in msrp_options:
                setattr(self, option, False)
            # Then set the selected one to True
            setattr(self, selected_option, True)
    
    # ========== Question 1-3 Toggle Methods (Multi-Select) ==========
    def toggle_city_streets(self): self.city_streets = not self.city_streets
    def toggle_highways(self): self.highways = not self.highways
    def toggle_heavy_rain(self): self.heavy_rain = not self.heavy_rain
    def toggle_rough_terrain(self): self.rough_terrain = not self.rough_terrain
    def toggle_snowy_roads(self): self.snowy_roads = not self.snowy_roads
    def toggle_daily_commuting(self): self.daily_commuting = not self.daily_commuting
    def toggle_weekend_getaways(self): self.weekend_getaways = not self.weekend_getaways
    def toggle_family_activities(self): self.family_activities = not self.family_activities
    def toggle_outdoor_hobby(self): self.outdoor_hobby = not self.outdoor_hobby
    def toggle_business_delivery(self): self.business_delivery = not self.business_delivery
    def toggle_compact_modern(self): self.compact_modern = not self.compact_modern
    def toggle_suv_adventurous(self): self.suv_adventurous = not self.suv_adventurous
    def toggle_sedan_elegant(self): self.sedan_elegant = not self.sedan_elegant
    def toggle_truck_bold(self): self.truck_bold = not self.truck_bold
    def toggle_minivan_family(self): self.minivan_family = not self.minivan_family
    
    # ========== Question 4 Toggle Methods (Multi-Select with Max Limit) ==========
    def _toggle_feature(self, feature_name: str, max_count: int = 2):
        """
        Helper to toggle features with max limit enforcement.
        Question 4 allows selecting up to 2 features.
        """
        feature_attrs = ["heated_seats", "blind_spot_monitor", "panoramic_roof", 
                        "wireless_carplay", "adaptive_cruise", "ventilated_seats", 
                        "premium_seating", "power_liftgate"]
        current_value = getattr(self, feature_name)
        
        if not current_value:
            # Check if we can add another selection (max 2)
            count = sum(getattr(self, attr) for attr in feature_attrs if attr != feature_name)
            if count < max_count:
                setattr(self, feature_name, True)
        else:
            # Always allow deselecting
            setattr(self, feature_name, False)
    
    def toggle_heated_seats(self): self._toggle_feature("heated_seats")
    def toggle_blind_spot_monitor(self): self._toggle_feature("blind_spot_monitor")
    def toggle_panoramic_roof(self): self._toggle_feature("panoramic_roof")
    def toggle_wireless_carplay(self): self._toggle_feature("wireless_carplay")
    def toggle_adaptive_cruise(self): self._toggle_feature("adaptive_cruise")
    def toggle_ventilated_seats(self): self._toggle_feature("ventilated_seats")
    def toggle_premium_seating(self): self._toggle_feature("premium_seating")
    def toggle_power_liftgate(self): self._toggle_feature("power_liftgate")
    
    # ========== Data Collection ==========
    def get_quiz_data(self) -> dict:
        """
        Collect all quiz answers into a structured dictionary.
        Returns a dictionary with all question responses for JSON export.
        """
        # Define option mappings for each question
        q1_options = [
            ("city_streets", "City streets / stop-and-go traffic"),
            ("highways", "Highways / long-distance"),
            ("heavy_rain", "Heavy rain or storms"),
            ("rough_terrain", "Rough terrain / off-road"),
            ("snowy_roads", "Snowy or icy roads"),
        ]
        q2_options = [
            ("daily_commuting", "Daily commuting"),
            ("weekend_getaways", "Weekend getaways or road trips"),
            ("family_activities", "Family activities and errands"),
            ("outdoor_hobby", "Outdoor or hobby trips"),
            ("business_delivery", "Business or delivery use"),
        ]
        q3_options = [
            ("compact_modern", "🚗 Compact & modern – city-friendly, sleek, and easy to park"),
            ("suv_adventurous", "🚙 SUV & adventurous – practical with space for family or weekend getaways"),
            ("sedan_elegant", "🚘 Sedan & elegant – refined, comfortable, and efficient for everyday drives"),
            ("truck_bold", "🛻 Truck & bold – capable, outdoorsy, and ready for tough jobs or adventures"),
            ("minivan_family", "🚐 Minivan & family-focused – roomy, reliable, and built for comfort on long trips"),
        ]
        q4_options = [
            ("heated_seats", "Heated front seats – stay warm on cold mornings"),
            ("blind_spot_monitor", "Blind spot monitor – extra awareness for lane changes"),
            ("panoramic_roof", "Panoramic roof – more light and open feel inside"),
            ("wireless_carplay", "Wireless Apple CarPlay – easy connection without cables"),
            ("adaptive_cruise", "Adaptive cruise control – less effort on long drives"),
            ("ventilated_seats", "Ventilated front seats – comfort in hot weather"),
            ("premium_seating", "Leather or premium seating – upgraded interior feel"),
            ("power_liftgate", "Power liftgate – hands-free loading for groceries or luggage"),
        ]
        q5_options = [
            ("msrp_under_25k", "Under $25,000"),
            ("msrp_25k_35k", "$25,000 - $35,000"),
            ("msrp_35k_45k", "$35,000 - $45,000"),
            ("msrp_45k_55k", "$45,000 - $55,000"),
            ("msrp_over_55k", "Over $55,000"),
            ("msrp_no_preference", "Doesn't matter / No preference"),
        ]
        
        def get_selected(options):
            """Helper to get selected option texts from state variables."""
            return [text for attr, text in options if getattr(self, attr)]
        
        return {
            "question_1": {
                "question": "What kind of roads or conditions do you often drive in?",
                "selected_options": get_selected(q1_options),
                "custom_answer": self.custom_road_condition
            },
            "question_2": {
                "question": "What do you mainly use your car for?",
                "selected_options": get_selected(q2_options),
                "custom_answer": self.custom_car_usage
            },
            "question_3": {
                "question": "What kind of vehicle fits your lifestyle and vibe best?",
                "selected_options": get_selected(q3_options),
                "custom_answer": self.custom_vehicle_type
            },
            "question_4": {
                "question": "Which features would make your driving experience better?",
                "selected_options": get_selected(q4_options),
                "custom_answer": self.custom_features
            },
            "question_5": {
                "question": "What is your MSRP price preference?",
                "selected_options": get_selected(q5_options)
            },
        }
    
    def save_quiz_to_file(self):
        """
        Save quiz data to a single JSON file.
        Overwrites existing file if present (quiz_data/quiz_response.json).
        """
        quiz_data = self.get_quiz_data()
        data_dir = "quiz_data"
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        filename = f"{data_dir}/quiz_response.json"
        with open(filename, "w") as f:
            json.dump(quiz_data, f, indent=2)
    
    # ========== Navigation & Validation ==========
    def validate_and_next(self):
        """
        Validate current step and proceed to next question.
        On the last question (step 5), saves data and triggers recommendation generation.
        """
        if self.current_step == 1:
            # Question 1: Road conditions - at least one option or custom answer required
            if not (self.city_streets or self.highways or self.heavy_rain or 
                   self.rough_terrain or self.snowy_roads or self.custom_road_condition.strip()):
                self.validation_error = "Pick at least one option or type your own."
                return
            self.validation_error = ""
            self.current_step = 2
            
        elif self.current_step == 2:
            # Question 2: Car usage - at least one option or custom answer required
            if not (self.daily_commuting or self.weekend_getaways or self.family_activities or 
                   self.outdoor_hobby or self.business_delivery or self.custom_car_usage.strip()):
                self.validation_error = "Pick at least one option or type your own."
                return
            self.validation_error = ""
            self.current_step = 3
            
        elif self.current_step == 3:
            # Question 3: Vehicle type - at least one option or custom answer required
            if not (self.compact_modern or self.suv_adventurous or self.sedan_elegant or 
                   self.truck_bold or self.minivan_family or self.custom_vehicle_type.strip()):
                self.validation_error = "Pick at least one option or type your own."
                return
            self.validation_error = ""
            self.current_step = 4
            
        elif self.current_step == 4:
            # Question 4: Features - 1-2 selections or custom answer required
            count = self.feature_selection_count
            if count == 0 and not self.custom_features.strip():
                self.validation_error = "Pick at least one feature or type your own."
                return
            if count > 2:
                self.validation_error = "You can only select up to 2 features."
                return
            self.validation_error = ""
            self.current_step = 5
            
        elif self.current_step == 5:
            # Question 5: MSRP - one option required
            if not (self.msrp_under_25k or self.msrp_25k_35k or self.msrp_35k_45k or 
                   self.msrp_45k_55k or self.msrp_over_55k or self.msrp_no_preference):
                self.validation_error = "Please select a price range."
                return
            self.validation_error = ""
            # Save quiz data and trigger recommendation generation
            self.save_quiz_to_file()
            # Show loading popup immediately
            self.show_loading_popup = True
            # Yield to allow UI to update before blocking operation
            yield
            # Now run recommendations (this will take time)
            self.run_recommendations()
    
    def go_back(self):
        """Navigate to previous question."""
        if self.current_step > 1:
            self.current_step -= 1
            self.validation_error = ""
    
    # ========== Popup Management ==========
    def close_loading_popup(self):
        """Close the loading popup."""
        self.show_loading_popup = False
    
    def close_recommendations_popup(self):
        """Close the recommendations popup."""
        self.show_recommendations_popup = False
    
    def copy_recommendations(self):
        """
        Copy recommendations to clipboard as plain text.
        Note: Clipboard API requires browser support. This will be handled client-side.
        """
        # The actual copy will be handled via JavaScript in the frontend
        # For now, we just trigger the action - the button will use browser clipboard API
        pass
    
    def save_recommendations_json(self):
        """Save current recommendations to result.json file."""
        import json
        root_dir = os.path.dirname(os.path.dirname(__file__))
        result_file = os.path.join(root_dir, "result.json")
        try:
            data = {"top_picks": self.recommendations_data}
            with open(result_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass
    
    # ========== Comparison Management ==========
    def toggle_comparison(self, rank: int):
        """Toggle a recommendation's selection for comparison (max 2)."""
        if rank in self.selected_for_comparison:
            # Deselect
            self.selected_for_comparison = [r for r in self.selected_for_comparison if r != rank]
        else:
            # Select (if less than 2 selected)
            if len(self.selected_for_comparison) < 2:
                self.selected_for_comparison = self.selected_for_comparison + [rank]
            else:
                # Replace first selection with new one
                self.selected_for_comparison = [self.selected_for_comparison[1], rank]
        
        # Don't auto-open comparison popup - user clicks "Compare" button instead
        # This keeps selections highlighted without forcing the popup
        if len(self.selected_for_comparison) < 2:
            self.show_comparison_popup = False
    
    def close_comparison_popup(self):
        """Close the comparison popup and return to recommendations."""
        self.show_comparison_popup = False
        # Keep selections highlighted - don't clear them
        # self.selected_for_comparison remains unchanged
    
    def back_to_recommendations(self):
        """Go back to recommendations popup from comparison."""
        self.show_comparison_popup = False
        self.show_recommendations_popup = True
        # Keep selections highlighted
    
    # ========== Info Popup Management ==========
    def open_info_popup(self, rank: int):
        """Open info popup for a specific recommendation."""
        self.info_rank = rank
        self.show_info_popup = True
    
    def close_info_popup(self):
        """Close the info popup."""
        self.show_info_popup = False
    
    # ========== Payment Calculator Management ==========
    async def open_calculator_popup(self, rank: int):
        """Open payment calculator popup for a specific recommendation."""
        self.calculator_rank = rank
        self.show_calculator_popup = True
        # Fetch latest FRED baseline if not already initialized
        if not self._apr_initialized:
            await self._fetch_fred_new_baseline()
            self._apr_initialized = True
        # Initialize APR value
        self._update_apr()
        yield
    
    def close_calculator_popup(self):
        """Close the payment calculator popup."""
        self.show_calculator_popup = False
    
    def set_credit_score(self, score):
        """Set credit score (300-850) and trigger APR recalculation."""
        # Handle both string and list inputs (slider returns list)
        try:
            if isinstance(score, list):
                score = score[0] if score else 700
            elif isinstance(score, str):
                score = int(score)
            else:
                score = int(score)
            self.credit_score = max(300, min(850, score))
            # Explicitly recalculate APR
            self._update_apr()
        except (ValueError, TypeError, IndexError):
            self.credit_score = 700
            self._update_apr()
        yield
    
    def _update_apr(self):
        """Update the APR value based on current credit score."""
        base_new = self.live_new_baseline
        score = max(300, min(850, int(self.credit_score)))
        delta = 0.0
        for i in range(len(DELTA_BANDS) - 1):
            s0, d0 = DELTA_BANDS[i]
            s1, d1 = DELTA_BANDS[i + 1]
            if s0 <= score <= s1:
                y0, y1 = d0["new"], d1["new"]
                t = 0 if s1 == s0 else (score - s0) / (s1 - s0)
                delta = y0 + (y1 - y0) * t
                break
        else:
            delta = DELTA_BANDS[-1][1]["new"]
        apr = base_new + delta
        self.calculator_apr_value = round(max(0.0, apr), 2)
    
    def set_down_payment(self, amount: str):
        """Set down payment amount."""
        try:
            self.down_payment = max(0, int(amount) if amount else 0)
        except:
            self.down_payment = 0
    
    def set_loan_months(self, months: str):
        """Set loan period in months."""
        try:
            self.loan_months = max(12, min(84, int(months)))
        except:
            pass
    
    def set_trade_in_value(self, value: str):
        """Set trade-in value."""
        try:
            self.trade_in_value = max(0, int(value) if value else 0)
        except:
            self.trade_in_value = 0
    
    @rx.var
    def calculator_msrp(self) -> int:
        """Get MSRP for the car in calculator."""
        if self.calculator_rank < 1 or self.calculator_rank > 5 or len(self.recommendations_data) < self.calculator_rank:
            return 0
        return self.recommendations_data[self.calculator_rank - 1].get("msrp_usd", 0)
    
    @rx.var
    def calculator_trim_name(self) -> str:
        """Get trim name for the car in calculator."""
        if self.calculator_rank < 1 or self.calculator_rank > 5:
            return ""
        rank_map = {1: "rec1_trim_name", 2: "rec2_trim_name", 3: "rec3_trim_name", 4: "rec4_trim_name", 5: "rec5_trim_name"}
        return getattr(self, rank_map.get(self.calculator_rank, "rec1_trim_name"), "")
    
    # ========== Dynamic APR State ==========
    live_new_baseline: float = AVG_Q_NEW  # fallback before API loads
    last_fred_date: str = ""
    _apr_initialized: bool = False
    
    def _interp_delta(self, score: int, kind: str = "new") -> float:
        """Interpolate delta for credit score between bands."""
        s = max(300, min(850, int(score)))
        for i in range(len(DELTA_BANDS) - 1):
            s0, d0 = DELTA_BANDS[i]
            s1, d1 = DELTA_BANDS[i + 1]
            if s0 <= s <= s1:
                y0, y1 = d0[kind], d1[kind]
                t = 0 if s1 == s0 else (s - s0) / (s1 - s0)
                return y0 + (y1 - y0) * t
        return DELTA_BANDS[-1][1][kind]
    
    async def _fetch_fred_new_baseline(self):
        """Fetch current 48-month new auto loan rate from FRED API."""
        if not FRED_KEY:
            # No API key, use fallback
            return
        
        params = {
            "series_id": FRED_SERIES_NEW_48M,
            "api_key": FRED_KEY,
            "file_type": "json",
            "sort_order": "desc",
            "observation_start": "2000-01-01",
            "limit": 12,  # check recent months and pick the latest with a value
        }
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get(FRED_API, params=params)
                r.raise_for_status()
                data = r.json()
            # Find the latest non-empty observation
            for obs in data.get("observations", []):
                v = obs.get("value", "")
                if v not in ("", ".", None):
                    self.live_new_baseline = round(float(v), 2)
                    self.last_fred_date = obs.get("date", "")
                    return
        except Exception:
            # Keep fallback value on error
            pass
    
    @rx.var
    def calculator_apr(self) -> float:
        """Get the current APR value (updated when credit score changes)."""
        # Return the cached APR value which is updated explicitly
        return self.calculator_apr_value
    
    @rx.var
    def calculator_principal(self) -> int:
        """Calculate principal: MSRP - down payment - trade-in."""
        return max(0, self.calculator_msrp - self.down_payment - self.trade_in_value)
    
    @rx.var
    def calculator_monthly_payment(self) -> float:
        """Calculate monthly payment - financing or leasing based on mode."""
        if self.calculator_mode == "leasing":
            return self._calculate_lease_payment()
        else:
            return self._calculate_financing_payment()
    
    def _calculate_financing_payment(self) -> float:
        """Calculate monthly payment using standard loan formula: M = P * [r(1+r)^n] / [(1+r)^n - 1]"""
        principal = self.calculator_principal
        if principal <= 0:
            return 0.0
        monthly_rate = (self.calculator_apr / 100) / 12
        months = self.loan_months
        if months == 0:
            return 0.0
        if monthly_rate == 0:
            return principal / months
        return principal * (monthly_rate * (1 + monthly_rate) ** months) / ((1 + monthly_rate) ** months - 1)
    
    def _calculate_lease_payment(self) -> float:
        """
        Calculate monthly lease payment using standard lease formula.
        
        Formula:
        Monthly Payment = Monthly Depreciation + Monthly Finance Charge
        
        Where:
        - Monthly Depreciation = (Capitalized Cost - Residual Value) / Term
        - Monthly Finance Charge = (Capitalized Cost + Residual Value) × Money Factor
        - Capitalized Cost = MSRP - Cash Down - Trade In
        - Residual Value = MSRP × Residual Percentage (adjusted for mileage)
        - Money Factor = APR / 2400
        
        Residual percentages are adjusted based on:
        - Term length (longer terms = lower residual)
        - Annual mileage (higher mileage = lower residual)
        """
        msrp = self.calculator_msrp
        if msrp <= 0:
            return 0.0
        
        # Base residual value percentages by term (for 12k miles/year)
        base_residuals = {
            24: 0.65,  # 65% residual for 24 months
            36: 0.55,  # 55% residual for 36 months
            39: 0.53,  # 53% residual for 39 months
            48: 0.45,  # 45% residual for 48 months
            60: 0.35,  # 35% residual for 60 months
        }
        
        term = self.lease_months
        base_residual_pct = base_residuals.get(term, 0.50)  # Default to 50% if term not found
        
        # Adjust residual based on annual mileage
        # 10k miles: +2%, 12k miles: base, 15k miles: -3%
        mileage_adjustments = {
            10000: 0.02,   # +2% for 10k miles
            12000: 0.00,   # Base for 12k miles
            15000: -0.03,  # -3% for 15k miles
        }
        mileage_adj = mileage_adjustments.get(self.annual_mileage, 0.00)
        residual_pct = base_residual_pct + mileage_adj
        residual_pct = max(0.20, min(0.70, residual_pct))  # Clamp between 20% and 70%
        
        residual_value = msrp * residual_pct
        
        # Capitalized cost = MSRP - Cash Down - Trade In
        capitalized_cost = msrp - self.down_payment - self.trade_in_value
        
        # Money factor = APR / 2400
        money_factor = (self.calculator_apr / 100) / 2400
        
        # Monthly depreciation = (Capitalized Cost - Residual Value) / Term
        monthly_depreciation = (capitalized_cost - residual_value) / term
        
        # Monthly finance charge = (Capitalized Cost + Residual Value) × Money Factor
        monthly_finance_charge = (capitalized_cost + residual_value) * money_factor
        
        # Total monthly payment = Depreciation + Finance Charge
        return monthly_depreciation + monthly_finance_charge
    
    def toggle_calculator_mode(self):
        """Toggle between financing and leasing mode."""
        self.calculator_mode = "leasing" if self.calculator_mode == "financing" else "financing"
        yield
    
    def set_lease_months(self, months: str):
        """Set lease term in months."""
        try:
            self.lease_months = max(24, min(60, int(months)))
        except:
            pass
    
    def set_annual_mileage(self, mileage: str):
        """Set annual mileage for lease."""
        try:
            mileage_int = int(mileage)
            # Round to nearest standard option (10k, 12k, 15k)
            if mileage_int <= 11000:
                self.annual_mileage = 10000
            elif mileage_int <= 13500:
                self.annual_mileage = 12000
            else:
                self.annual_mileage = 15000
        except:
            self.annual_mileage = 12000
    
    @rx.var
    def rec1_is_selected(self) -> bool:
        return 1 in self.selected_for_comparison
    @rx.var
    def rec2_is_selected(self) -> bool:
        return 2 in self.selected_for_comparison
    @rx.var
    def rec3_is_selected(self) -> bool:
        return 3 in self.selected_for_comparison
    @rx.var
    def rec4_is_selected(self) -> bool:
        return 4 in self.selected_for_comparison
    @rx.var
    def rec5_is_selected(self) -> bool:
        return 5 in self.selected_for_comparison
    
    @rx.var
    def comparison_car1_rank(self) -> int:
        return self.selected_for_comparison[0] if len(self.selected_for_comparison) > 0 else 0
    @rx.var
    def comparison_car2_rank(self) -> int:
        return self.selected_for_comparison[1] if len(self.selected_for_comparison) > 1 else 0
    
    @rx.var
    def comparison_car1_trim_id(self) -> str:
        rank = self.comparison_car1_rank
        if rank < 1 or rank > 5 or len(self.recommendations_data) < rank:
            return ""
        return self.recommendations_data[rank - 1].get("trim_id", "")
    
    @rx.var
    def comparison_car2_trim_id(self) -> str:
        rank = self.comparison_car2_rank
        if rank < 1 or rank > 5 or len(self.recommendations_data) < rank:
            return ""
        return self.recommendations_data[rank - 1].get("trim_id", "")
    
    @rx.var
    def comparison_car1_name(self) -> str:
        trim_id = self.comparison_car1_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return _format_pretty_name(trim_id, data.get("model", ""), data.get("year", 0), data.get("trim_name", ""))
    
    @rx.var
    def comparison_car1_msrp(self) -> int:
        trim_id = self.comparison_car1_trim_id
        if not trim_id:
            return 0
        data = _get_trim_comparison_data(trim_id)
        return data.get("msrp", 0)
    
    @rx.var
    def comparison_car1_image(self) -> str:
        trim_id = self.comparison_car1_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("image", "")
    
    @rx.var
    def comparison_car1_drive_type(self) -> str:
        trim_id = self.comparison_car1_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("drive_type", "")
    
    @rx.var
    def comparison_car1_fuel_type(self) -> str:
        trim_id = self.comparison_car1_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("fuel_type", "")
    
    @rx.var
    def comparison_car2_name(self) -> str:
        trim_id = self.comparison_car2_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return _format_pretty_name(trim_id, data.get("model", ""), data.get("year", 0), data.get("trim_name", ""))
    
    @rx.var
    def comparison_car2_msrp(self) -> int:
        trim_id = self.comparison_car2_trim_id
        if not trim_id:
            return 0
        data = _get_trim_comparison_data(trim_id)
        return data.get("msrp", 0)
    
    @rx.var
    def comparison_car2_image(self) -> str:
        trim_id = self.comparison_car2_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("image", "")
    
    @rx.var
    def comparison_car2_drive_type(self) -> str:
        trim_id = self.comparison_car2_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("drive_type", "")
    
    @rx.var
    def comparison_car2_fuel_type(self) -> str:
        trim_id = self.comparison_car2_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("fuel_type", "")
    
    @rx.var
    def comparison_car1_summary(self) -> str:
        """Generate friendly summary for car 1."""
        trim_id = self.comparison_car1_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        drive = data.get("drive_type", "")
        fuel = data.get("fuel_type", "").capitalize() if data.get("fuel_type") else ""
        features = data.get("features", [])
        
        parts = []
        if drive and fuel:
            parts.append(f"{drive} {fuel}")
        elif drive:
            parts.append(drive)
        elif fuel:
            parts.append(fuel)
        
        # Add key features
        key_features = []
        if "heated_front_seats" in features:
            key_features.append("heated seats")
        if "adaptive_cruise_control" in features or "adaptive_cruise" in features:
            key_features.append("adaptive cruise")
        if "blind_spot_monitor" in features:
            key_features.append("blind spot monitor")
        
        if key_features:
            parts.append("with " + ", ".join(key_features[:2]))
        
        if parts:
            return " ".join(parts) + " — great for your needs."
        return "A reliable Toyota option."
    
    @rx.var
    def comparison_car2_summary(self) -> str:
        """Generate friendly summary for car 2."""
        trim_id = self.comparison_car2_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        drive = data.get("drive_type", "")
        fuel = data.get("fuel_type", "").capitalize() if data.get("fuel_type") else ""
        features = data.get("features", [])
        
        parts = []
        if drive and fuel:
            parts.append(f"{drive} {fuel}")
        elif drive:
            parts.append(drive)
        elif fuel:
            parts.append(fuel)
        
        # Add key features
        key_features = []
        if "heated_front_seats" in features:
            key_features.append("heated seats")
        if "adaptive_cruise_control" in features or "adaptive_cruise" in features:
            key_features.append("adaptive cruise")
        if "blind_spot_monitor" in features:
            key_features.append("blind spot monitor")
        
        if key_features:
            parts.append("with " + ", ".join(key_features[:2]))
        
        if parts:
            return " ".join(parts) + " — great for your needs."
        return "A reliable Toyota option."
    
    def _trim_has_feature(self, trim_id: str, feature_key: str) -> bool:
        """Check if a trim has a specific feature."""
        if not trim_id:
            return False
        data = _get_trim_comparison_data(trim_id)
        features = data.get("features", [])
        normalized_key = _normalize_feature(feature_key)
        return normalized_key in features
    
    def _car_has_feature(self, rank: int, feature: str) -> bool:
        """Check if a car (by rank) has a specific feature."""
        if rank < 1 or rank > 5 or len(self.recommendations_data) < rank:
            return False
        rec = self.recommendations_data[rank - 1]
        trim_id = rec.get("trim_id", "")
        return self._trim_has_feature(trim_id, feature)
    
    # Feature check computed vars for comparison (using trim_id directly)
    @rx.var
    def comp1_has_heated_seats(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "heated_front_seats")
    @rx.var
    def comp2_has_heated_seats(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "heated_front_seats")
    @rx.var
    def comp1_has_blind_spot(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "blind_spot_monitor")
    @rx.var
    def comp2_has_blind_spot(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "blind_spot_monitor")
    @rx.var
    def comp1_has_panoramic_roof(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "panoramic_roof")
    @rx.var
    def comp2_has_panoramic_roof(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "panoramic_roof")
    @rx.var
    def comp1_has_wireless_carplay(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "wireless_carplay")
    @rx.var
    def comp2_has_wireless_carplay(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "wireless_carplay")
    @rx.var
    def comp1_has_adaptive_cruise(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "adaptive_cruise_control")
    @rx.var
    def comp2_has_adaptive_cruise(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "adaptive_cruise_control")
    @rx.var
    def comp1_has_ventilated_seats(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "ventilated_front_seats")
    @rx.var
    def comp2_has_ventilated_seats(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "ventilated_front_seats")
    @rx.var
    def comp1_has_leather_seats(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "leather_seats")
    @rx.var
    def comp2_has_leather_seats(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "leather_seats")
    @rx.var
    def comp1_has_power_liftgate(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "power_liftgate") or self._trim_has_feature(self.comparison_car1_trim_id, "power_trunk")
    @rx.var
    def comp2_has_power_liftgate(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "power_liftgate") or self._trim_has_feature(self.comparison_car2_trim_id, "power_trunk")
    @rx.var
    def comp1_has_lane_keep(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "lane_keep")
    @rx.var
    def comp2_has_lane_keep(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "lane_keep")
    @rx.var
    def comp1_has_wireless_android(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "wireless_android_auto")
    @rx.var
    def comp2_has_wireless_android(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "wireless_android_auto")
    @rx.var
    def comp1_has_navigation(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "built_in_navigation")
    @rx.var
    def comp2_has_navigation(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "built_in_navigation")
    @rx.var
    def comp1_has_moonroof(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "moonroof")
    @rx.var
    def comp2_has_moonroof(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "moonroof")
    @rx.var
    def comp1_has_heated_steering(self) -> bool:
        return self._trim_has_feature(self.comparison_car1_trim_id, "heated_steering_wheel")
    @rx.var
    def comp2_has_heated_steering(self) -> bool:
        return self._trim_has_feature(self.comparison_car2_trim_id, "heated_steering_wheel")
    
    def toggle_differences_only(self):
        """Toggle showing only differences in comparison."""
        self.show_differences_only = not self.show_differences_only
    
    # ========== Recommendation Generation ==========
    def run_recommendations(self):
        """
        Execute recommend.py subprocess to generate car recommendations.
        
        Process:
        1. Copy quiz_response.json from quiz_data/ to root directory (for recommend.py)
        2. Run recommend.py as subprocess
        3. Read result.json (created by recommend.py)
        4. Format recommendations for display
        5. Show recommendations popup
        """
        import subprocess
        import sys
        import shutil
        import json
        import time
        
        root_dir = os.path.dirname(os.path.dirname(__file__))
        quiz_file = os.path.join("quiz_data", "quiz_response.json")
        quiz_source = os.path.join(root_dir, quiz_file)
        quiz_dest = os.path.join(root_dir, "quiz_response.json")
        
        # Copy quiz file to root for recommend.py (it expects quiz_response.json in root)
        if os.path.exists(quiz_source):
            shutil.copy2(quiz_source, quiz_dest)
        
        # Run recommend.py and capture output
        try:
            result = subprocess.run(
                [sys.executable, "recommend.py"],
                cwd=root_dir,
                capture_output=True,
                text=True,
                timeout=120  # 2 minute timeout
            )
            
            result_file = os.path.join(root_dir, "result.json")
            time.sleep(0.5)  # Brief pause to ensure file is written
            
            if os.path.exists(result_file):
                with open(result_file, "r", encoding="utf-8") as f:
                    result_data = json.load(f)
                    self.recommendations_data = result_data.get("top_picks", [])
                    if "error" in result_data:
                        self.recommendations_error = result_data["error"]
                    else:
                        self.recommendations_error = ""
            
            self.show_loading_popup = False
            self.show_recommendations_popup = True
            
        except Exception as e:
            self.recommendations_error = f"Error: {str(e)}"
            self.recommendations_data = []
            self.show_loading_popup = False
            self.show_recommendations_popup = True
    
    def remove_selection(self, option_type: str):
        """
        Remove a selected option (used for question 1 chips).
        Allows users to deselect options by clicking the X on chips.
        """
        mapping = {
            "city_streets": "city_streets",
            "highways": "highways",
            "heavy_rain": "heavy_rain",
            "rough_terrain": "rough_terrain",
            "snowy_roads": "snowy_roads",
            "custom": "custom_road_condition"
        }
        if option_type in mapping:
            attr = mapping[option_type]
            setattr(self, attr, False if attr != "custom_road_condition" else "")
    
    # ========== Computed Variables ==========
    @rx.var
    def progress_percentage(self) -> str:
        """Calculate progress percentage for progress bar."""
        return str(int((self.current_step / self.total_steps) * 100))
    
    @rx.var
    def feature_selection_count(self) -> int:
        """Count how many features are selected in question 4."""
        return sum([
            self.heated_seats, self.blind_spot_monitor, self.panoramic_roof,
            self.wireless_carplay, self.adaptive_cruise, self.ventilated_seats,
            self.premium_seating, self.power_liftgate
        ])
    
    @rx.var
    def can_proceed(self) -> bool:
        """
        Determine if user can proceed to next question.
        Validates that current question has at least one answer.
        """
        if self.current_step == 1:
            return (self.city_streets or self.highways or self.heavy_rain or 
                   self.rough_terrain or self.snowy_roads or self.custom_road_condition.strip() != "")
        elif self.current_step == 2:
            return (self.daily_commuting or self.weekend_getaways or self.family_activities or 
                   self.outdoor_hobby or self.business_delivery or self.custom_car_usage.strip() != "")
        elif self.current_step == 3:
            return (self.compact_modern or self.suv_adventurous or self.sedan_elegant or 
                   self.truck_bold or self.minivan_family or self.custom_vehicle_type.strip() != "")
        elif self.current_step == 4:
            # Question 4: 1-2 features or custom answer
            count = self.feature_selection_count
            return (count >= 1 and count <= 2) or self.custom_features.strip() != ""
        elif self.current_step == 5:
            # Question 5: one MSRP option required
            return (self.msrp_under_25k or self.msrp_25k_35k or self.msrp_35k_45k or 
                   self.msrp_45k_55k or self.msrp_over_55k or self.msrp_no_preference)
        return False
    
    # Custom input length counters (for character limit display)
    @rx.var
    def custom_input_length(self) -> int: 
        return len(self.custom_road_condition) if self.custom_road_condition else 0
    
    @rx.var
    def custom_car_usage_length(self) -> int: 
        return len(self.custom_car_usage) if self.custom_car_usage else 0
    
    @rx.var
    def custom_vehicle_type_length(self) -> int: 
        return len(self.custom_vehicle_type) if self.custom_vehicle_type else 0
    
    @rx.var
    def custom_features_length(self) -> int: 
        return len(self.custom_features) if self.custom_features else 0
    
    @rx.var
    def has_recommendations(self) -> bool:
        """Check if recommendations data exists and is non-empty."""
        return bool(self.recommendations_data) and len(self.recommendations_data) > 0
    
    @rx.var
    def can_compare(self) -> bool:
        """Check if 2 cars are selected for comparison."""
        return len(self.selected_for_comparison) == 2
    
    def open_comparison(self):
        """Open comparison popup and close recommendations popup."""
        if len(self.selected_for_comparison) == 2:
            self.show_comparison_popup = True
            self.show_recommendations_popup = False
    
    # Individual recommendation field accessors (for Reflex compatibility)
    @rx.var
    def rec1_rank(self) -> int:
        return self.recommendations_data[0].get("rank", 0) if len(self.recommendations_data) > 0 else 0
    @rx.var
    def rec1_trim_name(self) -> str:
        trim_id = self.recommendations_data[0].get("trim_id", "") if len(self.recommendations_data) > 0 else ""
        return _get_trim_name(trim_id)
    @rx.var
    def rec1_features_str(self) -> str:
        trim_id = self.recommendations_data[0].get("trim_id", "") if len(self.recommendations_data) > 0 else ""
        return _format_features_str(_get_trim_features(trim_id))
    @rx.var
    def rec1_msrp(self) -> int:
        return self.recommendations_data[0].get("msrp_usd", 0) if len(self.recommendations_data) > 0 else 0
    @rx.var
    def rec1_why(self) -> str:
        return self.recommendations_data[0].get("why", "") if len(self.recommendations_data) > 0 else ""
    @rx.var
    def rec1_image(self) -> str:
        return self.recommendations_data[0].get("image", "") if len(self.recommendations_data) > 0 else ""
    @rx.var
    def rec2_rank(self) -> int:
        return self.recommendations_data[1].get("rank", 0) if len(self.recommendations_data) > 1 else 0
    @rx.var
    def rec2_trim_name(self) -> str:
        trim_id = self.recommendations_data[1].get("trim_id", "") if len(self.recommendations_data) > 1 else ""
        return _get_trim_name(trim_id)
    @rx.var
    def rec2_features_str(self) -> str:
        trim_id = self.recommendations_data[1].get("trim_id", "") if len(self.recommendations_data) > 1 else ""
        return _format_features_str(_get_trim_features(trim_id))
    @rx.var
    def rec2_msrp(self) -> int:
        return self.recommendations_data[1].get("msrp_usd", 0) if len(self.recommendations_data) > 1 else 0
    @rx.var
    def rec2_why(self) -> str:
        return self.recommendations_data[1].get("why", "") if len(self.recommendations_data) > 1 else ""
    @rx.var
    def rec2_image(self) -> str:
        return self.recommendations_data[1].get("image", "") if len(self.recommendations_data) > 1 else ""
    @rx.var
    def rec3_rank(self) -> int:
        return self.recommendations_data[2].get("rank", 0) if len(self.recommendations_data) > 2 else 0
    @rx.var
    def rec3_trim_name(self) -> str:
        trim_id = self.recommendations_data[2].get("trim_id", "") if len(self.recommendations_data) > 2 else ""
        return _get_trim_name(trim_id)
    @rx.var
    def rec3_features_str(self) -> str:
        trim_id = self.recommendations_data[2].get("trim_id", "") if len(self.recommendations_data) > 2 else ""
        return _format_features_str(_get_trim_features(trim_id))
    @rx.var
    def rec3_msrp(self) -> int:
        return self.recommendations_data[2].get("msrp_usd", 0) if len(self.recommendations_data) > 2 else 0
    @rx.var
    def rec3_why(self) -> str:
        return self.recommendations_data[2].get("why", "") if len(self.recommendations_data) > 2 else ""
    @rx.var
    def rec3_image(self) -> str:
        return self.recommendations_data[2].get("image", "") if len(self.recommendations_data) > 2 else ""
    @rx.var
    def rec4_rank(self) -> int:
        return self.recommendations_data[3].get("rank", 0) if len(self.recommendations_data) > 3 else 0
    @rx.var
    def rec4_trim_name(self) -> str:
        trim_id = self.recommendations_data[3].get("trim_id", "") if len(self.recommendations_data) > 3 else ""
        return _get_trim_name(trim_id)
    @rx.var
    def rec4_features_str(self) -> str:
        trim_id = self.recommendations_data[3].get("trim_id", "") if len(self.recommendations_data) > 3 else ""
        return _format_features_str(_get_trim_features(trim_id))
    @rx.var
    def rec4_msrp(self) -> int:
        return self.recommendations_data[3].get("msrp_usd", 0) if len(self.recommendations_data) > 3 else 0
    @rx.var
    def rec4_why(self) -> str:
        return self.recommendations_data[3].get("why", "") if len(self.recommendations_data) > 3 else ""
    @rx.var
    def rec4_image(self) -> str:
        return self.recommendations_data[3].get("image", "") if len(self.recommendations_data) > 3 else ""
    @rx.var
    def rec5_rank(self) -> int:
        return self.recommendations_data[4].get("rank", 0) if len(self.recommendations_data) > 4 else 0
    @rx.var
    def rec5_trim_name(self) -> str:
        trim_id = self.recommendations_data[4].get("trim_id", "") if len(self.recommendations_data) > 4 else ""
        return _get_trim_name(trim_id)
    @rx.var
    def rec5_features_str(self) -> str:
        trim_id = self.recommendations_data[4].get("trim_id", "") if len(self.recommendations_data) > 4 else ""
        return _format_features_str(_get_trim_features(trim_id))
    @rx.var
    def rec5_msrp(self) -> int:
        return self.recommendations_data[4].get("msrp_usd", 0) if len(self.recommendations_data) > 4 else 0
    @rx.var
    def rec5_why(self) -> str:
        return self.recommendations_data[4].get("why", "") if len(self.recommendations_data) > 4 else ""
    @rx.var
    def rec5_image(self) -> str:
        return self.recommendations_data[4].get("image", "") if len(self.recommendations_data) > 4 else ""
    
    # ========== Info Popup Data Accessors ==========
    @rx.var
    def info_trim_id(self) -> str:
        """Get trim_id for the car being shown in info popup."""
        if self.info_rank < 1 or self.info_rank > 5 or len(self.recommendations_data) < self.info_rank:
            return ""
        return self.recommendations_data[self.info_rank - 1].get("trim_id", "")
    
    @rx.var
    def info_trim_name(self) -> str:
        """Get trim name for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return _format_pretty_name(trim_id, data.get("model", ""), data.get("year", 0), data.get("trim_name", ""))
    
    @rx.var
    def info_image(self) -> str:
        """Get image URL for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("image", "")
    
    @rx.var
    def info_msrp(self) -> int:
        """Get MSRP for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return 0
        data = _get_trim_comparison_data(trim_id)
        return data.get("msrp", 0)
    
    @rx.var
    def info_drive_type(self) -> str:
        """Get drive type for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("drive_type", "")
    
    @rx.var
    def info_fuel_type(self) -> str:
        """Get fuel type for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        data = _get_trim_comparison_data(trim_id)
        return data.get("fuel_type", "")
    
    @rx.var
    def info_mpg_city(self) -> int:
        """Get city MPG for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return 0
        details = _get_trim_full_details(trim_id)
        return details.get("mpg", {}).get("city", 0)
    
    @rx.var
    def info_mpg_highway(self) -> int:
        """Get highway MPG for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return 0
        details = _get_trim_full_details(trim_id)
        return details.get("mpg", {}).get("highway", 0)
    
    @rx.var
    def info_mpg_combined(self) -> int:
        """Get combined MPG for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return 0
        details = _get_trim_full_details(trim_id)
        return details.get("mpg", {}).get("combined", 0)
    
    @rx.var
    def info_colors_count(self) -> int:
        """Get count of colors for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return 0
        details = _get_trim_full_details(trim_id)
        return len(details.get("colors", []))
    
    @rx.var
    def info_packages_count(self) -> int:
        """Get count of packages for info popup."""
        trim_id = self.info_trim_id
        if not trim_id:
            return 0
        details = _get_trim_full_details(trim_id)
        return len(details.get("packages", []))
    
    @rx.var
    def info_features_list(self) -> list:
        """Get features as a list for info popup (for rendering as chips)."""
        trim_id = self.info_trim_id
        if not trim_id:
            return []
        data = _get_trim_comparison_data(trim_id)
        features = data.get("features", [])
        if not features:
            return []
        # Format features nicely (replace underscores with spaces, capitalize)
        formatted = [f.replace("_", " ").replace("-", " ").title() for f in features]
        return formatted
    
    @rx.var
    def info_features_count(self) -> int:
        """Get count of features for info popup."""
        return len(self.info_features_list)
    
    # Individual feature accessors (up to 20 features)
    @rx.var
    def info_feature1(self) -> str:
        features = self.info_features_list
        return features[0] if len(features) > 0 else ""
    @rx.var
    def info_feature2(self) -> str:
        features = self.info_features_list
        return features[1] if len(features) > 1 else ""
    @rx.var
    def info_feature3(self) -> str:
        features = self.info_features_list
        return features[2] if len(features) > 2 else ""
    @rx.var
    def info_feature4(self) -> str:
        features = self.info_features_list
        return features[3] if len(features) > 3 else ""
    @rx.var
    def info_feature5(self) -> str:
        features = self.info_features_list
        return features[4] if len(features) > 4 else ""
    @rx.var
    def info_feature6(self) -> str:
        features = self.info_features_list
        return features[5] if len(features) > 5 else ""
    @rx.var
    def info_feature7(self) -> str:
        features = self.info_features_list
        return features[6] if len(features) > 6 else ""
    @rx.var
    def info_feature8(self) -> str:
        features = self.info_features_list
        return features[7] if len(features) > 7 else ""
    @rx.var
    def info_feature9(self) -> str:
        features = self.info_features_list
        return features[8] if len(features) > 8 else ""
    @rx.var
    def info_feature10(self) -> str:
        features = self.info_features_list
        return features[9] if len(features) > 9 else ""
    @rx.var
    def info_feature11(self) -> str:
        features = self.info_features_list
        return features[10] if len(features) > 10 else ""
    @rx.var
    def info_feature12(self) -> str:
        features = self.info_features_list
        return features[11] if len(features) > 11 else ""
    @rx.var
    def info_feature13(self) -> str:
        features = self.info_features_list
        return features[12] if len(features) > 12 else ""
    @rx.var
    def info_feature14(self) -> str:
        features = self.info_features_list
        return features[13] if len(features) > 13 else ""
    @rx.var
    def info_feature15(self) -> str:
        features = self.info_features_list
        return features[14] if len(features) > 14 else ""
    @rx.var
    def info_feature16(self) -> str:
        features = self.info_features_list
        return features[15] if len(features) > 15 else ""
    @rx.var
    def info_feature17(self) -> str:
        features = self.info_features_list
        return features[16] if len(features) > 16 else ""
    @rx.var
    def info_feature18(self) -> str:
        features = self.info_features_list
        return features[17] if len(features) > 17 else ""
    @rx.var
    def info_feature19(self) -> str:
        features = self.info_features_list
        return features[18] if len(features) > 18 else ""
    @rx.var
    def info_feature20(self) -> str:
        features = self.info_features_list
        return features[19] if len(features) > 19 else ""
    
    # Color accessors (up to 5 colors)
    @rx.var
    def info_color1_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[0].get("name", "") if len(colors) > 0 else ""
    
    @rx.var
    def info_color1_extra_cost(self) -> bool:
        trim_id = self.info_trim_id
        if not trim_id:
            return False
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[0].get("extra_cost", False) if len(colors) > 0 else False
    
    @rx.var
    def info_color2_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[1].get("name", "") if len(colors) > 1 else ""
    
    @rx.var
    def info_color2_extra_cost(self) -> bool:
        trim_id = self.info_trim_id
        if not trim_id:
            return False
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[1].get("extra_cost", False) if len(colors) > 1 else False
    
    @rx.var
    def info_color3_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[2].get("name", "") if len(colors) > 2 else ""
    
    @rx.var
    def info_color3_extra_cost(self) -> bool:
        trim_id = self.info_trim_id
        if not trim_id:
            return False
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[2].get("extra_cost", False) if len(colors) > 2 else False
    
    @rx.var
    def info_color4_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[3].get("name", "") if len(colors) > 3 else ""
    
    @rx.var
    def info_color4_extra_cost(self) -> bool:
        trim_id = self.info_trim_id
        if not trim_id:
            return False
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[3].get("extra_cost", False) if len(colors) > 3 else False
    
    @rx.var
    def info_color5_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[4].get("name", "") if len(colors) > 4 else ""
    
    @rx.var
    def info_color5_extra_cost(self) -> bool:
        trim_id = self.info_trim_id
        if not trim_id:
            return False
        details = _get_trim_full_details(trim_id)
        colors = details.get("colors", [])
        return colors[4].get("extra_cost", False) if len(colors) > 4 else False
    
    # Package accessors (up to 3 packages)
    @rx.var
    def info_package1_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        packages = details.get("packages", [])
        return packages[0].get("name", "") if len(packages) > 0 else ""
    
    @rx.var
    def info_package2_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        packages = details.get("packages", [])
        return packages[1].get("name", "") if len(packages) > 1 else ""
    
    @rx.var
    def info_package3_name(self) -> str:
        trim_id = self.info_trim_id
        if not trim_id:
            return ""
        details = _get_trim_full_details(trim_id)
        packages = details.get("packages", [])
        return packages[2].get("name", "") if len(packages) > 2 else ""