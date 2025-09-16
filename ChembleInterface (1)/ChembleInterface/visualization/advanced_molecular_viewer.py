import streamlit as st
import streamlit.components.v1 as components
import json
from typing import Dict, Any, List, Optional
import requests
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdvancedMolecularViewer:
    """Advanced molecular visualization using 3Dmol.js and SmilesDrawer"""  
    def __init__(self):
        self.viewer_height = 600
        self.viewer_width = "100%"
        
    def create_3dmol_viewer(self, smiles: str, compound_name: str = "Compound", 
                          style: str = "stick", color_scheme: str = "default") -> None:
        """Create interactive 3D molecular viewer using 3Dmol.js"""
        
        viewer_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://3Dmol.csb.pitt.edu/build/3Dmol-min.js"></script>
            <style>
                body {{ margin: 0; padding: 10px; font-family: Arial, sans-serif; }}
                .viewer-container {{ 
                    width: 100%; 
                    height: {self.viewer_height}px; 
                    min-height: 600px;
                    border: 1px solid #ddd; 
                    border-radius: 8px;
                    position: relative;
                    overflow: hidden;
                }}
                .controls {{ 
                    margin: 10px 0; 
                    padding: 10px; 
                    background: #f8f9fa; 
                    border-radius: 5px;
                }}
                .control-button {{ 
                    margin: 5px; 
                    padding: 8px 12px; 
                    background: #007bff; 
                    color: white; 
                    border: none; 
                    border-radius: 4px; 
                    cursor: pointer;
                }}
                .control-button:hover {{ background: #0056b3; }}
                .info {{ margin: 10px 0; padding: 10px; background: #e9ecef; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="info">
                <h3>🧬 3D Molecular Structure: {compound_name}</h3>
                <p><strong>SMILES:</strong> <code>{smiles}</code></p>
                <p><strong>Color Scheme:</strong> {color_scheme} | <strong>Style:</strong> {style}</p>
            </div>
            

            
            <div class="controls">
                <button class="control-button" onclick="setStyle('stick')">Stick Model</button>
                <button class="control-button" onclick="setStyle('sphere')">Space Filling</button>
                <button class="control-button" onclick="setStyle('line')">Wire Frame</button>
                <button class="control-button" onclick="setStyle('surface')">Surface</button>
                <button class="control-button" onclick="toggleSpin()">Toggle Rotation</button>
                <button class="control-button" onclick="resetView()">Reset View</button>

            </div>
            
            <div id="3dmolviewer" class="viewer-container"></div>
            

            
            <script>
                let viewer;
                let spinning = false;
                
                // Initialize 3Dmol viewer
                function initViewer() {{
                    const element = document.getElementById('3dmolviewer');
                    const config = {{ backgroundColor: 'white' }};
                    viewer = $3Dmol.createViewer(element, config);
                    
                    // Convert SMILES to 3D structure using a web service
                    loadMoleculeFromSMILES('{smiles}');
                }}
                
                function loadMoleculeFromSMILES(smiles) {{
                    // Use NIH CACTUS service to convert SMILES to SDF
                    const url = `https://cactus.nci.nih.gov/chemical/structure/${{encodeURIComponent(smiles)}}/sdf`;
                    
                    fetch(url)
                        .then(response => response.text())
                        .then(sdf => {{
                            if (sdf && sdf.trim() && !sdf.includes('Error')) {{
                                viewer.addModel(sdf, 'sdf');
                                setStyle('{style}');
                                viewer.zoomTo();
                                viewer.zoom(0.8); // Zoom out slightly to ensure full molecule is visible
                                viewer.render();
                            }} else {{
                                // Fallback: create a simple representation
                                document.getElementById('3dmolviewer').innerHTML = 
                                    '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#666;">' +
                                    '<div><h4>3D Structure Generation</h4><p>Unable to generate 3D coordinates for this molecule.</p>' +
                                    '<p>SMILES: {smiles}</p></div></div>';
                            }}
                        }})
                        .catch(error => {{
                            console.error('Error loading molecule:', error);
                            document.getElementById('3dmolviewer').innerHTML = 
                                '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#666;">' +
                                '<div><h4>3D Molecular Viewer</h4><p>Molecule structure visualization</p>' +
                                '<p>SMILES: {smiles}</p></div></div>';
                        }});
                }}
                
                function setStyle(style) {{
                    viewer.setStyle({{}}, {{}});
                    
                    switch(style) {{
                        case 'stick':
                            viewer.setStyle({{}}, {{stick: {{radius: 0.1}}, sphere: {{scale: 0.3}}}});
                            break;
                        case 'sphere':
                            viewer.setStyle({{}}, {{sphere: {{scale: 0.8}}}});
                            break;
                        case 'line':
                            viewer.setStyle({{}}, {{line: {{linewidth: 3}}}});
                            break;
                        case 'surface':
                            viewer.addSurface($3Dmol.VDW, {{opacity: 0.7, color: 'white'}});
                            break;
                    }}
                    viewer.render();
                }}
                
                function toggleSpin() {{
                    spinning = !spinning;
                    if (spinning) {{
                        viewer.spin(true);
                    }} else {{
                        viewer.spin(false);
                    }}
                }}
                
                function resetView() {{
                    viewer.zoomTo();
                    viewer.zoom(0.8); // Ensure full molecule is visible
                    viewer.render();
                }}
                

                // Initialize when page loads
                window.onload = initViewer;
            </script>
        </body>
        </html>
        """
        
        components.html(viewer_html, height=self.viewer_height + 200)
    
    def create_smilesdrawer_viewer(self, smiles: str, compound_name: str = "Compound", 
                                 width: int = 400, height: int = 300) -> None:
        """Create 2D chemical structure using SmilesDrawer"""
        
        smilesdrawer_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://unpkg.com/smiles-drawer@2.0.1/dist/smiles-drawer.min.js"></script>
            <style>
                body {{ margin: 0; padding: 10px; font-family: Arial, sans-serif; }}
                .structure-container {{ 
                    text-align: center; 
                    border: 1px solid #ddd; 
                    border-radius: 8px; 
                    padding: 15px;
                    background: white;
                }}
                .structure-title {{ 
                    margin-bottom: 10px; 
                    font-size: 16px; 
                    font-weight: bold; 
                    color: #333;
                }}
                .smiles-info {{ 
                    margin-top: 10px; 
                    font-size: 12px; 
                    color: #666; 
                    background: #f8f9fa; 
                    padding: 5px; 
                    border-radius: 3px;
                }}
                #canvas {{ border: 1px solid #eee; border-radius: 4px; }}
            </style>
        </head>
        <body>
            <div class="structure-container">
                <div class="structure-title">🧪 {compound_name}</div>
                <canvas id="canvas" width="{width}" height="{height}"></canvas>
                <div class="smiles-info">SMILES: {smiles}</div>
            </div>
            
            <script>
                // Initialize SmilesDrawer
                const smilesDrawer = new SmilesDrawer.Drawer({{
                    width: {width},
                    height: {height},
                    bondThickness: 2,
                    bondLength: 15,
                    shortBondLength: 0.85,
                    bondSpacing: 0.18 * 15,
                    atomVisualization: 'default',
                    isomeric: true,
                    debug: false,
                    terminalCarbons: false,
                    explicitHydrogens: true,
                    overlapSensitivity: 0.42,
                    overlapResolutionIterations: 1,
                    compactDrawing: true,
                    fontSizeLarge: 5,
                    fontSizeSmall: 3,
                    padding: 20.0,
                    themes: {{
                        dark: {{
                            C: '#fff',
                            O: '#e74c3c',
                            N: '#3498db',
                            F: '#27ae60',
                            CL: '#16a085',
                            BR: '#d35400',
                            I: '#8e44ad',
                            P: '#d68910',
                            S: '#f1c40f',
                            B: '#e67e22',
                            SI: '#6c3483',
                            H: '#fff',
                            BACKGROUND: '#2c3e50'
                        }},
                        light: {{
                            C: '#222',
                            O: '#e74c3c',
                            N: '#3498db',
                            F: '#27ae60',
                            CL: '#16a085',
                            BR: '#d35400',
                            I: '#8e44ad',
                            P: '#d68910',
                            S: '#f1c40f',
                            B: '#e67e22',
                            SI: '#6c3483',
                            H: '#222',
                            BACKGROUND: '#fff'
                        }}
                    }}
                }});
                
                // Parse and draw the molecule
                SmilesDrawer.parse('{smiles}', function(tree) {{
                    smilesDrawer.draw(tree, 'canvas', 'light', false);
                }}, function(err) {{
                    console.error('Error parsing SMILES:', err);
                    const canvas = document.getElementById('canvas');
                    const ctx = canvas.getContext('2d');
                    ctx.font = '14px Arial';
                    ctx.fillStyle = '#666';
                    ctx.textAlign = 'center';
                    ctx.fillText('Unable to parse SMILES', canvas.width/2, canvas.height/2 - 10);
                    ctx.fillText('{smiles}', canvas.width/2, canvas.height/2 + 10);
                }});
            </script>
        </body>
        </html>
        """
        
        components.html(smilesdrawer_html, height=height + 80)
    
    def create_comparison_viewer(self, compounds: List[Dict[str, Any]]) -> None:
        """Create side-by-side comparison of multiple compounds"""
        
        if not compounds or len(compounds) == 0:
            st.warning("No compounds provided for comparison")
            return
            
        # Limit to 4 compounds for better display
        compounds = compounds[:4]
        
        st.subheader("🔬 Molecular Structure Comparison")
        
        # Create columns for side-by-side display
        cols = st.columns(len(compounds))
        
        for i, compound in enumerate(compounds):
            with cols[i]:
                smiles = compound.get('canonical_smiles', '')
                name = compound.get('pref_name', compound.get('chembl_id', f'Compound {i+1}'))
                
                if smiles:
                    self.create_smilesdrawer_viewer(smiles, name, width=280, height=200)
                else:
                    st.warning(f"No SMILES data for {name}")
    
    def create_interactive_editor(self) -> None:
        """Create interactive molecular editor using Kekule.js"""
        
        editor_html = """
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://unpkg.com/kekule/dist/kekule.min.js"></script>
            <link rel="stylesheet" type="text/css" href="https://unpkg.com/kekule/dist/themes/default/kekule.css" />
            <style>
                body { margin: 0; padding: 15px; font-family: Arial, sans-serif; }
                .editor-container { 
                    border: 1px solid #ddd; 
                    border-radius: 8px; 
                    padding: 10px;
                    background: white;
                }
                .editor-title { 
                    margin-bottom: 15px; 
                    font-size: 18px; 
                    font-weight: bold; 
                    color: #333;
                }
                .controls { 
                    margin: 15px 0; 
                    padding: 10px; 
                    background: #f8f9fa; 
                    border-radius: 5px;
                }
                .control-button { 
                    margin: 5px; 
                    padding: 8px 12px; 
                    background: #28a745; 
                    color: white; 
                    border: none; 
                    border-radius: 4px; 
                    cursor: pointer;
                }
                .control-button:hover { background: #218838; }
                .output { 
                    margin-top: 15px; 
                    padding: 10px; 
                    background: #e9ecef; 
                    border-radius: 5px; 
                    font-family: monospace;
                }
            </style>
        </head>
        <body>
            <div class="editor-container">
                <div class="editor-title">⚗️ Interactive Molecular Editor</div>
                
                <div class="controls">
                    <button class="control-button" onclick="clearEditor()">Clear</button>
                    <button class="control-button" onclick="loadExample()">Load Example</button>
                    <button class="control-button" onclick="getSMILES()">Get SMILES</button>
                    <button class="control-button" onclick="getMolFile()">Get MOL File</button>
                </div>
                
                <div id="chemEditor" style="width: 100%; height: 400px;"></div>
                
                <div id="output" class="output" style="display: none;">
                    <h4>Structure Output:</h4>
                    <div id="outputContent"></div>
                </div>
            </div>
            
            <script>
                let editor;
                
                // Initialize Kekule editor
                function initEditor() {
                    try {
                        // Create editor
                        editor = new Kekule.Editor.ChemSpaceEditor(document.getElementById('chemEditor'));
                        editor.setDimension('100%', '400px');
                        editor.setEnableOperContext(true);
                        editor.setEnableDirectInteraction(true);
                        editor.setAllowCreateNewChild(true);
                        
                        // Load a simple example molecule
                        loadExample();
                        
                        console.log('Kekule editor initialized successfully');
                    } catch (error) {
                        console.error('Error initializing Kekule editor:', error);
                        document.getElementById('chemEditor').innerHTML = 
                            '<div style="display:flex;align-items:center;justify-content:center;height:400px;color:#666;">' +
                            '<div><h4>Molecular Editor</h4><p>Interactive chemical structure editor</p>' +
                            '<p>Draw and edit molecular structures</p></div></div>';
                    }
                }
                
                function clearEditor() {
                    if (editor) {
                        editor.setChemObj(null);
                    }
                }
                
                function loadExample() {
                    if (editor) {
                        // Load aspirin as example
                        const aspirin = Kekule.IO.loadFormatData('CC(=O)OC1=CC=CC=C1C(=O)O', 'smi');
                        editor.setChemObj(aspirin);
                    }
                }
                
                function getSMILES() {
                    if (editor) {
                        try {
                            const molecule = editor.getChemObj();
                            if (molecule) {
                                const smiles = Kekule.IO.saveFormatData(molecule, 'smi');
                                showOutput('SMILES: ' + smiles);
                            } else {
                                showOutput('No molecule in editor');
                            }
                        } catch (error) {
                            showOutput('Error generating SMILES: ' + error.message);
                        }
                    }
                }
                
                function getMolFile() {
                    if (editor) {
                        try {
                            const molecule = editor.getChemObj();
                            if (molecule) {
                                const molFile = Kekule.IO.saveFormatData(molecule, 'mol');
                                showOutput('MOL File:\\n' + molFile);
                            } else {
                                showOutput('No molecule in editor');
                            }
                        } catch (error) {
                            showOutput('Error generating MOL file: ' + error.message);
                        }
                    }
                }
                
                function showOutput(content) {
                    document.getElementById('outputContent').textContent = content;
                    document.getElementById('output').style.display = 'block';
                }
                
                // Initialize when page loads
                window.onload = function() {
                    // Wait a bit for Kekule to fully load
                    setTimeout(initEditor, 500);
                };
            </script>
        </body>
        </html>
        """
        
        components.html(editor_html, height=600)

def get_advanced_molecular_viewer():
    """Get instance of AdvancedMolecularViewer"""
    return AdvancedMolecularViewer()