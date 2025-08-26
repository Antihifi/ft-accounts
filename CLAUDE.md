# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Streamlit-based web application for Fever Tree account management and route planning for sales/delivery operations in New York City. The app provides mobile-optimized features for managing restaurant accounts, planning optimized delivery routes, and tracking visits.

## Commands

### Running the Application
```bash
# Run the Streamlit app locally
streamlit run streamlit_app.py

# Run with specific port
streamlit run streamlit_app.py --server.port 8501

# Run accessible on local network
streamlit run streamlit_app.py --server.address 0.0.0.0
```

### Installing Dependencies
```bash
# Install all required packages
pip install -r requirements.txt

# Key dependencies:
# - streamlit: Main web framework
# - streamlit-folium: Map integration
# - folium: Interactive maps
# - pandas: Data manipulation
# - openpyxl: Excel file handling
```

## Architecture

### Application Structure
The entire application is contained in a single `streamlit_app.py` file with the following components:

1. **Session State Management**: Uses `st.session_state` to persist data across user interactions
   - `accounts`: Dictionary storing all restaurant account data
   - `selected_accounts`: List of accounts selected for route planning
   - `optimized_route`: Calculated optimal route order
   - `transport_mode`: Driving or public transit selection

2. **Main Features** (organized as tabs):
   - **Map View**: Interactive Folium map showing all restaurant locations with popup information
   - **Route Planner**: TSP optimization for delivery routes, supports both optimal (for ≤8 stops) and nearest neighbor algorithms
   - **Account Manager**: CRUD operations for individual restaurant accounts
   - **Data Management**: Import/export functionality for Excel and CSV files

3. **Key Algorithms**:
   - **TSP Optimization**: 
     - `solve_tsp_optimal()`: Brute force for small routes (≤8 stops)
     - `solve_tsp_nearest_neighbor()`: Heuristic for larger routes
   - **Distance Calculation**: Haversine formula for geographic distances

4. **Map Integration**:
   - Folium for interactive maps with numbered route markers
   - Google Maps URL generation for navigation export
   - Custom HTML/CSS for mobile-optimized marker styling

5. **Data Model**:
   Each account contains:
   - Account Name, Address, Contact Name/Phone
   - Notes, Ordering source (Manhattan Beer/Baldor)
   - Visited status, latitude/longitude coordinates

### Mobile Optimization
- Custom CSS for responsive design
- Touch-friendly button sizes
- Collapsible sidebar by default
- Card-based UI components
- Responsive column layouts

## Restaurant Data
The app includes 19 pre-configured NYC restaurant locations with hardcoded coordinates. Any new accounts added via import require geocoding implementation (currently shows warning).

## Deployment Considerations
- Designed for Streamlit Cloud deployment (free tier compatible)
- Alternative deployment options include Heroku and local network
- No database required - uses session state for data persistence during session
- File upload/download for data persistence across sessions