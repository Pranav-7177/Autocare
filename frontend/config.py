"""Frontend configuration, constants, and asset loading for AutoCare."""

from pathlib import Path
from PIL import Image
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


@st.cache_resource(show_spinner=False)
def load_page_icon():
    """Load and cache the browser tab logo image once per server process."""
    if LOGO_PATH.is_file():
        return Image.open(LOGO_PATH)
    return APP_ICON


@st.cache_data(show_spinner=False)
def _read_css_text(styles_path: str) -> str:
    path = Path(styles_path)
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return ""


def load_css() -> None:
    """Load global CSS from frontend/assets/styles.css using cached file read."""
    css = _read_css_text(str(STYLES_PATH))
    if css.strip():
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
