"""
Real Estate Terminal
Macro-Level Region Stats with Optional Micro-Level Property Analysis
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import json
import os
from typing import Dict, Tuple, Optional

# Page configuration
st.set_page_config(
    page_title="Real Estate Terminal",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# RentCast API endpoints
RENTCAST_API_BASE = "https://api.rentcast.io/v1"
PROPERTIES_ENDPOINT = f"{RENTCAST_API_BASE}/properties"
AVM_VALUE_ENDPOINT = f"{RENTCAST_API_BASE}/avm/value"

# National average for comparison
NATIONAL_AVERAGE_GROWTH = 1.2


def load_market_data() -> Dict[str, Dict[str, float]]:
    """
    Load market data from markets.json file.
    
    Returns:
        Dictionary with city names as keys and market stats as values
    """
    try:
        with open("markets.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("⚠️ markets.json file not found. Please ensure it exists in the project root.")
        return {}
    except json.JSONDecodeError:
        st.error("⚠️ Error parsing markets.json. Please check the file format.")
        return {}


def get_market_grade(stats: Dict[str, float]) -> Tuple[str, str]:
    """
    Calculate market grade (A-F) based on population and job growth.
    
    A (Elite): Pop Growth > 2% AND Job Growth > 2.5%
    B (Strong): Pop Growth 1-2% AND Job Growth 1.5-2.5%
    C (Stable): Pop Growth 0-1% OR Job Growth 1-1.5%
    D/F (Avoid): Negative growth in either category
    
    Args:
        stats: Dictionary with 'pop_growth' and 'job_growth' keys
        
    Returns:
        Tuple of (grade, description) where grade is "A", "B", "C", "D", or "F"
    """
    pop_growth = stats.get("pop_growth", 0)
    job_growth = stats.get("job_growth", 0)
    
    # Check for negative growth (D/F - Avoid)
    if pop_growth < 0 or job_growth < 0:
        if pop_growth < 0 and job_growth < 0:
            return "F", "Avoid - Both metrics declining"
        return "D", "Avoid - One metric declining"
    
    # A (Elite): Pop Growth > 2% AND Job Growth > 2.5%
    if pop_growth > 2.0 and job_growth > 2.5:
        return "A", "Elite - Exceptional growth in both metrics"
    
    # B (Strong): Pop Growth 1-2% AND Job Growth 1.5-2.5%
    if 1.0 <= pop_growth <= 2.0 and 1.5 <= job_growth <= 2.5:
        return "B", "Strong - Solid growth in both metrics"
    
    # C (Stable): Pop Growth 0-1% OR Job Growth 1-1.5%
    if (0 <= pop_growth <= 1.0) or (1.0 <= job_growth <= 1.5):
        return "C", "Stable - Moderate growth"
    
    # Edge cases that don't fit cleanly into categories
    if pop_growth > 2.0 and job_growth <= 2.5:
        return "B", "Strong - High population growth"
    if pop_growth <= 2.0 and job_growth > 2.5:
        return "B", "Strong - High job growth"
    
    # Default to C for any remaining cases
    return "C", "Stable - Moderate growth"


def get_grade_color(grade: str) -> str:
    """
    Get color for market grade display.
    
    Args:
        grade: Market grade (A, B, C, D, F)
        
    Returns:
        Color string for Streamlit metric display
    """
    color_map = {
        "A": "normal",  # Green
        "B": "normal",  # Green
        "C": "off",     # Yellow/Gray
        "D": "inverse", # Red
        "F": "inverse"  # Red
    }
    return color_map.get(grade, "off")


def calculate_cap_rate(
    monthly_rent: float,
    property_value: float,
    vacancy_rate: float,
    maintenance_capex: float
) -> float:
    """
    Calculate cap rate with stress testing adjustments.
    
    Args:
        monthly_rent: Estimated monthly rent
        property_value: Property value/AVM
        vacancy_rate: Vacancy rate as percentage (e.g., 8.0 for 8%)
        maintenance_capex: Maintenance and CapEx as percentage (e.g., 10.0 for 10%)
        
    Returns:
        Cap rate as a percentage (e.g., 6.5 for 6.5%)
    """
    stress_test_decimal = (vacancy_rate + maintenance_capex) / 100
    annual_rent = monthly_rent * 12
    net_operating_income = annual_rent * (1 - stress_test_decimal)
    cap_rate = (net_operating_income / property_value) * 100
    return cap_rate


def fetch_rentcast_property_data(api_key: str, address: str) -> Optional[Dict]:
    """
    Fetch property data from RentCast API.
    
    Args:
        api_key: RentCast API key
        address: Property address
        
    Returns:
        Property data dictionary or None if error
    """
    headers = {
        "X-Api-Key": api_key,
        "accept": "application/json"
    }
    
    params = {"address": address}
    
    try:
        response = requests.get(PROPERTIES_ENDPOINT, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return None  # Address not found
        st.error(f"Error fetching property data: {str(e)}")
        return None
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching property data: {str(e)}")
        return None


def fetch_rentcast_avm_value(api_key: str, address: str) -> Optional[Dict]:
    """
    Fetch AVM (Automated Valuation Model) value from RentCast API.
    
    Args:
        api_key: RentCast API key
        address: Property address
        
    Returns:
        AVM value data dictionary or None if error
    """
    headers = {
        "X-Api-Key": api_key,
        "accept": "application/json"
    }
    
    params = {"address": address}
    
    try:
        response = requests.get(AVM_VALUE_ENDPOINT, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return None  # Address not found
        st.error(f"Error fetching AVM value: {str(e)}")
        return None
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching AVM value: {str(e)}")
        return None


def create_growth_comparison_chart(city_name: str, pop_growth: float, job_growth: float):
    """
    Create a bar chart comparing city growth metrics against national average.
    
    Args:
        city_name: Name of the city
        pop_growth: Population growth percentage
        job_growth: Job growth percentage
    """
    data = {
        "Metric": [
            "Population Growth", 
            "Job Growth", 
            "Population Growth", 
            "Job Growth"
        ],
        "Value": [
            pop_growth, 
            job_growth, 
            NATIONAL_AVERAGE_GROWTH, 
            NATIONAL_AVERAGE_GROWTH
        ],
        "Category": [
            city_name, 
            city_name, 
            "National Average", 
            "National Average"
        ]
    }
    
    df = pd.DataFrame(data)
    
    fig = px.bar(
        df,
        x="Metric",
        y="Value",
        color="Category",
        title=f"{city_name} Growth vs National Average ({NATIONAL_AVERAGE_GROWTH}%)",
        labels={"Value": "Growth (%)"},
        color_discrete_map={
            city_name: "#1f77b4",
            "National Average": "#ff7f0e"
        },
        barmode="group"
    )
    
    fig.add_hline(
        y=NATIONAL_AVERAGE_GROWTH,
        line_dash="dash",
        line_color="red",
        annotation_text=f"National Average ({NATIONAL_AVERAGE_GROWTH}%)"
    )
    
    fig.update_layout(
        showlegend=True,
        height=400,
        yaxis_title="Growth (%)"
    )
    
    st.plotly_chart(fig, use_container_width=True)


def main():
    """Main application function."""
    
    st.title("🏠 Real Estate Terminal")
    st.markdown("**Macro-Level Region Stats** with Optional Micro-Level Property Analysis")
    
    # Load market data
    market_data = load_market_data()
    
    if not market_data:
        st.warning("⚠️ No market data available. Please check markets.json file.")
        return
    
    # Load API key from secrets
    api_key = None
    try:
        if hasattr(st, "secrets") and "RENTCAST_API_KEY" in st.secrets:
            api_key = st.secrets["RENTCAST_API_KEY"]
    except Exception:
        pass
    
    # Sidebar configuration
    with st.sidebar:
        st.header("Configuration")
        
        # Region selection dropdown
        regions = list(market_data.keys())
        selected_region = st.selectbox(
            "Select Region",
            options=regions,
            index=0 if regions else None,
            help="Choose a region to view market statistics"
        )
        
        st.divider()
        
        # Financial Assumptions (collapsed expander)
        with st.expander("💰 Financial Assumptions & Stress Test", expanded=False):
            vacancy_rate = st.slider(
                "Vacancy Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=8.0,
                step=0.5,
                help="Expected vacancy rate as a percentage",
                key="vacancy_rate"
            )
            
            maintenance_capex = st.slider(
                "Maintenance & CapEx (%)",
                min_value=0.0,
                max_value=30.0,
                value=10.0,
                step=0.5,
                help="Expected maintenance and capital expenditures as a percentage",
                key="maintenance_capex"
            )
        
        st.divider()
        
        # Micro-Level Property Analysis Section
        st.subheader("🔍 Analyze a Specific Property")
        st.caption("Optional: Enter an address for detailed property analysis")
        
        property_address = st.text_input(
            "Property Address",
            placeholder="e.g., 123 Main St, Austin, TX 78701",
            help="Enter the full property address to analyze",
            key="property_address"
        )
    
    # Main content area - Macro-Level Interface (Default View)
    if selected_region and selected_region in market_data:
        region_stats = market_data[selected_region]
        pop_growth = region_stats.get("pop_growth", 0)
        job_growth = region_stats.get("job_growth", 0)
        
        # Calculate market grade
        grade, grade_description = get_market_grade(region_stats)
        grade_color = get_grade_color(grade)
        
        # Market Snapshot Section
        st.header(f"📊 Market Snapshot: {selected_region}")
        
        # 3 Big Metric Cards
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Market Grade",
                grade,
                delta=grade_description,
                delta_color=grade_color
            )
        
        with col2:
            st.metric(
                "Annual Pop Growth %",
                f"{pop_growth:.1f}%",
                delta=f"{pop_growth - NATIONAL_AVERAGE_GROWTH:+.1f}% vs National Avg"
            )
        
        with col3:
            st.metric(
                "Annual Job Growth %",
                f"{job_growth:.1f}%",
                delta=f"{job_growth - NATIONAL_AVERAGE_GROWTH:+.1f}% vs National Avg"
            )
        
        st.divider()
        
        # Bar chart comparing city growth against national average
        create_growth_comparison_chart(selected_region, pop_growth, job_growth)
        
        # Text summary
        employment_trend = "High" if job_growth > NATIONAL_AVERAGE_GROWTH else "Low"
        st.info(f"""
        **Market Summary:** This market is ranked **{grade}** due to **{employment_trend}** employment trends. 
        Population growth is at {pop_growth:.1f}% and job growth is at {job_growth:.1f}%, 
        compared to the national average of {NATIONAL_AVERAGE_GROWTH}%.
        """)
        
        # Micro-Level Interface (Optional Deep Dive)
        st.divider()
        st.header("🏡 Analyze a Specific Property")
        
        if property_address:
            if not api_key:
                st.error("⚠️ Please configure your RentCast API Key in .streamlit/secrets.toml file")
                st.info("Add your API key to `.streamlit/secrets.toml` in the format: `RENTCAST_API_KEY=\"your-api-key-here\"`")
            else:
                # Show loading state
                with st.spinner("Fetching property data from RentCast API..."):
                    property_data = fetch_rentcast_property_data(api_key, property_address)
                    avm_data = fetch_rentcast_avm_value(api_key, property_address)
                
                if not property_data or not avm_data:
                    st.warning("⚠️ Address not found or unable to retrieve property data. Please verify the address and try again.")
                else:
                    try:
                        # Extract property information
                        monthly_rent = property_data.get("rent", 0)
                        beds = property_data.get("bedrooms", 0)
                        baths = property_data.get("bathrooms", 0)
                        sqft = property_data.get("propertySize", 0)
                        year_built = property_data.get("yearBuilt", 0)
                        property_value = avm_data.get("price", 0)
                        
                        if monthly_rent == 0 or property_value == 0:
                            st.warning("⚠️ Missing critical data (rent or property value). Unable to calculate metrics.")
                        else:
                            # Get financial assumptions from sidebar (defaults if not set)
                            vacancy_rate = st.session_state.get("vacancy_rate", 8.0)
                            maintenance_capex = st.session_state.get("maintenance_capex", 10.0)
                            
                            # Calculate cap rate
                            cap_rate = calculate_cap_rate(monthly_rent, property_value, vacancy_rate, maintenance_capex)
                            
                            # Property vs Market comparison table
                            st.subheader("Property vs. Market Comparison")
                            
                            comparison_data = {
                                "Metric": [
                                    "Property Value",
                                    "Monthly Rent",
                                    "Annual Rent",
                                    "Property Size (sqft)",
                                    "Year Built",
                                    "Cap Rate (with stress test)",
                                    "Market Grade",
                                    "Market Pop Growth",
                                    "Market Job Growth"
                                ],
                                "Property Value": [
                                    f"${property_value:,.0f}",
                                    f"${monthly_rent:,.0f}",
                                    f"${monthly_rent * 12:,.0f}",
                                    f"{sqft:,}" if sqft > 0 else "N/A",
                                    str(year_built) if year_built > 0 else "N/A",
                                    f"{cap_rate:.2f}%",
                                    grade,
                                    f"{pop_growth:.1f}%",
                                    f"{job_growth:.1f}%"
                                ]
                            }
                            
                            comparison_df = pd.DataFrame(comparison_data)
                            st.dataframe(comparison_df, use_container_width=True, hide_index=True)
                            
                            # Additional property details
                            st.subheader("Property Details")
                            col1, col2, col3, col4 = st.columns(4)
                            
                            with col1:
                                st.metric("Bedrooms", beds if beds > 0 else "N/A")
                            with col2:
                                st.metric("Bathrooms", baths if baths > 0 else "N/A")
                            with col3:
                                st.metric("Square Feet", f"{sqft:,}" if sqft > 0 else "N/A")
                            with col4:
                                st.metric("Year Built", year_built if year_built > 0 else "N/A")
                            
                            # Financial summary
                            st.info(f"""
                            **Financial Summary:**
                            - **Property Value:** ${property_value:,.0f}
                            - **Monthly Rent:** ${monthly_rent:,.0f}
                            - **Annual Rent:** ${monthly_rent * 12:,.0f}
                            - **Cap Rate (after {vacancy_rate + maintenance_capex:.1f}% stress test):** {cap_rate:.2f}%
                            - **Stress Test Applied:** {vacancy_rate}% vacancy + {maintenance_capex}% maintenance/CapEx
                            """)
                    
                    except Exception as e:
                        st.error(f"❌ Error processing property data: {str(e)}")
                        st.exception(e)
        else:
            st.info("👆 Enter a property address above to analyze a specific property against this market.")
    
    else:
        st.warning("⚠️ Please select a region from the sidebar to view market statistics.")


if __name__ == "__main__":
    main()
