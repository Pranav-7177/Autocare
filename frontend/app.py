"""Central Streamlit application entry point for AutoCare."""

from pathlib import Path
import sys

FRONTEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = FRONTEND_DIR.parent
for _path_str in (str(FRONTEND_DIR), str(PROJECT_ROOT)):
    while _path_str in sys.path:
        sys.path.remove(_path_str)
sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image
import streamlit as st

from frontend.components.sidebar import (
    build_navigation_pages,
    render_db_status_sidebar,
    render_db_unavailable_banner,
    render_sidebar_account,
    render_sidebar_branding,
    render_sidebar_navigation,
)
from frontend.config import APP_ICON, APP_PAGE_TITLE, LOGO_PATH, PAGE_LAYOUT, load_css
from frontend.pages import (
    assignments,
    billing,
    customers,
    dashboard,
    estimates,
    inspections,
    inventory,
    job_cards,
    login,
    mechanics,
    reports,
    service_history,
    users,
    vehicles,
)
from frontend.utils.session import (
    ensure_database_connection,
    get_current_user,
    init_session_state,
    register_navigation_pages,
)
from utils.auth import is_admin

_page_icon = Image.open(LOGO_PATH) if LOGO_PATH.is_file() else APP_ICON

st.set_page_config(
    page_title=APP_PAGE_TITLE,
    page_icon=_page_icon,
    layout=PAGE_LAYOUT,
)

load_css()
init_session_state()

render_sidebar_branding()
db_status = ensure_database_connection()
current_user = get_current_user()

if not db_status.get("connected"):
    current_page = st.navigation(
        [st.Page(lambda: render_db_unavailable_banner(db_status), title="Database Unavailable", url_path="autocare_db_error")],
        position="hidden",
    )
    render_db_status_sidebar(db_status)
elif not current_user:
    current_page = st.navigation(
        [st.Page(login.render, title="Sign In", url_path="autocare_login")],
        position="hidden",
    )
    render_db_status_sidebar(db_status)
else:
    page_specs = [
        ("Dashboard", "🏠", "autocare_dashboard", dashboard.render),
        ("Customers", "👥", "autocare_customers", customers.render),
        ("Vehicles", "🚗", "autocare_vehicles", vehicles.render),
        ("Job Cards", "📝", "autocare_job_cards", job_cards.render),
        ("Mechanics", "🔧", "autocare_mechanics", mechanics.render),
        ("Assignments", "🛠️", "autocare_assignments", assignments.render),
        ("Inspections", "🔍", "autocare_inspection", inspections.render),
        ("Estimates", "💰", "autocare_estimates", estimates.render),
        ("Inventory", "📦", "autocare_inventory", inventory.render),
        ("Billing & Invoices", "🧾", "autocare_invoices", billing.render),
        ("Service History", "📜", "autocare_service_history", service_history.render),
        ("Reports", "📊", "autocare_reports", reports.render),
    ]
    if is_admin(current_user):
        page_specs.append(("User Management", "🔐", "autocare_users", users.render))

    nav_pages = build_navigation_pages(page_specs)
    register_navigation_pages({spec[2]: page for spec, page in zip(page_specs, nav_pages)})
    current_page = st.navigation(nav_pages, position="hidden")

    render_sidebar_navigation(nav_pages)
    render_sidebar_account(current_user)
    render_db_status_sidebar(db_status)

current_page.run()
