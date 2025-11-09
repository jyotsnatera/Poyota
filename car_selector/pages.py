"""
Page Components for the Car Selector Application

This module contains all page-level UI components:
- Homepage (index) with hero section
- Quiz page with 5 questions and navigation
- Loading and recommendations popups
- Reusable question content components
"""
import reflex as rx
from .constants import COLORS, STYLES
from .state import State
from .components import create_option_card, create_chip, create_custom_input, create_question_layout, create_nav_button
from .chat import finance_chat, finance_chat_button, FinanceChatState


# ========== Shared Components ==========

def navbar() -> rx.Component:
    """
    Navigation bar component displayed on all pages.
    Contains logo images and navigation buttons.
    """
    return rx.box(
        rx.hstack(
            rx.hstack(
                rx.image(src="/logofr.png", height="80px", max_width="400px", object_fit="contain", alt="Logo"),
                rx.image(src="/poyo.png", height="80px", max_width="400px", object_fit="contain", alt="Poyo"),
                spacing="3", align_items="center", padding="4",
            ),
            rx.box(width="200px"),  # Spacer
            rx.hstack(
                *[create_nav_button(btn) for btn in ["Home", "About", "Cars", "Contact"]],
                spacing="4", align_items="center", padding_right="0", margin_left="700px", margin_top="20px"
            ),
            align_items="flex-start", width="100%", padding_x="8", padding_y="6", padding_left="40px",
        ),
        bg="white", width="100%", box_shadow="0 2px 8px rgba(0,0,0,0.1)", position="sticky", top="0", z_index="1000", min_height="70px",
    )


def hero_section() -> rx.Component:
    """
    Hero section for homepage with background image and call-to-action.
    Contains main heading and button to start quiz.
    """
    return rx.box(
        rx.box(
            rx.image(src="/p4.png", width="100%", height="100%", object_fit="cover", position="absolute", top="0", left="0", z_index="1"),
            rx.box(
                rx.vstack(
                    rx.heading("Choose a Car That Fits YOUR Life!", font_size="3.5rem", font_weight="bold", color="black", text_align="left", text_shadow="2px 2px 8px rgba(0,0,0,0.5)", line_height="1.2"),
                    rx.link(
                        rx.button("Find the Perfect Toyota", bg=COLORS["red"], color="white", font_size="1.5rem", font_weight="600", padding_x="4rem", padding_y="1.5rem", border_radius="50px", margin_top="2rem", _hover={"bg": COLORS["red_dark"], "transform": "scale(1.05)", "box_shadow": "0 8px 24px rgba(220, 38, 38, 0.4)"}, transition="all 0.3s ease", cursor="pointer"),
                        href="/quiz",
                    ),
                    align_items="flex-start", spacing="4",
                ),
                position="absolute", left="10%", top="50%", transform="translateY(-50%)", z_index="10", max_width="600px",
            ),
            width="100%", min_height="calc(100vh - 80px)", position="relative", overflow="hidden",
        ),
        width="100%",
    )


def progress_header() -> rx.Component:
    """
    Progress header showing current question number and progress bar.
    Displays at top of quiz page.
    """
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.text(f"Question {State.current_step} of {State.total_steps}", font_size="18px", color=COLORS["black"], font_weight="600"),
                rx.spacer(),
                spacing="4", width="100%", align_items="center",
            ),
            rx.box(
                rx.box(
                    width=f"{State.progress_percentage}%",
                    height="8px",
                    bg=COLORS["red"],
                    border_radius="4px",
                    transition="width 0.3s ease",
                ),
                width="100%",
                height="8px",
                bg=COLORS["gray_light"],
                border_radius="4px",
                overflow="hidden",
            ),
            spacing="2",
            width="100%",
            padding_x="24",
            padding_y="20",
            bg=COLORS["white"],
            border_bottom=f"1px solid {COLORS['gray_light']}",
        ),
        position="sticky",
        top="70px",
        z_index="999",
        bg=COLORS["white"],
    )


# ========== Question 1: Road Conditions Components ==========

def option_card_city(): 
    return create_option_card("City streets / stop-and-go traffic", State.city_streets, State.toggle_city_streets)
def option_card_highways(): 
    return create_option_card("Highways / long-distance", State.highways, State.toggle_highways)
def option_card_rain(): 
    return create_option_card("Heavy rain or storms", State.heavy_rain, State.toggle_heavy_rain)
def option_card_terrain(): 
    return create_option_card("Rough terrain / off-road", State.rough_terrain, State.toggle_rough_terrain)
def option_card_snow(): 
    return create_option_card("Snowy or icy roads", State.snowy_roads, State.toggle_snowy_roads)

def chip_city(): 
    return create_chip("City streets / stop-and-go traffic", State.city_streets, State.remove_selection("city_streets"))
def chip_highways(): 
    return create_chip("Highways / long-distance", State.highways, State.remove_selection("highways"))
def chip_rain(): 
    return create_chip("Heavy rain or storms", State.heavy_rain, State.remove_selection("heavy_rain"))
def chip_terrain(): 
    return create_chip("Rough terrain / off-road", State.rough_terrain, State.remove_selection("rough_terrain"))
def chip_snow(): 
    return create_chip("Snowy or icy roads", State.snowy_roads, State.remove_selection("snowy_roads"))

def chip_custom():
    """Custom answer chip for question 1."""
    return rx.cond(
        State.custom_road_condition.strip() != "",
        rx.hstack(
            rx.text(State.custom_road_condition, font_size="14px", color=COLORS["black"]),
            rx.button(
                rx.text("×", font_size="18px", color=COLORS["gray"], font_weight="bold"),
                on_click=State.remove_selection("custom"),
                bg="transparent",
                _hover={"bg": COLORS["gray_light"]},
                padding="0",
                min_width="20px",
                height="20px",
            ),
            spacing="2",
            align_items="center",
            bg=COLORS["gray_bg"],
            border=f"1px solid {COLORS['gray_light']}",
            border_radius="12px",
            padding="6px 12px",
        ),
    )


def question_1_content() -> rx.Component:
    """Question 1: What kind of roads or conditions do you often drive in?"""
    return create_question_layout(
        "What kind of roads or conditions do you often drive in?",
        "(Select all that apply)",
        [option_card_city(), option_card_highways(), option_card_rain(), option_card_terrain(), option_card_snow()],
        create_custom_input(State.custom_road_condition, State.set_custom_road_condition, State.custom_input_length),
        [chip_city, chip_highways, chip_rain, chip_terrain, chip_snow, chip_custom],
    )


# ========== Question 2: Car Usage Components ==========

def option_card_daily_commuting(): 
    return create_option_card("Daily commuting", State.daily_commuting, State.toggle_daily_commuting)
def option_card_weekend_getaways(): 
    return create_option_card("Weekend getaways or road trips", State.weekend_getaways, State.toggle_weekend_getaways)
def option_card_family_activities(): 
    return create_option_card("Family activities and errands", State.family_activities, State.toggle_family_activities)
def option_card_outdoor_hobby(): 
    return create_option_card("Outdoor or hobby trips", State.outdoor_hobby, State.toggle_outdoor_hobby)
def option_card_business_delivery(): 
    return create_option_card("Business or delivery use", State.business_delivery, State.toggle_business_delivery)


def question_2_content() -> rx.Component:
    """Question 2: What do you mainly use your car for?"""
    return create_question_layout(
        "What do you mainly use your car for?",
        "(Select all that apply)",
        [option_card_daily_commuting(), option_card_weekend_getaways(), option_card_family_activities(), option_card_outdoor_hobby(), option_card_business_delivery()],
        create_custom_input(State.custom_car_usage, State.set_custom_car_usage, State.custom_car_usage_length),
    )


# ========== Question 3: Vehicle Type Components ==========

def option_card_compact_modern(): 
    return create_option_card("Compact & modern", State.compact_modern, State.toggle_compact_modern, "city-friendly, sleek, and easy to park", min_height="60px")
def option_card_suv_adventurous(): 
    return create_option_card("SUV & adventurous", State.suv_adventurous, State.toggle_suv_adventurous, "practical with space for family or weekend getaways", min_height="60px")
def option_card_sedan_elegant(): 
    return create_option_card("Sedan & elegant", State.sedan_elegant, State.toggle_sedan_elegant, "refined, comfortable, and efficient for everyday drives", min_height="60px")
def option_card_truck_bold(): 
    return create_option_card("Truck & bold", State.truck_bold, State.toggle_truck_bold, "capable, outdoorsy, and ready for tough jobs or adventures", min_height="60px")
def option_card_minivan_family(): 
    return create_option_card("Minivan & family-focused", State.minivan_family, State.toggle_minivan_family, "roomy, reliable, and built for comfort on long trips", min_height="60px")


def question_3_content() -> rx.Component:
    """Question 3: What kind of vehicle fits your lifestyle and vibe best?"""
    return create_question_layout(
        "What kind of vehicle fits your lifestyle and vibe best?",
        "(Select all that apply)",
        [option_card_compact_modern(), option_card_suv_adventurous(), option_card_sedan_elegant(), option_card_truck_bold(), option_card_minivan_family()],
        create_custom_input(State.custom_vehicle_type, State.set_custom_vehicle_type, State.custom_vehicle_type_length),
    )


# ========== Question 4: Comfort & Features Components ==========

def option_card_heated_seats(): 
    return create_option_card("Heated front seats", State.heated_seats, State.toggle_heated_seats, "stay warm on cold mornings")
def option_card_blind_spot(): 
    return create_option_card("Blind spot monitor", State.blind_spot_monitor, State.toggle_blind_spot_monitor, "extra awareness for lane changes")
def option_card_panoramic_roof(): 
    return create_option_card("Panoramic roof", State.panoramic_roof, State.toggle_panoramic_roof, "more light and open feel inside")
def option_card_wireless_carplay(): 
    return create_option_card("Wireless Apple CarPlay", State.wireless_carplay, State.toggle_wireless_carplay, "easy connection without cables")
def option_card_adaptive_cruise(): 
    return create_option_card("Adaptive cruise control", State.adaptive_cruise, State.toggle_adaptive_cruise, "less effort on long drives")
def option_card_ventilated_seats(): 
    return create_option_card("Ventilated front seats", State.ventilated_seats, State.toggle_ventilated_seats, "comfort in hot weather")
def option_card_premium_seating(): 
    return create_option_card("Leather or premium seating", State.premium_seating, State.toggle_premium_seating, "upgraded interior feel")
def option_card_power_liftgate(): 
    return create_option_card("Power liftgate", State.power_liftgate, State.toggle_power_liftgate, "hands-free loading for groceries or luggage")


def question_4_content() -> rx.Component:
    """Question 4: Which features would make your driving experience better? (Select up to 2)"""
    content = [
        rx.heading("Which features would make your driving experience better?", **STYLES["heading"]),
        rx.text("(Select up to 2)", **STYLES["subtext"]),
        rx.cond(State.feature_selection_count > 0, rx.text(f"{State.feature_selection_count} of 2 selected", font_size="14px", color=COLORS["gray"], margin_bottom="16")),
    ]
    cards = [
        option_card_heated_seats(), option_card_blind_spot(), option_card_panoramic_roof(), 
        option_card_wireless_carplay(), option_card_adaptive_cruise(), option_card_ventilated_seats(), 
        option_card_premium_seating(), option_card_power_liftgate()
    ]
    rows = [rx.hstack(rx.box(cards[i], width="50%"), rx.box(cards[i+1], width="50%"), spacing="4", width="100%") for i in range(0, len(cards), 2)]
    content.extend([
        rx.box(rx.vstack(*rows, spacing="4", width="100%"), width="100%", margin_bottom="32"),
        create_custom_input(State.custom_features, State.set_custom_features, State.custom_features_length),
        rx.cond(State.validation_error != "", rx.text(State.validation_error, font_size="14px", color=COLORS["error"], margin_bottom="16")),
    ])
    return rx.vstack(*content, spacing="4", width="100%")


# ========== Question 5: MSRP Price Range Components ==========

def option_card_msrp_under_25k(): 
    return create_option_card("Under $25,000", State.msrp_under_25k, State.toggle_msrp_under_25k)
def option_card_msrp_25k_35k(): 
    return create_option_card("$25,000 - $35,000", State.msrp_25k_35k, State.toggle_msrp_25k_35k)
def option_card_msrp_35k_45k(): 
    return create_option_card("$35,000 - $45,000", State.msrp_35k_45k, State.toggle_msrp_35k_45k)
def option_card_msrp_45k_55k(): 
    return create_option_card("$45,000 - $55,000", State.msrp_45k_55k, State.toggle_msrp_45k_55k)
def option_card_msrp_over_55k(): 
    return create_option_card("Over $55,000", State.msrp_over_55k, State.toggle_msrp_over_55k)
def option_card_msrp_no_preference(): 
    return create_option_card("Doesn't matter / No preference", State.msrp_no_preference, State.toggle_msrp_no_preference)


def question_5_content() -> rx.Component:
    """Question 5: What is your MSRP price preference? (Select one)"""
    return create_question_layout(
        "What is your MSRP price preference?",
        "(Select one)",
        [option_card_msrp_under_25k(), option_card_msrp_25k_35k(), option_card_msrp_35k_45k(), option_card_msrp_45k_55k(), option_card_msrp_over_55k(), option_card_msrp_no_preference()],
    )


# ========== Popup Components ==========

def loading_popup() -> rx.Component:
    """
    Loading popup with animated spinner shown while recommendations are being generated.
    Appears immediately when user clicks "Next" on the last question.
    """
    return rx.cond(
        State.show_loading_popup,
        rx.box(
            rx.box(
                rx.vstack(
                    rx.text(
                        "Loading your recommendations...",
                        font_size="28px",
                        color=COLORS["black"],
                        font_weight="700",
                        text_align="center",
                        margin_bottom="12",
                    ),
                    rx.text(
                        "Please wait while we find the perfect Toyota for you",
                        font_size="16px",
                        color=COLORS["gray"],
                        text_align="center",
                        margin_bottom="32",
                    ),
                    # Animated spinner
                    rx.box(
                        rx.html(
                            """
                            <style>
                                @keyframes spin {
                                    0% { transform: rotate(0deg); }
                                    100% { transform: rotate(360deg); }
                                }
                                .loading-spinner {
                                    width: 60px;
                                    height: 60px;
                                    border: 5px solid #E0E0E0;
                                    border-top: 5px solid #EB0A1E;
                                    border-radius: 50%;
                                    animation: spin 1s linear infinite;
                                }
                            </style>
                            <div class="loading-spinner"></div>
                            """
                        ),
                        display="flex",
                        align_items="center",
                        justify_content="center",
                        margin_bottom="24",
                    ),
                    spacing="4",
                    align_items="center",
                ),
                bg=COLORS["white"],
                border_radius="24px",
                padding="56px 48px",
                box_shadow="0 12px 48px rgba(0,0,0,0.4)",
                max_width="450px",
                width="90%",
            ),
            position="fixed",
            top="0",
            left="0",
            width="100%",
            height="100%",
            bg="rgba(0,0,0,0.6)",
            backdrop_filter="blur(4px)",
            display="flex",
            align_items="center",
            justify_content="center",
            z_index="10000",
        ),
    )


def create_recommendation_card(rank, trim_name, msrp, why, image_url, features_str, is_selected: bool = False) -> rx.Component:
    """
    Create a recommendation card for a single car pick.
    
    Args:
        rank: Rank number (1-5) - can be Var or int
        trim_name: Formatted trim name (pretty, no dashes) - can be Var or str
        msrp: MSRP price in USD - can be Var or int
        why: Reason text - can be Var or str
        image_url: Image URL (can be empty) - can be Var or str
        features_str: Comma-separated features string
        is_selected: Whether this card is selected for comparison - can be Var or bool
    
    Returns:
        A styled card component displaying the recommendation
    """
    # Image component - use conditional rendering with object-fit: contain (no cropping)
    image_component = rx.cond(
        image_url != "",
        rx.image(
            src=image_url,
            alt=trim_name,
            width="100%",
            height="200px",
            object_fit="contain",  # Changed from "cover" to "contain" to avoid cropping
            border_radius="12px",
        ),
        rx.box(
            rx.text("Image not available", color=COLORS["gray"], font_size="14px"),
            width="100%",
            height="200px",
            bg=COLORS["gray_bg"],
            border_radius="12px",
            display="flex",
            align_items="center",
            justify_content="center",
        ),
    )
    
    # Build card content
    return rx.box(
        rx.vstack(
            # Top row: Rank, Trim ID, and Price
            rx.hstack(
                rx.box(
                    rx.text(f"#{rank}", font_size="24px", font_weight="bold", color=COLORS["red"]),
                    bg=COLORS["red_chip_bg"],
                    border=f"2px solid {COLORS['red']}",
                    border_radius="8px",
                    padding="8px 12px",
                    min_width="60px",
                ),
                rx.vstack(
                    rx.text(
                        trim_name,
                        font_size="18px",
                        font_weight="600",
                        color=COLORS["gray_800"],
                        overflow="hidden",
                        text_overflow="ellipsis",
                        white_space="nowrap",
                        max_width="100%",
                    ),
                    rx.text(
                        f"${msrp:,}",
                        font_size="20px",
                        font_weight="bold",
                        color=COLORS["red"],
                    ),
                    spacing="2",
                    align_items="flex-start",
                    flex="1",
                ),
                spacing="4",
                width="100%",
                align_items="center",
            ),
            # Image (16:9 aspect ratio)
            rx.box(
                image_component,
                width="100%",
                margin_y="16",
            ),
            # Reason text
            rx.text(
                rx.cond(why != "", why, "No description available."),
                font_size="15px",
                color=COLORS["gray_800"],
                line_height="1.6",
                margin_bottom="12",
            ),
            # Features - display as styled box
            _render_features_box(features_str),
            # Info button
            rx.button(
                "More Info",
                bg=COLORS["red"],
                color="white",
                _hover={"bg": COLORS["red_dark"]},
                on_click=State.open_info_popup(rank),
                padding_x="24",
                padding_y="12",
                border_radius="8px",
                font_weight="500",
                width="100%",
                margin_top="12",
            ),
            # Payment Calculator button
            rx.button(
                "Payment Calculator",
                bg=COLORS["gray_100"],
                color=COLORS["black"],
                _hover={"bg": COLORS["gray_200"]},
                on_click=State.open_calculator_popup(rank),
                padding_x="24",
                padding_y="12",
                border_radius="8px",
                font_weight="500",
                width="100%",
                margin_top="8",
            ),
            spacing="3",
            width="100%",
            align_items="flex-start",
        ),
        bg=COLORS["white"],
        border=rx.cond(
            is_selected,
            f"3px solid {COLORS['red']}",
            f"1px solid {COLORS['gray_light']}"
        ),
        border_radius="16px",
        padding="20px",
        width="100%",
        box_shadow=rx.cond(
            is_selected,
            "0 4px 16px rgba(235, 10, 30, 0.3)",
            "0 2px 8px rgba(0,0,0,0.1)"
        ),
        _hover={"box_shadow": "0 4px 12px rgba(0,0,0,0.15)"},
        cursor="pointer",
    )


def _create_feature_chip(feature_text) -> rx.Component:
    """Create a single feature chip component."""
    return rx.cond(
        feature_text != "",
        rx.box(
            rx.text(feature_text, font_size="12px", color=COLORS["red"], font_weight="500"),
            bg=COLORS["red_chip_bg"],
            border=f"1px solid {COLORS['red_chip_border']}",
            border_radius="12px",
            padding="6px 12px",
        ),
    )


def _render_features_box(features_str) -> rx.Component:
    """Render features as a styled box with comma-separated text."""
    return rx.cond(
        features_str != "",
        rx.box(
            rx.text(
                features_str,
                font_size="12px",
                color=COLORS["red"],
                font_weight="500",
                white_space="normal",
                line_height="1.6",
            ),
            bg=COLORS["red_chip_bg"],
            border=f"1px solid {COLORS['red_chip_border']}",
            border_radius="8px",
            padding="12px 16px",
            width="100%",
        ),
    )


def _render_recommendations_list() -> rx.Component:
    """
    Helper to render recommendations list from state data.
    Uses individual computed vars for each recommendation field to work with Reflex.
    """
    return rx.vstack(
        # Recommendation 1
        rx.cond(
            State.rec1_rank > 0,
            rx.box(
                create_recommendation_card(
                    State.rec1_rank,
                    State.rec1_trim_name,
                    State.rec1_msrp,
                    State.rec1_why,
                    State.rec1_image,
                    State.rec1_features_str,
                    State.rec1_is_selected
                ),
                on_click=State.toggle_comparison(1),
            ),
        ),
        # Recommendation 2
        rx.cond(
            State.rec2_rank > 0,
            rx.box(
                create_recommendation_card(
                    State.rec2_rank,
                    State.rec2_trim_name,
                    State.rec2_msrp,
                    State.rec2_why,
                    State.rec2_image,
                    State.rec2_features_str,
                    State.rec2_is_selected
                ),
                on_click=State.toggle_comparison(2),
            ),
        ),
        # Recommendation 3
        rx.cond(
            State.rec3_rank > 0,
            rx.box(
                create_recommendation_card(
                    State.rec3_rank,
                    State.rec3_trim_name,
                    State.rec3_msrp,
                    State.rec3_why,
                    State.rec3_image,
                    State.rec3_features_str,
                    State.rec3_is_selected
                ),
                on_click=State.toggle_comparison(3),
            ),
        ),
        # Recommendation 4
        rx.cond(
            State.rec4_rank > 0,
            rx.box(
                create_recommendation_card(
                    State.rec4_rank,
                    State.rec4_trim_name,
                    State.rec4_msrp,
                    State.rec4_why,
                    State.rec4_image,
                    State.rec4_features_str,
                    State.rec4_is_selected
                ),
                on_click=State.toggle_comparison(4),
            ),
        ),
        # Recommendation 5
        rx.cond(
            State.rec5_rank > 0,
            rx.box(
                create_recommendation_card(
                    State.rec5_rank,
                    State.rec5_trim_name,
                    State.rec5_msrp,
                    State.rec5_why,
                    State.rec5_image,
                    State.rec5_features_str,
                    State.rec5_is_selected
                ),
                on_click=State.toggle_comparison(5),
            ),
        ),
        spacing="4",
        width="100%",
    )


def loading_skeleton() -> rx.Component:
    """Loading skeleton showing 5 placeholder cards."""
    def skeleton_card():
        return rx.box(
            rx.vstack(
                rx.hstack(
                    rx.box(width="60px", height="40px", bg=COLORS["gray_light"], border_radius="8px"),
                    rx.vstack(
                        rx.box(width="200px", height="20px", bg=COLORS["gray_light"], border_radius="4px"),
                        rx.box(width="120px", height="20px", bg=COLORS["gray_light"], border_radius="4px", margin_top="8"),
                        spacing="2",
                    ),
                    spacing="4",
                    width="100%",
                ),
                rx.box(width="100%", height="200px", bg=COLORS["gray_light"], border_radius="12px", margin_y="16"),
                rx.box(width="100%", height="16px", bg=COLORS["gray_light"], border_radius="4px"),
                rx.box(width="80%", height="16px", bg=COLORS["gray_light"], border_radius="4px", margin_top="8"),
                spacing="3",
                width="100%",
            ),
            bg=COLORS["white"],
            border=f"1px solid {COLORS['gray_light']}",
            border_radius="16px",
            padding="20px",
            width="100%",
        )
    
    return rx.vstack(
        *[skeleton_card() for _ in range(5)],
        spacing="4",
        width="100%",
    )


def error_callout(error_text: str) -> rx.Component:
    """Error callout component for displaying errors."""
    return rx.box(
        rx.hstack(
            rx.text("⚠", font_size="20px", margin_right="8"),
            rx.text(error_text, font_size="14px", color=COLORS["error"], font_weight="500"),
            spacing="2",
            align_items="center",
        ),
        bg=COLORS["red_chip_bg"],
        border=f"1px solid {COLORS['error']}",
        border_radius="8px",
        padding="12px 16px",
        width="100%",
        margin_bottom="16",
    )


def _create_feature_comparison_row(feature_name: str, car1_has: bool, car2_has: bool) -> rx.Component:
    """Create a table row comparing a single feature between two cars."""
    # Only show if at least one car has the feature (don't show if both don't have it)
    should_show = rx.cond(car1_has | car2_has, True, False)
    
    return rx.cond(
        should_show,
        rx.table.row(
            rx.table.row_header_cell(feature_name, font_weight="500", padding="12px 16px", color=COLORS["black"]),
            rx.table.cell(
                rx.text(
                    rx.cond(car1_has, "✓", "✗"),
                    color=rx.cond(car1_has, COLORS["red"], COLORS["black"]),
                    font_size="20px",
                    font_weight="bold",
                    text_align="center",
                ),
                padding="12px 16px",
                text_align="center",
            ),
            rx.table.cell(
                rx.text(
                    rx.cond(car2_has, "✓", "✗"),
                    color=rx.cond(car2_has, COLORS["red"], COLORS["black"]),
                    font_size="20px",
                    font_weight="bold",
                    text_align="center",
                ),
                padding="12px 16px",
                text_align="center",
            ),
            _hover={"bg": COLORS["gray_bg"]},
            border_bottom=f"1px solid {COLORS['gray_light']}",
        ),
    )


def _create_comparison_header_column(name: str, price: int, image_url: str, summary: str = "") -> rx.Component:
    """Create a header column with name, price, image, and friendly summary."""
    return rx.vstack(
        # Image container (16:9 aspect ratio)
        rx.box(
            rx.cond(
                image_url != "",
                rx.image(
                    src=image_url,
                    alt=name,
                    width="100%",
                    height="100%",
                    object_fit="contain",
                ),
                rx.box(
                    rx.text("Image not available", color=COLORS["gray"], font_size="14px"),
                    width="100%",
                    height="100%",
                    bg=COLORS["gray_bg"],
                    display="flex",
                    align_items="center",
                    justify_content="center",
                ),
            ),
            width="100%",
            aspect_ratio="16/9",
            bg=COLORS["gray_bg"],
            border_radius="12px",
            overflow="hidden",
            margin_bottom="12",
        ),
        # Name
        rx.text(
            name,
            font_size="18px",
            font_weight="600",
            color=COLORS["red"],
            text_align="center",
            margin_bottom="4",
        ),
        # Price
        rx.text(
            rx.cond(price > 0, f"${price:,}", "N/A"),
            font_size="20px",
            font_weight="bold",
            color=COLORS["gray_800"],
            text_align="center",
            margin_bottom="8",
        ),
        # Friendly summary
        rx.cond(
            summary != "",
            rx.text(
                summary,
                font_size="13px",
                color=COLORS["gray"],
                text_align="center",
                line_height="1.5",
                padding_x="8",
            ),
        ),
        spacing="2",
        align_items="center",
        width="100%",
    )


def comparison_popup() -> rx.Component:
    """Redesigned comparison popup with images, better layout, and differences toggle."""
    
    return rx.cond(
        State.show_comparison_popup,
        rx.box(
            # Backdrop
            rx.box(
                width="100%",
                height="100%",
                bg="rgba(0,0,0,0.5)",
                backdrop_filter="blur(4px)",
                position="absolute",
                top="0",
                left="0",
                on_click=State.close_comparison_popup,
            ),
            # Modal container
            rx.box(
                rx.vstack(
                    # Header with title and close button
                    rx.hstack(
                        rx.heading(
                            "Compare Cars",
                            font_size="30px",
                            font_weight="700",
                            color=COLORS["gray_800"],
                            flex="1",
                        ),
                        rx.button(
                            "×",
                            font_size="28px",
                            color=COLORS["gray"],
                            bg="transparent",
                            _hover={"bg": COLORS["gray_100"]},
                            on_click=State.close_comparison_popup,
                            padding="4px 12px",
                            border_radius="8px",
                        ),
                        spacing="4",
                        width="100%",
                        align_items="center",
                        margin_bottom="24",
                    ),
                    # Header row with car images, names, and prices
                    rx.hstack(
                        rx.box(width="30%"),  # Spacer for row labels
                        rx.box(
                            _create_comparison_header_column(
                                State.comparison_car1_name,
                                State.comparison_car1_msrp,
                                State.comparison_car1_image,
                                State.comparison_car1_summary
                            ),
                            flex="1",
                        ),
                        rx.box(
                            _create_comparison_header_column(
                                State.comparison_car2_name,
                                State.comparison_car2_msrp,
                                State.comparison_car2_image,
                                State.comparison_car2_summary
                            ),
                            flex="1",
                        ),
                        spacing="4",
                        width="100%",
                        margin_bottom="24",
                    ),
                    # Comparison table
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    rx.table.column_header_cell("", width="30%", padding="12px 16px"),
                                    rx.table.column_header_cell("", padding="12px 16px", text_align="center"),
                                    rx.table.column_header_cell("", padding="12px 16px", text_align="center"),
                                ),
                            ),
                            rx.table.body(
                                # Price row
                                rx.table.row(
                                    rx.table.row_header_cell("Price", font_weight="600", padding="12px 16px", color=COLORS["black"]),
                                    rx.table.cell(
                                        rx.text(
                                            rx.cond(State.comparison_car1_msrp > 0, f"${State.comparison_car1_msrp:,}", "—"),
                                            text_align="center",
                                            font_weight="500",
                                            color=COLORS["black"],
                                        ),
                                        padding="12px 16px",
                                        text_align="center",
                                    ),
                                    rx.table.cell(
                                        rx.text(
                                            rx.cond(State.comparison_car2_msrp > 0, f"${State.comparison_car2_msrp:,}", "—"),
                                            text_align="center",
                                            font_weight="500",
                                            color=COLORS["black"],
                                        ),
                                        padding="12px 16px",
                                        text_align="center",
                                    ),
                                    _hover={"bg": COLORS["gray_bg"]},
                                    border_bottom=f"1px solid {COLORS['gray_light']}",
                                ),
                                # Drivetrain row
                                rx.table.row(
                                    rx.table.row_header_cell("Drivetrain", font_weight="500", padding="12px 16px", color=COLORS["black"]),
                                    rx.table.cell(
                                        rx.text(
                                            State.comparison_car1_drive_type,
                                            text_align="center",
                                            color=COLORS["black"],
                                        ),
                                        padding="12px 16px",
                                        text_align="center",
                                    ),
                                    rx.table.cell(
                                        rx.text(
                                            State.comparison_car2_drive_type,
                                            text_align="center",
                                            color=COLORS["black"],
                                        ),
                                        padding="12px 16px",
                                        text_align="center",
                                    ),
                                    _hover={"bg": COLORS["gray_bg"]},
                                    border_bottom=f"1px solid {COLORS['gray_light']}",
                                ),
                                # Fuel type row
                                rx.table.row(
                                    rx.table.row_header_cell("Fuel Type", font_weight="500", padding="12px 16px", color=COLORS["black"]),
                                    rx.table.cell(
                                        rx.text(
                                            rx.cond(
                                                State.comparison_car1_fuel_type != "",
                                                State.comparison_car1_fuel_type.capitalize(),
                                                "—"
                                            ),
                                            text_align="center",
                                            color=COLORS["black"],
                                        ),
                                        padding="12px 16px",
                                        text_align="center",
                                    ),
                                    rx.table.cell(
                                        rx.text(
                                            rx.cond(
                                                State.comparison_car2_fuel_type != "",
                                                State.comparison_car2_fuel_type.capitalize(),
                                                "—"
                                            ),
                                            text_align="center",
                                            color=COLORS["black"],
                                        ),
                                        padding="12px 16px",
                                        text_align="center",
                                    ),
                                    _hover={"bg": COLORS["gray_bg"]},
                                    border_bottom=f"1px solid {COLORS['gray_light']}",
                                ),
                                # Feature rows
                                _create_feature_comparison_row("Heated Front Seats", State.comp1_has_heated_seats, State.comp2_has_heated_seats),
                                _create_feature_comparison_row("Ventilated Front Seats", State.comp1_has_ventilated_seats, State.comp2_has_ventilated_seats),
                                _create_feature_comparison_row("Leather Seats", State.comp1_has_leather_seats, State.comp2_has_leather_seats),
                                _create_feature_comparison_row("Heated Steering Wheel", State.comp1_has_heated_steering, State.comp2_has_heated_steering),
                                _create_feature_comparison_row("Blind Spot Monitor", State.comp1_has_blind_spot, State.comp2_has_blind_spot),
                                _create_feature_comparison_row("Lane Keep Assist", State.comp1_has_lane_keep, State.comp2_has_lane_keep),
                                _create_feature_comparison_row("Adaptive Cruise Control", State.comp1_has_adaptive_cruise, State.comp2_has_adaptive_cruise),
                                _create_feature_comparison_row("Power Liftgate/Trunk", State.comp1_has_power_liftgate, State.comp2_has_power_liftgate),
                                _create_feature_comparison_row("Wireless Apple CarPlay", State.comp1_has_wireless_carplay, State.comp2_has_wireless_carplay),
                                _create_feature_comparison_row("Wireless Android Auto", State.comp1_has_wireless_android, State.comp2_has_wireless_android),
                                _create_feature_comparison_row("Built-in Navigation", State.comp1_has_navigation, State.comp2_has_navigation),
                                _create_feature_comparison_row("Panoramic Roof", State.comp1_has_panoramic_roof, State.comp2_has_panoramic_roof),
                                _create_feature_comparison_row("Moonroof", State.comp1_has_moonroof, State.comp2_has_moonroof),
                            ),
                            width="100%",
                            border=f"1px solid {COLORS['gray_light']}",
                            border_radius="8px",
                        ),
                        width="100%",
                        overflow_x="auto",
                        max_height="calc(90vh - 500px)",
                        overflow_y="auto",
                        padding_right="4",
                    ),
                    # Footer buttons
                    rx.hstack(
                        rx.button(
                            "Back",
                            bg=COLORS["gray_100"],
                            color=COLORS["black"],
                            _hover={"bg": COLORS["gray_200"]},
                            on_click=State.back_to_recommendations,
                            padding_x="24",
                            padding_y="12",
                            border_radius="24px",
                            font_weight="500",
                        ),
                        rx.spacer(),
                        rx.button(
                            "Close",
                            bg=COLORS["gray_100"],
                            color=COLORS["black"],
                            _hover={"bg": COLORS["gray_200"]},
                            on_click=State.close_comparison_popup,
                            padding_x="24",
                            padding_y="12",
                            border_radius="24px",
                            font_weight="500",
                        ),
                        spacing="3",
                        width="100%",
                        margin_top="24",
                        padding_top="24",
                        border_top=f"1px solid {COLORS['gray_light']}",
                    ),
                    spacing="4",
                    width="100%",
                    align_items="stretch",
                ),
                bg=COLORS["white"],
                border_radius="24px",
                padding="40px",
                box_shadow="0 20px 60px rgba(0,0,0,0.3)",
                max_width="1040px",
                width="90%",
                max_height="90vh",
                position="relative",
                z_index="10000",
            ),
            position="fixed",
            top="0",
            left="0",
            width="100%",
            height="100%",
            display="flex",
            align_items="center",
            justify_content="center",
            z_index="9999",
        ),
    )


def recommendations_popup() -> rx.Component:
    """
    Redesigned recommendations popup modal with Toyota theme.
    Displays top 5 picks in card format with images, chips, and formatted data.
    """
    return rx.cond(
        State.show_recommendations_popup,
        rx.box(
            # Backdrop with blur effect
            rx.box(
                width="100%",
                height="100%",
                bg="rgba(0,0,0,0.5)",
                backdrop_filter="blur(4px)",
                position="absolute",
                top="0",
                left="0",
                on_click=State.close_recommendations_popup,
            ),
            # Modal container
            rx.box(
                rx.vstack(
                    # Header
                    rx.hstack(
                        rx.heading(
                            "Your Recommendations",
                            font_size="36px",
                            font_weight="700",
                            color=COLORS["gray_800"],
                            flex="1",
                        ),
                        rx.button(
                            "×",
                            font_size="28px",
                            color=COLORS["gray"],
                            bg="transparent",
                            _hover={"bg": COLORS["gray_100"]},
                            on_click=State.close_recommendations_popup,
                            padding="4px 12px",
                            border_radius="8px",
                        ),
                        spacing="4",
                        width="100%",
                        align_items="center",
                        margin_bottom="24",
                    ),
                    # Error callout if present
                    rx.cond(
                        State.recommendations_error != "",
                        error_callout(State.recommendations_error),
                    ),
                    # Recommendations list (scrollable)
                    rx.box(
                        rx.cond(
                            State.has_recommendations,
                            _render_recommendations_list(),
                            rx.text(
                                "No recommendations available.",
                                font_size="16px",
                                color=COLORS["gray"],
                                text_align="center",
                                padding="40px",
                            ),
                        ),
                        max_height="70vh",
                        overflow_y="auto",
                        width="100%",
                        padding_right="8",
                    ),
                    # Toolbar with action buttons
                    rx.hstack(
                        rx.button(
                            "Close",
                            bg=COLORS["gray_100"],
                            color=COLORS["gray_800"],
                            _hover={"bg": COLORS["gray_200"]},
                            on_click=State.close_recommendations_popup,
                            padding_x="24",
                            padding_y="12",
                            border_radius="24px",
                            font_weight="500",
                        ),
                        rx.spacer(),
                        rx.button(
                            "Copy",
                            bg=COLORS["gray_100"],
                            color=COLORS["gray_800"],
                            _hover={"bg": COLORS["gray_200"]},
                            on_click=State.copy_recommendations,
                            padding_x="24",
                            padding_y="12",
                            border_radius="24px",
                            font_weight="500",
                        ),
                        rx.button(
                            "Compare",
                            bg=rx.cond(State.can_compare, COLORS["red"], COLORS["gray_light"]),
                            color="white",
                            _hover=rx.cond(State.can_compare, {"bg": COLORS["red_dark"]}, {}),
                            on_click=State.open_comparison,
                            padding_x="24",
                            padding_y="12",
                            border_radius="24px",
                            font_weight="500",
                            disabled=rx.cond(State.can_compare, False, True),
                            cursor=rx.cond(State.can_compare, "pointer", "not-allowed"),
                        ),
                        spacing="3",
                        width="100%",
                        margin_top="24",
                        padding_top="24",
                        border_top=f"1px solid {COLORS['gray_light']}",
                    ),
                    spacing="4",
                    width="100%",
                    align_items="stretch",
                ),
                bg=COLORS["white"],
                border_radius="24px",
                padding="40px",
                box_shadow="0 20px 60px rgba(0,0,0,0.3)",
                max_width="900px",
                width="90%",
                max_height="90vh",
                position="relative",
                z_index="10000",
            ),
            position="fixed",
            top="0",
            left="0",
            width="100%",
            height="100%",
            display="flex",
            align_items="center",
            justify_content="center",
            z_index="9999",
        ),
    )


def payment_calculator_popup() -> rx.Component:
    """Payment calculator popup with toggle between financing and leasing."""
    return rx.cond(
        State.show_calculator_popup,
        rx.box(
            rx.box(width="100%", height="100%", bg="rgba(0,0,0,0.5)", backdrop_filter="blur(4px)", position="absolute", top="0", left="0", on_click=State.close_calculator_popup),
            rx.box(
                rx.vstack(
                    rx.hstack(rx.heading("Payment Calculator", font_size="30px", font_weight="700", color=COLORS["gray_800"], flex="1"),
                             rx.button("×", font_size="28px", color=COLORS["gray"], bg="transparent", _hover={"bg": COLORS["gray_100"]}, on_click=State.close_calculator_popup, padding="4px 12px", border_radius="8px"),
                             spacing="4", width="100%", align_items="center", margin_bottom="16"),
                    # Mode toggle
                    rx.hstack(
                        rx.button("Financing", 
                                 bg=rx.cond(State.calculator_mode == "financing", COLORS["red"], COLORS["gray_100"]),
                                 color=rx.cond(State.calculator_mode == "financing", "white", COLORS["black"]),
                                 _hover={"bg": rx.cond(State.calculator_mode == "financing", COLORS["red_dark"], COLORS["gray_200"])},
                                 on_click=State.toggle_calculator_mode,
                                 padding_x="24", padding_y="12", border_radius="8px", font_weight="600", flex="1"),
                        rx.button("Leasing",
                                 bg=rx.cond(State.calculator_mode == "leasing", COLORS["red"], COLORS["gray_100"]),
                                 color=rx.cond(State.calculator_mode == "leasing", "white", COLORS["black"]),
                                 _hover={"bg": rx.cond(State.calculator_mode == "leasing", COLORS["red_dark"], COLORS["gray_200"])},
                                 on_click=State.toggle_calculator_mode,
                                 padding_x="24", padding_y="12", border_radius="8px", font_weight="600", flex="1"),
                        spacing="8", width="100%", margin_bottom="24",
                    ),
                    rx.text(f"Vehicle: {State.calculator_trim_name}", font_size="18px", font_weight="600", color=COLORS["gray_800"], margin_bottom="8"),
                    rx.text(f"MSRP: ${State.calculator_msrp:,}", font_size="20px", font_weight="bold", color=COLORS["red"], margin_bottom="24"),
                    rx.vstack(
                        rx.vstack(rx.text(f"Credit Score: {State.credit_score}", font_size="16px", font_weight="600", color=COLORS["gray_800"], id="credit-display"),
                                 rx.slider(min=300, max=850, value=[State.credit_score], on_change=State.set_credit_score, width="100%", padding="8px 0", margin="8px 0"),
                                 rx.hstack(rx.text("300", font_size="12px", color=COLORS["gray"]), rx.spacer(), rx.text("850", font_size="12px", color=COLORS["gray"]), width="100%"),
                                 spacing="2", width="100%", margin_bottom="20"),
                        rx.cond(
                            State.calculator_mode == "financing",
                            rx.vstack(rx.text(f"Estimated APR: {State.calculator_apr:.1f}%", font_size="16px", font_weight="600", color=COLORS["red"], margin_bottom="8"),
                                     spacing="2", width="100%", margin_bottom="20"),
                        ),
                        rx.vstack(rx.text(rx.cond(State.calculator_mode == "financing", "Down Payment ($)", "Cash Down ($)"), font_size="16px", font_weight="600", color=COLORS["gray_800"]),
                                 rx.input(placeholder="Enter here", value="", on_change=State.set_down_payment, width="100%", padding="16px", border=f"1px solid {COLORS['gray_light']}", border_radius="8px", color=COLORS["black"], min_height="48px"),
                                 spacing="2", width="100%", margin_bottom="20"),
                        rx.vstack(rx.text("Trade-in Value ($)", font_size="16px", font_weight="600", color=COLORS["gray_800"]),
                                 rx.input(placeholder="Enter here", value="", on_change=State.set_trade_in_value, width="100%", padding="16px", border=f"1px solid {COLORS['gray_light']}", border_radius="8px", color=COLORS["black"], min_height="48px"),
                                 spacing="2", width="100%", margin_bottom="20"),
                        # Term length - different for financing vs leasing
                        rx.cond(
                            State.calculator_mode == "financing",
                            rx.vstack(rx.text("Loan Period (months)", font_size="16px", font_weight="600", color=COLORS["gray_800"]),
                                     rx.hstack(
                                         rx.button("12", on_click=lambda: State.set_loan_months("12"), bg=rx.cond(State.loan_months == 12, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.loan_months == 12, "white", COLORS["black"]), _hover={"bg": rx.cond(State.loan_months == 12, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                         rx.button("24", on_click=lambda: State.set_loan_months("24"), bg=rx.cond(State.loan_months == 24, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.loan_months == 24, "white", COLORS["black"]), _hover={"bg": rx.cond(State.loan_months == 24, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                         rx.button("36", on_click=lambda: State.set_loan_months("36"), bg=rx.cond(State.loan_months == 36, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.loan_months == 36, "white", COLORS["black"]), _hover={"bg": rx.cond(State.loan_months == 36, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                         rx.button("48", on_click=lambda: State.set_loan_months("48"), bg=rx.cond(State.loan_months == 48, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.loan_months == 48, "white", COLORS["black"]), _hover={"bg": rx.cond(State.loan_months == 48, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                         rx.button("60", on_click=lambda: State.set_loan_months("60"), bg=rx.cond(State.loan_months == 60, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.loan_months == 60, "white", COLORS["black"]), _hover={"bg": rx.cond(State.loan_months == 60, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                         rx.button("72", on_click=lambda: State.set_loan_months("72"), bg=rx.cond(State.loan_months == 72, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.loan_months == 72, "white", COLORS["black"]), _hover={"bg": rx.cond(State.loan_months == 72, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                         spacing="8", width="100%",
                                     ),
                                     spacing="2", width="100%", margin_bottom="20"),
                            rx.vstack(
                                rx.vstack(rx.text("Lease Term (months)", font_size="16px", font_weight="600", color=COLORS["gray_800"]),
                                         rx.hstack(
                                             rx.button("24", on_click=lambda: State.set_lease_months("24"), bg=rx.cond(State.lease_months == 24, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.lease_months == 24, "white", COLORS["black"]), _hover={"bg": rx.cond(State.lease_months == 24, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             rx.button("36", on_click=lambda: State.set_lease_months("36"), bg=rx.cond(State.lease_months == 36, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.lease_months == 36, "white", COLORS["black"]), _hover={"bg": rx.cond(State.lease_months == 36, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             rx.button("39", on_click=lambda: State.set_lease_months("39"), bg=rx.cond(State.lease_months == 39, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.lease_months == 39, "white", COLORS["black"]), _hover={"bg": rx.cond(State.lease_months == 39, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             rx.button("48", on_click=lambda: State.set_lease_months("48"), bg=rx.cond(State.lease_months == 48, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.lease_months == 48, "white", COLORS["black"]), _hover={"bg": rx.cond(State.lease_months == 48, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             rx.button("60", on_click=lambda: State.set_lease_months("60"), bg=rx.cond(State.lease_months == 60, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.lease_months == 60, "white", COLORS["black"]), _hover={"bg": rx.cond(State.lease_months == 60, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             spacing="8", width="100%",
                                         ),
                                         spacing="2", width="100%", margin_bottom="20"),
                                rx.vstack(rx.text("Annual Mileage", font_size="16px", font_weight="600", color=COLORS["gray_800"]),
                                         rx.hstack(
                                             rx.button("10,000", on_click=lambda: State.set_annual_mileage("10000"), bg=rx.cond(State.annual_mileage == 10000, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.annual_mileage == 10000, "white", COLORS["black"]), _hover={"bg": rx.cond(State.annual_mileage == 10000, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             rx.button("12,000", on_click=lambda: State.set_annual_mileage("12000"), bg=rx.cond(State.annual_mileage == 12000, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.annual_mileage == 12000, "white", COLORS["black"]), _hover={"bg": rx.cond(State.annual_mileage == 12000, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             rx.button("15,000", on_click=lambda: State.set_annual_mileage("15000"), bg=rx.cond(State.annual_mileage == 15000, COLORS["red"], COLORS["gray_100"]), color=rx.cond(State.annual_mileage == 15000, "white", COLORS["black"]), _hover={"bg": rx.cond(State.annual_mileage == 15000, COLORS["red_dark"], COLORS["gray_200"])}, padding_x="20", padding_y="12", border_radius="8px", font_weight="500", flex="1"),
                                             spacing="8", width="100%",
                                         ),
                                         spacing="2", width="100%", margin_bottom="20"),
                                spacing="0", width="100%",
                            ),
                        ),
                        # Show different info based on mode
                        rx.cond(
                            State.calculator_mode == "financing",
                            rx.box(rx.vstack(rx.text("Principal Amount", font_size="14px", color=COLORS["gray"]), rx.text(f"${State.calculator_principal:,}", font_size="24px", font_weight="bold", color=COLORS["gray_800"]), spacing="2"),
                                   width="100%", padding="20px", bg=COLORS["gray_bg"], border_radius="12px", margin_bottom="20"),
                            rx.box(rx.vstack(rx.text("Capitalized Cost", font_size="14px", color=COLORS["gray"]), rx.text(f"${State.calculator_principal:,}", font_size="24px", font_weight="bold", color=COLORS["gray_800"]), spacing="2"),
                                   width="100%", padding="20px", bg=COLORS["gray_bg"], border_radius="12px", margin_bottom="20"),
                        ),
                        rx.box(rx.vstack(rx.text(rx.cond(State.calculator_mode == "financing", "Estimated Monthly Payment", "Estimated Monthly Lease Payment"), font_size="18px", font_weight="600", color=COLORS["gray_800"]), rx.text(f"${State.calculator_monthly_payment:,.2f}", font_size="36px", font_weight="bold", color=COLORS["red"]), spacing="2"),
                               width="100%", padding="24px", bg=COLORS["red_chip_bg"], border=f"2px solid {COLORS['red']}", border_radius="12px", margin_bottom="20"),
                        spacing="4", width="100%", align_items="stretch"),
                    rx.button("Close", bg=COLORS["gray_100"], color=COLORS["black"], _hover={"bg": COLORS["gray_200"]}, on_click=State.close_calculator_popup, padding_x="24", padding_y="12", border_radius="24px", font_weight="500", width="100%"),
                    spacing="4", width="100%", align_items="stretch"),
                bg=COLORS["white"], border_radius="24px", padding="40px", box_shadow="0 20px 60px rgba(0,0,0,0.3)", max_width="600px", width="90%", max_height="90vh", position="relative", z_index="10000", overflow_y="auto"),
            position="fixed",
            top="0",
            left="0",
            width="100%",
            height="100%",
            display="flex",
            align_items="center",
            justify_content="center",
            z_index="9999",
        ),
    )


def info_popup() -> rx.Component:
    """Detailed info popup showing MPG, engine type, colors, packages, and features."""
    
    return rx.cond(
        State.show_info_popup,
        rx.box(
            # Backdrop
            rx.box(
                width="100%",
                height="100%",
                bg="rgba(0,0,0,0.5)",
                backdrop_filter="blur(4px)",
                position="absolute",
                top="0",
                left="0",
                on_click=State.close_info_popup,
            ),
            # Modal container
            rx.box(
                rx.vstack(
                    # Header with title and close button
                    rx.hstack(
                        rx.heading(
                            State.info_trim_name,
                            font_size="30px",
                            font_weight="700",
                            color=COLORS["gray_800"],
                            flex="1",
                        ),
                        rx.button(
                            "×",
                            font_size="28px",
                            color=COLORS["gray"],
                            bg="transparent",
                            _hover={"bg": COLORS["gray_100"]},
                            on_click=State.close_info_popup,
                            padding="4px 12px",
                            border_radius="8px",
                        ),
                        spacing="4",
                        width="100%",
                        align_items="center",
                        margin_bottom="24",
                    ),
                    # Image
                    rx.box(
                        rx.cond(
                            State.info_image != "",
                            rx.image(
                                src=State.info_image,
                                alt=State.info_trim_name,
                                width="100%",
                                height="100%",
                                object_fit="contain",
                            ),
                            rx.box(
                                rx.text("Image not available", color=COLORS["gray"], font_size="14px"),
                                width="100%",
                                height="100%",
                                bg=COLORS["gray_bg"],
                                display="flex",
                                align_items="center",
                                justify_content="center",
                            ),
                        ),
                        width="100%",
                        aspect_ratio="16/9",
                        bg=COLORS["gray_bg"],
                        border_radius="12px",
                        overflow="hidden",
                        margin_bottom="24",
                    ),
                    # Price
                    rx.text(
                        rx.cond(State.info_msrp > 0, f"${State.info_msrp:,}", "N/A"),
                        font_size="28px",
                        font_weight="bold",
                        color=COLORS["red"],
                        text_align="center",
                        margin_bottom="24",
                    ),
                    # Specifications grid
                    rx.vstack(
                        # MPG section
                        rx.box(
                            rx.vstack(
                                rx.heading("Fuel Economy", font_size="20px", font_weight="600", color=COLORS["gray_800"], margin_bottom="12"),
                                rx.hstack(
                                    rx.vstack(
                                        rx.text("City", font_size="14px", color=COLORS["gray"], margin_bottom="4"),
                                        rx.text(
                                            rx.cond(State.info_mpg_city > 0, f"{State.info_mpg_city} MPG", "N/A"),
                                            font_size="24px",
                                            font_weight="bold",
                                            color=COLORS["red"],
                                        ),
                                        align_items="center",
                                        spacing="2",
                                    ),
                                    rx.vstack(
                                        rx.text("Highway", font_size="14px", color=COLORS["gray"], margin_bottom="4"),
                                        rx.text(
                                            rx.cond(State.info_mpg_highway > 0, f"{State.info_mpg_highway} MPG", "N/A"),
                                            font_size="24px",
                                            font_weight="bold",
                                            color=COLORS["red"],
                                        ),
                                        align_items="center",
                                        spacing="2",
                                    ),
                                    rx.vstack(
                                        rx.text("Combined", font_size="14px", color=COLORS["gray"], margin_bottom="4"),
                                        rx.text(
                                            rx.cond(State.info_mpg_combined > 0, f"{State.info_mpg_combined} MPG", "N/A"),
                                            font_size="24px",
                                            font_weight="bold",
                                            color=COLORS["red"],
                                        ),
                                        align_items="center",
                                        spacing="2",
                                    ),
                                    spacing="6",
                                    width="100%",
                                    justify_content="space-around",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            width="100%",
                            padding="20px",
                            bg=COLORS["gray_bg"],
                            border_radius="12px",
                            margin_bottom="16",
                        ),
                        # Drive type and fuel type
                        rx.hstack(
                            rx.box(
                                rx.vstack(
                                    rx.text("Drivetrain", font_size="14px", color=COLORS["gray"], margin_bottom="4"),
                                    rx.text(
                                        State.info_drive_type,
                                        font_size="18px",
                                        font_weight="600",
                                        color=COLORS["black"],
                                    ),
                                    align_items="flex-start",
                                    spacing="2",
                                ),
                                flex="1",
                                padding="16px",
                                bg=COLORS["gray_bg"],
                                border_radius="12px",
                            ),
                            rx.box(
                                rx.vstack(
                                    rx.text("Fuel Type", font_size="14px", color=COLORS["gray"], margin_bottom="4"),
                                    rx.text(
                                        rx.cond(
                                            State.info_fuel_type != "",
                                            State.info_fuel_type.capitalize(),
                                            "N/A"
                                        ),
                                        font_size="18px",
                                        font_weight="600",
                                        color=COLORS["black"],
                                    ),
                                    align_items="flex-start",
                                    spacing="2",
                                ),
                                flex="1",
                                padding="16px",
                                bg=COLORS["gray_bg"],
                                border_radius="12px",
                                margin_left="12",
                            ),
                            spacing="4",
                            width="100%",
                            margin_bottom="16",
                        ),
                        # Colors section
                        rx.cond(
                            State.info_colors_count > 0,
                            rx.box(
                                rx.vstack(
                                    rx.heading("Available Colors", font_size="20px", font_weight="600", color=COLORS["gray_800"], margin_bottom="12"),
                                    rx.vstack(
                                        rx.cond(State.info_color1_name != "", 
                                            rx.hstack(
                                                rx.text(State.info_color1_name, font_size="15px", color=COLORS["black"], flex="1"),
                                                rx.cond(State.info_color1_extra_cost, rx.text("+$", font_size="14px", color=COLORS["red"], font_weight="500"), rx.text("")),
                                                spacing="2", width="100%", align_items="center", padding="8px 12px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}",
                                            )),
                                        rx.cond(State.info_color2_name != "",
                                            rx.hstack(
                                                rx.text(State.info_color2_name, font_size="15px", color=COLORS["black"], flex="1"),
                                                rx.cond(State.info_color2_extra_cost, rx.text("+$", font_size="14px", color=COLORS["red"], font_weight="500"), rx.text("")),
                                                spacing="2", width="100%", align_items="center", padding="8px 12px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}",
                                            )),
                                        rx.cond(State.info_color3_name != "",
                                            rx.hstack(
                                                rx.text(State.info_color3_name, font_size="15px", color=COLORS["black"], flex="1"),
                                                rx.cond(State.info_color3_extra_cost, rx.text("+$", font_size="14px", color=COLORS["red"], font_weight="500"), rx.text("")),
                                                spacing="2", width="100%", align_items="center", padding="8px 12px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}",
                                            )),
                                        rx.cond(State.info_color4_name != "",
                                            rx.hstack(
                                                rx.text(State.info_color4_name, font_size="15px", color=COLORS["black"], flex="1"),
                                                rx.cond(State.info_color4_extra_cost, rx.text("+$", font_size="14px", color=COLORS["red"], font_weight="500"), rx.text("")),
                                                spacing="2", width="100%", align_items="center", padding="8px 12px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}",
                                            )),
                                        rx.cond(State.info_color5_name != "",
                                            rx.hstack(
                                                rx.text(State.info_color5_name, font_size="15px", color=COLORS["black"], flex="1"),
                                                rx.cond(State.info_color5_extra_cost, rx.text("+$", font_size="14px", color=COLORS["red"], font_weight="500"), rx.text("")),
                                                spacing="2", width="100%", align_items="center", padding="8px 12px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}",
                                            )),
                                        spacing="8",
                                        width="100%",
                                    ),
                                    spacing="4",
                                    width="100%",
                                ),
                                width="100%",
                                padding="20px",
                                bg=COLORS["gray_bg"],
                                border_radius="12px",
                                margin_bottom="16",
                            ),
                        ),
                        # Packages section
                        rx.cond(
                            State.info_packages_count > 0,
                            rx.box(
                                rx.vstack(
                                    rx.heading("Available Packages", font_size="20px", font_weight="600", color=COLORS["gray_800"], margin_bottom="12"),
                                    rx.vstack(
                                        rx.cond(State.info_package1_name != "",
                                            rx.box(
                                                rx.text(State.info_package1_name, font_size="15px", color=COLORS["black"]),
                                                padding="12px 16px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}", width="100%",
                                            )),
                                        rx.cond(State.info_package2_name != "",
                                            rx.box(
                                                rx.text(State.info_package2_name, font_size="15px", color=COLORS["black"]),
                                                padding="12px 16px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}", width="100%",
                                            )),
                                        rx.cond(State.info_package3_name != "",
                                            rx.box(
                                                rx.text(State.info_package3_name, font_size="15px", color=COLORS["black"]),
                                                padding="12px 16px", bg=COLORS["white"], border_radius="8px", border=f"1px solid {COLORS['gray_light']}", width="100%",
                                            )),
                                        spacing="8",
                                        width="100%",
                                    ),
                                    spacing="4",
                                    width="100%",
                                ),
                                width="100%",
                                padding="20px",
                                bg=COLORS["gray_bg"],
                                border_radius="12px",
                                margin_bottom="16",
                            ),
                        ),
                        # Features section
                        rx.box(
                            rx.vstack(
                                rx.heading("Features", font_size="20px", font_weight="600", color=COLORS["gray_800"], margin_bottom="12"),
                                rx.box(
                                    rx.hstack(
                                        _create_feature_chip(State.info_feature1),
                                        _create_feature_chip(State.info_feature2),
                                        _create_feature_chip(State.info_feature3),
                                        _create_feature_chip(State.info_feature4),
                                        _create_feature_chip(State.info_feature5),
                                        _create_feature_chip(State.info_feature6),
                                        _create_feature_chip(State.info_feature7),
                                        _create_feature_chip(State.info_feature8),
                                        _create_feature_chip(State.info_feature9),
                                        _create_feature_chip(State.info_feature10),
                                        _create_feature_chip(State.info_feature11),
                                        _create_feature_chip(State.info_feature12),
                                        _create_feature_chip(State.info_feature13),
                                        _create_feature_chip(State.info_feature14),
                                        _create_feature_chip(State.info_feature15),
                                        _create_feature_chip(State.info_feature16),
                                        _create_feature_chip(State.info_feature17),
                                        _create_feature_chip(State.info_feature18),
                                        _create_feature_chip(State.info_feature19),
                                        _create_feature_chip(State.info_feature20),
                                        spacing="8",
                                        wrap="wrap",
                                        width="100%",
                                    ),
                                    width="100%",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            width="100%",
                            padding="20px",
                            bg=COLORS["gray_bg"],
                            border_radius="12px",
                            margin_bottom="16",
                        ),
                        spacing="4",
                        width="100%",
                        align_items="stretch",
                    ),
                    # Footer button
                    rx.hstack(
                        rx.button(
                            "Close",
                            bg=COLORS["gray_100"],
                            color=COLORS["black"],
                            _hover={"bg": COLORS["gray_200"]},
                            on_click=State.close_info_popup,
                            padding_x="24",
                            padding_y="12",
                            border_radius="24px",
                            font_weight="500",
                        ),
                        spacing="3",
                        width="100%",
                        justify_content="flex-end",
                        margin_top="24",
                        padding_top="24",
                        border_top=f"1px solid {COLORS['gray_light']}",
                    ),
                    spacing="4",
                    width="100%",
                    align_items="stretch",
                ),
                bg=COLORS["white"],
                border_radius="24px",
                padding="40px",
                box_shadow="0 20px 60px rgba(0,0,0,0.3)",
                max_width="800px",
                width="90%",
                max_height="90vh",
                position="relative",
                z_index="10000",
                overflow_y="auto",
            ),
            position="fixed",
            top="0",
            left="0",
            width="100%",
            height="100%",
            display="flex",
            align_items="center",
            justify_content="center",
            z_index="9999",
        ),
    )


# ========== Page Components ==========

def quiz_page() -> rx.Component:
    """
    Main quiz page component.
    Contains:
    - Navigation bar
    - Progress header
    - Loading and recommendations popups
    - Conditional question content based on current step
    - Navigation buttons (Back/Next)
    - Finance chatbot button and popup
    """
    return rx.vstack(
        navbar(),
        progress_header(),
        loading_popup(),
        recommendations_popup(),
        comparison_popup(),
        info_popup(),
        payment_calculator_popup(),
        finance_chat(),
        finance_chat_button(),
        rx.center(
            rx.vstack(
                rx.cond(
                    State.current_step == 1, question_1_content(),
                    rx.cond(
                        State.current_step == 2, question_2_content(),
                        rx.cond(
                            State.current_step == 3, question_3_content(),
                            rx.cond(
                                State.current_step == 4, question_4_content(),
                                rx.cond(State.current_step == 5, question_5_content(), question_1_content()),
                            ),
                        ),
                    ),
                ),
                rx.box(
                    rx.hstack(
                        rx.button("Back", variant="ghost", color=COLORS["gray"], _hover={"bg": COLORS["gray_bg"]}, padding_x="24", padding_y="12",
                                 on_click=State.go_back, disabled=rx.cond(State.current_step == 1, True, False)),
                        rx.spacer(),
                        rx.vstack(
                            rx.button("Next", bg=rx.cond(State.can_proceed, COLORS["red_light"], COLORS["gray_light"]), color="white",
                                     _hover=rx.cond(State.can_proceed, {"bg": COLORS["red_darker"]}, {}), padding_x="32", padding_y="12",
                                     border_radius="8px", on_click=State.validate_and_next, disabled=rx.cond(State.can_proceed, False, True),
                                     cursor=rx.cond(State.can_proceed, "pointer", "not-allowed")),
                            spacing="0", align_items="center",
                        ),
                        spacing="4", width="100%", align_items="center",
                    ),
                    position="sticky", bottom="0", bg="transparent", padding="24px", width="100%",
                ),
                spacing="6", width="100%", max_width="880px", padding_x="24", padding_y="40",
            ),
            width="100%", min_height="calc(100vh - 80px)",
        ),
        spacing="0", width="100%", min_height="100vh", align_items="stretch", bg=COLORS["white"],
    )


def index() -> rx.Component:
    """
    Homepage component.
    Contains navigation bar and hero section with call-to-action.
    """
    return rx.vstack(
        navbar(), 
        hero_section(), 
        finance_chat(),
        finance_chat_button(),
        spacing="0", 
        width="100%", 
        min_height="100vh", 
        align_items="stretch"
    )
