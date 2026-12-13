"""Frontend configuration, constants, and asset loading for AutoCare."""

from pathlib import Path
import streamlit as st

FRONTEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = FRONTEND_DIR.parent
ASSETS_DIR = FRONTEND_DIR / "assets"
STYLES_PATH = ASSETS_DIR / "styles.css"
LOGO_PATH = ASSETS_DIR / "logo.png"

APP_TITLE = "AutoCare"
APP_SUBTITLE = "Vehicle Service Management"
APP_PAGE_TITLE = "AutoCare – Vehicle Service Management"
APP_ICON = "🚗"
PAGE_LAYOUT = "wide"

FUEL_TYPES = ["PETROL", "DIESEL", "CNG", "ELECTRIC", "HYBRID", "OTHER"]
SERVICE_TYPES = [
    "General Service",
    "Repair",
    "Oil Change",
    "Engine Repair",
    "Brake Service",
    "Other",
]
ESTIMATE_STATUSES = ["DRAFT", "SENT", "APPROVED", "REJECTED", "REVISED"]
PAYMENT_METHODS = ["CASH", "UPI", "CARD", "BANK_TRANSFER", "OTHER"]
PAYMENT_STATUSES = ["SUCCESS", "PENDING", "FAILED", "REFUNDED"]
STOCK_MOVEMENT_TYPES = ["IN", "OUT", "ADJUSTMENT"]
USER_ROLES = ["STAFF", "ADMIN"]


def load_css() -> None:
    """Load global CSS from frontend/assets/styles.css if present."""
    if STYLES_PATH.is_file():
        css = STYLES_PATH.read_text(encoding="utf-8")
        if css.strip():
            st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
