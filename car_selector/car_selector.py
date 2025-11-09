"""
Car Selector Application - Main Entry Point

This module initializes the Reflex application and registers all routes.
The app provides a quiz-based car recommendation system for Toyota vehicles.
"""
import reflex as rx
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

from .pages import index, quiz_page

# Initialize the Reflex app with custom font styling
app = rx.App(style={"font_family": "Inter, -apple-system, SF Pro Display, system-ui, sans-serif"})

# Register application routes
app.add_page(index, route="/", title="Car Selector")  # Homepage
app.add_page(quiz_page, route="/quiz", title="Car Quiz")  # Quiz page
