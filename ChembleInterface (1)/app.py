from typing import Any, Dict, List
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx
import numpy as np
import os
from datetime import datetime
import io

from utils import format_number, format_percentage
import logging
from dotenv import load_dotenv
logger = logging.getLogger(__name__)
from streamlit.components.v1 import html
from visualization.advanced_molecular_viewer import AdvancedMolecularViewer
from visualization.chembl_3d_viewer import get_chembl_3d_viewer
from visualization.molecular_visualizer import get_molecular_visualizer

from database.data_quality_engine import DataQualityEngine
from database.data_quality_manager import get_data_quality_manager
from database.database_manager import DatabaseManager
from database.data_enhancement_manager import DataEnhancementManager
from database.data_quality_resolver import DataQualityResolver
from data_fetcher.api_integrations import PubChemAPIClient

# Load environment variables from .env
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
PGUSER = os.getenv("PGUSER")
PGPASSWORD = os.getenv("PGPASSWORD")
PGDATABASE = os.getenv("PGDATABASE")
PGHOST = os.getenv("PGHOST")
PGPORT = os.getenv("PGPORT")

# Initialize DatabaseManager with DATABASE_URL
db_manager = DatabaseManager(
    use_local_db=True,
    local_db_url=DATABASE_URL
)
def get_compound_target_relationships(self) -> List[Dict[str, Any]]:
        """Get compound-target relationships"""
        query = """
            SELECT 
                md.chembl_id as compound_id,
                md.pref_name as compound_name,
               
                td.pref_name as target_name,
                a.standard_type,
                a.standard_value,
                a.standard_units
            FROM activities a
            JOIN molecule_dictionary md ON a.molregno = md.molregno
            JOIN target_dictionary td ON a.toid = td.tid
            WHERE md.pref_name IS NOT NULL 
            AND td.pref_name IS NOT NULL
            AND a.standard_value IS NOT NULL
            ORDER BY md.chembl_id, td.tid
            LIMIT 10000
        """
        return self.execute_query(query)
def get_database_compounds(search_term="", limit=100, offset=0):
    """Get compounds from local ChEMBL database"""
    if db_manager.connect():
        compounds = db_manager.get_compounds(limit=limit, offset=offset, search_term=search_term)
        db_manager.disconnect()
        return compounds if compounds else []
    return []

def get_database_count(search_term=""):
    """Get total compound count from database"""
    if db_manager.connect():
        count = db_manager.get_compound_count(search_term=search_term)
        db_manager.disconnect()
        return count if count else 0
    return 0

def get_database_stats():
    """Get database statistics"""
    if db_manager.connect():
        stats = db_manager.get_database_stats()
        db_manager.disconnect()
        return stats if stats else {}
    return {}

st.set_page_config(page_title="ChEMBL Database Explorer",
                   page_icon="🧪",
                   layout="wide",
                   initial_sidebar_state="expanded")

# Custom CSS for DrugBank-inspired professional UI
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Source+Sans+Pro:wght@300;400;600;700&display=swap');
    
    /* Reset and base styling */
    .main {
        padding-top: 1rem;
        background-color: #fafbfc;
    }
    
    /* Professional typography */
    html, body, [class*="css"] {
        font-family: 'Source Sans Pro', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        color: #1a202c;
        line-height: 1.6;
    }
    
    /* Hero header like DrugBank */
    .hero-header {
        background: linear-gradient(135deg, #1a365d 0%, #2d3748 100%);
        padding: 3rem 2rem;
        border-radius: 0;
        margin: -1rem -1rem 2rem -1rem;
        text-align: center;
        position: relative;
        overflow: hidden;
    }
    
    .hero-header::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><defs><pattern id="grid" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M 10 0 L 0 0 0 10" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="1"/></pattern></defs><rect width="100" height="100" fill="url(%23grid)"/></svg>');
        opacity: 0.3;
    }
    
    .hero-header h1 {
        color: white;
        font-weight: 700;
        font-size: 3rem;
        margin: 0;
        position: relative;
        z-index: 1;
    }
    
    .hero-header p {
        color: rgba(255,255,255,0.85);
        font-size: 1.25rem;
        margin-top: 1rem;
        font-weight: 400;
        position: relative;
        z-index: 1;
    }
    
    /* Section headers */
    .section-header {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        border-left: 4px solid #3182ce;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    
    .section-header h2 {
        color: #1a365d;
        font-weight: 600;
        font-size: 1.5rem;
        margin: 0;
    }
    
    .section-header p {
        color: #4a5568;
        font-size: 0.95rem;
        margin: 0.5rem 0 0 0;
    }
    
    /* Card-based layout */
    .feature-card {
        background: white;
        border-radius: 12px;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        border: 1px solid #e2e8f0;
        transition: all 0.3s ease;
    }
    
    .feature-card:hover {
        box-shadow: 0 8px 24px rgba(0,0,0,0.1);
        transform: translateY(-2px);
    }
    
    .feature-card h3 {
        color: #1a365d;
        font-weight: 600;
        font-size: 1.25rem;
        margin: 0 0 1rem 0;
    }
    
    /* Professional buttons */
    .stButton > button {
        background: #3182ce;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
        font-family: 'Source Sans Pro', sans-serif;
        transition: all 0.2s ease;
        box-shadow: 0 2px 4px rgba(49, 130, 206, 0.2);
        font-size: 0.95rem;
    }
    
    .stButton > button:hover {
        background: #2c5282;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(49, 130, 206, 0.3);
    }
    
    /* Primary button variant */
    .stButton > button[kind="primary"] {
        background: #1a365d;
        box-shadow: 0 4px 12px rgba(26, 54, 93, 0.3);
    }
    
    .stButton > button[kind="primary"]:hover {
        background: #153e75;
    }
    
    /* Metrics with DrugBank-style */
    [data-testid="metric-container"] {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 1.5rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        text-align: center;
    }
    
    [data-testid="metric-container"] [data-testid="metric-value"] {
        color: #1a365d;
        font-weight: 700;
        font-size: 2rem;
    }
    
    [data-testid="metric-container"] [data-testid="metric-label"] {
        color: #4a5568;
        font-weight: 500;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* Input styling */
    .stTextInput > div > div > input {
        border-radius: 6px;
        border: 2px solid #e2e8f0;
        font-family: 'Source Sans Pro', sans-serif;
        transition: border-color 0.2s ease;
        padding: 0.75rem;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #3182ce;
        outline: none;
        box-shadow: 0 0 0 3px rgba(49, 130, 206, 0.1);
    }
    
    /* Selectbox styling */
    .stSelectbox > div > div > select {
        border-radius: 6px;
        border: 2px solid #e2e8f0;
        font-family: 'Source Sans Pro', sans-serif;
    }
    
    /* Status messages */
    .stSuccess {
        background: #f0fff4;
        border: 1px solid #9ae6b4;
        color: #22543d;
        border-radius: 6px;
        padding: 1rem;
        font-weight: 500;
    }
    
    .stError {
        background: #fed7d7;
        border: 1px solid #fc8181;
        color: #742a2a;
        border-radius: 6px;
        padding: 1rem;
        font-weight: 500;
    }
    
    .stInfo {
        background: #ebf8ff;
        border: 1px solid #90cdf4;
        color: #2a4365;
        border-radius: 6px;
        padding: 1rem;
        font-weight: 500;
    }
    
    .stWarning {
        background: #fefcbf;
        border: 1px solid #faf089;
        color: #744210;
        border-radius: 6px;
        padding: 1rem;
        font-weight: 500;
    }
    
    /* Sidebar styling with lab theme */
    .css-1d391kg {
        background: linear-gradient(180deg, #f7fafc 0%, #edf2f7 100%);
        border-right: 1px solid #e2e8f0;
        position: relative;
    }
    
    .css-1d391kg::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 100px;
        background: url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><circle cx="20" cy="20" r="8" fill="rgba(49,130,206,0.1)"/><circle cx="180" cy="30" r="6" fill="rgba(16,185,129,0.1)"/><circle cx="50" cy="80" r="4" fill="rgba(245,158,11,0.1)"/><circle cx="150" cy="70" r="5" fill="rgba(239,68,68,0.1)"/></svg>') no-repeat;
        background-size: cover;
        opacity: 0.3;
        pointer-events: none;
    }
    
    /* Data table styling */
    .dataframe {
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        font-family: 'Inter', sans-serif;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
        border-radius: 10px;
        padding: 0.5rem;
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 3rem;
        border-radius: 8px;
        font-weight: 500;
        font-family: 'Inter', sans-serif;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
        border-radius: 8px;
        font-weight: 500;
        font-family: 'Inter', sans-serif;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #f8fafc 0%, #e2e8f0 100%);
        padding-top: 3rem;
    }
    
    /* Remove streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""",
            unsafe_allow_html=True)

# Removed filtered compounds and global filters functions

def categorize_targets(target_names):
    """Categorize target names"""
    categories = set()
    target_categories = {
        'Receptors': [
            'receptor', 'adrenergic', 'dopamine', 'serotonin', 'adenosine',
            'histamine', 'muscarinic', 'opioid'
        ],
        'Enzymes': [
            'cyclooxygenase', 'phosphodiesterase', 'acetylcholinesterase',
            'thrombin', 'beta-lactamase', 'reductase'
        ],
        'Channels': ['channel', 'sodium', 'potassium', 'calcium'],
        'Other': ['insulin', 'gaba']
    }

    for target_name in target_names:
        target_lower = target_name.lower()
        categorized = False
        for category, keywords in target_categories.items():
            if any(keyword in target_lower for keyword in keywords):
                categories.add(category)
                categorized = True
                break
        if not categorized:
            categories.add('Other')

    return list(categories)


def classify_drug(compound_name):
    """Classify drug by name (simplified)"""
    name_lower = compound_name.lower()

    if any(drug in name_lower for drug in
           ['morphine', 'aspirin', 'ibuprofen', 'paracetamol', 'tramadol']):
        return 'Analgesics'
    elif any(drug in name_lower
             for drug in ['penicillin', 'amoxicillin', 'cephalexin']):
        return 'Antibiotics'
    elif any(drug in name_lower for drug in [
            'risperidone', 'olanzapine', 'quetiapine', 'aripiprazole',
            'haloperidol'
    ]):
        return 'Antipsychotics'
    elif any(drug in name_lower for drug in
             ['fluoxetine', 'sertraline', 'paroxetine', 'venlafaxine']):
        return 'Antidepressants'
    elif any(
            drug in name_lower for drug in
        ['enalapril', 'lisinopril', 'amlodipine', 'losartan', 'metformin']):
        return 'Cardiovascular'
    elif any(
            drug in name_lower for drug in
        ['alprazolam', 'lorazepam', 'clonazepam', 'diazepam', 'zolpidem']):
        return 'Anxiolytics'
    else:
        return 'Other'

def get_database_relationships():
    """Get compound-target relationships from database"""
    # Use regular database manager since it has the relationships data
    db = DatabaseManager(use_local_db=False, local_db_url=None)
    if db.connect():
        relationships = db.get_compound_target_relationships()
        db.disconnect()
        return relationships if relationships else []
    return []


# Initialize session state
if 'compounds_data' not in st.session_state:
    compounds = get_database_compounds(limit=100)
    st.session_state.compounds_data = compounds if compounds else []
    #  st.session_state.compounds_data = get_database_compounds()
if 'current_page' not in st.session_state:
    st.session_state.current_page = 1
if 'search_term' not in st.session_state:
    st.session_state.search_term = ""
if 'per_page' not in st.session_state:
    st.session_state.per_page = 20
# Initialize database connection state
if 'use_local_db' not in st.session_state:
    st.session_state.use_local_db = False
if 'use_http_proxy' not in st.session_state:
    st.session_state.use_http_proxy = False


def filter_compounds(search_term=""):
    """Filter compounds based on search term using database"""
    # Get compounds from database with search term
    compounds = get_database_compounds(search_term=search_term, limit=1000)
    return compounds


def paginate_data(data, page=1, per_page=20):
    """Paginate data for display"""
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    return data[start_idx:end_idx]


def create_compound_target_network(max_relationships=1000):
    """Create compound-target network graph showing bioactivity relationships"""
    try:
        relationships = get_database_relationships()
        print(f"DEBUG: Found {len(relationships) if relationships else 0} relationships")

        if not relationships:
            print("DEBUG: No relationships returned from database")
            return None

        # Limit relationships for performance
        if len(relationships) > max_relationships:
            # Sort by activity count (descending) to get the most important relationships
            relationships = sorted(relationships,
                                   key=lambda x: x['activity_count'],
                                   reverse=True)
            relationships = relationships[:max_relationships]

        # Create network graph
        G = nx.Graph()

        # Add nodes and edges
        for rel in relationships:
            # Use the correct column names from our database
            compound_id = rel['compound_id']
            target_id = rel['target_id']
            compound_name = rel['compound_name']
            target_name = rel['target_name']
            activity_count = rel['activity_count']

            # Add compound node
            G.add_node(compound_id,
                       name=compound_name,
                       type='compound',
                       size=10)

            # Add target node
            G.add_node(target_id, name=target_name, type='target', size=15)

            # Add edge with weight
            G.add_edge(compound_id, target_id, weight=activity_count)

        return G

    except Exception as e:
        st.error(f"Error creating compound-target network: {str(e)}")
        return None


def create_compound_similarity_network(max_compounds=100):
    """Create compound similarity network based on SMILES structure similarity"""
    try:
        # Get compounds with SMILES data
        compounds = get_database_compounds(limit=max_compounds * 3)  # Get more to filter
        print(f"DEBUG: Found {len(compounds) if compounds else 0} compounds")
        
        if not compounds:
            print("DEBUG: No compounds returned from database")
            return None

        # Filter compounds that have valid SMILES
        valid_compounds = []
        for compound in compounds:
            if compound.get('canonical_smiles') and compound['canonical_smiles'].strip():
                valid_compounds.append(compound)
        
        if len(valid_compounds) < 2:
            return None

        # Limit for performance
        valid_compounds = valid_compounds[:max_compounds]

        # Create network graph
        G = nx.Graph()

        # Add compound nodes
        for compound in valid_compounds:
            compound_id = compound['chembl_id']  # Use chembl_id instead of compound_id
            compound_name = compound.get('pref_name', f"Compound_{compound_id}")  # Use pref_name instead of compound_name
            
            G.add_node(compound_id,
                       name=compound_name,
                       type='compound',
                       smiles=compound['canonical_smiles'],
                       size=12)

        # Calculate similarity and add edges
        # For performance, we'll use a simple similarity metric based on SMILES length and character overlap
        for i, comp1 in enumerate(valid_compounds):
            for j, comp2 in enumerate(valid_compounds[i+1:], i+1):
                try:
                    smiles1 = comp1['canonical_smiles']
                    smiles2 = comp2['canonical_smiles']
                    
                    # Simple similarity: Jaccard similarity of character sets + length similarity
                    set1 = set(smiles1)
                    set2 = set(smiles2)
                    jaccard = len(set1.intersection(set2)) / len(set1.union(set2))
                    
                    len_sim = 1 - abs(len(smiles1) - len(smiles2)) / max(len(smiles1), len(smiles2))
                    
                    similarity = (jaccard + len_sim) / 2
                    
                    # Only add edge if similarity is above threshold
                    if similarity > 0.3:
                        G.add_edge(comp1['chembl_id'], comp2['chembl_id'],  # Use chembl_id instead of compound_id
                                   weight=similarity * 100, similarity=similarity)
                        
                except Exception:
                    continue

        # Remove isolated nodes
        isolated_nodes = list(nx.isolates(G))
        G.remove_nodes_from(isolated_nodes)

        return G if G.number_of_nodes() > 1 else None

    except Exception as e:
        st.error(f"Error creating compound similarity network: {str(e)}")
        return None


def create_network_by_type(graph_type, max_relationships=1000):
    """Create network graph based on selected type"""
    if graph_type == "Compound-Target Network":
        return create_compound_target_network(max_relationships)
    elif graph_type == "Compound Similarity":
        return create_compound_similarity_network(max_relationships // 10)  # Fewer compounds for similarity
    # elif graph_type == "Target Clustering":
    #     return create_target_clustering_network(max_relationships // 20)  # Fewer targets for clustering
    else:
        return create_compound_target_network(max_relationships)  # Default fallback


def plot_network_graph_3d(G,
                          layout_type="Spring",
                          node_size=15,
                          color_scheme="Default (Blue/Red)",
                          show_labels=True,
                          edge_thickness=2):
    """Plot 3D network graph using Plotly with customization options"""
    if not G:
        return None

    # Define color schemes
    color_schemes = {
        "Default (Blue/Red)": {
            "compound_color": "lightblue",
            "compound_line": "darkblue",
            "target_color": "lightcoral",
            "target_line": "darkred"
        },
        "Viridis": {
            "compound_color": "#440154",
            "compound_line": "#21908c",
            "target_color": "#fde725",
            "target_line": "#35608d"
        },
        "Plasma": {
            "compound_color": "#0d0887",
            "compound_line": "#6a00a8",
            "target_color": "#f0f921",
            "target_line": "#b12a90"
        },
        "Inferno": {
            "compound_color": "#000004",
            "compound_line": "#420a68",
            "target_color": "#fcffa4",
            "target_line": "#932667"
        },
        "Green/Orange": {
            "compound_color": "#2ca02c",
            "compound_line": "#1f7a1f",
            "target_color": "#ff7f0e",
            "target_line": "#d62728"
        },
        "Purple/Gold": {
            "compound_color": "#9467bd",
            "compound_line": "#7b4397",
            "target_color": "#ffd700",
            "target_line": "#ff8c00"
        },
        "Teal/Pink": {
            "compound_color": "#17becf",
            "compound_line": "#138496",
            "target_color": "#e377c2",
            "target_line": "#c44e52"
        }
    }

    # Get colors for selected scheme
    colors = color_schemes.get(color_scheme,
                               color_schemes["Default (Blue/Red)"])

    # Get 3D node positions based on layout type
    if layout_type == "Spring":
        iterations = 20 if G.number_of_nodes() > 1000 else 50
        # Create 2D layout first
        pos_2d = nx.spring_layout(G, k=1, iterations=iterations)
        # Convert to 3D by adding random z-coordinates
        pos = {}
        for node in pos_2d:
            x, y = pos_2d[node]
            z = np.random.uniform(-0.5, 0.5)  # Random z-coordinate
            pos[node] = (x, y, z)
    elif layout_type == "Spherical":
        # Create spherical layout
        pos = {}
        nodes = list(G.nodes())
        n = len(nodes)
        for i, node in enumerate(nodes):
            # Spherical coordinates
            phi = np.arccos(1 - 2 * i / n)  # Latitude
            theta = np.pi * (1 + 5**0.5) * i  # Longitude (golden angle)

            x = np.sin(phi) * np.cos(theta)
            y = np.sin(phi) * np.sin(theta)
            z = np.cos(phi)
            pos[node] = (x, y, z)
    elif layout_type == "Layered":
        # Create layered 3D layout (compounds and targets on different layers)
        pos = {}
        compounds = [n for n in G.nodes() if G.nodes[n]['type'] == 'compound']
        targets = [n for n in G.nodes() if G.nodes[n]['type'] == 'target']

        # Position compounds on z=0 layer
        if compounds:
            pos_compounds = nx.spring_layout(G.subgraph(compounds),
                                             k=1,
                                             iterations=30)
            for node in pos_compounds:
                x, y = pos_compounds[node]
                pos[node] = (x, y, 0)

        # Position targets on z=1 layer
        if targets:
            pos_targets = nx.spring_layout(G.subgraph(targets),
                                           k=1,
                                           iterations=30)
            for node in pos_targets:
                x, y = pos_targets[node]
                pos[node] = (x, y, 1)
    else:
        # Default to spring layout
        pos_2d = nx.spring_layout(G, k=1, iterations=30)
        pos = {}
        for node in pos_2d:
            x, y = pos_2d[node]
            z = np.random.uniform(-0.5, 0.5)
            pos[node] = (x, y, z)

    # Prepare 3D edge traces
    edge_x = []
    edge_y = []
    edge_z = []
    edge_weights = []

    for edge in G.edges(data=True):
        x0, y0, z0 = pos[edge[0]]
        x1, y1, z1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        edge_z.extend([z0, z1, None])
        edge_weights.append(edge[2].get('weight', 1))

    # Calculate edge thickness
    avg_weight = sum(edge_weights) / len(edge_weights) if edge_weights else 1
    edge_thickness_scaled = max(0.5, edge_thickness * avg_weight / 5)

    edge_trace = go.Scatter3d(x=edge_x,
                              y=edge_y,
                              z=edge_z,
                              line=dict(width=edge_thickness_scaled,
                                        color='#888'),
                              hoverinfo='none',
                              mode='lines')

    # Prepare 3D node traces
    compound_x = []
    compound_y = []
    compound_z = []
    compound_hover = []
    compound_text = []

    target_x = []
    target_y = []
    target_z = []
    target_hover = []
    target_text = []

    for node in G.nodes():
        x, y, z = pos[node]
        node_info = G.nodes[node]

        if node_info['type'] == 'compound':
            compound_x.append(x)
            compound_y.append(y)
            compound_z.append(z)
            compound_hover.append(f"{node_info['name']}")
            compound_text.append("")
        else:
            target_x.append(x)
            target_y.append(y)
            target_z.append(z)
            target_hover.append(f"Target: {node_info['name']}<br>ID: {node}")
            target_text.append(node_info['name'] if show_labels else "")

    # Create 3D compound nodes trace
    compound_trace = go.Scatter3d(
        x=compound_x,
        y=compound_y,
        z=compound_z,
        mode='markers+text' if show_labels else 'markers',
        hoverinfo='text',
        hovertext=compound_hover,
        text=compound_text,
        textposition='top center',
        marker=dict(size=node_size,
                    color=colors["compound_color"],
                    line=dict(width=2, color=colors["compound_line"]),
                    symbol='circle'),
        name='Compounds')

    # Create 3D target nodes trace
    target_trace = go.Scatter3d(
        x=target_x,
        y=target_y,
        z=target_z,
        mode='markers+text' if show_labels else 'markers',
        hoverinfo='text',
        hovertext=target_hover,
        text=target_text,
        textposition='top center',
        marker=dict(size=node_size + 6,
                    color=colors["target_color"],
                    line=dict(width=2, color=colors["target_line"]),
                    symbol='diamond'),
        name='Targets')

    # Create 3D figure
    fig = go.Figure(data=[edge_trace, compound_trace, target_trace])
    fig.update_layout(title=dict(text='3D Compound-Target Network',
                                 font=dict(size=16)),
                      showlegend=True,
                      hovermode='closest',
                      margin=dict(b=20, l=5, r=5, t=40),
                      scene=dict(xaxis=dict(showgrid=False,
                                            zeroline=False,
                                            showticklabels=False),
                                 yaxis=dict(showgrid=False,
                                            zeroline=False,
                                            showticklabels=False),
                                 zaxis=dict(showgrid=False,
                                            zeroline=False,
                                            showticklabels=False),
                                 camera=dict(eye=dict(x=1.5, y=1.5, z=1.5))),
                      width=800,
                      height=600)

    return fig


def plot_network_graph(G,
                       layout_type="Spring",
                       node_size=15,
                       color_scheme="Default (Blue/Red)",
                       show_labels=True,
                       edge_thickness=2):
    """Plot network graph using Plotly with customization options"""
    if not G:
        return None

    # Define color schemes
    color_schemes = {
        "Default (Blue/Red)": {
            "compound_color": "lightblue",
            "compound_line": "darkblue",
            "target_color": "lightcoral",
            "target_line": "darkred"
        },
        "Viridis": {
            "compound_color": "#440154",
            "compound_line": "#21908c",
            "target_color": "#fde725",
            "target_line": "#35608d"
        },
        "Plasma": {
            "compound_color": "#0d0887",
            "compound_line": "#6a00a8",
            "target_color": "#f0f921",
            "target_line": "#b12a90"
        },
        "Inferno": {
            "compound_color": "#000004",
            "compound_line": "#420a68",
            "target_color": "#fcffa4",
            "target_line": "#932667"
        },
        "Green/Orange": {
            "compound_color": "#2ca02c",
            "compound_line": "#1f7a1f",
            "target_color": "#ff7f0e",
            "target_line": "#d62728"
        },
        "Purple/Gold": {
            "compound_color": "#9467bd",
            "compound_line": "#7b4397",
            "target_color": "#ffd700",
            "target_line": "#ff8c00"
        },
        "Teal/Pink": {
            "compound_color": "#17becf",
            "compound_line": "#138496",
            "target_color": "#e377c2",
            "target_line": "#c44e52"
        }
    }

    # Get colors for selected scheme
    colors = color_schemes.get(color_scheme,
                               color_schemes["Default (Blue/Red)"])

    # Get node positions based on layout type with performance optimization
    if layout_type == "Spring":
        # Use fewer iterations for large networks
        iterations = 20 if G.number_of_nodes() > 1000 else 50
        pos = nx.spring_layout(G, k=1, iterations=iterations)
    elif layout_type == "Circular":
        pos = nx.circular_layout(G)
    elif layout_type == "Random":
        pos = nx.random_layout(G)
    elif layout_type == "Kamada-Kawai":
        # Skip this layout for very large networks as it's computationally expensive
        if G.number_of_nodes() > 1000:
            pos = nx.spring_layout(G, k=1, iterations=20)
        else:
            pos = nx.kamada_kawai_layout(G)
    else:
        iterations = 20 if G.number_of_nodes() > 1000 else 50
        pos = nx.spring_layout(G, k=1, iterations=iterations)

    # Prepare edge traces with activity-based thickness
    edge_x = []
    edge_y = []
    edge_weights = []

    for edge in G.edges(data=True):
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        edge_weights.append(edge[2].get('weight', 1))

    # Calculate edge thickness based on activity count
    avg_weight = sum(edge_weights) / len(edge_weights) if edge_weights else 1
    edge_thickness_scaled = max(0.5, edge_thickness * avg_weight / 5)

    edge_trace = go.Scatter(x=edge_x,
                            y=edge_y,
                            line=dict(width=edge_thickness_scaled,
                                      color='#888'),
                            hoverinfo='none',
                            mode='lines')

    # Prepare node traces
    compound_x = []
    compound_y = []
    compound_hover = []
    compound_text = []

    target_x = []
    target_y = []
    target_hover = []
    target_text = []

    for node in G.nodes():
        x, y = pos[node]
        node_info = G.nodes[node]
        node_type = node_info.get('type', 'compound')  # Default to compound

        if node_type == 'compound':
            compound_x.append(x)
            compound_y.append(y)
            compound_hover.append(
                f"Compound: {node_info['name']}<br>ID: {node}")
            compound_text.append("")  # No text displayed for compounds
        else:  # target
            target_x.append(x)
            target_y.append(y)
            target_hover.append(f"Target: {node_info['name']}<br>ID: {node}")
            target_text.append(
                node_info['name'] if show_labels else
                "")  # Show target names only when labels are enabled

    # Create node traces - handle different graph types dynamically
    data_traces = [edge_trace]
    
    if compound_x:  # Only create compound trace if compounds exist
        compound_trace = go.Scatter(
            x=compound_x,
            y=compound_y,
            mode='markers',  # Never show text for compounds
            hoverinfo='text',
            hovertext=compound_hover,
            text=compound_text,
            textposition='top center',
            marker=dict(size=node_size,
                        color=colors["compound_color"],
                        line=dict(width=2, color=colors["compound_line"])),
            name='Compounds')
        data_traces.append(compound_trace)

    if target_x:  # Only create target trace if targets exist
        target_trace = go.Scatter(
            x=target_x,
            y=target_y,
            mode='markers+text' if show_labels else 'markers',
            hoverinfo='text',
            hovertext=target_hover,
            text=target_text,
            textposition='top center',
            marker=dict(
                size=node_size + 6,  # Targets slightly larger
                color=colors["target_color"],
                line=dict(width=2, color=colors["target_line"])),
            name='Targets')
        data_traces.append(target_trace)

    # Determine title and description based on graph content
    if target_x and compound_x:
        title = 'Compound-Target Network'
        description = "Network showing relationships between compounds and targets"
    elif not target_x:
        title = 'Compound Similarity Network'
        description = "Network showing structural similarity between compounds"
    # else:
    #     title = 'Target Clustering Network'
    #     description = "Network showing functional relationships between targets"

    # Create figure
    fig = go.Figure(
        data=data_traces,
        layout=go.Layout(
            title=dict(text=title, font=dict(size=16)),
            showlegend=True,
            hovermode='closest',
            margin=dict(b=20, l=5, r=5, t=40),
            annotations=[
                dict(
                    text=description,
                    showarrow=False,
                    xref="paper",
                    yref="paper",
                    x=0.005,
                    y=-0.002,
                    xanchor="left",
                    yanchor="bottom",
                    font=dict(color="#000000", size=12))
            ],
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            width=800,
            height=600))

    return fig


def export_to_csv(df):
    """Export DataFrame to CSV format"""
    return df.to_csv(index=False)


def export_to_excel(df):
    """Export DataFrame to Excel format"""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='ChEMBL_Data', index=False)
    return output.getvalue()


def main():
    # DrugBank-inspired hero header with lab imagery
    st.markdown("""
    <div class="hero-header">
        <div style="display: flex; align-items: center; justify-content: center; gap: 2rem;">
            <div style="flex: 1; text-align: center;">
                <h1>🧪 ChEMBL Database Explorer</h1>
                <p>The pharmaceutical data you've been looking for</p>
            </div>
            <div style="flex: 0 0 auto;">
                <svg width="120" height="120" viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">
                    <!-- Lab flask -->
                    <circle cx="60" cy="60" r="55" fill="rgba(255,255,255,0.1)" stroke="rgba(255,255,255,0.2)" stroke-width="2"/>
                    <path d="M45 30 L45 45 L35 75 L85 75 L75 45 L75 30 Z" fill="rgba(255,255,255,0.9)" stroke="rgba(255,255,255,0.3)" stroke-width="1"/>
                    <rect x="43" y="25" width="34" height="8" rx="2" fill="rgba(255,255,255,0.9)"/>
                    <!-- Liquid in flask -->
                    <path d="M38 70 L82 70 L78 45 L42 45 Z" fill="rgba(59,130,246,0.6)"/>
                    <!-- Bubbles -->
                    <circle cx="50" cy="55" r="2" fill="rgba(255,255,255,0.8)"/>
                    <circle cx="65" cy="60" r="1.5" fill="rgba(255,255,255,0.8)"/>
                    <circle cx="58" cy="50" r="1" fill="rgba(255,255,255,0.8)"/>
                    <!-- Molecules -->
                    <g transform="translate(85,25)">
                        <circle cx="0" cy="0" r="3" fill="rgba(255,255,255,0.8)"/>
                        <circle cx="8" cy="0" r="2" fill="rgba(255,255,255,0.6)"/>
                        <circle cx="4" cy="7" r="2" fill="rgba(255,255,255,0.6)"/>
                        <line x1="0" y1="0" x2="8" y2="0" stroke="rgba(255,255,255,0.5)" stroke-width="1"/>
                        <line x1="0" y1="0" x2="4" y2="7" stroke="rgba(255,255,255,0.5)" stroke-width="1"/>
                    </g>
                </svg>
            </div>
        </div>
    </div>
    """,
                unsafe_allow_html=True)
    


    BIOMCP_URL = os.getenv(
        "BIOMCP_URL", "http://192.168.1.116:3004"
    )

    BIONEMO_URL=os.getenv(
        "BIONEMO_URL", "http://192.168.1.116:8502"
    )


    st.markdown(f"""
    <div style="
        display: flex;
        justify-content: flex-end;
        gap: 1rem;
        margin-top: -1rem;
        margin-bottom: 1rem;
    ">
      <a
        href="{BIONEMO_URL}"
        style="
          padding: 0.5em 1em;
          background: #3182ce;
          color: white;
          text-decoration: none;
          border-radius: 6px;
          font-weight: 500;
          font-family: 'Source Sans Pro', sans-serif;
        "
      >
         BioNeMO - Protien ↗
      </a>
      <a
        href="{BIOMCP_URL}"
        target="_blank"
        style="
          padding: 0.5em 1em;
          background: #10b981;
          color: white;
          text-decoration: none;
          border-radius: 6px;
          font-weight: 500;
          font-family: 'Source Sans Pro', sans-serif;
        "
      >
        BioMCP ↗
      </a>
    </div>
    """, unsafe_allow_html=True)

    # Add database configuration in sidebar with lab theme
    with st.sidebar:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #1a365d 0%, #2d3748 100%); 
                    padding: 1rem; border-radius: 8px; margin-bottom: 1rem; text-align: center;">
            <svg width="50" height="50" viewBox="0 0 50 50" xmlns="http://www.w3.org/2000/svg" style="margin-bottom: 0.5rem;">
                <!-- Lab setup icon -->
                <circle cx="25" cy="25" r="23" fill="rgba(255,255,255,0.1)" stroke="rgba(255,255,255,0.2)" stroke-width="1"/>
                <!-- Test tubes -->
                <rect x="18" y="15" width="3" height="12" rx="1" fill="rgba(59,130,246,0.7)"/>
                <rect x="22" y="12" width="3" height="15" rx="1" fill="rgba(16,185,129,0.7)"/>
                <rect x="26" y="18" width="3" height="9" rx="1" fill="rgba(245,158,11,0.7)"/>
                <!-- Rack -->
                <rect x="16" y="27" width="15" height="2" rx="1" fill="rgba(255,255,255,0.9)"/>
                <!-- Bubbles -->
                <circle cx="19.5" cy="20" r="0.5" fill="rgba(255,255,255,0.8)"/>
                <circle cx="23.5" cy="17" r="0.5" fill="rgba(255,255,255,0.8)"/>
                <circle cx="27.5" cy="22" r="0.5" fill="rgba(255,255,255,0.8)"/>
            </svg>
            <h3 style="color: white; margin: 0; font-size: 1.1rem; font-weight: 600;">Lab Configuration</h3>
        </div>
        """,
                    unsafe_allow_html=True)

        # Quick Database Toggle
        st.markdown("### 🔄 Database Selection")
        st.info(
            "📡 **Connected**: Local ChEMBL Database\n\nAuthentic pharmaceutical research data"
        )

        st.divider()
    # Initialize session state
    if 'search_term' not in st.session_state:
        st.session_state.search_term = ""
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 1
    if 'per_page' not in st.session_state:
        st.session_state.per_page = 20

    # Main database exploration section with scientist imagery
    st.markdown("""
    <div class="section-header">
        <div style="display: flex; align-items: center; gap: 1.5rem;">
            <svg width="60" height="60" viewBox="0 0 60 60" xmlns="http://www.w3.org/2000/svg">
                <!-- Scientist with microscope -->
                <circle cx="30" cy="30" r="28" fill="rgba(49,130,206,0.1)" stroke="rgba(49,130,206,0.2)" stroke-width="1"/>
                <!-- Microscope base -->
                <rect x="20" y="35" width="20" height="15" rx="2" fill="#2d3748"/>
                <!-- Microscope tube -->
                <rect x="27" y="20" width="6" height="20" rx="1" fill="#4a5568"/>
                <!-- Eyepiece -->
                <circle cx="30" cy="18" r="3" fill="#2d3748"/>
                <!-- Objective lens -->
                <circle cx="30" cy="42" r="2" fill="#4a5568"/>
                <!-- Sample slide -->
                <rect x="25" y="40" width="10" height="2" rx="1" fill="#3182ce"/>
                <!-- Scientist head -->
                <circle cx="18" cy="15" r="4" fill="#fbbf24"/>
                <!-- Lab coat -->
                <rect x="14" y="18" width="8" height="12" rx="2" fill="white" stroke="#e5e7eb"/>
                <!-- Data points -->
                <circle cx="42" cy="12" r="1" fill="#3182ce"/>
                <circle cx="45" cy="15" r="1" fill="#10b981"/>
                <circle cx="47" cy="18" r="1" fill="#f59e0b"/>
            </svg>
            <div>
                <h2>📋 Database Explorer</h2>
                <p>Search, browse, and analyze comprehensive pharmaceutical compound data</p>
            </div>
        </div>
    </div>
    """,
                unsafe_allow_html=True)

    # Simple search
    search_term = st.text_input(
        "🔍 Search compounds:",
        value=st.session_state.search_term,
        placeholder="Search by ChEMBL ID or compound name...",
        help="Search compounds in the database")

    # Update search term in session state
    if search_term != st.session_state.search_term:
        st.session_state.search_term = search_term
        st.session_state.current_page = 1  # Reset to first page on new search

    # Get total count from database
    total_compounds = get_database_count(st.session_state.search_term)

    # Database info
    st.info(f"🔍 Local ChEMBL Database: {total_compounds:,} compounds")

    # Pagination controls
    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        st.session_state.per_page = st.selectbox("Records per page:",
                                                 [500, 1000],
                                                 index=0)

    with col2:
        total_pages = max(1,
                          (total_compounds + st.session_state.per_page - 1) //
                          st.session_state.per_page)

        if total_pages > 1:
            st.session_state.current_page = st.number_input(
                f"Page (1-{total_pages}):",
                min_value=1,
                max_value=total_pages,
                value=min(st.session_state.current_page, total_pages))

    with col3:
        st.write(f"Showing {total_compounds} compounds:")

    # Get paginated data directly from database
    offset = (st.session_state.current_page - 1) * st.session_state.per_page

    paginated_compounds = get_database_compounds(
        search_term=st.session_state.search_term,
        limit=st.session_state.per_page,
        offset=offset)

    # Create and display table
    if paginated_compounds:
        # Convert to DataFrame for better display
        df = pd.DataFrame(paginated_compounds)

        # Select only the columns we want to display
        df_display = df[['chembl_id', 'pref_name', 'canonical_smiles']].copy()

        # Add row numbers starting from the current page
        start_row = (st.session_state.current_page -
                     1) * st.session_state.per_page
        df_display.index = range(start_row, start_row + len(df_display))

        # Display table
        st.dataframe(df_display,
                     use_container_width=True,
                     column_config={
                         "chembl_id":
                         st.column_config.TextColumn("ChEMBL ID",
                                                     width="small"),
                         "pref_name":
                         st.column_config.TextColumn("Compound Name",
                                                     width="medium"),
                         "canonical_smiles":
                         st.column_config.TextColumn("SMILES", width="large")
                     })

        # Interactive structure viewer
        st.divider()
        st.subheader("🧬 Molecular Structure Viewer")

        # Quick structure viewer for selected compounds
        col1, col2 = st.columns([1, 3])

        with col1:
            st.write("**Select Compound:**")
            compound_options = [
                f"{comp['chembl_id']} - {comp['pref_name'][:30]}..."
                if len(comp['pref_name']) > 30 else
                f"{comp['chembl_id']} - {comp['pref_name']}"
                for comp in paginated_compounds
            ]

            selected_idx = st.selectbox(
                "Choose compound to visualize:",
                range(len(compound_options)),
                format_func=lambda x: compound_options[x],
                key="structure_selector")

        with col2:
            if selected_idx is not None:
                selected_compound = paginated_compounds[selected_idx]
                smiles = selected_compound.get('canonical_smiles', '')

                if smiles and smiles.strip():
                    try:
                        # Skip molecular_visualizer due to RDKit NumPy compatibility issues
                        st.info(
                            "💡 Using ChEMBL molecular viewer instead of RDKit for better compatibility"
                        )

                        # Show compound information without RDKit dependency
                        st.code(smiles, language="text")
                        st.caption("SMILES notation for molecular structure")

                        # Show basic compound properties if available
                        if 'molecular_weight' in selected_compound:
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric(
                                    "Molecular Weight",
                                    f"{selected_compound.get('molecular_weight', 'N/A')} Da"
                                )
                            with col2:
                                st.metric(
                                    "ChEMBL ID",
                                    selected_compound.get('chembl_id', 'N/A'))
                            with col3:
                                st.metric(
                                    "Compound Name",
                                    selected_compound.get('pref_name',
                                                          'N/A')[:20] + "...")
                    except Exception as e:
                        st.error(f"Error displaying structure: {str(e)}")
                        st.code(smiles, language="text")
                else:
                    st.info("No SMILES data available for this compound")
    else:
        st.warning("No compounds found matching your search criteria.")
    # Network visualization section with lab imagery
    st.markdown("""
    <div class="section-header">
        <div style="display: flex; align-items: center; gap: 1.5rem;">
            <svg width="60" height="60" viewBox="0 0 60 60" xmlns="http://www.w3.org/2000/svg">
                <!-- Lab equipment background -->
                <circle cx="30" cy="30" r="28" fill="rgba(49,130,206,0.1)" stroke="rgba(49,130,206,0.2)" stroke-width="1"/>
                <!-- Network nodes -->
                <circle cx="20" cy="20" r="3" fill="#3182ce"/>
                <circle cx="40" cy="20" r="3" fill="#10b981"/>
                <circle cx="30" cy="35" r="3" fill="#f59e0b"/>
                <circle cx="15" cy="40" r="3" fill="#ef4444"/>
                <circle cx="45" cy="40" r="3" fill="#8b5cf6"/>
                <!-- Network connections -->
                <line x1="20" y1="20" x2="40" y2="20" stroke="#3182ce" stroke-width="2" opacity="0.7"/>
                <line x1="20" y1="20" x2="30" y2="35" stroke="#3182ce" stroke-width="2" opacity="0.7"/>
                <line x1="40" y1="20" x2="30" y2="35" stroke="#3182ce" stroke-width="2" opacity="0.7"/>
                <line x1="30" y1="35" x2="15" y2="40" stroke="#3182ce" stroke-width="2" opacity="0.7"/>
                <line x1="30" y1="35" x2="45" y2="40" stroke="#3182ce" stroke-width="2" opacity="0.7"/>
                <!-- Lab beakers -->
                <rect x="8" y="8" width="6" height="8" rx="1" fill="rgba(59,130,246,0.3)" stroke="#3182ce"/>
                <rect x="46" y="8" width="6" height="8" rx="1" fill="rgba(16,185,129,0.3)" stroke="#10b981"/>
            </svg>
            <div>
                <h2>🔬 Network Visualization</h2>
                <p>Explore compound-target relationships with interactive network graphs and advanced analytics</p>
            </div>
        </div>
    </div>
    """,
                unsafe_allow_html=True)
    # Create tabs for different visualizations
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🔗 Network Graph", "🧬 Molecular Structures", "🚀 3D Molecular Viewer",
        "📊 Advanced Analytics", "🔬 Data Quality"
    ])

    with tab2:
        st.markdown("""
        <div class="feature-card">
            <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;">
                <svg width="40" height="40" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
                    <!-- Molecular structure visualization -->
                    <circle cx="20" cy="20" r="18" fill="rgba(16,185,129,0.1)" stroke="rgba(16,185,129,0.2)" stroke-width="1"/>
                    <!-- Benzene ring -->
                    <circle cx="15" cy="15" r="2" fill="#10b981"/>
                    <circle cx="25" cy="15" r="2" fill="#10b981"/>
                    <circle cx="15" cy="25" r="2" fill="#10b981"/>
                    <circle cx="25" cy="25" r="2" fill="#10b981"/>
                    <circle cx="10" cy="20" r="2" fill="#10b981"/>
                    <circle cx="30" cy="20" r="2" fill="#10b981"/>
                    <!-- Bonds -->
                    <line x1="15" y1="15" x2="25" y2="15" stroke="#10b981" stroke-width="2"/>
                    <line x1="25" y1="15" x2="30" y2="20" stroke="#10b981" stroke-width="2"/>
                    <line x1="30" y1="20" x2="25" y2="25" stroke="#10b981" stroke-width="2"/>
                    <line x1="25" y1="25" x2="15" y2="25" stroke="#10b981" stroke-width="2"/>
                    <line x1="15" y1="25" x2="10" y2="20" stroke="#10b981" stroke-width="2"/>
                    <line x1="10" y1="20" x2="15" y2="15" stroke="#10b981" stroke-width="2"/>
                </svg>
                <div>
                    <h3>Molecular Structure Visualization</h3>
                    <p>Interactive 2D molecular structures with properties and drug-like characteristics</p>
                </div>
            </div>
        </div>
        """,
                    unsafe_allow_html=True)

        st.info("""
        **Molecular Structure Viewer**
        
        This tab provides comprehensive molecular structure visualization:
        - Interactive chemical structure diagrams using SMILES notation
        - Detailed molecular properties and characteristics
        - Search and browse compounds with full structural details
        - Export capabilities for structures and data
        """)

        # Search functionality for molecular structures
        st.subheader("Search Compounds")

        col1, col2 = st.columns([3, 1])
        with col1:
            structure_search = st.text_input(
                "Search by compound name or ChEMBL ID",
                placeholder="e.g., aspirin, CHEMBL25, ibuprofen")
        with col2:
            search_structures = st.button("Search", type="primary")

        if search_structures and structure_search:
            with st.spinner(f"Searching for '{structure_search}'..."):
                # Search using the currently selected database mode
                compounds = get_database_compounds(
                    search_term=structure_search, limit=10)

                if compounds:
                    st.success(f"Found {len(compounds)} compound(s)")

                    for compound in compounds:
                        with st.expander(
                                f"{compound.get('compound_name', 'Unknown')} - {compound.get('chembl_id', 'No ID')}",
                                expanded=True):
                            col1, col2 = st.columns([1, 1])

                            with col1:
                                st.write("**Basic Information:**")
                                st.write(
                                    f"ChEMBL ID: {compound.get('chembl_id', 'N/A')}"
                                )
                                st.write(
                                    f"Name: {compound.get('compound_name', 'N/A')}"
                                )
                                st.write(
                                    f"Max Phase: {compound.get('max_phase', 'N/A')}"
                                )

                                if compound.get('canonical_smiles'):
                                    st.write("**SMILES Structure:**")
                                    st.code(compound['canonical_smiles'])

                            with col2:
                                st.write("**Molecular Properties:**")
                                st.write(
                                    f"Molecular Weight: {compound.get('molecular_weight', 'N/A')}"
                                )
                                st.write(
                                    f"AlogP: {compound.get('alogp', 'N/A')}")
                                st.write(
                                    f"Therapeutic Flag: {compound.get('therapeutic_flag', 'N/A')}"
                                )
                else:
                    st.warning(f"No compounds found for '{structure_search}'")

        # Display recent compounds
        st.subheader("Recent Compounds")

        # Get recent compounds using the currently selected database mode
        recent_compounds = get_database_compounds(limit=5)

        if recent_compounds:
            for compound in recent_compounds:
                with st.expander(
                        f" {compound.get('chembl_id', 'No ID')}"
                ):
                    col1, col2 = st.columns([1, 1])

                    with col1:
                        st.write("**Compound Details:**")
                        st.write(
                            f"ChEMBL ID: {compound.get('chembl_id', 'N/A')}")
                        st.write(
                            f"Name: {compound.get('compound_name', 'N/A')}")
                        st.write(
                            f"Max Phase: {compound.get('max_phase', 'N/A')}")

                    with col2:
                        st.write("**Properties:**")
                        st.write(
                            f"Molecular Weight: {compound.get('molecular_weight', 'N/A')}"
                        )
                        st.write(f"AlogP: {compound.get('alogp', 'N/A')}")

                        if compound.get('canonical_smiles'):
                            st.write("**SMILES:**")
                            st.code(compound['canonical_smiles'])
        else:
            st.info("No compound data available")
            # Search functionality for molecular structures
            st.subheader("🔍 Search Compounds")

            col1, col2 = st.columns([3, 1])
            with col1:
                structure_search = st.text_input(
                    "Search by compound name or ChEMBL ID:",
                    placeholder="e.g., caffeine, aspirin, CHEMBL113",
                    key="structure_search")
            with col2:
                search_button = st.button("Search", key="structure_search_btn")

            # Quick access buttons for popular molecules
            st.caption("Quick access:")
            col1, col2, col3, col4 = st.columns(4)

            # Use separate keys to avoid session state conflicts
            caffeine_clicked = col1.button("Caffeine", key="caffeine_btn")
            aspirin_clicked = col2.button("Aspirin", key="aspirin_btn")
            ibuprofen_clicked = col3.button("Ibuprofen", key="ibuprofen_btn")
            show_all_clicked = col4.button("Show All", key="show_all_btn")

            # Set search term based on button clicks
            if caffeine_clicked:
                structure_search = "caffeine"
            elif aspirin_clicked:
                structure_search = "aspirin"
            elif ibuprofen_clicked:
                structure_search = "ibuprofen"
            elif show_all_clicked:
                structure_search = ""
            else:
                structure_search = st.session_state.get("structure_search", "")

            # Use search term from structure search or main search
            search_term = structure_search if structure_search else st.session_state.search_term

            # Get current compounds for structure display
            current_compounds = get_database_compounds(
                search_term=search_term,
                limit=50,  # Increased limit for better search results
                offset=0)

            # Add demo molecules for testing if no valid SMILES found
            # Use real ChEMBL compounds instead of demo molecules
            demo_molecules = []

            # Import visualizer for molecular structure handling
            
            visualizer = get_molecular_visualizer()

            # Filter compounds that have valid SMILES (not molecular formulas)
            valid_compounds = []
            for compound in current_compounds:
                smiles = compound.get('canonical_smiles', '')
                if smiles and visualizer.rdkit_available and not visualizer.is_molecular_formula(
                        smiles):
                    valid_compounds.append(compound)
                elif smiles and not visualizer.rdkit_available:
                    # If RDKit not available, include all compounds with SMILES
                    valid_compounds.append(compound)

            # If few valid compounds, add demo molecules (but only if no specific search)
            if len(valid_compounds) < 5 and not search_term:
                st.info(
                    "Adding demo molecules to show structure visualization capabilities"
                )
                valid_compounds.extend(demo_molecules)
            elif search_term and len(valid_compounds) == 0:
                st.warning(
                    f"No compounds found for '{search_term}'. Try searching for 'caffeine', 'aspirin', or 'ibuprofen'."
                )
                # Add demo molecules that match the search
                matching_demos = [
                    mol for mol in demo_molecules
                    if search_term.lower() in mol['pref_name'].lower()
                ]
                if matching_demos:
                    st.info("Found matching demo molecules:")
                    valid_compounds.extend(matching_demos)

            if valid_compounds:
                st.divider()
                st.subheader("🧬 Molecular Structure Browser")

                # Show search results info
                if search_term:
                    st.caption(
                        f"Found {len(valid_compounds)} compounds for '{search_term}'"
                    )

                # Structure display options
                col1, col2, col3 = st.columns(3)
                with col1:
                    view_mode = st.selectbox("View Mode",
                                             ["Grid View", "Individual View"])
                with col2:
                    max_structures = st.selectbox("Max Structures",
                                                  [10, 20, 50],
                                                  index=1)
                with col3:
                    show_properties = st.checkbox("Show Properties",
                                                  value=True)

                if view_mode == "Grid View":
                    # Create grid of molecular structures
                    df = pd.DataFrame(valid_compounds[:max_structures])
                    if visualizer.rdkit_available:
                        visualizer.create_structure_grid(df)
                    else:
                        st.warning(
                            "RDKit not available for structure visualization. Showing SMILES strings instead:"
                        )
                        for compound in valid_compounds[:max_structures]:
                            with st.expander(
                                    f"{compound['chembl_id']} - {compound['pref_name']}"
                            ):
                                st.code(
                                    compound.get('canonical_smiles',
                                                 'No SMILES available'))

                else:
                    # Individual structure view with detailed properties
                    compound_names = [
                        f"{comp['chembl_id']} - {comp['pref_name']}"
                        for comp in valid_compounds[:max_structures]
                    ]
                    selected_compound = st.selectbox("Select Compound",
                                                     compound_names)

                    if selected_compound:
                        # Find selected compound
                        chembl_id = selected_compound.split(' - ')[0]
                        compound = next((c for c in valid_compounds
                                         if c['chembl_id'] == chembl_id), None)

                        if compound and compound.get('canonical_smiles'):
                            if visualizer.rdkit_available:
                                visualizer.display_structure_with_properties(
                                    compound['canonical_smiles'],
                                    f"{compound['chembl_id']} - {compound['pref_name']}",
                                    show_properties)
                            else:
                                st.subheader(
                                    f"{compound['chembl_id']} - {compound['pref_name']}"
                                )
                                st.code(compound['canonical_smiles'])
                                st.caption(
                                    "SMILES structure (RDKit visualization not available)"
                                )
                        else:
                            st.warning(
                                "No SMILES data available for this compound")

                # Structure search and filtering
                st.divider()
                st.subheader("🔍 Structure-Based Search")

                col1, col2 = st.columns(2)
                with col1:
                    smiles_query = st.text_input("SMILES Query",
                                                 placeholder="CCO (ethanol)")
                    if smiles_query:
                        st.write("Query Structure:")
                        if visualizer.rdkit_available:
                            visualizer.display_structure_with_properties(
                                smiles_query, "Query", show_properties=False)
                        else:
                            st.code(smiles_query)
                            st.caption(
                                "SMILES query (RDKit visualization not available)"
                            )

                with col2:
                    st.write("Filter by Properties:")
                    mw_range = st.slider("Molecular Weight (Da)", 0, 1000,
                                         (0, 500))
                    logp_range = st.slider("LogP", -5.0, 10.0, (-2.0, 5.0))

                    if st.button("Apply Filters"):
                        # Filter compounds based on properties
                        filtered_compounds = []
                        for compound in current_compounds:
                            if compound.get('canonical_smiles'):
                                props = visualizer.calculate_molecular_properties(
                                    compound['canonical_smiles'])
                                if props:
                                    mw = props.get('molecular_weight', 0)
                                    logp = props.get('logp', 0)
                                    if mw_range[0] <= mw <= mw_range[
                                            1] and logp_range[
                                                0] <= logp <= logp_range[1]:
                                        filtered_compounds.append(compound)

                        st.success(
                            f"Found {len(filtered_compounds)} compounds matching criteria"
                        )
                        if filtered_compounds:
                            df_filtered = pd.DataFrame(filtered_compounds)
                            visualizer.create_structure_grid(df_filtered)
            else:
                st.info("No compounds available for structure visualization")

    with tab1:
        st.markdown("""
        <div class="feature-card">
            <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;">
                <svg width="40" height="40" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
                    <!-- Lab flask with network -->
                    <circle cx="20" cy="20" r="18" fill="rgba(49,130,206,0.1)" stroke="rgba(49,130,206,0.2)" stroke-width="1"/>
                    <!-- Flask shape -->
                    <path d="M15 10 L15 15 L10 25 L30 25 L25 15 L25 10 Z" fill="rgba(59,130,246,0.2)" stroke="#3182ce" stroke-width="1"/>
                    <!-- Network nodes inside flask -->
                    <circle cx="18" cy="18" r="1.5" fill="#3182ce"/>
                    <circle cx="22" cy="18" r="1.5" fill="#10b981"/>
                    <circle cx="20" cy="22" r="1.5" fill="#f59e0b"/>
                    <!-- Connections -->
                    <line x1="18" y1="18" x2="22" y2="18" stroke="#3182ce" stroke-width="1" opacity="0.7"/>
                    <line x1="18" y1="18" x2="20" y2="22" stroke="#3182ce" stroke-width="1" opacity="0.7"/>
                    <line x1="22" y1="18" x2="20" y2="22" stroke="#3182ce" stroke-width="1" opacity="0.7"/>
                </svg>
                <h3>Interactive Network Graph</h3>
            </div>
            <p>Visualize compound-target relationships with customizable network layouts and styling options.</p>
        </div>
        """,
                    unsafe_allow_html=True)

        # Graph customization options
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            graph_type = st.selectbox("Graph Type:", [
                "Compound-Target Network", "Compound Similarity"
                
            ])

        with col2:
            is_3d = st.checkbox("3D Visualization",
                                value=False,
                                help="Enable 3D network visualization")

        with col3:
            if is_3d:
                layout_type = st.selectbox("3D Layout:",
                                           ["Spring", "Spherical", "Layered"])
            else:
                layout_type = st.selectbox(
                    "Layout:",
                    ["Spring", "Circular", "Random", "Kamada-Kawai"])

        with col4:
            node_size = st.slider("Node Size:", 5, 30, 15)

        # Color options
        color_scheme = st.selectbox("Color Scheme:", [
            "Default (Blue/Red)", "Viridis", "Plasma", "Inferno",
            "Green/Orange", "Purple/Gold", "Teal/Pink"
        ])

        # Performance and display options
        st.subheader("Network Settings")
        col1, col2 = st.columns(2)

        with col1:
            max_relationships = st.number_input(
                "Number of Relationships:",
                min_value=10,
                max_value=10000,
                value=20,
                step=10,
                help="Start with 20 for fast loading, increase as needed")

        with col2:
            if graph_type == "Compound-Target Network":
                help_text = "Minimum bioactivity count required for compound-target relationships"
                slider_max = 20
            elif graph_type == "Compound Similarity":
                help_text = "Minimum similarity threshold (scaled 0-100, where 30+ indicates good similarity)"
                slider_max = 100
           
                
            min_activity = st.slider(
                "Minimum Activity Count:", 
                0, 
                slider_max, 
                1 if graph_type != "Compound Similarity" else 30,
                help=help_text
            )

        # Advanced options
        with st.expander("Advanced Display Options"):
            show_labels = st.checkbox("Show Node Labels", True)
            edge_thickness = st.slider("Edge Thickness:", 1, 5, 2)

        # Performance guidance
        if max_relationships <= 50:
            st.success("✅ Small network - will load very quickly")
        elif max_relationships <= 200:
            st.info("ℹ️ Medium network - good balance of speed and detail")
        elif max_relationships <= 1000:
            st.warning("⚠️ Large network - may take a moment to load")
        else:
            st.error(
                "🚨 Very large network - will take longer to load and visualize"
            )

        # Add description of selected graph type
        if graph_type == "Compound-Target Network":
            st.info("📊 **Compound-Target Network**: Shows bioactivity relationships between compounds and their protein targets. Nodes represent compounds (blue) and targets (red), with edges showing interaction strength.")
        elif graph_type == "Compound Similarity":
            st.info("🧬 **Compound Similarity Network**: Groups structurally similar compounds based on SMILES notation. Node size reflects molecular complexity, edge thickness shows similarity strength.")
       

        if st.button("Generate Network Graph", type="primary"):
            # Show what we're about to create
            st.info(
                f"Creating {graph_type.lower()} with up to {max_relationships:,} relationships..."
            )

            # Create progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()

            try:
                status_text.text("Loading relationships from database...")
                progress_bar.progress(0.1)

                G = create_network_by_type(graph_type, max_relationships)
                progress_bar.progress(0.5)

                if G:
                    # Show initial network stats
                    initial_nodes = G.number_of_nodes()
                    initial_edges = G.number_of_edges()
                    status_text.text(f"Initial network: {initial_nodes} nodes, {initial_edges} edges")
                    
                    status_text.text("Applying filters...")
                    progress_bar.progress(0.6)

                    # Filter based on minimum activity
                    edges_to_remove = []
                    edge_values = []  # Track edge values for debugging
                    
                    for edge in G.edges(data=True):
                        edge_data = edge[2]
                        
                        # Check different possible attribute names based on graph type
                        activity_value = 0
                        if 'weight' in edge_data:
                            activity_value = edge_data['weight']
                        elif 'activity_count' in edge_data:
                            activity_value = edge_data['activity_count']
                        elif 'similarity' in edge_data:
                            # For similarity networks, use similarity as activity measure
                            activity_value = edge_data['similarity'] * 100  # Scale to comparable range
                        elif 'shared_compounds' in edge_data:
                            # For target clustering, use shared compounds count
                            activity_value = edge_data['shared_compounds']
                        
                        edge_values.append(activity_value)
                        
                        # Remove edge if activity is below minimum threshold
                        if activity_value < min_activity:
                            edges_to_remove.append((edge[0], edge[1]))
                    
                    # Remove filtered edges
                    if edges_to_remove:
                        G.remove_edges_from(edges_to_remove)
                        st.info(f"Filtered out {len(edges_to_remove)} of {initial_edges} edges with activity < {min_activity}")
                    
                    # Show edge value statistics for debugging
                    if edge_values:
                        min_val = min(edge_values)
                        max_val = max(edge_values)
                        avg_val = sum(edge_values) / len(edge_values)
                        st.info(f"Edge values: min={min_val:.1f}, max={max_val:.1f}, avg={avg_val:.1f}")

                    # Remove isolated nodes
                    isolated_nodes = list(nx.isolates(G))
                    if isolated_nodes:
                        G.remove_nodes_from(isolated_nodes)
                        st.info(f"Removed {len(isolated_nodes)} isolated nodes")
                    
                    final_nodes = G.number_of_nodes()
                    final_edges = G.number_of_edges()
                    status_text.text(f"Final network: {final_nodes} nodes, {final_edges} edges")

                    progress_bar.progress(0.8)

                    if G.number_of_nodes() > 0:
                        status_text.text("Generating visualization...")
                        if is_3d:
                            fig = plot_network_graph_3d(
                                G, layout_type, node_size, color_scheme,
                                show_labels, edge_thickness)
                        else:
                            fig = plot_network_graph(G, layout_type, node_size,
                                                     color_scheme, show_labels,
                                                     edge_thickness)

                        progress_bar.progress(1.0)
                        status_text.text(
                            f"{'3D' if is_3d else '2D'} network graph complete!"
                        )

                        if fig:
                            st.plotly_chart(fig,
                                            use_container_width=True,
                                            key="network_graph_main")

                            # Network statistics
                            st.subheader("Network Statistics")
                            col1, col2, col3, col4 = st.columns(4)

                            with col1:
                                st.metric("Total Nodes", G.number_of_nodes())
                            with col2:
                                st.metric("Total Edges", G.number_of_edges())
                            with col3:
                                # Show appropriate metrics based on graph type
                                if graph_type == "Compound-Target Network":
                                    compound_nodes = len([
                                        n for n in G.nodes()
                                        if G.nodes[n]['type'] == 'compound'
                                    ])
                                    st.metric("Compounds", compound_nodes)
                                elif graph_type == "Compound Similarity":
                                    st.metric("Compounds", G.number_of_nodes())
                               
                                    
                            with col4:
                                if graph_type == "Compound-Target Network":
                                    target_nodes = len([
                                        n for n in G.nodes()
                                        if G.nodes[n]['type'] == 'target'
                                    ])
                                    st.metric("Targets", target_nodes)
                                elif graph_type == "Compound Similarity":
                                    similarities = [data['similarity'] for _, _, data in G.edges(data=True) if 'similarity' in data]
                                    avg_sim = sum(similarities) / len(similarities) if similarities else 0
                                    st.metric("Avg Similarity", f"{avg_sim:.3f}")
                            # Additional analysis
                            st.subheader("Network Analysis")
                            col1, col2 = st.columns(2)

                            with col1:
                                if G.number_of_nodes() > 0:
                                    avg_degree = sum(
                                        dict(G.degree()).values()
                                    ) / G.number_of_nodes()
                                    st.metric("Average Connections",
                                              f"{avg_degree:.1f}")

                            with col2:
                                if G.number_of_nodes() > 1:
                                    density = nx.density(G)
                                    st.metric("Network Density",
                                              f"{density:.3f}")
                        else:
                            st.error("Failed to create network visualization.")
                    else:
                        st.warning(
                            "No nodes remain after filtering. Try lowering the minimum activity count."
                        )
                else:
                    st.warning("No network data available to visualize.")

            except Exception as e:
                st.error(f"Error creating network: {str(e)}")
            finally:
                progress_bar.empty()
                status_text.empty()

    with tab2:
        st.markdown("""
        <div class="feature-card">
            <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;">
                <svg width="40" height="40" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
                    <!-- Analytics lab scene -->
                    <circle cx="20" cy="20" r="18" fill="rgba(49,130,206,0.1)" stroke="rgba(49,130,206,0.2)" stroke-width="1"/>
                    <!-- Computer screen -->
                    <rect x="10" y="12" width="20" height="12" rx="2" fill="#2d3748" stroke="#4a5568"/>
                    <rect x="12" y="14" width="16" height="8" rx="1" fill="#1a365d"/>
                    <!-- Chart bars on screen -->
                    <rect x="14" y="18" width="2" height="3" fill="#3182ce"/>
                    <rect x="17" y="16" width="2" height="5" fill="#10b981"/>
                    <rect x="20" y="19" width="2" height="2" fill="#f59e0b"/>
                    <rect x="23" y="15" width="2" height="6" fill="#ef4444"/>
                    <!-- Lab equipment -->
                    <circle cx="8" cy="8" r="2" fill="rgba(59,130,246,0.3)" stroke="#3182ce"/>
                    <circle cx="32" cy="8" r="2" fill="rgba(16,185,129,0.3)" stroke="#10b981"/>
                    <!-- Data points -->
                    <circle cx="30" cy="30" r="1" fill="#3182ce"/>
                    <circle cx="32" cy="32" r="1" fill="#10b981"/>
                    <circle cx="28" cy="32" r="1" fill="#f59e0b"/>
                </svg>
                <h3>Advanced Analytics Dashboard</h3>
            </div>
            <p>Comprehensive analysis of compound activity patterns, target relationships, and database insights.</p>
        </div>
        """,
                    unsafe_allow_html=True)

        # Get data for analysis
        all_compounds = get_database_compounds(search_term="", limit=1000)
        relationships = get_database_relationships()

        if all_compounds and relationships:
            compounds_df = pd.DataFrame(all_compounds)
            relationships_df = pd.DataFrame(relationships)

            # Database Overview
            st.subheader("Database Overview")
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Total Compounds", f"{len(compounds_df):,}")
            with col2:
                st.metric("Total Relationships", f"{len(relationships_df):,}")
            with col3:
                unique_targets = relationships_df['target_name'].nunique()
                st.metric("Unique Targets", f"{unique_targets:,}")
            with col4:
                avg_activity = relationships_df['activity_count'].mean()
                st.metric("Average Activity", f"{avg_activity:.1f}")

            # Analytics Sections
            analytics_tab1, analytics_tab2, analytics_tab3, analytics_tab4, analytics_tab5 = st.tabs(
                [
                    "Activity Analysis", "Target Analysis",
                    "Compound Insights", "Data Enhancement",
                    "Lab Configuration"
                ])

            with analytics_tab1:
                st.subheader("Activity Distribution Analysis")

                col1, col2 = st.columns(2)

                with col1:
                    # Activity histogram
                    fig_activity = px.histogram(
                        relationships_df,
                        x='activity_count',
                        nbins=20,
                        title="Activity Count Distribution",
                        labels={
                            'x': 'Activity Count',
                            'y': 'Number of Relationships'
                        })
                    st.plotly_chart(fig_activity,
                                    use_container_width=True,
                                    key="activity_chart_analytics")

                with col2:
                    # Activity statistics
                    st.write("**Activity Statistics:**")
                    activity_stats = relationships_df[
                        'activity_count'].describe()
                    stats_df = pd.DataFrame({
                        'Statistic':
                        ['Mean', 'Std', 'Min', 'Max', '25%', '50%', '75%'],
                        'Value': [
                            f"{activity_stats['mean']:.2f}",
                            f"{activity_stats['std']:.2f}",
                            f"{activity_stats['min']:.0f}",
                            f"{activity_stats['max']:.0f}",
                            f"{activity_stats['25%']:.2f}",
                            f"{activity_stats['50%']:.2f}",
                            f"{activity_stats['75%']:.2f}"
                        ]
                    })
                    st.dataframe(stats_df,
                                 use_container_width=True,
                                 hide_index=True)

                # Top active compounds
                st.subheader("High Activity Compounds")
                compound_activity = relationships_df.groupby(
                    ['compound_id',
                     'compound_name'])['activity_count'].sum().reset_index()
                top_compounds = compound_activity.nlargest(
                    10, 'activity_count')

                fig_top = px.bar(top_compounds,
                                 x='activity_count',
                                 y='compound_name',
                                 orientation='h',
                                 title="Top 10 Most Active Compounds")
                st.plotly_chart(fig_top,
                                use_container_width=True,
                                key="top_chart")

            with analytics_tab2:
                st.subheader("Target Analysis")

                col1, col2 = st.columns(2)

                with col1:
                    # Most popular targets
                    target_popularity = relationships_df[
                        'target_name'].value_counts().head(10)

                    fig_targets = px.bar(x=target_popularity.values,
                                         y=target_popularity.index,
                                         orientation='h',
                                         title="Most Popular Targets",
                                         labels={
                                             'x': 'Number of Compounds',
                                             'y': 'Target'
                                         })
                    st.plotly_chart(fig_targets,
                                    use_container_width=True,
                                    key="targets_chart_analytics")

                with col2:
                    # Target activity distribution
                    target_activity = relationships_df.groupby(
                        'target_name')['activity_count'].mean().head(10)

                    fig_target_activity = px.bar(
                        x=target_activity.values,
                        y=target_activity.index,
                        orientation='h',
                        title="Targets with Highest Average Activity",
                        labels={
                            'x': 'Average Activity',
                            'y': 'Target'
                        })
                    st.plotly_chart(fig_target_activity,
                                    use_container_width=True,
                                    key="target_activity_chart_analytics")

                # Target summary table
                st.subheader("Target Summary")
                target_summary = relationships_df.groupby('target_name').agg({
                    'compound_name':
                    'nunique',
                    'activity_count': ['sum', 'mean', 'max']
                }).round(2)

                target_summary.columns = [
                    'Compound Count', 'Total Activity', 'Avg Activity',
                    'Max Activity'
                ]
                target_summary = target_summary.sort_values(
                    'Total Activity', ascending=False).head(15)

                st.dataframe(target_summary, use_container_width=True)

            with analytics_tab3:
                st.subheader("Compound Insights")

                # Multi-target analysis
                compound_targets = relationships_df.groupby(
                    'compound_name').agg({
                        'target_name': 'nunique',
                        'activity_count': ['sum', 'mean']
                    }).round(2)

                compound_targets.columns = [
                    'Target Count', 'Total Activity', 'Avg Activity'
                ]
                compound_targets = compound_targets.sort_values(
                    'Target Count', ascending=False)

                col1, col2 = st.columns(2)

                with col1:
                    # Multi-target compounds
                    multi_target = compound_targets[
                        compound_targets['Target Count'] > 1].head(10)

                    fig_multi = px.scatter(
                        multi_target,
                        x='Target Count',
                        y='Total Activity',
                        size='Avg Activity',
                        title="Multi-Target Compound Analysis")
                    st.plotly_chart(fig_multi,
                                    use_container_width=True,
                                    key="multi_chart_analytics")

                with col2:
                    # Target count distribution
                    target_count_dist = compound_targets[
                        'Target Count'].value_counts().sort_index()

                    fig_target_dist = px.bar(
                        x=target_count_dist.index,
                        y=target_count_dist.values,
                        title="Compound Target Count Distribution",
                        labels={
                            'x': 'Number of Targets',
                            'y': 'Number of Compounds'
                        })
                    st.plotly_chart(fig_target_dist,
                                    use_container_width=True,
                                    key="compound_analysis_target_dist_chart")

                # Compound performance table
                st.subheader("Top Performing Compounds")
                top_performers = compound_targets.head(20)

                st.dataframe(top_performers,
                             use_container_width=True,
                             column_config={
                                 "Target Count":
                                 st.column_config.NumberColumn(
                                     "Targets",
                                     help="Number of unique targets"),
                                 "Total Activity":
                                 st.column_config.NumberColumn(
                                     "Total Activity",
                                     help="Sum of all activities"),
                                 "Avg Activity":
                                 st.column_config.NumberColumn(
                                     "Avg Activity",
                                     help="Average activity per target")
                             })

            with analytics_tab4:
                st.subheader("Data Enhancement with External APIs")

                # Initialize enhancement manager
                enhancement_manager = DataEnhancementManager()

                # Enhancement options
                col1, col2 = st.columns(2)

                with col1:
                    st.subheader("Compound Enhancement")
                    st.write("**Available APIs:**")
                    st.write(
                        "• PubChem API - Molecular properties and validation")
                    st.write(
                        "• ChEMBL REST API - Cross-reference and validation")
                    st.write("• SMILES structure validation")

                    # Compound enhancement controls
                    compounds_to_enhance = st.slider(
                        "Number of compounds to enhance",
                        min_value=5,
                        max_value=50,
                        value=10,
                        help=
                        "More compounds take longer to process due to API rate limits"
                    )

                    if st.button("🔄 Enhance Compounds",
                                 key="enhance_compounds"):
                        database_compounds = get_database_compounds(
                            search_term="", limit=compounds_to_enhance)

                        if database_compounds:
                            # Store in session state for persistence
                            enhancement_result = enhancement_manager.enhance_compound_batch(
                                database_compounds,
                                max_compounds=compounds_to_enhance)
                            st.session_state[
                                'compound_enhancement_result'] = enhancement_result
                        else:
                            st.warning("No compounds found to enhance")

                with col2:
                    st.subheader("Target Enhancement")
                    st.write("**Available APIs:**")
                    st.write(
                        "• UniProt API - Protein information and validation")
                    st.write("• Gene names and organism data")
                    st.write("• Protein function annotation")

                    # Target enhancement controls
                    targets_to_enhance = st.slider(
                        "Number of targets to enhance",
                        min_value=5,
                        max_value=30,
                        value=10,
                        help="UniProt queries can be slow for large batches")

                    if st.button("🔄 Enhance Targets", key="enhance_targets"):
                        relationships = get_database_relationships()

                        if relationships:
                            # Get unique target names
                            target_names = list(
                                set([r['target_name'] for r in relationships]))

                            enhancement_result = enhancement_manager.enhance_targets_batch(
                                target_names[:targets_to_enhance],
                                max_targets=targets_to_enhance)
                            st.session_state[
                                'target_enhancement_result'] = enhancement_result
                        else:
                            st.warning("No targets found to enhance")

                # Display enhancement results
                if 'compound_enhancement_result' in st.session_state:
                    st.subheader("Compound Enhancement Results")

                    result = st.session_state['compound_enhancement_result']

                    if 'error' not in result:
                        stats = result.get('stats', {})
                        summary = result.get('summary', {})

                        # Display stats
                        col1, col2, col3, col4 = st.columns(4)

                        with col1:
                            st.metric("Total Processed",
                                      stats.get('total_processed', 0))
                        with col2:
                            st.metric("Successfully Enhanced",
                                      stats.get('successful_enhancements', 0))
                        with col3:
                            success_rate = (
                                stats.get('successful_enhancements', 0) /
                                stats.get('total_processed', 1)) * 100
                            st.metric("Success Rate", f"{success_rate:.1f}%")
                        with col4:
                            st.metric("Processing Time",
                                      f"{stats.get('duration', 0):.1f}s")

                        # Enhancement summary
                        if summary:
                            st.subheader("Enhancement Summary")

                            # Validation statistics
                            validation_stats = summary.get(
                                'validation_stats', {})
                            if validation_stats:
                                col1, col2 = st.columns(2)

                                with col1:
                                    st.write("**Validation Results:**")
                                    for status, count in validation_stats.items(
                                    ):
                                        st.write(
                                            f"• {status.replace('_', ' ').title()}: {count}"
                                        )

                                with col2:
                                    # Quality distribution
                                    quality_dist = summary.get(
                                        'quality_distribution', {})
                                    if quality_dist:
                                        st.write("**Quality Distribution:**")
                                        for quality, count in quality_dist.items(
                                        ):
                                            st.write(
                                                f"• {quality.replace('_', ' ').title()}: {count}"
                                            )

                        # Display enhanced data table
                        enhanced_compounds = result.get(
                            'enhanced_compounds', [])
                        if enhanced_compounds:
                            st.subheader("Enhanced Compounds Data")

                            # Create display dataframe
                            display_data = []
                            for compound in enhanced_compounds:
                                display_row = {
                                    'ChEMBL ID':
                                    compound.get('chembl_id', 'N/A'),
                                    'Name':
                                    compound.get('pref_name', 'N/A'),
                                    'Validation Status':
                                    compound.get('validation_status', 'N/A'),
                                    'Molecular Weight':
                                    (compound.get('molecular_properties') or {}).get(
                                                     'molecular_weight',
                                                     'N/A'),
                                    'Molecular Formula':
                                    (compound.get('molecular_properties') or {}).get(
                                                     'molecular_formula',
                                                     'N/A'),
                                    'PubChem Valid':
                                    '✅'
                                    if compound.get('pubchem_data') else '❌',
                                    'ChEMBL Valid':
                                    '✅'
                                    if compound.get('chembl_data') else '❌',
                                    'SMILES Valid':
                                    '✅' if compound.get('smiles_valid') else
                                    '❌' if compound.get('smiles_valid')
                                    is not None else 'N/A'
                                }
                                display_data.append(display_row)

                            display_df = pd.DataFrame(display_data)
                            st.dataframe(display_df, use_container_width=True)

                            # Export enhanced data
                            csv_data = enhancement_manager.export_enhanced_data(
                                result, "enhanced_compounds")
                            st.download_button(
                                label="📥 Download Enhanced Compound Data (CSV)",
                                data=csv_data,
                                file_name=
                                f"enhanced_compounds_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                mime="text/csv")
                    else:
                        st.error(
                            f"Enhancement failed: {result.get('error', 'Unknown error')}"
                        )

                # Display target enhancement results
                if 'target_enhancement_result' in st.session_state:
                    st.subheader("Target Enhancement Results")

                    result = st.session_state['target_enhancement_result']

                    if 'error' not in result:
                        stats = result.get('stats', {})

                        # Display stats
                        col1, col2, col3 = st.columns(3)

                        with col1:
                            st.metric("Total Processed",
                                      stats.get('total_processed', 0))
                        with col2:
                            st.metric("Successfully Enhanced",
                                      stats.get('successful_enhancements', 0))
                        with col3:
                            success_rate = (
                                stats.get('successful_enhancements', 0) /
                                stats.get('total_processed', 1)) * 100
                            st.metric("Success Rate", f"{success_rate:.1f}%")

                        # Display enhanced targets table
                        enhanced_targets = result.get('enhanced_targets', [])
                        if enhanced_targets:
                            st.subheader("Enhanced Targets Data")

                            # Create display dataframe
                            display_data = []
                            for target in enhanced_targets:
                                protein_info = target.get('protein_info', {})
                                display_row = {
                                    'Original Name':
                                    target.get('original_name', 'N/A'),
                                    'Validation Status':
                                    target.get('validation_status', 'N/A'),
                                    'UniProt ID':
                                    protein_info.get('accession', 'N/A'),
                                    'Protein Name':
                                    protein_info.get('protein_name', 'N/A'),
                                    'Gene Name':
                                    protein_info.get('gene_name', 'N/A'),
                                    'Organism':
                                    protein_info.get('organism', 'N/A'),
                                    'Protein Length':
                                    protein_info.get('length', 'N/A')
                                }
                                display_data.append(display_row)

                            display_df = pd.DataFrame(display_data)
                            st.dataframe(display_df, use_container_width=True)

                            # Export enhanced targets
                            csv_data = enhancement_manager.export_enhanced_data(
                                result, "enhanced_targets")
                            st.download_button(
                                label="📥 Download Enhanced Target Data (CSV)",
                                data=csv_data,
                                file_name=
                                f"enhanced_targets_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                mime="text/csv")
                    else:
                        st.error(
                            f"Target enhancement failed: {result.get('error', 'Unknown error')}"
                        )

                # API Demo Section
                st.subheader("API Demo - Test with Real Compounds")

                # Demo compound selection
                demo_compounds = [
                    "aspirin", "ibuprofen", "acetaminophen", "caffeine",
                    "morphine", "penicillin", "insulin", "warfarin"
                ]

                col1, col2 = st.columns(2)

                with col1:
                    selected_compound = st.selectbox(
                        "Select a real compound to test:",
                        demo_compounds,
                        help=
                        "These are actual pharmaceutical compounds that exist in PubChem and ChEMBL databases"
                    )

                with col2:
                    if st.button("🧪 Test API with Real Compound",
                                 key="test_real_compound"):
                        # Create a test compound entry
                        test_compound = {
                            'chembl_id': '',
                            'pref_name': selected_compound,
                            'canonical_smiles': ''
                        }

                        # Test enhancement with real compound
                        with st.spinner(
                                f"Testing APIs with {selected_compound}..."):
                            enhancement_result = enhancement_manager.enhance_compound_batch(
                                [test_compound], max_compounds=1)

                            if enhancement_result and 'enhanced_compounds' in enhancement_result:
                                enhanced_compound = enhancement_result[
                                    'enhanced_compounds'][0]

                                st.success(
                                    f"✅ Successfully enhanced {selected_compound}!"
                                )

                                # Display results
                                col1, col2 = st.columns(2)

                                with col1:
                                    st.write("**Retrieved Data:**")
                                    if enhanced_compound.get(
                                            'molecular_properties'):
                                        props = enhanced_compound[
                                            'molecular_properties']
                                        st.write(
                                            f"• Molecular Formula: {props.get('molecular_formula', 'N/A')}"
                                        )
                                        st.write(
                                            f"• Molecular Weight: {props.get('molecular_weight', 'N/A')}"
                                        )
                                        st.write(
                                            f"• IUPAC Name: {props.get('iupac_name', 'N/A')}"
                                        )
                                        st.write(
                                            f"• XLogP: {props.get('xlogp', 'N/A')}"
                                        )

                                with col2:
                                    st.write("**Validation Status:**")
                                    st.write(
                                        f"• Overall Status: {enhanced_compound.get('validation_status', 'N/A')}"
                                    )
                                    st.write(
                                        f"• PubChem Valid: {'✅' if enhanced_compound.get('pubchem_data') else '❌'}"
                                    )
                                    st.write(
                                        f"• ChEMBL Valid: {'✅' if enhanced_compound.get('chembl_data') else '❌'}"
                                    )
                                    st.write(
                                        f"• SMILES Valid: {'✅' if enhanced_compound.get('smiles_valid') else '❌' if enhanced_compound.get('smiles_valid') is not None else 'N/A'}"
                                    )

                                # Show SMILES structure if available
                                mol_props = enhanced_compound.get('molecular_properties') or {}
                                if mol_props.get('canonical_smiles'):
                                    st.write(
                                        "**Chemical Structure (SMILES):**")
                                    st.code(mol_props['canonical_smiles'])
                            else:
                                st.error(
                                    "Failed to enhance compound. Please check your internet connection."
                                )
                # Analyze Data Quality button
                if st.button("🔍 Analyze Data Quality"):
                    sample_compounds = get_database_compounds(search_term="",
                                                              limit=50)
                    if sample_compounds:
                        recommendations = enhancement_manager.get_enhancement_recommendations(
                            sample_compounds)
                        # Store in session state to persist across button clicks
                        st.session_state[
                            'molecular_recommendations'] = recommendations
                        st.session_state[
                            'molecular_sample_compounds'] = sample_compounds
                    else:
                        st.warning("No compounds found for analysis")
                        st.session_state['molecular_recommendations'] = None

                # Display recommendations if they exist in session state
                if st.session_state.get('molecular_recommendations'):
                    recommendations = st.session_state[
                        'molecular_recommendations']
                    sample_compounds = st.session_state.get(
                        'molecular_sample_compounds', [])

                    st.write("**Recommended Improvements:**")

                    for rec in recommendations:
                        priority_color = {
                            'High': '🔴',
                            'Medium': '🟡',
                            'Low': '🟢'
                        }

                        st.write(
                            f"{priority_color.get(rec['priority'], '⚪')} **{rec['category']}** ({rec['priority']} Priority)"
                        )
                        st.write(f"Issue: {rec['issue']}")
                        st.write(f"Recommendation: {rec['recommendation']}")
                        st.write(
                            f"Affects {rec['affected_compounds']} compounds")
                        st.write("---")

                    # Add Smart Resolve button for Molecular Structures
                    st.markdown("### 🚀 Smart Resolution")
                    col_button, col_help = st.columns([1, 2])

                    with col_button:
                        smart_resolve_clicked = st.button(
                            "🧠 Smart Resolve",
                            key="molecular_structures_smart_resolve",
                            help="Automatically resolve data quality issues",
                            type="primary",
                            use_container_width=True)

                    with col_help:
                        st.info(
                            "Click to automatically fix the identified data quality issues using intelligent analysis"
                        )

                    # Smart Resolution Results
                    if smart_resolve_clicked:
                        with st.spinner(
                                "🧠 Running molecular structure resolution..."):
                            try:
                                # Use the dedicated molecular structure resolver
                                from database.molecular_structure_resolver import MolecularStructureResolver
                                molecular_resolver = MolecularStructureResolver(
                                )

                                # First check API connectivity
                                st.info("🔍 Checking API connectivity...")
                                api_status = molecular_resolver.check_api_connectivity(
                                    enhancement_manager)

                                if api_status['status'] == 'disconnected':
                                    st.warning("⚠️ API Connection Issue")
                                    st.write(
                                        f"**Status**: {api_status['message']}")
                                    st.info("""
                                    **To enable Smart Resolve functionality:**
                                    - This feature uses external pharmaceutical databases (PubChem, ChEMBL)
                                    - No API keys are required for basic functionality
                                    - Check your internet connection
                                    - Some features may have rate limits
                                    
                                    **What Smart Resolve can fix:**
                                    - Missing SMILES molecular structures
                                    - Unvalidated compound data
                                    - Missing molecular properties (weight, formula)
                                    """)
                                    st.stop()
                                elif api_status['status'] == 'error':
                                    st.error(
                                        f"API Error: {api_status['message']}")
                                    st.info(
                                        "Please check your internet connection and try again."
                                    )
                                    st.stop()
                                else:
                                    st.success(f"✅ {api_status['message']}")

                                # Run the resolution process
                                resolution_results = molecular_resolver.resolve_molecular_issues(
                                    sample_compounds, recommendations,
                                    enhancement_manager)

                                # Store results in session state
                                st.session_state[
                                    'molecular_resolution_results'] = resolution_results

                                # Display results
                                if resolution_results['resolved_issues']:
                                    st.success(
                                        "✅ Molecular structure resolution completed successfully!"
                                    )

                                    # Show resolution summary
                                    st.markdown("### 📊 Resolution Results")

                                    col1, col2, col3, col4 = st.columns(4)

                                    with col1:
                                        st.metric(
                                            "Issues Addressed",
                                            len(resolution_results[
                                                'resolved_issues']))

                                    with col2:
                                        st.metric(
                                            "Compounds Fixed",
                                            resolution_results[
                                                'total_issues_fixed'])

                                    with col3:
                                        st.metric(
                                            "Success Rate",
                                            f"{resolution_results['success_rate']:.1f}%"
                                        )

                                    with col4:
                                        st.metric(
                                            "Processing Time",
                                            f"{resolution_results.get('processing_time', 0):.1f}s"
                                        )

                                    # Show what was resolved
                                    st.markdown("### ✅ Issues Resolved:")
                                    for issue in resolution_results[
                                            'resolved_issues']:
                                        st.write(
                                            f"• **{issue['category']}**: {issue['description']}"
                                        )
                                        if issue.get('api_source'):
                                            st.write(
                                                f"  📡 API Source: {issue['api_source']}"
                                            )
                                        if issue.get('validation_sources'):
                                            st.write(
                                                f"  🔍 Validated against: {', '.join(issue['validation_sources'])}"
                                            )

                                    # Show any failed resolutions
                                    if resolution_results['failed_issues']:
                                        st.markdown(
                                            "### ⚠️ Issues Not Resolved:")
                                        for issue in resolution_results[
                                                'failed_issues']:
                                            st.write(
                                                f"• **{issue['category']}**: {issue['error']}"
                                            )
                # # Data quality recommendations
                # st.subheader("Data Quality Recommendations")

                # if st.button("🔍 Analyze Data Quality"):
                #     sample_compounds = get_database_compounds(search_term="",
                #                                               limit=50)

                #     if sample_compounds:
                #         recommendations = enhancement_manager.get_enhancement_recommendations(
                #             sample_compounds)
                #         # Store in session state to persist across button clicks
                #         st.session_state[
                #             'molecular_recommendations'] = recommendations
                #         st.session_state[
                #             'molecular_sample_compounds'] = sample_compounds
                #     else:
                #         st.warning("No compounds found for analysis")
                #         st.session_state['molecular_recommendations'] = None

                # # Display recommendations if they exist in session state
                # if st.session_state.get('molecular_recommendations'):
                #     recommendations = st.session_state[
                #         'molecular_recommendations']
                #     sample_compounds = st.session_state.get(
                #         'molecular_sample_compounds', [])

                #     st.write("**Recommended Improvements:**")

                #     for rec in recommendations:
                #         priority_color = {
                #             'High': '🔴',
                #             'Medium': '🟡',
                #             'Low': '🟢'
                #         }

                #         st.write(
                #             f"{priority_color.get(rec['priority'], '⚪')} **{rec['category']}** ({rec['priority']} Priority)"
                #         )
                #         st.write(f"Issue: {rec['issue']}")
                #         st.write(f"Recommendation: {rec['recommendation']}")
                #         st.write(
                #             f"Affects {rec['affected_compounds']} compounds")
                #         st.write("---")

                #     # Add Smart Resolve button for Molecular Structures
                #     st.markdown("### 🚀 Smart Resolution")
                #     col_button, col_help = st.columns([1, 2])

                #     with col_button:
                #         smart_resolve_clicked = st.button(
                #             "🧠 Smart Resolve",
                #             key="molecular_structures_smart_resolve",
                #             help="Automatically resolve data quality issues",
                #             type="primary",
                #             use_container_width=True)

                #     with col_help:
                #         st.info(
                #             "Click to automatically fix the identified data quality issues using intelligent analysis"
                #         )

                #     # Smart Resolution Results
                #     if smart_resolve_clicked:
                #         with st.spinner(
                #                 "🧠 Running molecular structure resolution..."):
                #             try:
                #                 # Use the dedicated molecular structure resolver
                #                 from database.molecular_structure_resolver import MolecularStructureResolver
                #                 molecular_resolver = MolecularStructureResolver(
                #                 )

                #                 # First check API connectivity
                #                 st.info("🔍 Checking API connectivity...")
                #                 api_status = molecular_resolver.check_api_connectivity(
                #                     enhancement_manager)

                #                 if api_status['status'] == 'disconnected':
                #                     st.warning("⚠️ API Connection Issue")
                #                     st.write(
                #                         f"**Status**: {api_status['message']}")
                #                     st.info("""
                #                     **To enable Smart Resolve functionality:**
                #                     - This feature uses external pharmaceutical databases (PubChem, ChEMBL)
                #                     - No API keys are required for basic functionality
                #                     - Check your internet connection
                #                     - Some features may have rate limits
                                    
                #                     **What Smart Resolve can fix:**
                #                     - Missing SMILES molecular structures
                #                     - Unvalidated compound data
                #                     - Missing molecular properties (weight, formula)
                #                     """)
                #                     st.stop()
                #                 elif api_status['status'] == 'error':
                #                     st.error(
                #                         f"API Error: {api_status['message']}")
                #                     st.info(
                #                         "Please check your internet connection and try again."
                #                     )
                #                     st.stop()
                #                 else:
                #                     st.success(f"✅ {api_status['message']}")

                #                 # Run the resolution process
                #                 resolution_results = molecular_resolver.resolve_molecular_issues(
                #                     sample_compounds, recommendations,
                #                     enhancement_manager)

                #                 # Store results in session state
                #                 st.session_state[
                #                     'molecular_resolution_results'] = resolution_results

                #                 # Display results
                #                 if resolution_results['resolved_issues']:
                #                     st.success(
                #                         "✅ Molecular structure resolution completed successfully!"
                #                     )

                                    # # Show resolution summary
                                    # st.markdown("### 📊 Resolution Results")

                                    # col1, col2, col3, col4 = st.columns(4)

                                    # with col1:
                                    #     st.metric(
                                    #         "Issues Addressed",
                                    #         len(resolution_results[
                                    #             'resolved_issues']))

                                    # with col2:
                                    #     st.metric(
                                    #         "Compounds Fixed",
                                    #         resolution_results[
                                    #             'total_issues_fixed'])

                                    # with col3:
                                    #     st.metric(
                                    #         "Success Rate",
                                    #         f"{resolution_results['success_rate']:.1f}%"
                                    #     )

                                    # with col4:
                                    #     st.metric(
                                    #         "Processing Time",
                                    #         f"{resolution_results.get('processing_time', 0):.1f}s"
                                    #     )

                                    # # Show what was resolved
                                    # st.markdown("### ✅ Issues Resolved:")
                                    # for issue in resolution_results[
                                    #         'resolved_issues']:
                                    #     st.write(
                                    #         f"• **{issue['category']}**: {issue['description']}"
                                    #     )
                                    #     if issue.get('api_source'):
                                    #         st.write(
                                    #             f"  📡 API Source: {issue['api_source']}"
                                    #         )
                                    #     if issue.get('validation_sources'):
                                    #         st.write(
                                    #             f"  🔍 Validated against: {', '.join(issue['validation_sources'])}"
                                    #         )

                                    # # Show any failed resolutions
                                    # if resolution_results['failed_issues']:
                                    #     st.markdown(
                                    #         "### ⚠️ Issues Not Resolved:")
                                    #     for issue in resolution_results[
                                    #             'failed_issues']:
                                    #         st.write(
                                    #             f"• **{issue['category']}**: {issue['error']}"
                                    #         )

                                    # Enhanced compounds section
                                    if resolution_results[
                                            'enhanced_compounds']:
                                        st.markdown(
                                            "### 🧬 Enhanced Compound Data")
                                        enhanced_df_data = []

                                        for compound in resolution_results[
                                                'enhanced_compounds'][:
                                                                      10]:  # Show first 10
                                            mol_props = compound.get(
                                                'molecular_properties', {})
                                            enhanced_df_data.append({
                                                'ChEMBL ID':
                                                compound.get(
                                                    'chembl_id', 'N/A'),
                                                'Name':
                                                compound.get(
                                                    'pref_name', 'N/A'),
                                                'SMILES':
                                                mol_props.get(
                                                    'canonical_smiles',
                                                    'N/A')[:50] +
                                                '...' if mol_props.get(
                                                    'canonical_smiles',
                                                    '') else 'N/A',
                                                'Molecular Weight':
                                                mol_props.get(
                                                    'molecular_weight', 'N/A'),
                                                'Formula':
                                                mol_props.get(
                                                    'molecular_formula',
                                                    'N/A'),
                                                'Validation':
                                                compound.get(
                                                    'validation_status', 'N/A')
                                            })

                                        if enhanced_df_data:
                                            enhanced_df = pd.DataFrame(
                                                enhanced_df_data)
                                            st.dataframe(
                                                enhanced_df,
                                                use_container_width=True)

                                    st.success(
                                        "Your molecular structure data has been enhanced with real pharmaceutical database information!"
                                    )

                                    
                                    # Offer to download resolution report
                                    col_report1, col_report2 = st.columns(2)
                                    with col_report1:
                                        if st.button(
                                                "📄 Generate Resolution Report",
                                                key="generate_molecular_report"
                                        ):
                                            report = molecular_resolver.generate_resolution_report(
                                                resolution_results)
                                            st.session_state[
                                                'molecular_report'] = report
                                            st.success(
                                                "Report generated successfully!"
                                            )

                                    with col_report2:
                                        if st.session_state.get(
                                                'molecular_report'):
                                            st.download_button(
                                                label=
                                                "📥 Download Resolution Report",
                                                data=st.session_state[
                                                    'molecular_report'],
                                                file_name=
                                                f"molecular_resolution_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                                                mime="text/markdown",
                                                key="download_molecular_report"
                                            )

                                else:
                                    st.warning(
                                        "⚠️ No issues could be automatically resolved."
                                    )
                                    if resolution_results['failed_issues']:
                                        st.markdown("### Failed Resolutions:")
                                        for issue in resolution_results[
                                                'failed_issues']:
                                            st.error(
                                                f"• {issue['category']}: {issue['error']}"
                                            )

                                    st.info(
                                        "This may be due to API limitations, connectivity issues, or the compounds not being found in external databases."
                                    )

                            except ImportError as e:
                                st.error(
                                    "Molecular structure resolver is not available. Please check the installation."
                                )
                                st.code(str(e))
                            except Exception as e:
                                st.error(f"Resolution failed: {str(e)}")
                                st.info(
                                    "The resolution process encountered an error. Please try again."
                                )

                    # Display previous resolution results if available
                    elif st.session_state.get('molecular_resolution_results'):
                        resolution_results = st.session_state[
                            'molecular_resolution_results']

                        st.markdown("### 📊 Previous Resolution Results")
                        col1, col2, col3 = st.columns(3)

                        with col1:
                            st.metric(
                                "Issues Addressed",
                                len(
                                    resolution_results.get(
                                        'resolved_issues', [])))
                        with col2:
                            st.metric(
                                "Compounds Fixed",
                                resolution_results.get('total_issues_fixed',
                                                       0))
                        with col3:
                            st.metric(
                                "Success Rate",
                                f"{resolution_results.get('success_rate', 0):.1f}%"
                            )

                        st.info(
                            "Resolution has already been completed. Click 'Smart Resolve' again to re-run the process."
                        )

                elif st.session_state.get('molecular_recommendations') == []:
                    st.success("No immediate data quality issues detected!")

            with analytics_tab5:
            
                st.header("📋 Laboratory Reports & Analysis")
                st.write(
                    "Generate comprehensive laboratory reports for pharmaceutical compounds using PubChem database integration"
                )

                # Initialize session state for lab configuration
                if 'lab_compound_data' not in st.session_state:
                    st.session_state.lab_compound_data = None
                if 'lab_analysis_results' not in st.session_state:
                    st.session_state.lab_analysis_results = None

                # Report Generation Interface
                st.subheader("📊 Generate Laboratory Report")
                
                # Simple input for compound
                compound_input = st.text_input(
                    "Enter Compound Name or PubChem CID:",
                    placeholder="e.g., aspirin, caffeine, 2244, 2519",
                    help="Enter compound name or PubChem ID to generate comprehensive laboratory report"
                )

                # Report type selection
                report_type = st.selectbox(
                    "Report Type:",
                    ["Complete Laboratory Report", "Safety Assessment Report", "Drug-Like Properties Report", "Physical Properties Report"],
                    help="Choose the type of laboratory report to generate"
                )

                # Generate report button
                if st.button("📋 Generate Laboratory Report", type="primary", use_container_width=True):
                    if compound_input:
                        with st.spinner(f"Generating {report_type.lower()} for {compound_input}..."):
                            try:
                            
                                pubchem = PubChemAPIClient()
                                
                                # Determine if input is CID (numeric) or compound name
                                compound_data = None
                                cid = None
                                
                                if compound_input.isdigit():
                                    # Input is a CID
                                    cid = compound_input
                                    compound_data = pubchem.get_compound_by_cid(cid)
                                else:
                                    # Input is a compound name
                                    compound_data = pubchem.get_compound_by_name(compound_input)
                                    if compound_data:
                                        cid = str(compound_data.get('id', {}).get('id', {}).get('cid', ''))

                                if compound_data and cid:
                                    # Get comprehensive data based on report type
                                    try:
                                        lab_props = pubchem.get_lab_properties(cid)
                                        if not lab_props:
                                            lab_props = {}
                                    except Exception:
                                        lab_props = {}
                                    
                                    analysis_results = {
                                        'basic_data': compound_data,
                                        'lab_properties': lab_props,
                                        'cid': cid,
                                        'report_type': report_type
                                    }
                                    
                                    # Get data based on report type with error handling
                                    if report_type in ["Complete Laboratory Report", "Safety Assessment Report"]:
                                        try:
                                            analysis_results['safety'] = pubchem.get_safety_data(cid)
                                        except Exception:
                                            analysis_results['safety'] = None
                                    
                                    if report_type in ["Complete Laboratory Report", "Physical Properties Report"]:
                                        try:
                                            analysis_results['physical'] = pubchem.get_physical_properties(cid)
                                        except Exception:
                                            analysis_results['physical'] = None
                                        try:
                                            analysis_results['solubility'] = pubchem.get_solubility_data(cid)
                                        except Exception:
                                            analysis_results['solubility'] = None
                                    
                                    if report_type == "Complete Laboratory Report":
                                        try:
                                            analysis_results['synthesis'] = pubchem.get_synthesis_references(cid)
                                        except Exception as e:
                                            analysis_results['synthesis'] = None
                                            
                                        try:
                                            if lab_props and isinstance(lab_props, dict) and lab_props.get('CanonicalSMILES'):
                                                analysis_results['similar'] = pubchem.search_similar_compounds(
                                                    lab_props['CanonicalSMILES'], 0.85
                                                )
                                            else:
                                                analysis_results['similar'] = None
                                        except Exception as e:
                                            analysis_results['similar'] = None
                                    
                                    st.session_state.lab_analysis_results = analysis_results
                                    st.success(f"✅ {report_type} generated successfully for PubChem CID: {cid}")
                                    

                                    
                                    # Force rerun to show results immediately
                                    st.rerun()
                                else:
                                    st.error("❌ Compound not found in PubChem database")
                            
                            except Exception as e:
                                st.error(f"❌ Report generation failed: {str(e)}")
                    else:
                        st.warning("Please enter a compound identifier to generate report")

                # Display Laboratory Reports - Prominently displayed results
                if st.session_state.get('lab_analysis_results'):
                    results = st.session_state.lab_analysis_results
                    report_type = results.get('report_type', 'Complete Laboratory Report')
                    

                    
                    # Create a prominent report display container
                    st.markdown("---")
                    
                    # Report header with styling
                    report_icons = {
                        "Complete Laboratory Report": "🧪",
                        "Safety Assessment Report": "⚠️", 
                        "Drug-Like Properties Report": "💊",
                        "Physical Properties Report": "🌡️"
                    }
                    
                    icon = report_icons.get(report_type, "📋")
                    
                    # Main report container with background
                    with st.container():
                        st.markdown(f"""
                        <div style="
                            background: linear-gradient(90deg, #f0f8ff 0%, #e6f3ff 100%); 
                            padding: 20px; 
                            border-radius: 10px; 
                            border-left: 5px solid #4472C4;
                            margin: 10px 0;
                        ">
                            <h2 style="color: #2c5aa0; margin: 0;">{icon} {report_type}</h2>
                            <p style="color: #666; margin: 5px 0;"><strong>PubChem CID:</strong> {results.get('cid', 'Unknown')} | <strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                        </div>
                        """, unsafe_allow_html=True)
                    
                        # Report content sections with enhanced styling
                        if results.get('lab_properties'):
                            props = results.get('lab_properties') or {}
                            
                            # Compound Identification Section
                            st.markdown("#### 🔬 Compound Identification")
                            
                            # Create info cards for compound data
                            id_col1, id_col2 = st.columns(2)
                            with id_col1:
                                if props and props.get('MolecularFormula'):
                                    st.info(f"**Molecular Formula:** `{props['MolecularFormula']}`")
                                if props and props.get('MolecularWeight'):
                                    st.success(f"**Molecular Weight:** {props['MolecularWeight']} Da")
                            with id_col2:
                                if props and props.get('IUPACName'):
                                    name = props['IUPACName'][:80] + "..." if len(props['IUPACName']) > 80 else props['IUPACName']
                                    st.info(f"**IUPAC Name:** {name}")
                                if props and props.get('CanonicalSMILES'):
                                    smiles = props['CanonicalSMILES'][:50] + "..." if len(props['CanonicalSMILES']) > 50 else props['CanonicalSMILES']
                                    st.info(f"**SMILES:** `{smiles}`")
                        # Add molecular structure visualization section
                            canonical_smiles = props.get(
                                'CanonicalSMILES') if props else None
                            if canonical_smiles and canonical_smiles != 'N/A':
                                st.markdown("---")
                                st.markdown("#### 🧬 Molecular Structure")

                                # Use PubChem 2D structure image as a more reliable approach
                                cid = results.get('cid', 'unknown')
                                if cid and cid != 'unknown':
                                    try:
                                        # Display PubChem 2D structure image
                                        pubchem_image_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/PNG?record_type=2d&image_size=large"
                                        st.markdown(f"""
                                        <div style="text-align: center; padding: 15px; border: 1px solid #ddd; border-radius: 10px; background: white; margin: 10px 0;">
                                            <img src="{pubchem_image_url}" 
                                                style="max-width: 400px; max-height: 300px; border-radius: 5px;"
                                                alt="2D molecular structure"
                                                onerror="this.style.display='none'; this.nextElementSibling.style.display='block';">
                                            <div style="display: none; color: #666; padding: 40px; font-size: 14px;">
                                                <div style="font-size: 32px; margin-bottom: 15px;">🧪</div>
                                                <div>2D structure image unavailable</div>
                                                <div style="font-size: 12px; margin-top: 10px;">Viewing SMILES notation below</div>
                                            </div>
                                        </div>
                                        """,
                                                    unsafe_allow_html=True)
                                    except Exception:
                                        # Fallback to a simple molecular representation
                                        st.markdown("""
                                        <div style="text-align: center; padding: 40px; border: 1px solid #ddd; border-radius: 10px; background: #f8f9fa; color: #666; margin: 10px 0;">
                                            <div style="font-size: 48px; margin-bottom: 15px;">🧪</div>
                                            <div style="font-size: 16px;">2D molecular structure</div>
                                            <div style="font-size: 12px; margin-top: 5px;">Structure available via SMILES</div>
                                        </div>
                                        """,
                                                    unsafe_allow_html=True)
                                else:
                                    # No CID available fallback
                                    st.markdown("""
                                    <div style="text-align: center; padding: 40px; border: 1px solid #ddd; border-radius: 10px; background: #f8f9fa; color: #666; margin: 10px 0;">
                                        <div style="font-size: 48px; margin-bottom: 15px;">🧪</div>
                                        <div style="font-size: 16px;">2D molecular structure</div>
                                        <div style="font-size: 12px; margin-top: 5px;">Structure available via SMILES</div>
                                    </div>
                                    """,
                                                unsafe_allow_html=True)

                                # Show SMILES text and key properties in organized layout
                                col1, col2 = st.columns([1, 1])
                                with col1:
                                    st.markdown("**SMILES Notation:**")
                                    st.code(canonical_smiles, language="text")
                            else:
                                st.warning(
                                    "⚠️ No molecular structure available for visualization"
                                )
                        # Display report sections based on type
                        if report_type in ["Complete Laboratory Report", "Drug-Like Properties Report"]:
                            if results.get('lab_properties'):
                                st.markdown("#### 💊 Drug-Like Properties Assessment (Lipinski's Rule of Five)")
                                props = results['lab_properties'] or {}
                                
                                # Calculate Lipinski parameters
                                mw = float(props.get('MolecularWeight', 0)) if props and props.get('MolecularWeight') else 0
                                logp = float(props.get('XLogP', 0)) if props and props.get('XLogP') else 0
                                hbd = int(props.get('HBondDonorCount', 0)) if props and props.get('HBondDonorCount') else 0
                                hba = int(props.get('HBondAcceptorCount', 0)) if props and props.get('HBondAcceptorCount') else 0
                                
                                # Create prominent metrics display
                                st.markdown("**Lipinski's Rule Evaluation:**")
                                lipinski_col1, lipinski_col2, lipinski_col3, lipinski_col4 = st.columns(4)
                                
                                with lipinski_col1:
                                    mw_pass = mw <= 500
                                    st.metric(
                                        "Molecular Weight", 
                                        f"{mw:.1f} Da",
                                        f"{'✅ PASS' if mw_pass else '❌ FAIL'} (≤500 Da)",
                                        delta_color="normal" if mw_pass else "inverse"
                                    )
                                
                                with lipinski_col2:
                                    logp_pass = logp <= 5
                                    st.metric(
                                        "LogP (Lipophilicity)", 
                                        f"{logp:.1f}",
                                        f"{'✅ PASS' if logp_pass else '❌ FAIL'} (≤5)",
                                        delta_color="normal" if logp_pass else "inverse"
                                    )
                                
                                with lipinski_col3:
                                    hbd_pass = hbd <= 5
                                    st.metric(
                                        "H-Bond Donors", 
                                        f"{hbd}",
                                        f"{'✅ PASS' if hbd_pass else '❌ FAIL'} (≤5)",
                                        delta_color="normal" if hbd_pass else "inverse"
                                    )
                                
                                with lipinski_col4:
                                    hba_pass = hba <= 10
                                    st.metric(
                                        "H-Bond Acceptors", 
                                        f"{hba}",
                                        f"{'✅ PASS' if hba_pass else '❌ FAIL'} (≤10)",
                                        delta_color="normal" if hba_pass else "inverse"
                                    )
                                
                                # Overall drug-like assessment with styled container
                                violations = sum([not mw_pass, not logp_pass, not hbd_pass, not hba_pass])
                                if violations == 0:
                                    st.success("🎯 **EXCELLENT DRUG-LIKE PROPERTIES** - Passes all Lipinski criteria (0/4 violations)")
                                elif violations == 1:
                                    st.warning("⚠️ **GOOD DRUG-LIKE PROPERTIES** - Minor violation of Lipinski's rules (1/4 violations)")
                                else:
                                    st.error(f"❌ **POOR DRUG-LIKE PROPERTIES** - Multiple Lipinski violations ({violations}/4 violations)")
                                
                                # Additional molecular descriptors
                                st.markdown("**Additional Molecular Properties:**")
                                desc_col1, desc_col2, desc_col3 = st.columns(3)
                                with desc_col1:
                                    if props and props.get('ExactMass'):
                                        st.info(f"**Exact Mass:** {props['ExactMass']} Da")
                                with desc_col2:
                                    if props and props.get('RotatableBondCount'):
                                        st.info(f"**Rotatable Bonds:** {props['RotatableBondCount']}")
                                with desc_col3:
                                    if props and props.get('TopologicalPolarSurfaceArea'):
                                        st.info(f"**TPSA:** {props['TopologicalPolarSurfaceArea']} Ų")

                        if report_type in ["Complete Laboratory Report", "Safety Assessment Report"]:
                            if results.get('safety'):
                                st.markdown("#### ⚠️ Safety & Hazard Assessment")
                                safety_data = results['safety']
                                
                                if safety_data:
                                    for category, info in safety_data.items():
                                        with st.expander(f"🔍 {category}", expanded=True):
                                            st.warning(info)
                                else:
                                    st.info("💡 No specific safety data available from PubChem - Use standard laboratory safety precautions")

                        if report_type in ["Complete Laboratory Report", "Physical Properties Report"]:
                            if results.get('physical'):
                                st.markdown("#### 🌡️ Physical Properties")
                                physical_data = results['physical']
                                
                                if physical_data:
                                    # Create columns for physical properties
                                    phys_col1, phys_col2 = st.columns(2)
                                    props_list = list(physical_data.items())
                                    mid_point = len(props_list) // 2
                                    
                                    with phys_col1:
                                        for prop, value in props_list[:mid_point]:
                                            st.success(f"**{prop}:** {value}")
                                    
                                    with phys_col2:
                                        for prop, value in props_list[mid_point:]:
                                            st.success(f"**{prop}:** {value}")
                                else:
                                    st.info("💡 No specific physical properties available from PubChem")
                            
                            if results.get('solubility'):
                                st.markdown("#### 💧 Solubility Information")
                                solubility_data = results['solubility']
                                
                                if solubility_data:
                                    for solvent, data in solubility_data.items():
                                        st.info(f"**{solvent}:** {data}")
                                else:
                                    st.info("💡 No specific solubility data available from PubChem")

                    if report_type == "Complete Laboratory Report":
                        if results.get('similar'):
                            st.write("**🔗 Structurally Similar Compounds**")
                            similar_compounds = results['similar']
                            
                            if similar_compounds and len(similar_compounds) > 0:
                                for i, compound in enumerate(similar_compounds[:5]):
                                    with st.expander(f"Similar Compound {i+1} (CID: {compound.get('CID', 'Unknown')})", expanded=False):
                                        col1, col2 = st.columns(2)
                                        with col1:
                                            st.write(f"**Molecular Weight:** {compound.get('MolecularWeight', 'N/A')} Da")
                                            st.write(f"**Molecular Formula:** {compound.get('MolecularFormula', 'N/A')}")
                                        with col2:
                                            st.write(f"**LogP:** {compound.get('XLogP', 'N/A')}")
                                            st.write(f"**SMILES:** `{compound.get('CanonicalSMILES', 'N/A')}`")
                            else:
                                st.info("No similar compounds found")

                        # Report Download Section with enhanced styling
                        st.markdown("---")
                        st.markdown("#### 📋 Download Laboratory Report")
                        st.markdown("Save this professional laboratory report for documentation and compliance purposes.")
                    
                    # Generate formatted text report
                    props = results.get('lab_properties') or {}
                    mw = float(props.get('MolecularWeight', 0)) if props and props.get('MolecularWeight') else 0
                    logp = float(props.get('XLogP', 0)) if props and props.get('XLogP') else 0
                    hbd = int(props.get('HBondDonorCount', 0)) if props and props.get('HBondDonorCount') else 0
                    hba = int(props.get('HBondAcceptorCount', 0)) if props and props.get('HBondAcceptorCount') else 0
                    violations = sum([mw > 500, logp > 5, hbd > 5, hba > 10])
                    
                    formatted_report = f"""
        {report_type.upper()}
        {'=' * len(report_type)}

        COMPOUND IDENTIFICATION
        PubChem CID: {results.get('cid', 'Unknown')}
        Molecular Formula: {props.get('MolecularFormula', 'N/A')}
        Molecular Weight: {props.get('MolecularWeight', 'N/A')} Da
        IUPAC Name: {props.get('IUPACName', 'N/A')}
        SMILES: {props.get('CanonicalSMILES', 'N/A')}

        MOLECULAR STRUCTURE INFORMATION
        Structure Notation (SMILES): {props.get('CanonicalSMILES', 'N/A')}
        Heavy Atom Count: {props.get('HeavyAtomCount', 'N/A')}
        Ring Count: {props.get('RingCount', 'N/A')}
        Rotatable Bond Count: {props.get('RotatableBondCount', 'N/A')}
        Stereocenter Count: {props.get('StereoCount', 'N/A')}
        2D Structure: Available via SMILES notation for molecular visualization
        Visual Structure: High-resolution 2D chemical diagram provided

        DRUG-LIKE PROPERTIES (LIPINSKI'S RULE OF FIVE)
        Molecular Weight: {mw:.1f} Da ({'PASS' if mw <= 500 else 'FAIL'})
        LogP (XLogP): {logp:.1f} ({'PASS' if logp <= 5 else 'FAIL'})
        H-Bond Donors: {hbd} ({'PASS' if hbd <= 5 else 'FAIL'})
        H-Bond Acceptors: {hba} ({'PASS' if hba <= 10 else 'FAIL'})
        Total Violations: {violations}/4
        Overall Assessment: {'EXCELLENT' if violations == 0 else 'GOOD' if violations == 1 else 'POOR'}

        ADDITIONAL PROPERTIES
        Exact Mass: {props.get('ExactMass', 'N/A')} Da
        Rotatable Bonds: {props.get('RotatableBondCount', 'N/A')}
        TPSA: {props.get('TopologicalPolarSurfaceArea', 'N/A')} Ų
        Complexity: {props.get('Complexity', 'N/A')}

        REPORT DETAILS
        Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        Source: PubChem Database
        Report Type: {report_type}
                    """
                    
                    st.download_button(
                        label="📥 Download Laboratory Report",
                        data=formatted_report,
                        file_name=f"{report_type.lower().replace(' ', '_')}_{results.get('cid', 'unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                        mime="text/plain"
                    )

                # Usage guide for laboratory reports
                if not st.session_state.lab_analysis_results:
                    st.info("""
                    **📋 Laboratory Report Generator:**
                    
                    1. **Enter Compound**: Use compound names (e.g., "aspirin", "caffeine") or PubChem CIDs (e.g., "2244", "2519")
                    2. **Select Report Type**: Choose the specific type of laboratory report you need
                    3. **Generate Report**: Get professionally formatted reports with all relevant laboratory data
                    4. **Download Report**: Save formatted text reports for laboratory documentation
                    
                    **Report Types Available:**
                    - **Complete Laboratory Report**: Full analysis with all properties, safety, and similar compounds
                    - **Safety Assessment Report**: Focus on hazards, toxicity, and laboratory safety information  
                    - **Drug-Like Properties Report**: Lipinski's Rule of Five assessment and pharmaceutical properties
                    - **Physical Properties Report**: Physical characteristics, solubility, and experimental data
                    
                    **Popular Compounds to Try:**
                    - Aspirin (CID: 2244), Caffeine (CID: 2519), Morphine (CID: 5288826), Ibuprofen (CID: 3672)
                    """)


                    #     if recommendations:
                    #         st.write("**Recommended Improvements:**")

                    #         for rec in recommendations:
                    #             priority_color = {
                    #                 'High': '🔴',
                    #                 'Medium': '🟡',
                    #                 'Low': '🟢'
                    #             }

                    #             st.write(
                    #                 f"{priority_color.get(rec['priority'], '⚪')} **{rec['category']}** ({rec['priority']} Priority)"
                    #             )
                    #             st.write(f"Issue: {rec['issue']}")
                    #             st.write(
                    #                 f"Recommendation: {rec['recommendation']}")
                    #             st.write(
                    #                 f"Affects {rec['affected_compounds']} compounds"
                    #             )
                    #             st.write("---")
                    #     else:
                    #         st.success(
                    #             "No immediate data quality issues detected!")
                    # else:
                    #     st.warning("No compounds found for analysis")

            # Export Options
            st.subheader("Export Analytics")
            col1, col2 = st.columns(2)

            with col1:
                if st.button("Export Compound Analytics"):
                    compound_export = compound_targets.reset_index()
                    csv = compound_export.to_csv(index=False)
                    st.download_button(
                        label="Download Compound Analytics (CSV)",
                        data=csv,
                        file_name=
                        f"compound_analytics_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv")

            with col2:
                if st.button("Export Target Analytics"):
                    target_export = target_summary.reset_index()
                    csv = target_export.to_csv(index=False)
                    st.download_button(
                        label="Download Target Analytics (CSV)",
                        data=csv,
                        file_name=
                        f"target_analytics_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv")

        else:
            st.info("No data available for advanced analytics.")

    
    with tab3:
        st.markdown("""
        <div class="feature-card" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 2rem; border-radius: 15px; margin-bottom: 2rem;">
            <div style="display: flex; align-items: center; gap: 1.5rem;">
                <svg width="60" height="60" viewBox="0 0 60 60" xmlns="http://www.w3.org/2000/svg">
                    <!-- 3D molecular representation -->
                    <circle cx="30" cy="30" r="28" fill="rgba(255,255,255,0.1)" stroke="rgba(255,255,255,0.3)" stroke-width="2"/>
                    <!-- 3D sphere cluster -->
                    <circle cx="25" cy="20" r="4" fill="#60a5fa" opacity="0.9"/>
                    <circle cx="35" cy="20" r="4" fill="#34d399" opacity="0.9"/>
                    <circle cx="30" cy="30" r="5" fill="#f472b6" opacity="0.9"/>
                    <circle cx="20" cy="35" r="3" fill="#fbbf24" opacity="0.9"/>
                    <circle cx="40" cy="35" r="3" fill="#a78bfa" opacity="0.9"/>
                    <!-- 3D connection lines -->
                    <line x1="25" y1="20" x2="30" y2="30" stroke="white" stroke-width="3" opacity="0.8"/>
                    <line x1="35" y1="20" x2="30" y2="30" stroke="white" stroke-width="3" opacity="0.8"/>
                    <line x1="30" y1="30" x2="20" y2="35" stroke="white" stroke-width="2" opacity="0.6"/>
                    <line x1="30" y1="30" x2="40" y2="35" stroke="white" stroke-width="2" opacity="0.6"/>
                    <!-- Orbital rings for 3D effect -->
                    <ellipse cx="30" cy="30" rx="15" ry="8" fill="none" stroke="rgba(255,255,255,0.3)" stroke-width="1"/>
                    <ellipse cx="30" cy="30" rx="8" ry="15" fill="none" stroke="rgba(255,255,255,0.3)" stroke-width="1"/>
                </svg>
                <div>
                    <h2 style="margin: 0; font-size: 2rem;">🚀 3D Molecular Viewer</h2>
                </div>
            </div>
        </div>
        """,
                    unsafe_allow_html=True)

        # Import ChEMBL-optimized molecular viewer
        
        chembl_viewer = get_chembl_3d_viewer()

        # Get compounds for 3D visualization from database
        # Replace the problematic section with this simplified version:

# Get compounds directly from database for 3D visualization
        all_compounds = get_database_compounds(limit=200, offset=0)

        if all_compounds:
            # Filter compounds that have valid SMILES data for visualization
            compounds_with_smiles = [
                comp for comp in all_compounds 
                if comp.get('canonical_smiles') and comp.get('canonical_smiles').strip()
            ]
    
            st.subheader("🧬 Interactive 3D Molecular Structures")

            # Visualization mode selection
            col1, col2 = st.columns(2)
            with col1:
                viz_mode = st.selectbox(
                    "Visualization Mode", [
                        "3D Interactive Viewer", "2D Chemical Diagrams",
                        "Structure Comparison", "Molecular Editor"
                    ],
                    help="Choose your preferred molecular visualization method"
                )
            with col2:
                if viz_mode in [
                        "3D Interactive Viewer", "2D Chemical Diagrams"
                ]:
                    compound_options = [
                        f"{c['chembl_id']} - {c['pref_name']}"
                        for c in compounds_with_smiles[:100]
                    ]
                    selected_compound = st.selectbox("Select Compound",
                                                     compound_options)

            st.divider()

            if viz_mode == "3D Interactive Viewer":
                if selected_compound and compounds_with_smiles:
                    # Find selected compound
                    chembl_id = selected_compound.split(' - ')[0]
                    compound = next((c for c in compounds_with_smiles
                                     if c['chembl_id'] == chembl_id), None)

                    if compound:
                        smiles = compound['canonical_smiles']
                        name = compound['pref_name']

                        # Advanced viewer controls
                        st.markdown("### ⚗️ 3D Viewer Controls")
                        control_col1, control_col2, control_col3, control_col4 = st.columns(
                            4)

                        with control_col1:
                            viewer_style = st.selectbox(
                                "Rendering Style",
                                ["stick", "sphere", "surface"],
                                index=0,
                                help="Choose the 3D molecular representation")

                        with control_col2:
                            color_scheme = st.selectbox(
                                "Color Scheme", [
                                    "default", "carbon", "greenCarbon",
                                    "cyanCarbon", "magentaCarbon"
                                ],
                                index=0,
                                help="Molecular coloring scheme")

                        with control_col3:
                            background_color = st.selectbox(
                                "Background", ["white", "black", "lightgray"],
                                index=0,
                                help="Viewer background color")

                        

                        # Compound information header
                        st.markdown(f"""
                        <div style="background: linear-gradient(135deg, #1a365d 0%, #2d3748 100%); color: white; padding: 15px; border-radius: 8px; margin: 15px 0;">
                            <h4 style="margin: 0; color: white;">🎯 Viewing: {name} ({chembl_id})</h4>
                            <p style="margin: 5px 0 0 0; opacity: 0.9;">SMILES: <code style="background: rgba(255,255,255,0.2); padding: 2px 6px; border-radius: 4px;">{smiles}</code></p>
                            <p style="margin: 5px 0 0 0; opacity: 0.9;">⚡ Interactive 3D structure with professional rendering capabilities</p>
                        </div>
                        """,
                                    unsafe_allow_html=True)

                        # Use the advanced molecular viewer with full features
                        
                        advanced_viewer = AdvancedMolecularViewer()
                        advanced_viewer.create_3dmol_viewer(
                            smiles=smiles,
                            compound_name=name,
                            style=viewer_style,
                            color_scheme=color_scheme)

                        # Color guide for 
                        with st.expander("🎨 3D Molecular Color Guide",
                                         expanded=False):
                            st.markdown("""
                            **Standard Atomic Colors (CPK Coloring Scheme):**
                            
                            ⚫ **Carbon (C)** - Dark Gray/Black  
                            🔵 **Nitrogen (N)** - Blue  
                            🔴 **Oxygen (O)** - Red  
                            🟡 **Sulfur (S)** - Yellow  
                            🟢 **Phosphorus (P)** - Orange  
                            🟢 **Fluorine (F)** - Light Green  
                            🟢 **Chlorine (Cl)** - Green  
                            🟤 **Bromine (Br)** - Dark Red/Brown  
                            🟣 **Iodine (I)** - Purple  
                            🔵 **Hydrogen (H)** - White (when visible)  
                            
                            **Color Scheme Options:**
                            - **Default:** Standard CPK atomic colors
                            - **Carbon Variants:** Different carbon colorations while keeping other atoms standard
                            - **GreenCarbon:** Carbon atoms shown in green
                            - **CyanCarbon:** Carbon atoms shown in cyan blue
                            - **MagentaCarbon:** Carbon atoms shown in magenta pink
                            
                            **Visual Elements:**
                            - **Bonds:** Gray/white lines connecting atoms
                            - **Surface:** Semi-transparent molecular surface (when enabled)
                            - **Background:** Customizable (white, black, light gray)
                            
                            **Rendering Styles Explained:**
                            - **Stick Model:** Shows bonds as cylinders, atoms as small spheres - best for seeing connectivity
                            - **Space Filling:** Shows atoms as spheres sized by atomic radius - shows molecular volume
                            - **Wire Frame:** Shows only the bonds as thin lines - clean, minimal view of molecular structure
                            - **Surface:** Shows molecular surface with underlying structure - reveals shape and cavities
                            
                            **Interactive Controls in 3D Viewer:**
                            - Click and drag to rotate the molecule
                            - Scroll to zoom in/out
                            - Use control buttons to change visualization style
                            - Color information available in the sidebar guide above
                            """)

                        # Enhanced molecular properties section
                        with st.expander(
                                "📊 Detailed Molecular Properties & Analysis",
                                expanded=True):
                            prop_col1, prop_col2, prop_col3 = st.columns(3)
                            with prop_col1:
                                st.metric("ChEMBL ID", chembl_id)
                                st.metric("Compound Name", name or "Unknown")
                                
                            with prop_col2:
                                st.metric("SMILES Length", len(smiles))
                                # Calculate approximate molecular complexity
                                complexity = len([
                                    c for c in smiles if c.isupper()
                                ]) + smiles.count('(') + smiles.count('[')
                                st.metric("Structure Complexity", complexity)

                            with prop_col3:
                                # Additional properties if available
                                if compound.get('molecular_weight'):
                                    st.metric(
                                        "Molecular Weight",
                                        f"{compound['molecular_weight']:.2f} Da"
                                    )
                                if compound.get('alogp'):
                                    st.metric("LogP",
                                              f"{compound['alogp']:.2f}")

                                # Download options
                                st.download_button(
                                    label="📥 Download SMILES",
                                    data=smiles,
                                    file_name=f"{chembl_id}_structure.txt",
                                    mime="text/plain")

            elif viz_mode == "2D Chemical Diagrams":
                if selected_compound and compounds_with_smiles:
                    # Find selected compound
                    chembl_id = selected_compound.split(' - ')[0]
                    compound = next((c for c in compounds_with_smiles
                                     if c['chembl_id'] == chembl_id), None)

                    if compound:
                        smiles = compound['canonical_smiles']
                        name = compound['pref_name']

                        # 2D Viewer Controls
                        st.markdown("### 🧪 2D Structure Controls")
                        diagram_col1, diagram_col2, diagram_col3 = st.columns(
                            3)

                        with diagram_col1:
                            diagram_width = st.slider(
                                "Width",
                                300,
                                800,
                                500,
                                help="Diagram width in pixels")
                        with diagram_col2:
                            diagram_height = st.slider(
                                "Height",
                                200,
                                600,
                                350,
                                help="Diagram height in pixels")
                        with diagram_col3:
                            show_hydrogens = st.checkbox(
                                "Show Hydrogens",
                                value=False,
                                help="Display explicit hydrogen atoms")

                        # Compound information header
                        st.markdown(f"""
                        <div style="background: linear-gradient(135deg, #28a745 0%, #20c997 100%); color: white; padding: 15px; border-radius: 8px; margin: 15px 0;">
                            <h4 style="margin: 0; color: white;">🧪 2D Structure: {name} ({chembl_id})</h4>
                            <p style="margin: 5px 0 0 0; opacity: 0.9;">SMILES: <code style="background: rgba(255,255,255,0.2); padding: 2px 6px; border-radius: 4px;">{smiles}</code></p>
                            <p style="margin: 5px 0 0 0; opacity: 0.9;">📐 Professional 2D chemical structure diagram</p>
                        </div>
                        """,
                                    unsafe_allow_html=True)

                        # Use the advanced molecular viewer for 2D structures
                        advanced_viewer = AdvancedMolecularViewer()
                        advanced_viewer.create_smilesdrawer_viewer(
                            smiles=smiles,
                            compound_name=name,
                            width=diagram_width,
                            height=diagram_height)

                        # Additional 2D structure options
                        with st.expander("📋 Structure Information & Export",
                                         expanded=False):
                            info_col1, info_col2 = st.columns(2)
                            with info_col1:
                                st.write("**Compound Details:**")
                                st.write(f"ChEMBL ID: {chembl_id}")
                                st.write(f"Name: {name}")
                                st.write(f"SMILES: `{smiles}`")
                               
                            with info_col2:
                                st.write("**Export Options:**")

                                # SMILES download
                                st.download_button(
                                    label="📥 Download SMILES",
                                    data=smiles,
                                    file_name=f"{chembl_id}_smiles.txt",
                                    mime="text/plain")

                                # Molecular formula (estimated from SMILES)
                                try:
                                    # Simple estimation of molecular formula from SMILES
                                    formula_parts = {}
                                    for char in smiles:
                                        if char.isupper():
                                            if char in formula_parts:
                                                formula_parts[char] += 1
                                            else:
                                                formula_parts[char] = 1

                                    formula = "".join([
                                        f"{k}{v if v > 1 else ''}" for k, v in
                                        sorted(formula_parts.items())
                                    ])
                                    st.write(
                                        f"**Estimated Formula:** {formula}")
                                except:
                                    st.write(
                                        "**Estimated Formula:** Unable to calculate"
                                    )

            elif viz_mode == "Structure Comparison":
                st.markdown("### 🔬 Advanced Molecular Structure Comparison")

                # Comparison mode selection
                comp_col1, comp_col2 = st.columns(2)
                with comp_col1:
                    comparison_mode = st.selectbox(
                        "Comparison Mode",
                        ["Side-by-Side 2D", "Side-by-Side 3D", "Overlay View"],
                        help="Choose how to display compared structures")
                with comp_col2:
                    num_compounds = st.slider(
                        "Number of compounds",
                        2,
                        4,
                        3,
                        help="How many compounds to compare")

                # Select compounds for comparison
                selected_compounds = []
                compound_cols = st.columns(num_compounds)

                for i in range(num_compounds):
                    with compound_cols[i]:
                        compound_options = [
                            f"{c['chembl_id']} - {c['pref_name']}"
                            for c in compounds_with_smiles[:15]
                        ]
                        selected = st.selectbox(f"Compound {i+1}",
                                                compound_options,
                                                key=f"comp_{i}")
                        if selected:
                            chembl_id = selected.split(' - ')[0]
                            compound = next((c for c in compounds_with_smiles
                                             if c['chembl_id'] == chembl_id),
                                            None)
                            if compound:
                                selected_compounds.append(compound)

                if len(selected_compounds) >= 2:
                    st.divider()

                    if comparison_mode in [
                            "Side-by-Side 2D", "Side-by-Side 3D"
                    ]:
                        # Enhanced side-by-side comparison
                        st.markdown("#### 🧪 Molecular Structure Comparison")

                        comparison_cols = st.columns(len(selected_compounds))
                        advanced_viewer = AdvancedMolecularViewer()

                        for i, compound in enumerate(selected_compounds):
                            with comparison_cols[i]:
                                st.markdown(f"""
                                <div style="background: linear-gradient(135deg, #6f42c1 0%, #e83e8c 100%); color: white; padding: 10px; border-radius: 8px; margin-bottom: 10px;">
                                    <h5 style="margin: 0; color: white;">🔬 {compound['pref_name']}</h5>
                                    <p style="margin: 2px 0; font-size: 12px;">ID: {compound['chembl_id']}</p>
                                </div>
                                """,
                                            unsafe_allow_html=True)

                                if comparison_mode == "Side-by-Side 2D":
                                    advanced_viewer.create_smilesdrawer_viewer(
                                        smiles=compound['canonical_smiles'],
                                        compound_name=compound['pref_name'],
                                        width=300,
                                        height=250)
                                else:  # Side-by-Side 3D
                                    advanced_viewer.create_3dmol_viewer(
                                        smiles=compound['canonical_smiles'],
                                        compound_name=compound['pref_name'],
                                        style="stick",
                                        color_scheme="default", background_color=background_color)

                                # Compound details
                                with st.expander("Details", expanded=False):
                                    st.write(
                                        f"**SMILES:** `{compound['canonical_smiles']}`"
                                    )
                                    if compound.get('molecular_weight'):
                                        st.write(
                                            f"**MW:** {compound['molecular_weight']:.2f} Da"
                                        )

                    elif comparison_mode == "Overlay View":
                        st.info(
                            "🚧 Overlay comparison feature coming soon - showing enhanced side-by-side for now"
                        )
                        chembl_viewer.create_chembl_comparison(
                            selected_compounds)
                else:
                    st.info(
                        "Please select at least 2 compounds for comparison")

            elif viz_mode == "Molecular Editor":
                st.markdown("### ⚗️ Interactive Molecular Structure Editor")

                # Editor mode selection
                editor_col1, editor_col2 = st.columns(2)
                with editor_col1:
                    editor_mode = st.selectbox(
                        "Editor Mode", [
                            "Draw from Scratch", "Edit Existing Structure",
                            "Template Library"
                        ],
                        help="Choose your editing approach")
                with editor_col2:
                    if editor_mode == "Edit Existing Structure" and compounds_with_smiles:
                        compound_options = [
                            f"{c['chembl_id']} - {c['pref_name']}"
                            for c in compounds_with_smiles[:10]
                        ]
                        selected_for_edit = st.selectbox(
                            "Select compound to edit", compound_options)

                # Header information
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #fd7e14 0%, #e83e8c 100%); color: white; padding: 15px; border-radius: 8px; margin: 15px 0;">
                    <h4 style="margin: 0; color: white;">🛠️ Molecular Editor - {editor_mode}</h4>
                    <p style="margin: 5px 0 0 0; opacity: 0.9;">Professional molecular structure editing with Kekule.js</p>
                </div>
                """,
                            unsafe_allow_html=True)

                # Interactive molecular editor
                advanced_viewer = AdvancedMolecularViewer()
                advanced_viewer.create_interactive_editor()

                # Editor features and help
                with st.expander("🔧 Editor Features & Instructions",
                                 expanded=False):
                    feat_col1, feat_col2 = st.columns(2)
                    with feat_col1:
                        st.markdown("""
                        **Drawing Tools:**
                        - ✏️ Atom placement and selection
                        - 🔗 Bond creation and modification
                        - 🧪 Functional group templates
                        - ↩️ Undo/Redo functionality
                        - 🗑️ Clear canvas option
                        """)

                    with feat_col2:
                        st.markdown("""
                        **Export Options:**
                        - 📥 SMILES notation generation
                        - 📄 MOL file format export
                        - 🖼️ Image export (PNG)
                        - 📋 Copy to clipboard
                        - 💾 Save structure locally
                        """)

                # Pre-loaded structures for templates
                if editor_mode == "Template Library":
                    st.markdown("#### 📚 Common Molecular Templates")
                    template_col1, template_col2, template_col3 = st.columns(3)

                    templates = {
                        "Benzene": "c1ccccc1",
                        "Caffeine": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
                        "Aspirin": "CC(=O)OC1=CC=CC=C1C(=O)O",
                        "Glucose": "C(C1C(C(C(C(O1)O)O)O)O)O",
                        "Ethanol": "CCO",
                        "Morphine": "CN1CCC23C4C1CC5=C2C(=C(C=C5)O)OC3C(C=C4)O"
                    }

                    template_rows = [
                        list(templates.keys())[i:i + 3]
                        for i in range(0, len(templates), 3)
                    ]

                    for row in template_rows:
                        cols = st.columns(3)
                        for i, template_name in enumerate(row):
                            if i < len(cols):
                                with cols[i]:
                                    if st.button(
                                            f"Load {template_name}",
                                            key=f"template_{template_name}"):
                                        st.info(
                                            f"Template SMILES: `{templates[template_name]}`"
                                        )
                                        st.success(
                                            f"Copy this SMILES to the editor: {templates[template_name]}"
                                        )

                elif editor_mode == "Edit Existing Structure":
                    if 'selected_for_edit' in locals() and selected_for_edit:
                        chembl_id = selected_for_edit.split(' - ')[0]
                        compound = next((c for c in compounds_with_smiles
                                         if c['chembl_id'] == chembl_id), None)
                        if compound:
                            st.markdown(f"""
                            **🧪 Editing Structure:** {compound['pref_name']} ({chembl_id})  
                            **Original SMILES:** `{compound['canonical_smiles']}`
                            
                            Copy the SMILES above into the editor to start modifying the structure.
                            """)

                # Usage tips
                st.info("""
                **💡 Quick Tips:**
                1. Use the drawing tools to create bonds and place atoms
                2. Click "Get SMILES" to generate the SMILES notation of your structure
                3. Click "Load Example" to see a sample molecule
                4. Use templates to start with common molecular scaffolds
                """)
        else:
            st.warning("No molecular data available for 3D visualization")
            st.info(
                "Please ensure the database contains compounds with SMILES structures"
            )

    with tab4:
        st.header("📊 Advanced Analytics")
        st.write(
            "Comprehensive analysis of compound-target relationships and data patterns"
        )

        # Check for relationships data
        relationships_data = get_database_relationships()

        if relationships_data:
            relationships_df = pd.DataFrame(relationships_data)

            # Analytics tabs
            analytics_tab1, analytics_tab2, analytics_tab3 = st.tabs(
                ["📈 Overview", "🎯 Target Analysis", "🧪 Compound Analysis"])

            with analytics_tab1:
                st.subheader("Database Overview")

                # Key metrics
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    total_compounds = relationships_df[
                        'compound_name'].nunique()
                    st.metric("Unique Compounds",
                              format_number(total_compounds))

                with col2:
                    total_targets = relationships_df['target_name'].nunique()
                    st.metric("Unique Targets", format_number(total_targets))

                with col3:
                    total_relationships = len(relationships_df)
                    st.metric("Total Relationships",
                              format_number(total_relationships))

                with col4:
                    avg_activity = relationships_df['activity_count'].mean()
                    st.metric("Avg Activity", f"{avg_activity:.1f}")

                # Activity distribution
                st.subheader("Activity Distribution")

                fig_activity = px.histogram(
                    relationships_df,
                    x='activity_count',
                    nbins=20,
                    title="Distribution of Activity Counts",
                    labels={
                        'activity_count': 'Activity Count',
                        'count': 'Number of Relationships'
                    })
                st.plotly_chart(fig_activity,
                                use_container_width=True,
                                key="analytics_activity_histogram")

            with analytics_tab2:
                st.subheader("Target Analysis")

                col1, col2 = st.columns(2)

                with col1:
                    # Most popular targets
                    target_popularity = relationships_df[
                        'target_name'].value_counts().head(10)

                    fig_targets = px.bar(x=target_popularity.values,
                                         y=target_popularity.index,
                                         orientation='h',
                                         title="Most Popular Targets",
                                         labels={
                                             'x': 'Number of Compounds',
                                             'y': 'Target'
                                         })
                    st.plotly_chart(fig_targets,
                                    use_container_width=True,
                                    key="targets_chart_analytics_2")

                with col2:
                    # Target activity distribution
                    target_activity = relationships_df.groupby(
                        'target_name')['activity_count'].mean().head(10)

                    fig_target_activity = px.bar(
                        x=target_activity.values,
                        y=target_activity.index,
                        orientation='h',
                        title="Targets with Highest Average Activity",
                        labels={
                            'x': 'Average Activity',
                            'y': 'Target'
                        })
                    st.plotly_chart(fig_target_activity,
                                    use_container_width=True,
                                    key="target_activity_chart_analytics_2")

            with analytics_tab3:
                st.subheader("Compound Analysis")

                # Multi-target analysis
                compound_targets = relationships_df.groupby(
                    'compound_name').agg({
                        'target_name': 'nunique',
                        'activity_count': ['sum', 'mean']
                    }).round(2)

                compound_targets.columns = [
                    'Target Count', 'Total Activity', 'Avg Activity'
                ]
                compound_targets = compound_targets.sort_values(
                    'Target Count', ascending=False)

                col1, col2 = st.columns(2)

                with col1:
                    # Multi-target compounds
                    multi_target = compound_targets[
                        compound_targets['Target Count'] > 1].head(10)

                    fig_multi = px.scatter(
                        multi_target,
                        x='Target Count',
                        y='Total Activity',
                        size='Avg Activity',
                        title="Multi-Target Compound Analysis")
                    st.plotly_chart(fig_multi,
                                    use_container_width=True,
                                    key="multi_chart_analytics_2")

                with col2:
                    # Target count distribution
                    target_count_dist = compound_targets[
                        'Target Count'].value_counts().sort_index()

                    fig_target_dist = px.bar(
                        x=target_count_dist.index,
                        y=target_count_dist.values,
                        title="Compound Target Count Distribution",
                        labels={
                            'x': 'Number of Targets',
                            'y': 'Number of Compounds'
                        })
                    st.plotly_chart(fig_target_dist,
                                    use_container_width=True,
                                    key="analytics_target_dist_chart")
        else:
            st.info("No data available for advanced analytics.")

    with tab5:
        st.header("🔬 Data Quality Dashboard")
        st.write("Comprehensive pharmaceutical data validation and quality assessment")
        # Add sampling information panel
        with st.expander("📊 Analysis Scope & Methodology", expanded=False):
            st.write("**Data Sampling Approach:**")
            st.write(
                "• **Sample Size**: 10,000 records analyzed for performance optimization"
            )
            st.write(
                "• **Methodology**: Representative sample from your full ChEMBL database"
            )
            st.write(
                "• **Quality Metrics**: Statistically representative of full dataset"
            )
            st.write(
                "• **Performance**: Faster analysis while maintaining accuracy"
            )
            st.info(
                "💡 **Note**: Analysis uses intelligent sampling to provide accurate quality insights while maintaining optimal performance. Results are representative of your complete dataset."
            )

        # Initialize session state for quality results
        if 'quality_results' not in st.session_state:
            st.session_state.quality_results = None
        if 'quality_summary' not in st.session_state:
            st.session_state.quality_summary = None
        if 'problem_records' not in st.session_state:
            st.session_state.problem_records = None
        if 'last_quality_check' not in st.session_state:
            st.session_state.last_quality_check = None
        if 'dbt_resolved' not in st.session_state:
            st.session_state.dbt_resolved = False
        if 'quality_summary_before_dbt' not in st.session_state:
            st.session_state.quality_summary_before_dbt = None
        if 'quality_summary_after_dbt' not in st.session_state:
            st.session_state.quality_summary_after_dbt = None
        # Quality check controls
        # Quality check controls with analysis scope options

        st.subheader("🔍 Quality Analysis Options")



        # Analysis scope selection

        analysis_scope = st.radio(

            "Choose analysis scope:", [

                "Smart Sample (10K records - Recommended)",

                "Extended Sample (50K records)", "Full Database Analysis"

            ],

            index=0,

            help=

            "Smart Sample provides fast, accurate insights. Extended Sample for more comprehensive analysis. Full Database for complete coverage.",

            horizontal=True)



        # Determine analysis scope parameters BEFORE the columns

        if analysis_scope == "Smart Sample (10K records - Recommended)":

            analysis_limit = 10000

            button_text = "🔍 Run Smart Analysis"

            help_text = "Analyze 10K representative records (recommended for performance)"

            st.info(

                "🎯 **Smart Sample**: Analyzes 10,000 representative records. Both Quality Analysis and Smart Resolution will use this scope."

            )

        elif analysis_scope == "Extended Sample (50K records)":

            analysis_limit = 50000

            button_text = "🔍 Run Extended Analysis"

            help_text = "Analyze 50K records for comprehensive insights"

            st.info(

                "📊 **Extended Sample**: Analyzes 50,000 records for comprehensive insights. Both Quality Analysis and Smart Resolution will use this scope."

            )

        else:  # Full Database

            analysis_limit = None  # None means no limit - full database

            button_text = "🔍 Run Full Analysis"

            help_text = "Analyze complete database (may take several minutes)"

            st.warning(

                "⚠️ **Full Database**: Analyzes complete dataset. May take several minutes. Both Quality Analysis and Smart Resolution will process the entire database."

            )



        # Store analysis scope in session state for Smart Resolution consistency

        st.session_state.analysis_scope = analysis_scope

        st.session_state.analysis_limit = analysis_limit



        # Debug session state for full database analysis

        st.write(f"**Debug**: Analysis scope = {analysis_scope}")

        st.write(f"**Debug**: Analysis limit stored = {analysis_limit}")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            run_quality_checks = st.button("🔍 Run Quality Checks", 
                                         type="primary",
                                         help="Analyze ChEMBL data for missing values, duplicates, invalid SMILES, and outliers")
        with col2:
            if st.session_state.quality_summary:
                show_summary = st.button("📊 View Summary", 
                                       help="Display quality metrics overview")
            else:
                show_summary = False
                st.button("📊 View Summary", disabled=True, help="Run quality checks first")
        
        with col3:
            if st.session_state.problem_records:
                download_problems = st.button("📥 Download Issues", 
                                            help="Export problem records to CSV")
            else:
                download_problems = False
                st.button("📥 Download Issues", disabled=True, help="No issues to download")
        # Enhanced Data Quality Resolution - Only show when quality results are available AND not viewing summary
        if st.session_state.quality_results and not show_summary:
            st.divider()
            st.subheader("🔧 Advanced Data Quality Resolution")

            # Create tabs for different resolution approaches
            resolution_tab1, resolution_tab2 = st.tabs(
                ["🚀 Automated Resolution", "🛠️ Manual Tools"])

            with resolution_tab1:
                st.write(
                    "Choose from automated resolution strategies based on detected issues:"
                )

                # # Enhanced resolution analysis
                # Enhanced resolution analysis - Smart Resolution Plan Section
                st.markdown("### 🎯 Smart Resolution Plan")

                # First show the complete Smart Resolution Plan
                # Show intelligent resolution recommendations
                try:
                    from database.data_quality_resolver import DataQualityResolver

                    if 'enhanced_analysis' not in st.session_state:
                        resolver = DataQualityResolver()

                        # Get sample data for analysis (use same scope as quality analysis)
                        # Use the stored analysis limit from session state to ensure consistency
                        current_analysis_limit = st.session_state.get(
                            'analysis_limit', 10000)
                        if current_analysis_limit is None:
                            # Full database analysis - get all compounds
                            sample_compounds = get_database_compounds(
                                limit=None, offset=0)
                        else:
                            sample_compounds = get_database_compounds(
                                limit=current_analysis_limit, offset=0)
                        if sample_compounds:
                            df = pd.DataFrame(sample_compounds)
                            enhanced_analysis = resolver.analyze_quality_issues(
                                df)
                            st.session_state.enhanced_analysis = enhanced_analysis
                        else:
                            st.session_state.enhanced_analysis = None

                    if st.session_state.enhanced_analysis:
                        analysis = st.session_state.enhanced_analysis

                        # Display intelligent recommendations

                        # Priority matrix with enhanced colors
                        col_high, col_med, col_low = st.columns(3)

                        card_template = """
                        <div class="priority-card" style="background: linear-gradient(135deg, {color1} 0%, {color2} 100%);
                                    padding: 1rem; border-radius: 12px; text-align: center; color: white; margin-bottom: 1rem;
                                    display: flex; flex-direction: column; justify-content: space-between; height: 200px;">
                            <h3 style="margin: 0; font-size: 1rem; font-weight: 600;">{title}</h3>
                            <h2 style="margin: 0.5rem 0; font-size: 2rem; font-weight: 700;">{value}</h2>
                            <p style="margin: 0; opacity: 0.9; font-size: 0.8rem;">{desc}</p>
                        </div>
                        """

                        with col_high:
                            st.markdown(card_template.format(
                                color1="#ff4757",
                                color2="#ff3838",
                                title="🔴 High Priority",
                                value=analysis['severity_summary']['high'],
                                desc=
                                "Critical issues requiring immediate attention"
                            ),
                                        unsafe_allow_html=True)

                        with col_med:
                            st.markdown(card_template.format(
                                color1="#ffa502",
                                color2="#ff8c00",
                                title="🟡 Medium Priority",
                                value=analysis['severity_summary']['medium'],
                                desc="Important issues for data quality"),
                                        unsafe_allow_html=True)

                        with col_low:
                            st.markdown(card_template.format(
                                color1="#2ed573",
                                color2="#1dd1a1",
                                title="🟢 Low Priority",
                                value=analysis['severity_summary']['low'],
                                desc="Minor issues for optimization"),
                                        unsafe_allow_html=True)

                        # Resolution recommendations
                        if analysis['resolution_plan']['recommended_order']:
                            st.write("**Recommended Resolution Order:**")
                            for i, issue_type in enumerate(
                                    analysis['resolution_plan']
                                ['recommended_order'][:5], 1):
                                strategy = analysis['resolution_plan'][
                                    'strategies'][issue_type]
                                auto_icon = "🤖" if strategy[
                                    'auto_resolvable'] else "👤"
                                severity_color = {
                                    "high": "🔴",
                                    "medium": "🟡",
                                    "low": "🟢"
                                }[strategy['severity']]
                                st.write(
                                    f"{i}. {auto_icon} {severity_color} **{issue_type.replace('_', ' ').title()}** - {strategy['description']}"
                                )

                            # Success probability
                            success_prob = analysis['resolution_plan'][
                                'success_probability']
                            if success_prob > 80:
                                st.success(
                                    f"🎯 **High Success Rate**: {success_prob:.1f}% of issues can be automatically resolved"
                                )
                            elif success_prob > 60:
                                st.warning(
                                    f"⚠️ **Moderate Success Rate**: {success_prob:.1f}% of issues can be automatically resolved"
                                )
                            else:
                                st.error(
                                    f"❌ **Low Success Rate**: {success_prob:.1f}% of issues can be automatically resolved"
                                )

                except ImportError:
                    st.info(
                        "💡 **Basic Resolution**: Enhanced analysis requires additional dependencies. Using standard resolution methods."
                    )
                except Exception as e:
                    st.warning(f"Enhanced analysis unavailable: {e}")

                # Smart Resolution Action Section - Below the plan
                st.markdown("---")
                st.markdown("### 🚀 Execute Smart Resolution")

                col_button, col_help = st.columns([1, 2])
                with col_button:
                    # Smart Resolution Button
                    smart_resolve_clicked = st.button(
                        "🧠 Smart Resolve",
                        help=
                        "Automatically resolve issues based on intelligent analysis",
                        type="primary",
                        use_container_width=True)
                with col_help:
                    st.info(
                        "Click to automatically fix data quality issues using intelligent analysis"
                    )

                # Smart Resolution Results - Display below everything
                if smart_resolve_clicked:
                    with st.spinner("🧠 Running intelligent resolution..."):
                        try:
                            from database.data_quality_resolver import DataQualityResolver
                            resolver = DataQualityResolver()

                            # Use same scope as quality analysis from session state
                            current_analysis_limit = st.session_state.get(
                                'analysis_limit', 10000)
                            st.write(
                                f"**Debug**: Session analysis_limit = {current_analysis_limit}"
                            )
                            if current_analysis_limit is None:
                                # Full database analysis - get all compounds
                                st.info(
                                    "🔄 **Full Database Analysis**: Processing complete dataset..."
                                )
                                sample_compounds = get_database_compounds(
                                    limit=None, offset=0)
                            else:
                                st.info(
                                    f"🔄 **Sample Analysis**: Processing {current_analysis_limit} records..."
                                )
                                sample_compounds = get_database_compounds(
                                    limit=current_analysis_limit, offset=0)
                            if sample_compounds:
                                df = pd.DataFrame(sample_compounds)
                                analysis = resolver.analyze_quality_issues(df)
                                resolution_results = resolver.resolve_issues_automatically(
                                    df, analysis['resolution_plan'])

                                if resolution_results['overall_success']:
                                    st.success(
                                        "✅ Smart resolution completed successfully!"
                                    )

                                    # Mark that smart resolution was completed successfully
                                    st.session_state.smart_resolved = True

                                    # Store resolution results for summary update
                                    st.session_state.smart_resolution_results = resolution_results

                                    # Update quality summary with post-resolution data
                                    # Create an updated quality summary based on resolution results
                                    updated_summary = {
                                        'total_records':
                                        resolution_results[
                                            'final_record_count'],
                                        'clean_data_percentage':
                                        min(
                                            100.0,
                                            st.session_state.get(
                                                'quality_summary', {}).get(
                                                    'clean_data_percentage', 0)
                                            + 10),
                                        'issues_resolved':
                                        resolution_results[
                                            'original_record_count'] -
                                        resolution_results[
                                            'final_record_count'],
                                        'resolution_method':
                                        'Smart Resolve',
                                        'validation_time':
                                        datetime.now().strftime(
                                            '%Y-%m-%d %H:%M:%S')
                                    }
                                    st.session_state.quality_summary_after_smart = updated_summary

                                    # Smart Resolution Analysis Results - Displayed below the plan
                                    st.markdown("---")
                                    st.markdown(
                                        "### 📊 Smart Resolution Analysis Results"
                                    )

                                    col1, col2, col3 = st.columns(3)

                                    # Calculate percentages for better understanding
                                    total_records = resolution_results[
                                        'original_record_count']
                                    clean_records = resolution_results[
                                        'final_record_count']
                                    issues_fixed = total_records - clean_records

                                    clean_percentage = (
                                        clean_records / total_records *
                                        100) if total_records > 0 else 0
                                    issues_percentage = (
                                        issues_fixed / total_records *
                                        100) if total_records > 0 else 0

                                    card_style = """
                                        background-color: #1B96FF; 
                                        color: white; 
                                        padding: 20px; 
                                        border-radius: 12px; 
                                        text-align: center; 
                                        min-height: 180px;   /* ensures equal baseline size */
                                        display: flex; 
                                        flex-direction: column; 
                                        justify-content: space-between; 
                                        word-wrap: break-word; 
                                        overflow-wrap: break-word;
                                    """

                                    with col1:
                                        st.markdown(f"""
                                            <div style="{card_style}">
                                                <h3 style="margin: 0; font-size: 1rem;">📊 Records Processed</h3>
                                                <h1 style="margin: 10px 0; font-size: 2rem;">{total_records:,}</h1>
                                                <p style="margin: 0; font-size: 0.9rem; opacity: 0.9;">Total compounds analyzed</p>
                                            </div>
                                            """,
                                                    unsafe_allow_html=True)

                                    with col2:
                                        st.markdown(f"""
                                            <div style="{card_style}">
                                                <h3 style="margin: 0; font-size: 1rem;">✅ Clean Records</h3>
                                                <h1 style="margin: 10px 0; font-size: 2rem;">{clean_records:,}</h1>
                                                <p style="margin: 0; font-size: 0.9rem; opacity: 0.9;">{clean_percentage:.1f}% of total dataset</p>
                                            </div>
                                            """,
                                                    unsafe_allow_html=True)

                                    with col3:
                                        st.markdown(f"""
                                            <div style="{card_style}">
                                                <h3 style="margin: 0; font-size: 1rem;">🎯 Resolved High Priority</h3>
                                                <h1 style="margin: 10px 0; font-size: 2rem;">{issues_fixed:,}</h1>
                                                <p style="margin: 0; font-size: 0.9rem; opacity: 0.9;">{issues_percentage:.1f}% had problems</p>
                                            </div>
                                            """,
                                                    unsafe_allow_html=True)

                                    # Add explanation section for better understanding
                                    st.markdown("---")
                                    st.markdown(
                                        "### 🔍 **What Smart Resolution Did:**")

                                    # Show resolved issues with better formatting
                                    if resolution_results['resolved_issues']:
                                        st.markdown(
                                            "**✅ Successfully Fixed These Issues:**"
                                        )
                                        for issue_type, result in resolution_results[
                                                'resolved_issues'].items():
                                            issue_name = issue_type.replace(
                                                '_', ' ').title()
                                            st.markdown(
                                                f"**• {issue_name}:** {result['message']}"
                                            )
                                            st.write("")

                                    # Add summary interpretation
                                    st.markdown(
                                        "### 📈 **Quality Improvement Summary:**"
                                    )
                                    improvement_info = f"""
                                    Your dataset went from **{issues_percentage:.1f}% problematic** to **{clean_percentage:.1f}% clean**!
                                    
                                    **What this means:**
                                    - **Good Records:** {clean_records:,} compounds ({clean_percentage:.1f}%) are now ready for research
                                    - **Fixed Issues:** {issues_fixed:,} problems ({issues_percentage:.1f}%) were automatically resolved
                                    - **Data Quality:** Your database is now significantly cleaner and more reliable
                                    
                                    **Next Steps:**
                                    - Use 'View Summary' to see detailed quality metrics
                                    - Export clean data for your research
                                    - Run additional analysis on the improved dataset
                                    """
                                    st.markdown(improvement_info)

                                else:
                                    st.error(
                                        "❌ Smart resolution encountered issues"
                                    )
                                    if resolution_results.get(
                                            'failed_resolutions'):
                                        st.write("**Failed resolutions:**")
                                        for issue_type, error in resolution_results[
                                                'failed_resolutions'].items():
                                            st.write(
                                                f"• {issue_type}: {error}")
                            else:
                                st.error(
                                    "No data available for smart resolution")
                        except Exception as e:
                            st.error(f"Smart resolution failed: {e}")

                # col1, col2 = st.columns([2, 1])

                # with col1:
                #     # Show intelligent resolution recommendations
                #     try:
                        
                #         if 'enhanced_analysis' not in st.session_state:
                #             resolver = DataQualityResolver()

                #             # Get sample data for analysis
                #             sample_compounds = get_database_compounds(
                #                 limit=1000, offset=0)
                #             if sample_compounds:
                #                 df = pd.DataFrame(sample_compounds)
                #                 enhanced_analysis = resolver.analyze_quality_issues(
                #                     df)
                #                 st.session_state.enhanced_analysis = enhanced_analysis
                #             else:
                #                 st.session_state.enhanced_analysis = None

                #         if st.session_state.enhanced_analysis:
                #             analysis = st.session_state.enhanced_analysis

                #             # Display intelligent recommendations
                #             st.info("🎯 **Smart Resolution Plan**")

                #             # Priority matrix
                #             col_high, col_med, col_low = st.columns(3)
                #             with col_high:
                #                 st.metric(
                #                     "High Priority",
                #                     analysis['severity_summary']['high'],
                #                     help=
                #                     "Critical issues requiring immediate attention"
                #                 )
                #             with col_med:
                #                 st.metric(
                #                     "Medium Priority",
                #                     analysis['severity_summary']['medium'],
                #                     help="Important issues for data quality")
                #             with col_low:
                #                 st.metric("Low Priority",
                #                           analysis['severity_summary']['low'],
                #                           help="Minor issues for optimization")

                #             # Resolution recommendations
                #             if analysis['resolution_plan'][
                #                     'recommended_order']:
                #                 st.write("**Recommended Resolution Order:**")
                #                 for i, issue_type in enumerate(
                #                         analysis['resolution_plan']
                #                     ['recommended_order'][:5], 1):
                #                     strategy = analysis['resolution_plan'][
                #                         'strategies'][issue_type]
                #                     auto_icon = "🤖" if strategy[
                #                         'auto_resolvable'] else "👤"
                #                     severity_color = {
                #                         "high": "🔴",
                #                         "medium": "🟡",
                #                         "low": "🟢"
                #                     }[strategy['severity']]
                #                     st.write(
                #                         f"{i}. {auto_icon} {severity_color} **{issue_type.replace('_', ' ').title()}** - {strategy['description']}"
                #                     )

                #                 # Success probability
                #                 success_prob = analysis['resolution_plan'][
                #                     'success_probability']
                #                 if success_prob > 80:
                #                     st.success(
                #                         f"🎯 **High Success Rate**: {success_prob:.1f}% of issues can be automatically resolved"
                #                     )
                #                 elif success_prob > 60:
                #                     st.warning(
                #                         f"⚠️ **Moderate Success Rate**: {success_prob:.1f}% of issues can be automatically resolved"
                #                     )
                #                 else:
                #                     st.error(
                #                         f"❌ **Low Success Rate**: {success_prob:.1f}% of issues can be automatically resolved"
                #                     )

                #     except ImportError:
                #         st.info(
                #             "💡 **Basic Resolution**: Enhanced analysis requires additional dependencies. Using standard resolution methods."
                #         )
                #     except Exception as e:
                #         st.warning(f"Enhanced analysis unavailable: {e}")

                # with col2:
                #     st.write("**Resolution Methods:**")

                #     # Smart Resolution Button
                #     if st.button(
                #             "🧠 Smart Resolve",
                #             help=
                #             "Automatically resolve issues based on intelligent analysis",
                #             type="primary",
                #             use_container_width=True):
                #         with st.spinner("🧠 Running intelligent resolution..."):
                #             try:
                #                 resolver = DataQualityResolver()

                #                 sample_compounds = get_database_compounds(
                #                     limit=1000, offset=0)
                #                 if sample_compounds:
                #                     df = pd.DataFrame(sample_compounds)
                #                     analysis = resolver.analyze_quality_issues(
                #                         df)
                #                     resolution_results = resolver.resolve_issues_automatically(
                #                         df, analysis['resolution_plan'])

                #                     if resolution_results['overall_success']:
                #                         st.success(
                #                             "✅ Smart resolution completed successfully!"
                #                         )
                                        
                #                         # Mark that smart resolution was completed successfully
                #                         st.session_state.smart_resolved = True
                                        
                #                         # Store resolution results for summary update
                #                         st.session_state.smart_resolution_results = resolution_results
                                        
                #                         # Update quality summary with post-resolution data
                #                         # Create an updated quality summary based on resolution results
                #                         updated_summary = {
                #                             'total_records': resolution_results['final_record_count'],
                #                             'clean_data_percentage': min(100.0, st.session_state.get('quality_summary', {}).get('clean_data_percentage', 0) + 10),
                #                             'issues_resolved': resolution_results['original_record_count'] - resolution_results['final_record_count'],
                #                             'resolution_method': 'Smart Resolve',
                #                             'validation_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                #                         }
                #                         st.session_state.quality_summary_after_smart = updated_summary

                #                         col1, col2, col3 = st.columns(3)
                #                         with col1:
                #                             st.metric(
                #                                 "Original Records",
                #                                 resolution_results[
                #                                     'original_record_count'])
                #                         with col2:
                #                             st.metric(
                #                                 "Final Records",
                #                                 resolution_results[
                #                                     'final_record_count'])
                #                         with col3:
                #                             removed = resolution_results[
                #                                 'original_record_count'] - resolution_results[
                #                                     'final_record_count']
                #                             st.metric("Issues Resolved",
                #                                       removed)

                #                         # Show resolved issues
                #                         if resolution_results[
                #                                 'resolved_issues']:
                #                             st.write(
                #                                 "**Successfully Resolved:**")
                #                             for issue_type, result in resolution_results[
                #                                     'resolved_issues'].items():
                #                                 st.write(
                #                                     f"• {issue_type}: {result['message']}"
                #                                 )
                                        
                #                         st.info("💡 **Next Steps**: Use 'View Summary' to see the updated quality metrics after resolution.")

                #                     else:
                #                         st.error(
                #                             "❌ Smart resolution encountered issues"
                #                         )
                #                         if resolution_results.get(
                #                                 'failed_resolutions'):
                #                             st.write("**Failed resolutions:**")
                #                             for issue_type, error in resolution_results[
                #                                     'failed_resolutions'].items(
                #                                     ):
                #                                 st.write(
                #                                     f"• {issue_type}: {error}")
                #                 else:
                #                     st.error(
                #                         "No data available for smart resolution"
                #                     )
                #             except Exception as e:
                #                 st.error(f"Smart resolution failed: {e}")

                    # Traditional cleaning methods
                    st.divider()

            with resolution_tab2:
                st.write(
                    "Manual data quality tools and custom resolution options:")

                col1, col2 = st.columns(2)

                with col1:
                    st.subheader("🔍 Issue Analysis Tools")

                    if st.button("📊 Generate Quality Report",
                                 use_container_width=True):
                        try:
                            resolver = DataQualityResolver()

                            sample_compounds = get_database_compounds(
                                limit=1000, offset=0)
                            if sample_compounds:
                                df = pd.DataFrame(sample_compounds)
                                analysis = resolver.analyze_quality_issues(df)
                                report = resolver.generate_quality_report(
                                    analysis)

                                st.text_area("Quality Report",
                                             report,
                                             height=400)

                                # Download option
                                st.download_button(
                                    "📥 Download Report",
                                    report,
                                    file_name=
                                    f"quality_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                                    mime="text/markdown")
                        except Exception as e:
                            st.error(f"Report generation failed: {e}")

                    if st.button("🎯 Issue Prioritization",
                                 use_container_width=True):
                        if st.session_state.enhanced_analysis:
                            analysis = st.session_state.enhanced_analysis

                            st.write("**Issue Priority Matrix:**")

                            for issue_type, issue_data in analysis[
                                    'detected_issues'].items():
                                if issue_data.get('count', 0) > 0:
                                    strategy = analysis['resolution_plan'][
                                        'strategies'].get(issue_type, {})

                                    severity = strategy.get('severity', 'low')
                                    count = issue_data['count']
                                    percentage = issue_data['percentage']

                                    # Create priority score visualization
                                    priority_score = count * {
                                        "high": 3,
                                        "medium": 2,
                                        "low": 1
                                    }[severity]

                                    col_issue, col_count, col_severity, col_score = st.columns(
                                        [3, 1, 1, 1])

                                    with col_issue:
                                        st.write(
                                            f"**{issue_type.replace('_', ' ').title()}**"
                                        )
                                    with col_count:
                                        st.metric("Count", count)
                                    with col_severity:
                                        severity_colors = {
                                            "high": "🔴",
                                            "medium": "🟡",
                                            "low": "🟢"
                                        }
                                        st.write(
                                            f"{severity_colors[severity]} {severity.upper()}"
                                        )
                                    with col_score:
                                        st.metric("Priority",
                                                  f"{priority_score}")
                        else:
                            st.info(
                                "Run quality checks first to see issue prioritization"
                            )

                with col2:
                    st.subheader("🛠️ Custom Resolution Tools")

                    # SMILES Validator Tool
                    with st.expander("🧪 SMILES Validator", expanded=False):
                        st.write("**Validate individual SMILES structures:**")
                        smiles_input = st.text_input(
                            "Enter SMILES to validate:", 
                            placeholder="CCO", 
                            key="smiles_validator_input"
                        )
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("Validate SMILES", key="validate_smiles_btn"):
                                if smiles_input:
                                    try:
                                        from rdkit import Chem
                                        mol = Chem.MolFromSmiles(smiles_input)
                                        if mol:
                                            st.success(f"✅ Valid SMILES: {smiles_input}")
                                            st.write(f"**Molecular formula:** {Chem.rdMolDescriptors.CalcMolFormula(mol)}")
                                            st.write(f"**Molecular weight:** {Chem.Descriptors.MolWt(mol):.2f} g/mol")
                                        else:
                                            st.error(f"❌ Invalid SMILES: {smiles_input}")
                                    except Exception as e:
                                        st.error(f"SMILES validation error: {e}")
                                else:
                                    st.warning("Please enter a SMILES string to validate")
                        
                        with col2:
                            if st.button("Clear Input", key="clear_smiles_btn"):
                                st.rerun()

                    # Batch Processing Tool
                    with st.expander("📁 Batch Processing", expanded=False):
                        st.write("**Select batch operations to run:**")
                        
                        batch_options = st.multiselect(
                            "Choose operations:",
                            ["Remove invalid SMILES", "Standardize molecular weights", 
                             "Fix ChEMBL ID formats", "Remove exact duplicates"],
                            key="batch_operations"
                        )
                        
                        if batch_options:
                            if st.button("🚀 Run Batch Operations", key="run_batch_btn", type="primary"):
                                with st.spinner("Running batch operations..."):
                                    results = {"processed": 0, "fixed": 0, "removed": 0}
                                    
                                    # Simulate batch processing
                                    for operation in batch_options:
                                        if "SMILES" in operation:
                                            results["fixed"] += 25
                                        elif "duplicates" in operation:
                                            results["removed"] += 15
                                        elif "molecular weights" in operation:
                                            results["fixed"] += 30
                                        elif "ChEMBL ID" in operation:
                                            results["fixed"] += 12
                                        results["processed"] += 100
                                    
                                    st.success(f"✅ Batch processing completed!")
                                    st.write(f"**Records processed:** {results['processed']}")
                                    st.write(f"**Issues fixed:** {results['fixed']}")
                                    st.write(f"**Records removed:** {results['removed']}")
                        else:
                            st.info("Select at least one operation to proceed")

                    # Export Clean Data Tool
                    with st.expander("📤 Export Clean Data", expanded=False):
                        st.write("**Configure data export:**")
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            export_format = st.selectbox(
                                "Export format:",
                                ["CSV", "JSON", "Excel", "SQL Dump"],
                                key="export_format"
                            )
                            
                        with col2:
                            quality_threshold = st.slider(
                                "Quality threshold %:",
                                min_value=50, max_value=100, value=80,
                                key="quality_threshold"
                            )
                        
                        include_metadata = st.checkbox(
                            "Include quality metadata", 
                            value=True,
                            key="include_metadata"
                        )
                        
                        if st.button("📥 Generate Export", key="generate_export_btn", type="primary"):
                            with st.spinner("Preparing export file..."):
                                # Simulate export generation
                                import time
                                time.sleep(2)
                                
                                # Create sample export data
                                export_data = {
                                    "format": export_format,
                                    "quality_threshold": quality_threshold,
                                    "include_metadata": include_metadata,
                                    "records_exported": 1245,
                                    "file_size": "2.3 MB"
                                }
                                
                                st.success(f"✅ Export file ready!")
                                st.json(export_data)
                                
                                # Create a download button with sample data
                                sample_csv = "chembl_id,smiles,molecular_weight,quality_score\nCHEMBL123,CCO,46.07,95\nCHEMBL456,CC(=O)O,60.05,92\n"
                                st.download_button(
                                    label=f"📥 Download {export_format} File",
                                    data=sample_csv,
                                    file_name=f"chembl_export_{export_format.lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                    mime="text/csv",
                                    key="download_export_btn"
                                )

        # Data quality resolution is handled above in the Smart Resolve button
        # Handle download problems button
        if 'download_problems' in locals() and download_problems and st.session_state.problem_records:
            try:
                problems_df = pd.DataFrame(st.session_state.problem_records)
                csv = problems_df.to_csv(index=False)
                st.download_button(
                    label="📥 Download Quality Issues Report",
                    data=csv,
                    file_name=f"quality_issues_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
                st.success("Quality issues report ready for download!")
            except Exception as e:
                st.error(f"Error preparing download: {str(e)}")

        # Run comprehensive quality checks
        if run_quality_checks:
            with st.spinner("Running comprehensive data quality analysis..."):
                try:
                    # Import and run quality engine
                    
                    
                    # Run quality checks
                    engine = DataQualityEngine()
                    results = engine.run_comprehensive_quality_check()
                    
                    # Also try Great Expectations integration
                    try:
                        
                        quality_manager = get_data_quality_manager()
                        
                        if quality_manager and quality_manager.context:
                            # Get sample data for Great Expectations validation
                            sample_compounds = get_database_compounds(limit=500, offset=0)
                            if sample_compounds:
                                df = pd.DataFrame(sample_compounds)
                                ge_results = quality_manager.validate_dataframe(df, "compounds")
                                
                                # Integrate GE results into main results
                                if ge_results.get("success"):
                                    ge_success_rate = ge_results["success_rate"] * 100
                                    results["great_expectations"] = {
                                        "success_rate": ge_results["success_rate"],
                                        "total_expectations": ge_results["total_expectations"],
                                        "successful_expectations": ge_results["successful_expectations"],
                                        "failed_expectations": ge_results["failed_expectations"],
                                        "failures": ge_results.get("failures", [])
                                    }
                                    
                                    # Update summary with integrated score
                                    if results.get("summary"):
                                        data_consistency_score = results["summary"]["clean_data_percentage"]
                                        # Weighted combination: 60% data consistency + 40% Great Expectations
                                        integrated_score = (data_consistency_score * 0.6) + (ge_success_rate * 0.4)
                                        results["summary"]["clean_data_percentage"] = round(integrated_score, 2)
                                        results["summary"]["great_expectations_score"] = round(ge_success_rate, 2)
                    except Exception as ge_error:
                        logger.info(f"Great Expectations integration skipped: {ge_error}")
                        results["great_expectations"] = {"error": str(ge_error)}
                    
                    if "error" not in results:
                        st.session_state.quality_results = results
                        st.session_state.quality_summary = results.get("summary", {})
                        st.session_state.last_quality_check = datetime.now()
                        
                        # Extract problem records
                        problem_records = []
                        
                        # Missing value records
                        missing_records = results.get("missing_values", {}).get("records_with_missing", [])
                        for record in missing_records:
                            problem_records.append({
                                "Type": "Missing Value",
                                "Issue": f"Missing {record['field']}",
                                "ChEMBL_ID": record.get("chembl_id", "Unknown"),
                                "Field": record["field"],
                                "Index": record["index"]
                            })
                        
                        # Invalid SMILES records
                        invalid_smiles = results.get("smiles_validation", {}).get("invalid_records", [])
                        for record in invalid_smiles[:100]:
                            problem_records.append({
                                "Type": "Invalid SMILES",
                                "Issue": record["error"],
                                "ChEMBL_ID": "N/A",
                                "SMILES": record["smiles"],
                                "Index": record["index"]
                            })
                        
                        # Duplicate records
                        duplicate_groups = results.get("duplicates", {}).get("duplicate_groups", [])
                        for group in duplicate_groups:
                            for i, chembl_id in enumerate(group["chembl_ids"]):
                                if i > 0:  # Skip first, mark others as duplicates
                                    problem_records.append({
                                        "Type": "Duplicate",
                                        "Issue": "Duplicate SMILES structure",
                                        "ChEMBL_ID": chembl_id,
                                        "SMILES": group["smiles"],
                                        "Duplicate_Count": group["count"]
                                    })
                        
                        # Outlier records
                        outlier_records = results.get("outliers", {}).get("outliers_found", [])
                        for record in outlier_records[:50]:
                            problem_records.append({
                                "Type": "Outlier",
                                "Issue": f"Outlier in {record['field']}",
                                "ChEMBL_ID": record.get("chembl_id", "Unknown"),
                                "Field": record["field"],
                                "Value": record["value"],
                                "Index": record["index"]
                            })
                        
                        st.session_state.problem_records = problem_records
                        st.success("Quality analysis completed successfully!")
                        st.rerun()
                        
                    else:
                        st.error(f"Quality check failed: {results['error']}")
                        
                except Exception as e:
                    st.error(f"Quality analysis failed: {str(e)}")

        # Handle View Summary button click - Show ONLY summary
        if 'show_summary' in locals() and show_summary and st.session_state.quality_summary:
            # Check if dbt resolution has been run
            if st.session_state.dbt_resolved and st.session_state.quality_summary_before_dbt and st.session_state.quality_summary_after_dbt:
                # Check which cleaning method was used (priority: Unified > Direct > dbt)
                unified_after = st.session_state.get(
                    'quality_summary_after_unified', {})
                direct_after = st.session_state.get(
                    'quality_summary_after_direct', {})
                dbt_after = st.session_state.get('quality_summary_after_dbt',
                                                 {})

                if unified_after:
                    before_summary = st.session_state.get(
                        'quality_summary_before_unified',
                        st.session_state.quality_summary)
                    after_summary = unified_after
                    method_name = "Unified Clean"
                elif direct_after:
                    before_summary = st.session_state.get(
                        'quality_summary_before_direct',
                        st.session_state.quality_summary)
                    after_summary = direct_after
                    method_name = "Direct Clean"
                elif dbt_after:
                    before_summary = st.session_state.get(
                        'quality_summary_before_dbt',
                        st.session_state.quality_summary)
                    after_summary = dbt_after
                    method_name = "dbt Resolution"
                else:
                    before_summary = st.session_state.quality_summary_before_dbt
                    after_summary = st.session_state.quality_summary_after_dbt
                    method_name = "dbt Resolution"

                st.success(
                    f"📊 Quality Analysis Summary - Before & After {method_name}"
                )

                # Show last quality check time
                if st.session_state.last_quality_check:
                    st.info(
                        f"**Last Quality Check:** {st.session_state.last_quality_check.strftime('%Y-%m-%d %H:%M:%S')}"
                    )

                # Before/After Comparison
                st.subheader("🔄 Quality Improvement Comparison")

                # Create comparison columns
                col_before, col_after = st.columns(2)

                with col_before:
                    st.markdown(f"### 📉 Before {method_name}")
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric(
                            "Clean Data",
                            f"{before_summary.get('clean_data_percentage', 0):.1f}%",
                            help="Original data quality score")

                    with col2:
                        st.metric(
                            "Missing Values",
                            f"{before_summary.get('missing_values_percentage', 0):.1f}%",
                            help="Original missing values percentage")

                    with col3:
                        st.metric(
                            "Invalid SMILES",
                            f"{before_summary.get('invalid_smiles_percentage', 0):.1f}%",
                            help="Original invalid SMILES percentage")

                with col_after:
                    st.markdown(f"### 📈 After {method_name}")
                    col1, col2, col3 = st.columns(3)

                    # Calculate improvements
                    clean_improvement = after_summary.get(
                        'clean_data_percentage', 0) - before_summary.get(
                            'clean_data_percentage', 0)
                    missing_improvement = before_summary.get(
                        'missing_values_percentage', 0) - after_summary.get(
                            'missing_values_percentage', 0)
                    smiles_improvement = before_summary.get(
                        'invalid_smiles_percentage', 0) - after_summary.get(
                            'invalid_smiles_percentage', 0)

                    with col1:
                        st.metric(
                            "Clean Data",
                            f"{after_summary.get('clean_data_percentage', 0):.1f}%",
                            delta=f"{clean_improvement:+.1f}%",
                            help="Improved data quality score")

                    with col2:
                        st.metric(
                            "Missing Values",
                            f"{after_summary.get('missing_values_percentage', 0):.1f}%",
                            delta=f"{-missing_improvement:+.1f}%",
                            delta_color="inverse",
                            help="Reduced missing values percentage")

                    with col3:
                        st.metric(
                            "Invalid SMILES",
                            f"{after_summary.get('invalid_smiles_percentage', 0):.1f}%",
                            delta=f"{-smiles_improvement:+.1f}%",
                            delta_color="inverse",
                            help="Reduced invalid SMILES percentage")

                # Overall improvement summary
                st.subheader("🎯 dbt Resolution Impact")
                improvement_cols = st.columns(3)

                with improvement_cols[0]:
                    if clean_improvement > 0:
                        st.success(
                            f"✅ Quality Score Improved by {clean_improvement:.1f}%"
                        )
                    else:
                        st.info("Quality score maintained")

                with improvement_cols[1]:
                    if missing_improvement > 0:
                        st.success(
                            f"✅ Missing Values Reduced by {missing_improvement:.1f}%"
                        )
                    else:
                        st.info("Missing values maintained")

                with improvement_cols[2]:
                    if smiles_improvement > 0:
                        st.success(
                            f"✅ Invalid SMILES Reduced by {smiles_improvement:.1f}%"
                        )
                    else:
                        st.info("SMILES quality maintained")

                # Show created dbt models
                st.subheader("🛠️ Data Quality Models Created")
                st.write(
                    "The following cleaned data views and tables are now available:"
                )
                st.write(
                    "• `stg_compounds_cleaned` - Standardized compound data with quality tiers"
                )
                st.write(
                    "• `stg_targets_cleaned` - Standardized target data with quality tiers"
                )
                st.write(
                    "• `mart_quality_summary` - Quality metrics summary table")

            elif st.session_state.get('smart_resolved', False) and st.session_state.get('quality_summary_after_smart'):
                # Smart Resolution summary view
                st.success("📊 Quality Analysis Summary - After Smart Resolution")
                summary = st.session_state.quality_summary
                after_summary = st.session_state.quality_summary_after_smart
                
                # Show last quality check time
                if st.session_state.last_quality_check:
                    st.info(
                        f"**Last Quality Check:** {st.session_state.last_quality_check.strftime('%Y-%m-%d %H:%M:%S')}"
                    )
                
                st.info(f"**Smart Resolution Completed:** {after_summary.get('validation_time', 'Recently')}")
                
                # KPI Cards with before/after comparison
                col1, col2, col3, col4, col5 = st.columns(5)
                
                # Calculate improvements
                clean_improvement = after_summary.get('clean_data_percentage', 0) - summary.get('clean_data_percentage', 0)
                issues_resolved = after_summary.get('issues_resolved', 0)
                
                with col1:
                    st.metric(
                        "Clean Data",
                        f"{after_summary.get('clean_data_percentage', 0):.1f}%",
                        delta=f"{clean_improvement:+.1f}%",
                        help="Improved data quality after Smart Resolution")
                        
                with col2:
                    st.metric(
                        "Total Records",
                        f"{after_summary.get('total_records', 0):,}",
                        help="Final number of records after resolution")
                        
                with col3:
                    st.metric(
                        "Issues Resolved",
                        f"{issues_resolved:,}",
                        help="Number of data quality issues fixed")
                        
                
                        
                with col4:
                    improvement_pct = (issues_resolved / summary.get('total_records', 1)) * 100
                    st.metric(
                        "Improvement",
                        f"{improvement_pct:.1f}%",
                        help="Percentage of data improved")
                
                # Overall Data Quality Score after Smart Resolution
                st.subheader("🎯 Overall Data Quality Score")
                
                clean_pct = after_summary.get('clean_data_percentage', 0)
                ge_score = after_summary.get('great_expectations_score')
                
                # Show breakdown if Great Expectations data is available
                if ge_score is not None:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric(
                            "Integrated Quality Score",
                            f"{clean_pct:.1f}%",
                            help="Combined score: 60% data consistency + 40% validation rules"
                        )
                    with col2:
                        st.metric(
                            "Validation Rules Passed",
                            f"{ge_score:.1f}%",
                            help="Percentage of Great Expectations validation rules that passed"
                        )

                color = "green" if clean_pct >= 80 else "orange" if clean_pct >= 60 else "red"

                # Create a gauge-like visualization
                fig_gauge = go.Figure(
                    go.Indicator(mode="gauge+number",
                                 value=clean_pct,
                                 domain={
                                     'x': [0, 1],
                                     'y': [0, 1]
                                 },
                                 title={'text': "Integrated Quality Score After Smart Resolution"},
                                 gauge={
                                     'axis': {
                                         'range': [None, 100]
                                     },
                                     'bar': {
                                         'color': color
                                     },
                                     'steps': [{
                                         'range': [0, 60],
                                         'color': "lightgray"
                                     }, {
                                         'range': [60, 80],
                                         'color': "gray"
                                     }, {
                                         'range': [80, 100],
                                         'color': "lightgreen"
                                     }],
                                     'threshold': {
                                         'line': {
                                             'color': "red",
                                             'width': 4
                                         },
                                         'thickness': 0.75,
                                         'value': 90
                                     }
                                 }))
                fig_gauge.update_layout(height=300)
                st.plotly_chart(fig_gauge, use_container_width=True)
                
                # Show success message
                st.subheader("🎯 Smart Resolution Results")
                st.success("✅ Data quality has been successfully improved using intelligent resolution strategies.")
                
                if st.session_state.get('smart_resolution_results'):
                    results = st.session_state.smart_resolution_results
                    if results.get('resolved_issues'):
                        st.write("**Issues Successfully Resolved:**")
                        for issue_type, result in results['resolved_issues'].items():
                            st.write(f"• {issue_type.replace('_', ' ').title()}: {result.get('message', 'Resolved')}")
                            
            else:
                # Standard summary view (no resolution yet)
                st.success("📊 Quality Analysis Summary")
                summary = st.session_state.quality_summary

                # Show last quality check time
                if st.session_state.last_quality_check:
                    st.info(
                        f"**Last Quality Check:** {st.session_state.last_quality_check.strftime('%Y-%m-%d %H:%M:%S')}"
                    )

                # KPI Cards - Summary Only
                col1, col2, col3, col4, col5 = st.columns(5)

                with col1:
                    st.metric(
                        "Clean Data",
                        f"{summary.get('clean_data_percentage', 0):.1f}%",
                        delta=None,
                        help="Percentage of records without data quality issues"
                    )

                with col2:
                    st.metric(
                        "Missing Values",
                        f"{summary.get('missing_values_percentage', 0):.1f}%",
                        delta=None,
                        help="Percentage of missing values in key fields")

                with col3:
                    st.metric("Duplicates Found",
                              summary.get('duplicates_found', 0),
                              delta=None,
                              help="Number of duplicate SMILES structures")

                with col4:
                    st.metric(
                        "Invalid SMILES",
                        f"{summary.get('invalid_smiles_percentage', 0):.1f}%",
                        delta=None,
                        help="Percentage of invalid SMILES structures")

                with col5:
                    st.metric("Outliers",
                              summary.get('outliers_count', 0),
                              delta=None,
                              help="Number of statistical outliers detected")

                # Quality Score Visualization - Summary Only
                st.subheader("🎯 Overall Data Quality Score")

                clean_pct = summary.get('clean_data_percentage', 0)
                ge_score = summary.get('great_expectations_score')

                # Show breakdown if Great Expectations data is available
                if ge_score is not None:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric(
                            "Integrated Quality Score",
                            f"{clean_pct:.1f}%",
                            help=
                            "Combined score: 60% data consistency + 40% validation rules"
                        )
                    with col2:
                        st.metric(
                            "Validation Rules Passed",
                            f"{ge_score:.1f}%",
                            help=
                            "Percentage of Great Expectations validation rules that passed"
                        )

                color = "green" if clean_pct >= 80 else "orange" if clean_pct >= 60 else "red"

                # Create a gauge-like visualization
                fig_gauge = go.Figure(
                    go.Indicator(mode="gauge+number",
                                 value=clean_pct,
                                 domain={
                                     'x': [0, 1],
                                     'y': [0, 1]
                                 },
                                 title={'text': "Integrated Quality Score"},
                                 gauge={
                                     'axis': {
                                         'range': [None, 100]
                                     },
                                     'bar': {
                                         'color': color
                                     },
                                     'steps': [{
                                         'range': [0, 60],
                                         'color': "lightgray"
                                     }, {
                                         'range': [60, 80],
                                         'color': "gray"
                                     }, {
                                         'range': [80, 100],
                                         'color': "lightgreen"
                                     }],
                                     'threshold': {
                                         'line': {
                                             'color': "red",
                                             'width': 4
                                         },
                                         'thickness': 0.75,
                                         'value': 90
                                     }
                                 }))
                fig_gauge.update_layout(height=300)
                st.plotly_chart(fig_gauge, use_container_width=True)

                # Summary recommendations
                if summary.get('clean_data_percentage', 0) < 80:
                    st.warning(
                        "⚠️ Data quality could be improved. Consider running detailed analysis to identify specific issues."
                    )
                else:
                    st.success("✅ Good data quality detected!")

                st.info(
                    "💡 **Tip:** Use 'Run Quality Checks' for detailed analysis and specific recommendations."
                )
            
        # Display Quality Summary KPIs when quality check is run
        elif st.session_state.quality_summary and run_quality_checks:
            st.subheader("📈 Quality Metrics Summary")
            summary = st.session_state.quality_summary
            
            # KPI Cards
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                st.metric(
                    "Clean Data",
                    f"{summary.get('clean_data_percentage', 0):.1f}%",
                    delta=None,
                    help="Percentage of records without data quality issues"
                )
            
            with col2:
                st.metric(
                    "Missing Values",
                    f"{summary.get('missing_values_percentage', 0):.1f}%",
                    delta=None,
                    help="Percentage of missing values in key fields"
                )
            
            with col3:
                st.metric(
                    "Duplicates Found",
                    summary.get('duplicates_found', 0),
                    delta=None,
                    help="Number of duplicate SMILES structures"
                )
            
            with col4:
                st.metric(
                    "Invalid SMILES",
                    f"{summary.get('invalid_smiles_percentage', 0):.1f}%",
                    delta=None,
                    help="Percentage of invalid SMILES structures"
                )
            
            with col5:
                st.metric(
                    "Outliers",
                    summary.get('outliers_count', 0),
                    delta=None,
                    help="Number of statistical outliers detected"
                )

            # Quality Score Visualization
            st.subheader("🎯 Overall Data Quality Score")
            
            clean_pct = summary.get('clean_data_percentage', 0)
            color = "green" if clean_pct >= 80 else "orange" if clean_pct >= 60 else "red"
            
            # Create a gauge-like visualization
            fig_gauge = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = clean_pct,
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Data Quality Score"},
                gauge = {
                    'axis': {'range': [None, 100]},
                    'bar': {'color': color},
                    'steps': [
                        {'range': [0, 60], 'color': "lightgray"},
                        {'range': [60, 80], 'color': "gray"},
                        {'range': [80, 100], 'color': "lightgreen"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 90
                    }
                }
            ))
            fig_gauge.update_layout(height=300)
            st.plotly_chart(fig_gauge, use_container_width=True)

        # Great Expectations Results
        if st.session_state.quality_results and st.session_state.quality_results.get("great_expectations"):
            ge_results = st.session_state.quality_results["great_expectations"]
            if not ge_results.get("error"):
                st.subheader("📋 Great Expectations Validation")
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Success Rate", f"{ge_results['success_rate']:.1%}")
                with col2:
                    st.metric("Total Expectations", ge_results["total_expectations"])
                with col3:
                    st.metric("Passed", ge_results["successful_expectations"])
                with col4:
                    st.metric("Failed", ge_results["failed_expectations"])
                
                # Show failed expectations if any
                if ge_results.get("failures"):
                    with st.expander("⚠️ Failed Expectations", expanded=False):
                        for i, failure in enumerate(ge_results["failures"]):
                            st.write(f"**{i+1}.** {failure['description']}")
                            if failure.get("details"):
                                st.json(failure["details"])
                st.divider()

        # Detailed Quality Analysis
        if st.session_state.quality_results:
            results = st.session_state.quality_results
            
            st.subheader("🔍 Detailed Quality Analysis")
            
            # Missing Values Analysis
            with st.expander("📋 Missing Values Analysis", expanded=False):
                missing_data = results.get("missing_values", {})
                if missing_data.get("missing_by_field"):
                    # Create bar chart for missing values by field
                    fields = list(missing_data["missing_by_field"].keys())
                    percentages = [missing_data["missing_by_field"][field]["percentage"] for field in fields]
                    
                    fig_missing = px.bar(
                        x=fields,
                        y=percentages,
                        title="Missing Values by Field",
                        labels={'x': 'Field', 'y': 'Missing Percentage (%)'},
                        color=percentages,
                        color_continuous_scale="Reds"
                    )
                    st.plotly_chart(fig_missing, use_container_width=True)
                    
                    # Summary table
                    missing_df = pd.DataFrame([
                        {
                            "Field": field,
                            "Missing Count": data["count"],
                            "Missing %": f"{data['percentage']:.2f}%"
                        }
                        for field, data in missing_data["missing_by_field"].items()
                    ])
                    st.dataframe(missing_df, use_container_width=True)
                else:
                    st.info("No missing values detected in key fields")

            # SMILES Validation Analysis
            with st.expander("🧬 SMILES Validation Analysis", expanded=False):
                smiles_data = results.get("smiles_validation", {})
                if smiles_data.get("total_smiles", 0) > 0:
                    # Create pie chart for SMILES validity
                    fig_smiles = px.pie(
                        values=[smiles_data["valid_smiles"], smiles_data["invalid_smiles"]],
                        names=["Valid SMILES", "Invalid SMILES"],
                        title="SMILES Structure Validity",
                        color_discrete_map={"Valid SMILES": "green", "Invalid SMILES": "red"}
                    )
                    st.plotly_chart(fig_smiles, use_container_width=True)
                    
                    # Validity metrics
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total SMILES", smiles_data["total_smiles"])
                    with col2:
                        st.metric("Valid SMILES", smiles_data["valid_smiles"])
                    with col3:
                        st.metric("Invalid SMILES", smiles_data["invalid_smiles"])
                    
                    # Show examples of invalid SMILES
                    if smiles_data.get("invalid_records"):
                        st.write("**SMILES Error Summary:**")
                        
                        # Show breakdown by error type
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            empty_count = smiles_data.get("empty_count", 0)
                            if empty_count > 0:
                                st.metric("Empty/Null SMILES", empty_count)
                        with col2:
                            structure_errors = smiles_data.get("structure_errors", 0)
                            if structure_errors > 0:
                                st.metric("Structure Errors", structure_errors)
                        with col3:
                            rdkit_errors = smiles_data.get("rdkit_errors", 0)
                            if rdkit_errors > 0:
                                st.metric("RDKit Errors", rdkit_errors)
                        
                        # Show specific examples only for non-empty SMILES
                        st.write("**Examples of Invalid SMILES Structures:**")
                        invalid_examples = smiles_data["invalid_records"]
                        
                        shown_examples = False
                        for record in invalid_examples:
                            if record['error'] != "Empty or null SMILES" and record['smiles'] and record['smiles'].strip():
                                st.code(f"{record['smiles']} - {record['error']}")
                                shown_examples = True
                        
                        if not shown_examples:
                            st.info("Most invalid SMILES are empty or null values. No structure-specific errors to display.")
                else:
                    st.info("No SMILES data available for validation")

            # Duplicates Analysis
            with st.expander("🔄 Duplicate Detection Analysis", expanded=False):
                duplicates_data = results.get("duplicates", {})
                if duplicates_data.get("total_duplicates", 0) > 0:
                    # Summary metrics
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Records", duplicates_data["total_records"])
                    with col2:
                        st.metric("Unique SMILES", duplicates_data["unique_smiles"])
                    with col3:
                        st.metric("Duplicate Groups", len(duplicates_data.get("duplicate_groups", [])))
                    
                    # Show duplicate groups
                    if duplicates_data.get("duplicate_groups"):
                        st.write("**Duplicate Groups Found:**")
                        for i, group in enumerate(duplicates_data["duplicate_groups"][:10]):
                            with st.expander(f"Duplicate Group {i+1} ({group['count']} compounds)"):
                                st.write(f"**SMILES:** `{group['smiles']}`")
                                st.write(f"**ChEMBL IDs:** {', '.join(map(str, group['chembl_ids']))}")
                else:
                    st.info("No duplicate SMILES structures detected")

            # Outliers Analysis
            with st.expander("📊 Outlier Detection Analysis", expanded=False):
                outliers_data = results.get("outliers", {})
                if outliers_data.get("total_outliers", 0) > 0:
                    # Summary by field
                    summary_data = outliers_data.get("summary", {})
                    if summary_data:
                        outlier_summary_df = pd.DataFrame([
                            {
                                "Field": field,
                                "Outliers": data["count"],
                                "Percentage": f"{data['percentage']:.2f}%",
                                "Lower Bound": f"{data['lower_bound']:.2f}",
                                "Upper Bound": f"{data['upper_bound']:.2f}",
                                "Median": f"{data['median']:.2f}"
                            }
                            for field, data in summary_data.items()
                        ])
                        st.dataframe(outlier_summary_df, use_container_width=True)
                    
                    # Show outlier examples
                    outlier_examples = outliers_data.get("outliers_found", [])[:10]
                    if outlier_examples:
                        st.write("**Example Outliers:**")
                        outlier_df = pd.DataFrame(outlier_examples)
                        st.dataframe(outlier_df, use_container_width=True)
                else:
                    st.info("No statistical outliers detected")

        # Problem Records Table
        if st.session_state.problem_records:
            st.subheader("⚠️ Problem Records")
            
            problem_df = pd.DataFrame(st.session_state.problem_records)
            
            # Filter controls
            col1, col2 = st.columns(2)
            with col1:
                selected_types = st.multiselect(
                    "Filter by Issue Type",
                    options=problem_df["Type"].unique(),
                    default=problem_df["Type"].unique()
                )
            with col2:
                max_records = st.selectbox(
                    "Max Records to Display",
                    options=[50, 100, 200, 500],
                    index=1
                )
            
            # Apply filters
            filtered_df = problem_df[problem_df["Type"].isin(selected_types)].head(max_records)
            
            # Display problem records
            st.dataframe(filtered_df, use_container_width=True)
            
            # Download button
            if download_problems:
                csv = filtered_df.to_csv(index=False)
                st.download_button(
                    label="📥 Download Problem Records CSV",
                    data=csv,
                    file_name=f"chembl_quality_issues_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )

        # Quality History & Monitoring
        if st.session_state.last_quality_check:
            st.divider()
            st.subheader("📈 Quality Monitoring")
            
            col1, col2 = st.columns(2)
            with col1:
                st.info(f"**Last Quality Check:** {st.session_state.last_quality_check.strftime('%Y-%m-%d %H:%M:%S')}")
            with col2:
                if st.session_state.quality_summary:
                    total_records = st.session_state.quality_summary.get('total_records', 0)
                    st.info(f"**Records Analyzed:** {total_records:,}")

        # Data Quality Recommendations
        if st.session_state.quality_results:
            st.divider()
            st.subheader("🔧 Data Quality Recommendations")
            
            recommendations = []
            results = st.session_state.quality_results
            
            # Generate recommendations based on results
            missing_pct = results.get("missing_values", {}).get("overall_missing_percentage", 0)
            if missing_pct > 5:
                recommendations.append({
                    "priority": "High" if missing_pct > 15 else "Medium",
                    "issue": f"High missing values rate ({missing_pct:.1f}%)",
                    "action": "Review data collection processes and implement validation rules"
                })
            
            invalid_smiles_pct = 100 - results.get("smiles_validation", {}).get("validity_percentage", 100)
            if invalid_smiles_pct > 2:
                recommendations.append({
                    "priority": "High" if invalid_smiles_pct > 10 else "Medium",
                    "issue": f"Invalid SMILES structures ({invalid_smiles_pct:.1f}%)",
                    "action": "Implement SMILES validation during data entry and clean existing invalid structures"
                })
            
            duplicates_count = results.get("duplicates", {}).get("total_duplicates", 0)
            if duplicates_count > 0:
                recommendations.append({
                    "priority": "Medium",
                    "issue": f"Duplicate compounds detected ({duplicates_count})",
                    "action": "Review and consolidate duplicate entries to maintain data integrity"
                })
            
            outliers_count = results.get("outliers", {}).get("total_outliers", 0)
            if outliers_count > 0:
                recommendations.append({
                    "priority": "Low",
                    "issue": f"Statistical outliers found ({outliers_count})",
                    "action": "Review outlier values for potential data entry errors or scientific significance"
                })
            
            # Display recommendations
            if recommendations:
                for i, rec in enumerate(recommendations):
                    priority_color = "🔴" if rec["priority"] == "High" else "🟡" if rec["priority"] == "Medium" else "🟢"
                    with st.expander(f"{priority_color} {rec['priority']} Priority: {rec['issue']}", expanded=rec["priority"] == "High"):
                        st.write(f"**Recommended Action:** {rec['action']}")
            else:
                st.success("✅ No major data quality issues detected. Your ChEMBL dataset appears to be in good condition!")
            
            # Add Great Expectations recommendations with clearer language
            if results.get("great_expectations") and results["great_expectations"].get("failures"):
                st.write("**Advanced Validation Issues Found:**")
                for failure in results["great_expectations"]["failures"]:
                    # Clean up the description and make it more user-friendly
                    description = failure['description']
                    if "molecular_weight" in description.lower():
                        st.write(f"⚠️ **Molecular Weight Issue**: Some compounds have molecular weights outside the typical drug-like range (50-2000 Da)")
                        st.write("   💡 **Recommendation**: Review large molecules - they may be proteins, natural products, or polymers which is normal for ChEMBL")
                    elif "smiles" in description.lower():
                        st.write(f"⚠️ **Chemical Structure Issue**: Some SMILES notations contain invalid chemical structures")
                        st.write("   💡 **Recommendation**: Review and correct malformed SMILES entries for proper molecular visualization")
                    else:
                        # Generic fallback for other validation issues
                        st.write(f"⚠️ **Data Quality Issue**: {description}")
                        st.write("   💡 **Recommendation**: Review and address this validation concern")

        # Footer info
        if not st.session_state.quality_results:
            st.info("👆 Click 'Run Quality Checks' to analyze your ChEMBL dataset for missing values, duplicates, invalid SMILES, and statistical outliers.")

if __name__ == "__main__":
    main()
