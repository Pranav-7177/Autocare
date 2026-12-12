import streamlit as st

st.set_page_config(
    page_title="AutoCare",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 AutoCare")
st.subheader("Vehicle Service Centre Management")

st.sidebar.title("AutoCare Menu")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Customers",
        "Vehicles",
        "Job Cards",
        "Mechanics",
        "Inventory",
        "Invoices",
        "Reports"
    ]
)

if page == "Dashboard":
    st.title("Dashboard")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Customers", 0)
    c2.metric("Vehicles", 0)
    c3.metric("Active Jobs", 0)
    c4.metric("Completed Jobs", 0)

elif page == "Customers":
    st.title("Customer Management")

elif page == "Vehicles":
    st.title("Vehicle Management")

elif page == "Job Cards":
    st.title("Job Card Management")

elif page == "Mechanics":
    st.title("Mechanic Management")

elif page == "Inventory":
    st.title("Spare Parts Inventory")

elif page == "Invoices":
    st.title("Billing & Invoices")

elif page == "Reports":
    st.title("Service Reports")
