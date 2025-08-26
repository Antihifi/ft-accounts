# Fever Tree Account Management - Native Web App
# File: streamlit_app.py

import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import json
import math
import itertools
from datetime import datetime
import requests
from typing import List, Tuple, Dict
import io

# Page config for mobile optimization
st.set_page_config(
    page_title="Fever Tree Account Manager",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed"  # Better for mobile
)

# Custom CSS for mobile optimization
st.markdown("""
<style>
/* Mobile-first responsive design */
.main > div {
    padding-top: 1rem;
}

/* Mobile-optimized buttons */
.stButton > button {
    width: 100%;
    height: 3rem;
    font-size: 1.1rem;
    border-radius: 0.5rem;
    margin: 0.25rem 0;
}

/* Better mobile spacing */
.stSelectbox, .stMultiselect, .stTextInput, .stTextArea {
    margin-bottom: 1rem;
}

/* Mobile-friendly headers */
h1, h2, h3 {
    text-align: center;
}

/* Card-like containers for mobile */
.metric-card {
    background: white;
    padding: 1rem;
    border-radius: 0.5rem;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    margin: 0.5rem 0;
}

/* Mobile-optimized columns */
@media (max-width: 768px) {
    .stColumns > div {
        min-width: 100% !important;
        flex: 1 1 100% !important;
    }
}

/* Better mobile map */
iframe {
    width: 100% !important;
    height: 400px !important;
    border-radius: 0.5rem;
}

/* Loading spinner */
.stSpinner {
    text-align: center;
}

/* Success/error messages */
.stAlert {
    border-radius: 0.5rem;
    margin: 1rem 0;
}
</style>
""", unsafe_allow_html=True)

# Restaurant data
RESTAURANT_LOCATIONS = {
    "Oscar Wilde": {"address": "45 W 27TH ST, NEW YORK, NY", "lat": 40.745182, "lng": -73.988176},
    "Frenchette": {"address": "241 W BROADWAY, NEW YORK, NY", "lat": 40.721419, "lng": -74.005711},
    "Cafe Altro Paradiso": {"address": "234 SPRING ST, NEW YORK, NY", "lat": 40.724671, "lng": -74.005539},
    "Chinese Tuxedo": {"address": "5 DOYERS ST, NEW YORK, NY", "lat": 40.714608, "lng": -73.999042},
    "Foursome": {"address": "9 JONES ST, NEW YORK, NY", "lat": 40.728985, "lng": -74.000374},
    "Porter House Bar & Grill": {"address": "10 COLUMBUS CIR STE 4, NEW YORK, NY", "lat": 40.768731, "lng": -73.983526},
    "The Tyger": {"address": "1 HOWARD ST, NEW YORK, NY", "lat": 40.719537, "lng": -74.002622},
    "Massara": {"address": "913 BROADWAY, NEW YORK, NY", "lat": 40.740467, "lng": -73.990089},
    "Le Pavillon": {"address": "1 VANDERBILT AVE, NEW YORK, NY", "lat": 40.753182, "lng": -73.978674},
    "Rezdora": {"address": "27 E 20TH ST, NEW YORK, NY", "lat": 40.738895, "lng": -73.989021},
    "Pastis": {"address": "52 GANSEVOORT ST STE 16, NEW YORK, NY", "lat": 40.739441, "lng": -74.008972},
    "Lola Taverna": {"address": "210 6TH AVE, NEW YORK, NY", "lat": 40.728985, "lng": -73.999329},
    "Ana Bar & Eatery": {"address": "20 HUDSON YARDS UNIT 207A, NEW YORK, NY", "lat": 40.754932, "lng": -74.001384},
    "Port Said": {"address": "350 HUDSON ST, NEW YORK, NY", "lat": 40.728408, "lng": -74.008659},
    "Point Seven": {"address": "200 PARK AVE, NEW YORK, NY", "lat": 40.753182, "lng": -73.977624},
    "ROKC": {"address": "3452 BROADWAY, NEW YORK, NY", "lat": 40.827751, "lng": -73.942627},
    "Lantica Pizzeria Da Michele": {"address": "81 GREENWICH AVE, NEW YORK, NY", "lat": 40.735657, "lng": -74.002622},
    "Rafs": {"address": "290 ELIZABETH ST, NEW YORK, NY", "lat": 40.722789, "lng": -73.993683},
    "Forgione": {"address": "30 HUDSON ST, NEW YORK, NY", "lat": 40.718391, "lng": -74.008659}
}

# Initialize session state
def init_session_state():
    if 'accounts' not in st.session_state:
        st.session_state.accounts = {}
        for name, location in RESTAURANT_LOCATIONS.items():
            st.session_state.accounts[name] = {
                'Account Name': name,
                'Account Address': location['address'],
                'Contact Name': '',
                'Contact Phone': '',
                'Notes': '',
                'Ordering from': 'Manhattan Beer',
                'Visited': False,
                'latitude': location['lat'],
                'longitude': location['lng']
            }
    
    if 'selected_accounts' not in st.session_state:
        st.session_state.selected_accounts = []
    
    if 'optimized_route' not in st.session_state:
        st.session_state.optimized_route = None
    
    if 'transport_mode' not in st.session_state:
        st.session_state.transport_mode = 'driving'

# Utility functions
def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two points in km"""
    R = 6371
    lat1, lng1, lat2, lng2 = map(math.radians, [lat1, lng1, lat2, lng2])
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

def solve_tsp_optimal(locations: List[str], accounts_data: dict) -> Tuple[List[str], float]:
    """Solve TSP optimally for small routes"""
    if len(locations) <= 1:
        return locations, 0
    if len(locations) > 8:
        return solve_tsp_nearest_neighbor(locations, accounts_data)
    
    distances = {}
    for i, loc1 in enumerate(locations):
        for j, loc2 in enumerate(locations):
            if i != j:
                data1 = accounts_data[loc1]
                data2 = accounts_data[loc2]
                distance = haversine_distance(
                    data1['latitude'], data1['longitude'],
                    data2['latitude'], data2['longitude']
                )
                distances[(loc1, loc2)] = distance
    
    start = locations[0]
    remaining = locations[1:]
    best_route = None
    best_distance = float('inf')
    
    for perm in itertools.permutations(remaining):
        route = [start] + list(perm)
        distance = sum(distances.get((route[i], route[i+1]), 0) for i in range(len(route)-1))
        if distance < best_distance:
            best_distance = distance
            best_route = route
    
    return best_route or locations, best_distance

def solve_tsp_nearest_neighbor(locations: List[str], accounts_data: dict) -> Tuple[List[str], float]:
    """Solve TSP using nearest neighbor"""
    if len(locations) <= 1:
        return locations, 0
    
    distances = {}
    for i, loc1 in enumerate(locations):
        for j, loc2 in enumerate(locations):
            if i != j:
                data1 = accounts_data[loc1]
                data2 = accounts_data[loc2]
                distance = haversine_distance(
                    data1['latitude'], data1['longitude'],
                    data2['latitude'], data2['longitude']
                )
                distances[(loc1, loc2)] = distance
    
    current = locations[0]
    route = [current]
    unvisited = set(locations) - {current}
    total_distance = 0
    
    while unvisited:
        nearest = min(unvisited, key=lambda x: distances.get((current, x), float('inf')))
        total_distance += distances.get((current, nearest), 0)
        route.append(nearest)
        current = nearest
        unvisited.remove(nearest)
    
    return route, total_distance

def create_map(accounts_data: dict, selected_accounts: list = None, route_order: list = None):
    """Create Folium map with accounts"""
    m = folium.Map(
        location=[40.7589, -73.9851],
        zoom_start=12,
        tiles='OpenStreetMap'
    )
    
    # Add route if provided
    if route_order and len(route_order) > 1:
        colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred']
        
        # Add route lines
        for i in range(len(route_order) - 1):
            start_data = accounts_data[route_order[i]]
            end_data = accounts_data[route_order[i + 1]]
            
            folium.PolyLine(
                [(start_data['latitude'], start_data['longitude']),
                 (end_data['latitude'], end_data['longitude'])],
                color=colors[i % len(colors)],
                weight=4,
                opacity=0.8
            ).add_to(m)
        
        # Add numbered markers for route
        for i, name in enumerate(route_order):
            data = accounts_data[name]
            
            # Custom numbered marker
            marker_html = f"""
            <div style="
                background-color: #007bff;
                color: white;
                border-radius: 50%;
                width: 30px;
                height: 30px;
                text-align: center;
                line-height: 30px;
                font-weight: bold;
                font-size: 14px;
                border: 2px solid white;
                box-shadow: 0 2px 4px rgba(0,0,0,0.3);
            ">
                {i + 1}
            </div>
            """
            
            folium.Marker(
                [data['latitude'], data['longitude']],
                popup=f"<b>Stop #{i+1}: {name}</b><br>{data['Account Address']}",
                tooltip=f"Stop #{i+1}: {name}",
                icon=folium.DivIcon(html=marker_html, icon_size=(30, 30), icon_anchor=(15, 15))
            ).add_to(m)
    
    else:
        # Regular markers
        for name, data in accounts_data.items():
            is_selected = selected_accounts and name in selected_accounts
            is_visited = data['Visited']
            
            # Determine marker color and icon
            if is_selected:
                color = 'green'
                icon = 'check'
            elif is_visited:
                color = 'blue'
                icon = 'star'
            else:
                color = 'red'
                icon = 'home'
            
            popup_html = f"""
            <div style='width: 250px; font-family: Arial, sans-serif;'>
                <h4 style='color: #007bff; margin-bottom: 10px;'>{name}</h4>
                <p><strong>Address:</strong> {data['Account Address']}</p>
                <p><strong>Contact:</strong> {data['Contact Name'] or 'Not set'}</p>
                <p><strong>Phone:</strong> {data['Contact Phone'] or 'Not set'}</p>
                <p><strong>Ordering from:</strong> {data['Ordering from']}</p>
                <p><strong>Visited:</strong> {'Yes' if is_visited else 'No'}</p>
                {f"<p><strong>Notes:</strong> {data['Notes'][:100]}...</p>" if data['Notes'] else ""}
            </div>
            """
            
            folium.Marker(
                [data['latitude'], data['longitude']],
                popup=folium.Popup(popup_html, max_width=270),
                tooltip=name,
                icon=folium.Icon(color=color, icon=icon, prefix='fa')
            ).add_to(m)
    
    return m

def generate_google_maps_url(route_order: list, accounts_data: dict, transport_mode: str) -> str:
    """Generate Google Maps URL for navigation"""
    if not route_order or len(route_order) < 2:
        return ""
    
    waypoints = []
    for account_name in route_order:
        data = accounts_data[account_name]
        waypoints.append(f"{data['latitude']},{data['longitude']}")
    
    base_url = "https://www.google.com/maps/dir/" + "/".join(waypoints)
    if transport_mode == 'driving':
        return base_url + "/@40.7589,-73.9851,13z/data=!3m1!4b1!4m2!4m1!3e0"
    else:
        return base_url + "/@40.7589,-73.9851,13z/data=!3m1!4b1!4m2!4m1!3e3"

# Main App
def main():
    init_session_state()
    
    # Header
    st.markdown("""
    <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                color: white; padding: 2rem; border-radius: 1rem; margin-bottom: 2rem; text-align: center;'>
        <h1 style='margin: 0; font-size: 2rem;'>🌿 Fever Tree Account Manager</h1>
        <p style='margin: 0.5rem 0 0 0; opacity: 0.9; font-size: 1.1rem;'>Mobile-Optimized Route Planning</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Navigation tabs
    tab1, tab2, tab3, tab4 = st.tabs(["🗺️ Map View", "📊 Route Planner", "📝 Account Manager", "📁 Data"])
    
    with tab1:
        st.markdown("### 🗺️ Account Locations")
        
        # Map view controls
        col1, col2 = st.columns(2)
        with col1:
            show_selected_only = st.checkbox("Show selected accounts only", value=False)
        with col2:
            center_on_selection = st.checkbox("Center on selection", value=True)
        
        # Create and display map
        if st.session_state.optimized_route:
            map_obj = create_map(
                st.session_state.accounts,
                st.session_state.selected_accounts,
                st.session_state.optimized_route
            )
            st.markdown("**🗺️ Optimized Route Displayed**")
        else:
            selected = st.session_state.selected_accounts if show_selected_only else None
            map_obj = create_map(st.session_state.accounts, selected)
        
        # Display map with click data
        map_data = st_folium(map_obj, width=700, height=500, returned_objects=["last_object_clicked"])
        
        # Handle map clicks for selection
        if map_data["last_object_clicked"]:
            clicked_tooltip = map_data["last_object_clicked"].get("tooltip", "")
            if clicked_tooltip and clicked_tooltip in st.session_state.accounts:
                if clicked_tooltip not in st.session_state.selected_accounts:
                    st.session_state.selected_accounts.append(clicked_tooltip)
                    st.success(f"✅ Added {clicked_tooltip} to route")
                    st.rerun()
        
        # Display selection
        if st.session_state.selected_accounts:
            st.markdown("**Selected Accounts:**")
            st.info(", ".join(st.session_state.selected_accounts))
    
    with tab2:
        st.markdown("### 🚀 Route Planner")
        
        # Transport mode selection
        transport_mode = st.radio(
            "Transportation Mode:",
            ["🚗 Driving", "🚇 Public Transit"],
            index=0 if st.session_state.transport_mode == 'driving' else 1,
            horizontal=True
        )
        st.session_state.transport_mode = 'driving' if transport_mode == '🚗 Driving' else 'transit'
        
        # Account selection
        st.markdown("#### Select Accounts for Route:")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("➕ Add All Accounts", use_container_width=True):
                st.session_state.selected_accounts = list(st.session_state.accounts.keys())
                st.success(f"Added all {len(st.session_state.selected_accounts)} accounts")
                st.rerun()
        
        with col2:
            if st.button("🧹 Clear Selection", use_container_width=True):
                st.session_state.selected_accounts = []
                st.session_state.optimized_route = None
                st.success("Selection cleared")
                st.rerun()
        
        # Multi-select for accounts
        selected_accounts = st.multiselect(
            "Choose accounts to visit:",
            options=list(st.session_state.accounts.keys()),
            default=st.session_state.selected_accounts,
            key="account_multiselect"
        )
        
        # Update session state
        if selected_accounts != st.session_state.selected_accounts:
            st.session_state.selected_accounts = selected_accounts
            st.session_state.optimized_route = None
        
        # Route optimization
        if len(st.session_state.selected_accounts) >= 2:
            if st.button("⚡ Optimize Route", use_container_width=True, type="primary"):
                with st.spinner("🧠 Calculating optimal route..."):
                    if len(st.session_state.selected_accounts) <= 8:
                        route, distance = solve_tsp_optimal(st.session_state.selected_accounts, st.session_state.accounts)
                        algorithm = "Optimal"
                    else:
                        route, distance = solve_tsp_nearest_neighbor(st.session_state.selected_accounts, st.session_state.accounts)
                        algorithm = "Nearest Neighbor"
                    
                    st.session_state.optimized_route = route
                    
                    st.success(f"✅ Route optimized using {algorithm} algorithm!")
                    st.info(f"📏 Total distance: {distance:.1f} km ({distance*0.621371:.1f} miles)")
        else:
            st.warning("⚠️ Select at least 2 accounts to optimize route")
        
        # Export to Google Maps
        if st.session_state.optimized_route and len(st.session_state.optimized_route) >= 2:
            st.markdown("#### 🗺️ Export Route")
            
            gmaps_url = generate_google_maps_url(
                st.session_state.optimized_route,
                st.session_state.accounts,
                st.session_state.transport_mode
            )
            
            st.markdown(f"[📱 **Open in Google Maps**]({gmaps_url})", unsafe_allow_html=True)
            
            # Show route order
            st.markdown("**Route Order:**")
            for i, account in enumerate(st.session_state.optimized_route, 1):
                address = st.session_state.accounts[account]['Account Address']
                st.write(f"{i}. **{account}** - {address}")
        
        # Route statistics
        if st.session_state.selected_accounts:
            visited = sum(1 for acc in st.session_state.selected_accounts if st.session_state.accounts[acc]['Visited'])
            not_visited = len(st.session_state.selected_accounts) - visited
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Stops", len(st.session_state.selected_accounts))
            with col2:
                st.metric("Visited", visited)
            with col3:
                st.metric("Not Visited", not_visited)
    
    with tab3:
        st.markdown("### 📝 Account Management")
        
        # Account selector
        account_to_edit = st.selectbox(
            "Select account to edit:",
            options=list(st.session_state.accounts.keys()),
            key="edit_account_selector"
        )
        
        if account_to_edit:
            account_data = st.session_state.accounts[account_to_edit]
            
            st.markdown(f"#### Editing: {account_to_edit}")
            
            # Form fields
            col1, col2 = st.columns(2)
            
            with col1:
                account_name = st.text_input("Account Name", value=account_data['Account Name'])
                contact_name = st.text_input("Contact Name", value=account_data['Contact Name'])
                ordering_from = st.selectbox(
                    "Ordering From",
                    ["Manhattan Beer", "Baldor", "No Longer Ordering"],
                    index=["Manhattan Beer", "Baldor", "No Longer Ordering"].index(account_data['Ordering from'])
                )
            
            with col2:
                contact_phone = st.text_input("Contact Phone", value=account_data['Contact Phone'])
                visited = st.checkbox("Visited", value=account_data['Visited'])
            
            account_address = st.text_area("Account Address", value=account_data['Account Address'], height=100)
            notes = st.text_area("Notes", value=account_data['Notes'], height=100)
            
            # Save changes
            col1, col2 = st.columns(2)
            with col1:
                if st.button("💾 Save Changes", use_container_width=True, type="primary"):
                    # Update account data
                    st.session_state.accounts[account_to_edit].update({
                        'Account Name': account_name,
                        'Contact Name': contact_name,
                        'Contact Phone': contact_phone,
                        'Account Address': account_address,
                        'Notes': notes,
                        'Ordering from': ordering_from,
                        'Visited': visited
                    })
                    st.success(f"✅ Updated {account_to_edit}")
                    st.rerun()
            
            with col2:
                if st.button("🔄 Reset Form", use_container_width=True):
                    st.rerun()
    
    with tab4:
        st.markdown("### 📁 Data Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### 📥 Import Data")
            uploaded_file = st.file_uploader(
                "Upload Excel or CSV file",
                type=['xlsx', 'xls', 'csv'],
                help="File should contain columns: Account Name, Account Address, Contact Name, Contact Phone, Notes, Ordering from, Visited"
            )
            
            if uploaded_file is not None:
                if st.button("📥 Import Data", use_container_width=True):
                    try:
                        # Read file
                        if uploaded_file.name.endswith('.csv'):
                            df = pd.read_csv(uploaded_file)
                        else:
                            df = pd.read_excel(uploaded_file)
                        
                        # Process data
                        imported = 0
                        updated = 0
                        new = 0
                        
                        for _, row in df.iterrows():
                            account_name = str(row.get('Account Name', '')).strip()
                            if not account_name:
                                continue
                            
                            if account_name in st.session_state.accounts:
                                # Update existing
                                account = st.session_state.accounts[account_name]
                                for col in ['Account Address', 'Contact Name', 'Contact Phone', 'Notes']:
                                    if col in row and pd.notna(row[col]):
                                        account[col] = str(row[col]).strip()
                                if 'Ordering from' in row and pd.notna(row['Ordering from']):
                                    account['Ordering from'] = str(row['Ordering from']).strip()
                                if 'Visited' in row and pd.notna(row['Visited']):
                                    account['Visited'] = str(row['Visited']).lower() in ['yes', 'true', '1', 'y']
                                updated += 1
                            else:
                                # Create new (would need geocoding for coordinates)
                                st.warning(f"⚠️ New account '{account_name}' found but coordinates needed")
                                new += 1
                            
                            imported += 1
                        
                        st.success(f"✅ Import complete! Total: {imported}, Updated: {updated}, New: {new}")
                        st.rerun()
                        
                    except Exception as e:
                        st.error(f"❌ Import failed: {str(e)}")
        
        with col2:
            st.markdown("#### 📤 Export Data")
            
            # Export format selection
            export_format = st.radio("Export format:", ["Excel", "CSV"], horizontal=True)
            
            if st.button("📊 Export Data", use_container_width=True):
                # Prepare export data
                export_data = []
                for name, data in st.session_state.accounts.items():
                    export_data.append({
                        'Account Name': data['Account Name'],
                        'Account Address': data['Account Address'],
                        'Contact Name': data['Contact Name'],
                        'Contact Phone': data['Contact Phone'],
                        'Notes': data['Notes'],
                        'Ordering from': data['Ordering from'],
                        'Visited': 'Yes' if data['Visited'] else 'No'
                    })
                
                df = pd.DataFrame(export_data)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                
                if export_format == "Excel":
                    output = io.BytesIO()
                    df.to_excel(output, index=False, engine='openpyxl')
                    output.seek(0)
                    
                    st.download_button(
                        label="📥 Download Excel File",
                        data=output,
                        file_name=f"fever_tree_accounts_{timestamp}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                else:
                    csv_data = df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download CSV File",
                        data=csv_data,
                        file_name=f"fever_tree_accounts_{timestamp}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
        
        # Data summary
        st.markdown("#### 📊 Data Summary")
        total_accounts = len(st.session_state.accounts)
        visited_accounts = sum(1 for acc in st.session_state.accounts.values() if acc['Visited'])
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Accounts", total_accounts)
        with col2:
            st.metric("Visited", visited_accounts)
        with col3:
            st.metric("Not Visited", total_accounts - visited_accounts)

# Deployment instructions
def show_deployment_guide():
    st.sidebar.markdown("""
    ## 🚀 Deployment Options
    
    ### 1. Streamlit Cloud (Free)
    1. Push code to GitHub
    2. Visit share.streamlit.io
    3. Connect GitHub repo
    4. Deploy instantly!
    
    ### 2. Heroku
    ```bash
    pip install streamlit
    echo "streamlit run streamlit_app.py" > Procfile
    git push heroku main
    ```
    
    ### 3. Local Network
    ```bash
    streamlit run streamlit_app.py --server.address 0.0.0.0
    ```
    Access via your IP address
    """)

if __name__ == "__main__":
    show_deployment_guide()
    main()