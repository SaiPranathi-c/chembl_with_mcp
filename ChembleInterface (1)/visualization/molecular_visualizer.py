"""
Molecular structure visualization using RDKit
Provides 2D structure rendering and molecular property calculations
"""
import streamlit as st
import pandas as pd
import base64
from io import BytesIO
from typing import Optional, Dict, Any, List
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from rdkit import Chem
    from rdkit.Chem import Draw, Descriptors, rdMolDescriptors
    from rdkit.Chem.Draw import rdMolDraw2D
    from PIL import Image
    RDKIT_AVAILABLE = True
    logger.info("RDKit successfully imported")
except ImportError as e:
    RDKIT_AVAILABLE = False
    logger.warning(f"RDKit not available: {e}")

class MolecularVisualizer:
    """Handles molecular structure visualization and property calculations"""
    
    def __init__(self):
        self.rdkit_available = RDKIT_AVAILABLE
        
    def smiles_to_mol(self, smiles: str) -> Optional[object]:
        """Convert SMILES string to RDKit molecule object"""
        if not self.rdkit_available or not smiles:
            return None
        
        # Clean and validate SMILES string
        smiles = smiles.strip()
        if not smiles:
            return None
        
        # Skip molecular formulas (they contain numbers after letters like C11H36N1O5)
        if self.is_molecular_formula(smiles):
            logger.warning(f"Skipping molecular formula (not SMILES): {smiles}")
            return None
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                logger.warning(f"Invalid SMILES: {smiles}")
                return None
            
            # Try to sanitize the molecule
            try:
                Chem.SanitizeMol(mol)
            except:
                # If sanitization fails, try without it
                pass
            
            return mol
        except Exception as e:
            logger.error(f"Error parsing SMILES {smiles}: {e}")
            return None
    
    def is_molecular_formula(self, text: str) -> bool:
        """Check if text is a molecular formula rather than SMILES"""
        import re
        # Molecular formulas typically have the pattern: Letter followed by number
        # and don't contain SMILES-specific characters like (), =, #, etc.
        molecular_formula_pattern = r'^[A-Z][0-9]+[A-Z][0-9]+.*$'
        smiles_chars = ['(', ')', '=', '#', '[', ']', '@', '/', '\\']
        
        # If it matches molecular formula pattern and has no SMILES chars, it's likely a formula
        if re.match(molecular_formula_pattern, text) and not any(char in text for char in smiles_chars):
            return True
        return False
    
    def generate_2d_structure(self, smiles: str, width: int = 300, height: int = 200) -> Optional[str]:
        """Generate 2D molecular structure as base64 encoded PNG"""
        if not self.rdkit_available:
            return None
            
        try:
            # Create fresh molecule from SMILES to avoid any issues
            from rdkit import Chem
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return None
            
            # Use the most basic Draw.MolToImage method without any extra parameters
            # This avoids compatibility issues with different RDKit versions
            img = Draw.MolToImage(mol, size=(width, height))
            
            # Convert PIL image to base64
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            png_data = buffer.getvalue()
            return base64.b64encode(png_data).decode()
            
        except Exception as e:
            logger.error(f"Error generating 2D structure for {smiles}: {e}")
            return None
    
    def calculate_molecular_properties(self, smiles: str) -> Dict[str, Any]:
        """Calculate molecular descriptors and properties"""
        if not self.rdkit_available:
            return {}
        
        mol = self.smiles_to_mol(smiles)
        if mol is None:
            return {}
        
        try:
            properties = {
                'molecular_weight': round(Descriptors.MolWt(mol), 2),
                'logp': round(Descriptors.MolLogP(mol), 2),
                'h_bond_donors': Descriptors.NumHDonors(mol),
                'h_bond_acceptors': Descriptors.NumHAcceptors(mol),
                'rotatable_bonds': Descriptors.NumRotatableBonds(mol),
                'tpsa': round(Descriptors.TPSA(mol), 2),
                'heavy_atoms': Descriptors.HeavyAtomCount(mol),
                'molecular_formula': rdMolDescriptors.CalcMolFormula(mol),
                'num_rings': Descriptors.RingCount(mol),
                'aromatic_rings': Descriptors.NumAromaticRings(mol)
            }
            return properties
        except Exception as e:
            logger.error(f"Error calculating properties for {smiles}: {e}")
            return {}
    
    def check_lipinski_rule(self, properties: Dict[str, Any]) -> Dict[str, bool]:
        """Check Lipinski's Rule of Five compliance"""
        if not properties:
            return {}
        
        lipinski = {
            'mw_compliant': properties.get('molecular_weight', 0) <= 500,
            'logp_compliant': properties.get('logp', 0) <= 5,
            'hbd_compliant': properties.get('h_bond_donors', 0) <= 5,
            'hba_compliant': properties.get('h_bond_acceptors', 0) <= 10
        }
        
        lipinski['rule_of_five_compliant'] = all(lipinski.values())
        return lipinski
    
    def display_structure_with_properties(self, smiles: str, compound_name: str = "", 
                                        show_properties: bool = True) -> None:
        """Display molecular structure with properties in Streamlit"""
        if not self.rdkit_available:
            st.warning("RDKit not available. Cannot display molecular structures.")
            return
        
        # Generate structure image
        structure_b64 = self.generate_2d_structure(smiles)
        
        if structure_b64:
            col1, col2 = st.columns([1, 1])
            
            with col1:
                st.markdown(f"**{compound_name}**" if compound_name else "**Molecular Structure**")
                st.markdown(f'<img src="data:image/png;base64,{structure_b64}" style="max-width:100%; height:auto;">', 
                           unsafe_allow_html=True)
                st.code(f"SMILES: {smiles}")
            
            if show_properties:
                with col2:
                    properties = self.calculate_molecular_properties(smiles)
                    if properties:
                        st.markdown("**Molecular Properties**")
                        
                        # Basic properties
                        st.metric("Molecular Weight", f"{properties.get('molecular_weight', 'N/A')} Da")
                        st.metric("LogP", properties.get('logp', 'N/A'))
                        st.metric("TPSA", f"{properties.get('tpsa', 'N/A')} Ų")
                        
                        # Lipinski compliance
                        lipinski = self.check_lipinski_rule(properties)
                        if lipinski:
                            compliance_color = "🟢" if lipinski.get('rule_of_five_compliant') else "🔴"
                            st.metric("Lipinski Rule of Five", f"{compliance_color} {'Pass' if lipinski.get('rule_of_five_compliant') else 'Fail'}")
                        
                        # Additional properties in expander
                        with st.expander("Detailed Properties"):
                            st.write(f"**Formula:** {properties.get('molecular_formula', 'N/A')}")
                            st.write(f"**H-bond Donors:** {properties.get('h_bond_donors', 'N/A')}")
                            st.write(f"**H-bond Acceptors:** {properties.get('h_bond_acceptors', 'N/A')}")
                            st.write(f"**Rotatable Bonds:** {properties.get('rotatable_bonds', 'N/A')}")
                            st.write(f"**Heavy Atoms:** {properties.get('heavy_atoms', 'N/A')}")
                            st.write(f"**Rings:** {properties.get('num_rings', 'N/A')}")
                            st.write(f"**Aromatic Rings:** {properties.get('aromatic_rings', 'N/A')}")
        else:
            st.error(f"Could not generate structure for SMILES: {smiles}")
    
    def create_structure_grid(self, compounds_df: pd.DataFrame, 
                            smiles_col: str = 'canonical_smiles', 
                            name_col: str = 'pref_name',
                            max_compounds: int = 20) -> None:
        """Create a grid view of molecular structures"""
        if not self.rdkit_available:
            st.warning("RDKit not available. Cannot display molecular structures.")
            return
        
        if compounds_df.empty:
            st.info("No compounds to display")
            return
        
        # Limit number of compounds for performance
        display_df = compounds_df.head(max_compounds)
        
        st.markdown(f"**Showing structures for {len(display_df)} compounds**")
        
        # Create grid layout
        cols_per_row = 3
        rows = (len(display_df) + cols_per_row - 1) // cols_per_row
        
        for row in range(rows):
            cols = st.columns(cols_per_row)
            for col_idx in range(cols_per_row):
                compound_idx = row * cols_per_row + col_idx
                if compound_idx < len(display_df):
                    compound = display_df.iloc[compound_idx]
                    smiles = compound.get(smiles_col, '')
                    name = compound.get(name_col, f'Compound {compound_idx + 1}')
                    
                    with cols[col_idx]:
                        if smiles and smiles.strip():
                            st.markdown(f"**{name[:20]}...**" if len(name) > 20 else f"**{name}**")
                            
                            structure_b64 = self.generate_2d_structure(smiles, width=200, height=150)
                            if structure_b64:
                                st.markdown(f'<img src="data:image/png;base64,{structure_b64}" style="width:100%; height:auto;">', 
                                           unsafe_allow_html=True)
                            else:
                                # Fallback: show SMILES string with basic info
                                st.code(smiles, language="text")
                                st.caption("2D structure generation failed")
                            
                            # Show basic properties
                            properties = self.calculate_molecular_properties(smiles)
                            if properties:
                                st.caption(f"MW: {properties.get('molecular_weight', 'N/A')} Da")
                                st.caption(f"LogP: {properties.get('logp', 'N/A')}")
                        else:
                            st.info("No SMILES data")

# Global visualizer instance
@st.cache_resource
def get_molecular_visualizer():
    """Get cached molecular visualizer instance"""
    return MolecularVisualizer()