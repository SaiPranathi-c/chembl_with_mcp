"""
API Integrations for ChEMBL Database Enhancement
Provides data validation and enrichment using external APIs
"""

import requests
import json
import time
from typing import Dict, List, Optional, Any
import pandas as pd
from urllib.parse import quote
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChEMBLAPIClient:
    """Client for ChEMBL REST API"""
    
    def __init__(self):
        self.base_url = "https://www.ebi.ac.uk/chembl/api/data"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ChEMBL-Explorer/1.0',
            'Accept': 'application/json'
        })
    
    def get_compound_by_chembl_id(self, chembl_id: str) -> Optional[Dict]:
        """Get compound data by ChEMBL ID"""
        try:
            url = f"{self.base_url}/molecule/{chembl_id}"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"ChEMBL API error for {chembl_id}: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error fetching ChEMBL data for {chembl_id}: {e}")
            return None
    
    def search_compounds(self, query: str, limit: int = 20) -> List[Dict]:
        """Search compounds by name or structure"""
        try:
            url = f"{self.base_url}/molecule/search"
            params = {
                'q': query,
                'limit': limit,
                'format': 'json'
            }
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('molecules', [])
            else:
                logger.warning(f"ChEMBL search error: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Error searching ChEMBL: {e}")
            return []
    
    def get_target_by_chembl_id(self, target_id: str) -> Optional[Dict]:
        """Get target data by ChEMBL target ID"""
        try:
            url = f"{self.base_url}/target/{target_id}"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"ChEMBL target API error for {target_id}: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error fetching ChEMBL target data for {target_id}: {e}")
            return None

class PubChemAPIClient:
    """Client for PubChem REST API"""
    
    def __init__(self):
        self.base_url = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
        self.view_url = "https://pubchem.ncbi.nlm.nih.gov/rest/pug_view"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ChEMBL-Explorer-Lab/1.0'
        })
    
    def get_compound_by_name(self, name: str) -> Optional[Dict]:
        """Get compound data by name"""
        try:
            url = f"{self.base_url}/compound/name/{quote(name)}/JSON"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if 'PC_Compounds' in data and len(data['PC_Compounds']) > 0:
                    return data['PC_Compounds'][0]
            else:
                logger.warning(f"PubChem API error for {name}: {response.status_code}")
            return None
        except Exception as e:
            logger.error(f"Error fetching PubChem data for {name}: {e}")
            return None
    
    def get_compound_by_cid(self, cid: str) -> Optional[Dict]:
        """Get compound data by CID"""
        try:
            url = f"{self.base_url}/compound/cid/{cid}/JSON"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if 'PC_Compounds' in data and len(data['PC_Compounds']) > 0:
                    return data['PC_Compounds'][0]
            return None
        except Exception as e:
            logger.error(f"Error fetching PubChem data for CID {cid}: {e}")
            return None
    
    def get_compound_properties(self, name: str) -> Optional[Dict]:
        """Get compound properties by name"""
        try:
            properties = "MolecularFormula,MolecularWeight,CanonicalSMILES,IUPACName,XLogP"
            url = f"{self.base_url}/compound/name/{quote(name)}/property/{properties}/JSON"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if 'PropertyTable' in data and 'Properties' in data['PropertyTable']:
                    props = data['PropertyTable']['Properties']
                    return props[0] if len(props) > 0 else None
            return None
        except Exception as e:
            logger.error(f"Error fetching PubChem properties for {name}: {e}")
            return None
    def get_lab_properties(self, cid: str) -> Optional[Dict]:

        """Get laboratory-relevant properties for compound"""
        try:
            # Use the working properties that we confirmed work
            properties = "MolecularFormula,MolecularWeight,XLogP,HBondDonorCount,HBondAcceptorCount,ConnectivitySMILES,IUPACName"
            url = f"{self.base_url}/compound/cid/{cid}/property/{properties}/JSON"
            response = self.session.get(url, timeout=15)            
            if response.status_code == 200:
                data = response.json()

                if 'PropertyTable' in data and 'Properties' in data['PropertyTable']:
                    props = data['PropertyTable']['Properties']
                    if len(props) > 0:

                        # Rename ConnectivitySMILES to CanonicalSMILES for consistency
                        result = props[0].copy()
                        if 'ConnectivitySMILES' in result:
                            result['CanonicalSMILES'] = result.pop('ConnectivitySMILES')
                        return result
            return None
        except Exception as e:
            logger.error(f"Error fetching lab properties for CID {cid}: {e}")
            return None

    def get_safety_data(self, cid: str) -> Optional[Dict]:
        """Get safety and hazard information for laboratory use"""
        try:

            # Get basic compound properties for safety assessment
            lab_props = self.get_lab_properties(cid)
            if not lab_props:
                return None
            safety_info = {}
            # Basic safety assessment based on molecular properties
            mw = float(lab_props.get('MolecularWeight', 0))

            xlogp = float(lab_props.get('XLogP', 0))

            hbd = int(lab_props.get('HBondDonorCount', 0))

            hba = int(lab_props.get('HBondAcceptorCount', 0))
            # Lipinski's Rule of Five compliance
            lipinski_violations = 0
            if mw > 500: lipinski_violations += 1

            if xlogp > 5: lipinski_violations += 1  

            if hbd > 5: lipinski_violations += 1

            if hba > 10: lipinski_violations += 1

            safety_info['Lipinski_Violations'] = lipinski_violations
            safety_info['Drug_Like_Assessment'] = 'Good' if lipinski_violations <= 1 else 'Poor'
            # Basic handling recommendations based on properties

            if xlogp > 3:

                safety_info['Handling_Note'] = 'Lipophilic compound - use appropriate organic solvents'

            elif xlogp < 0:

                safety_info['Handling_Note'] = 'Hydrophilic compound - water soluble'
            else:

                safety_info['Handling_Note'] = 'Moderate polarity - versatile solubility'
            if mw > 300:
                safety_info['Storage_Note'] = 'Large molecule - store in dry conditions'
            else:
                safety_info['Storage_Note'] = 'Small molecule - standard storage conditions'
            return safety_info
        except Exception as e:
            logger.error(f"Error generating safety data for CID {cid}: {e}")
            return None

    def get_physical_properties(self, cid: str) -> Optional[Dict]:
        """Get physical properties relevant for laboratory work"""
        try:
            # Get basic compound properties
            lab_props = self.get_lab_properties(cid)

            if not lab_props:
                return None
            physical_props = {}
            # Extract available physical properties

            physical_props['Molecular_Formula'] = lab_props.get('MolecularFormula', 'N/A')
            physical_props['Molecular_Weight'] = f"{lab_props.get('MolecularWeight', 'N/A')} g/mol"
            physical_props['IUPAC_Name'] = lab_props.get('IUPACName', 'N/A')
            # Calculate derived properties
            mw = float(lab_props.get('MolecularWeight', 0))
            xlogp = float(lab_props.get('XLogP', 0))
            # Solubility prediction based on XLogP
            if xlogp <= 0:
                solubility = "Highly water soluble"
            elif xlogp <= 2:
                solubility = "Moderately water soluble"
            elif xlogp <= 4:
                solubility = "Poorly water soluble"
            else:
                solubility = "Very poorly water soluble"
            physical_props['Predicted_Solubility'] = solubility
            # State prediction based on molecular weight
            if mw < 200:
                state = "Likely liquid or low-melting solid at room temperature"
            elif mw < 400:
                state = "Likely solid at room temperature"
            else:
                state = "Likely crystalline solid at room temperature"

            physical_props['Physical_State'] = state
            # Laboratory handling recommendations
            if xlogp > 3:
                handling = "Use organic solvents (ethanol, DMSO) for dissolution"

            elif xlogp < 0:

                handling = "Water-soluble - can use aqueous solutions"
            else:

                handling = "Can use mixed solvent systems (water/ethanol)"
            physical_props['Lab_Handling'] = handling
            return physical_props
        except Exception as e:
            logger.error(f"Error generating physical properties for CID {cid}: {e}")
            return None

    def get_solubility_data(self, cid: str) -> Optional[Dict]:
        """Get solubility data for laboratory preparation"""
        try:
            url = f"{self.view_url}/data/compound/{cid}/JSON"
            response = self.session.get(url, timeout=15)
            if response.status_code == 200:
                data = response.json()
                solubility_info = {}    

                if 'Record' in data and 'Section' in data['Record']:
                    sections = data['Record']['Section']
                    for section in sections:
                        if 'Solubility' in section.get('TOCHeading', ''):
                            solubility_info = self._extract_solubility_info(section)
                            break
                return solubility_info if solubility_info else None
            return None
        except Exception as e:
            logger.error(f"Error fetching solubility data for CID {cid}: {e}")
            return None

    def get_synthesis_references(self, cid: str) -> Optional[List[Dict]]:
        """Get synthesis and preparation references"""
        try:
            url = f"{self.view_url}/data/compound/{cid}/JSON"
            response = self.session.get(url, timeout=15)           
            if response.status_code == 200:
                data = response.json()
                references = []            
                if 'Record' in data and 'Reference' in data['Record']:
                    refs = data['Record']['Reference']
                    synthesis_refs = [ref for ref in refs if 
                                    any(keyword in str(ref.get('ReferenceNumber', '')).lower() 
                                        for keyword in ['synthesis', 'preparation', 'method'])]
                    references = synthesis_refs[:10]  # Limit to 10 most relevant            
                return references if references else None
            return None
        except Exception as e:
            logger.error(f"Error fetching synthesis references for CID {cid}: {e}")
            return None
    
    def search_similar_compounds(self, smiles: str, threshold: float = 0.9) -> Optional[List[Dict]]:
        """Search for structurally similar compounds for lab comparisons"""
        try:
            url = f"{self.base_url}/compound/fastsimilarity_2d/smiles/{quote(smiles)}/cids/JSON"
            params = {'Threshold': int(threshold * 100)}
            response = self.session.get(url, params=params, timeout=20)
            if response.status_code == 200:
                data = response.json()
                if 'IdentifierList' in data and 'CID' in data['IdentifierList']:
                    similar_cids = data['IdentifierList']['CID'][:20]  # Limit to 20                   
                    # Get properties for similar compounds
                    similar_compounds = []
                    for cid in similar_cids:
                        props = self.get_lab_properties(str(cid))
                        if props:
                            props['CID'] = cid
                            similar_compounds.append(props) 
                    return similar_compounds
            return None
        except Exception as e:

            logger.error(f"Error searching similar compounds for {smiles}: {e}")
            return None
    def validate_smiles(self, smiles: str) -> bool:
        """Validate SMILES string"""
        try:
            url = f"{self.base_url}/compound/smiles/{quote(smiles)}/cids/JSON"
            response = self.session.get(url, timeout=10)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error validating SMILES {smiles}: {e}")
            return False
    def _extract_safety_info(self, section: Dict) -> Dict:
        """Extract safety information from PubChem section"""
        safety_data = {}
        try:
            if 'Information' in section:
                for info in section['Information']:
                    if 'Name' in info and 'Description' in info:
                        safety_data[info['Name']] = info['Description']
        except Exception as e:
            logger.warning(f"Error extracting safety info: {e}")
        return safety_data

    

    def _extract_physical_props(self, section: Dict) -> Dict:
        """Extract physical properties from PubChem section"""
        props = {}
        try:
            if 'Information' in section:
                for info in section['Information']:
                    if 'Name' in info and 'Description' in info:
                        props[info['Name']] = info['Description']
        except Exception as e:
            logger.warning(f"Error extracting physical properties: {e}")
        return props

    def _extract_solubility_info(self, section: Dict) -> Dict:
        """Extract solubility information from PubChem section"""
        solubility = {}
        try:
            if 'Information' in section:
                for info in section['Information']:
                    if 'Name' in info and 'Description' in info:
                        solubility[info['Name']] = info['Description']
        except Exception as e:
            logger.warning(f"Error extracting solubility info: {e}")
        return solubility


class UniProtAPIClient:
    """Client for UniProt REST API"""
    
    def __init__(self):
        self.base_url = "https://rest.uniprot.org"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ChEMBL-Explorer/1.0'
        })
    
    def search_protein(self, query: str) -> Optional[Dict]:
        """Search protein by name or ID"""
        try:
            url = f"{self.base_url}/uniprotkb/search"
            params = {
                'query': query,
                'format': 'json',
                'limit': 1
            }
            
            response = self.session.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if 'results' in data and len(data['results']) > 0:
                    return data['results'][0]
            return None
        except Exception as e:
            logger.error(f"Error searching UniProt for {query}: {e}")
            return None
    
    def get_protein_by_id(self, uniprot_id: str) -> Optional[Dict]:
        """Get protein data by UniProt ID"""
        try:
            url = f"{self.base_url}/uniprotkb/{uniprot_id}"
            params = {'format': 'json'}
            
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Error fetching UniProt data for {uniprot_id}: {e}")
            return None

class DataEnhancer:
    """Main class for data enhancement using multiple APIs"""
    
    def __init__(self):
        self.chembl_client = ChEMBLAPIClient()
        self.pubchem_client = PubChemAPIClient()
        self.uniprot_client = UniProtAPIClient()
        self.rate_limit_delay = 0.5  # seconds between API calls
    
    def enhance_compound_data(self, compound_name: str, chembl_id: str = None) -> Dict[str, Any]:
        """Enhance compound data using multiple APIs"""
        enhanced_data = {
            'original_name': compound_name,
            'chembl_id': chembl_id,
            'validation_status': 'pending',
            'pubchem_data': None,
            'chembl_data': None,
            'molecular_properties': None,
            'validation_errors': []
        }
        
        try:
            # Get ChEMBL data if ID provided
            if chembl_id:
                time.sleep(self.rate_limit_delay)
                chembl_data = self.chembl_client.get_compound_by_chembl_id(chembl_id)
                if chembl_data:
                    enhanced_data['chembl_data'] = chembl_data
                    enhanced_data['validation_status'] = 'chembl_validated'
            
            # Get PubChem data
            time.sleep(self.rate_limit_delay)
            pubchem_props = self.pubchem_client.get_compound_properties(compound_name)
            if pubchem_props:
                enhanced_data['pubchem_data'] = pubchem_props
                enhanced_data['molecular_properties'] = {
                    'molecular_formula': pubchem_props.get('MolecularFormula'),
                    'molecular_weight': pubchem_props.get('MolecularWeight'),
                    'canonical_smiles': pubchem_props.get('CanonicalSMILES'),
                    'iupac_name': pubchem_props.get('IUPACName'),
                    'xlogp': pubchem_props.get('XLogP')
                }
                if enhanced_data['validation_status'] == 'pending':
                    enhanced_data['validation_status'] = 'pubchem_validated'
            else:
                enhanced_data['validation_errors'].append('Compound not found in PubChem database')
            
            # Validate SMILES if available
            if enhanced_data.get('molecular_properties') and enhanced_data['molecular_properties'].get('canonical_smiles'):
                smiles = enhanced_data['molecular_properties']['canonical_smiles']
                time.sleep(self.rate_limit_delay)
                if self.pubchem_client.validate_smiles(smiles):
                    enhanced_data['smiles_valid'] = True
                else:
                    enhanced_data['smiles_valid'] = False
                    enhanced_data['validation_errors'].append('Invalid SMILES structure')
            
            if enhanced_data['validation_status'] == 'pending':
                enhanced_data['validation_status'] = 'not_found'
                enhanced_data['validation_errors'].append('Compound not found in external databases')
            
        except Exception as e:
            enhanced_data['validation_status'] = 'error'
            enhanced_data['validation_errors'].append(f'Enhancement error: {str(e)}')
            logger.error(f"Error enhancing compound {compound_name}: {e}")
        
        return enhanced_data
    
    def enhance_target_data(self, target_name: str) -> Dict[str, Any]:
        """Enhance target data using UniProt API"""
        enhanced_data = {
            'original_name': target_name,
            'validation_status': 'pending',
            'uniprot_data': None,
            'protein_info': None,
            'validation_errors': []
        }
        
        try:
            time.sleep(self.rate_limit_delay)
            uniprot_data = self.uniprot_client.search_protein(target_name)
            
            if uniprot_data:
                enhanced_data['uniprot_data'] = uniprot_data
                enhanced_data['validation_status'] = 'uniprot_validated'
                
                # Extract key protein information
                enhanced_data['protein_info'] = {
                    'accession': uniprot_data.get('primaryAccession'),
                    'protein_name': uniprot_data.get('proteinDescription', {}).get('recommendedName', {}).get('fullName', {}).get('value'),
                    'gene_name': uniprot_data.get('genes', [{}])[0].get('geneName', {}).get('value') if uniprot_data.get('genes') else None,
                    'organism': uniprot_data.get('organism', {}).get('scientificName'),
                    'length': uniprot_data.get('sequence', {}).get('length'),
                    'function': uniprot_data.get('comments', [{}])[0].get('texts', [{}])[0].get('value') if uniprot_data.get('comments') else None
                }
            else:
                enhanced_data['validation_status'] = 'not_found'
                enhanced_data['validation_errors'].append('Target not found in UniProt database')
        
        except Exception as e:
            enhanced_data['validation_status'] = 'error'
            enhanced_data['validation_errors'].append(f'Enhancement error: {str(e)}')
            logger.error(f"Error enhancing target {target_name}: {e}")
        
        return enhanced_data
    
    def batch_enhance_compounds(self, compounds: List[Dict], max_compounds: int = 50) -> List[Dict]:
        """Batch enhance multiple compounds with rate limiting"""
        enhanced_compounds = []
        
        for i, compound in enumerate(compounds[:max_compounds]):
            if i > 0 and i % 10 == 0:  # Progress indicator
                logger.info(f"Enhanced {i}/{min(len(compounds), max_compounds)} compounds")
            
            enhanced_data = self.enhance_compound_data(
                compound.get('pref_name', ''),
                compound.get('chembl_id', '')
            )
            
            # Merge with original data
            enhanced_compound = {**compound, **enhanced_data}
            enhanced_compounds.append(enhanced_compound)
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
        
        return enhanced_compounds
    
    def batch_enhance_targets(self, targets: List[str], max_targets: int = 30) -> List[Dict]:
        """Batch enhance multiple targets with rate limiting"""
        enhanced_targets = []
        
        for i, target_name in enumerate(targets[:max_targets]):
            if i > 0 and i % 5 == 0:  # Progress indicator
                logger.info(f"Enhanced {i}/{min(len(targets), max_targets)} targets")
            
            enhanced_data = self.enhance_target_data(target_name)
            enhanced_targets.append(enhanced_data)
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
        
        return enhanced_targets

def validate_compound_data(compound_data: Dict) -> Dict[str, Any]:
    """Validate compound data quality"""
    validation_report = {
        'compound_id': compound_data.get('chembl_id', 'unknown'),
        'name': compound_data.get('pref_name', 'unknown'),
        'issues': [],
        'quality_score': 0,
        'recommendations': []
    }
    
    # Check for missing SMILES
    if not compound_data.get('canonical_smiles'):
        validation_report['issues'].append('Missing SMILES structure')
        validation_report['recommendations'].append('Add canonical SMILES structure')
    else:
        validation_report['quality_score'] += 25
    
    # Check for valid molecular weight
    if compound_data.get('molecular_properties', {}).get('molecular_weight'):
        try:
            mw = float(compound_data['molecular_properties']['molecular_weight'])
            if 50 <= mw <= 2000:  # Reasonable range for drug-like molecules
                validation_report['quality_score'] += 25
            else:
                validation_report['issues'].append(f'Unusual molecular weight: {mw}')
        except (ValueError, TypeError):
            validation_report['issues'].append('Invalid molecular weight format')
    
    # Check external validation
    if compound_data.get('validation_status') in ['chembl_validated', 'pubchem_validated']:
        validation_report['quality_score'] += 30
    else:
        validation_report['issues'].append('Not validated in external databases')
    
    # Check for complete naming
    if compound_data.get('pref_name') and len(compound_data['pref_name']) > 2:
        validation_report['quality_score'] += 20
    else:
        validation_report['issues'].append('Incomplete or missing compound name')
    
    # Overall quality assessment
    if validation_report['quality_score'] >= 80:
        validation_report['quality_level'] = 'High'
    elif validation_report['quality_score'] >= 60:
        validation_report['quality_level'] = 'Medium'
    else:
        validation_report['quality_level'] = 'Low'
    
    return validation_report

def create_enhancement_summary(enhanced_data: List[Dict]) -> Dict[str, Any]:
    """Create summary of enhancement results"""
    summary = {
        'total_processed': len(enhanced_data),
        'successfully_enhanced': 0,
        'validation_stats': {
            'chembl_validated': 0,
            'pubchem_validated': 0,
            'uniprot_validated': 0,
            'not_found': 0,
            'errors': 0
        },
        'quality_distribution': {
            'high_quality': 0,
            'medium_quality': 0,
            'low_quality': 0
        },
        'common_issues': []
    }
    
    for item in enhanced_data:
        status = item.get('validation_status', 'unknown')
        if status in summary['validation_stats']:
            summary['validation_stats'][status] += 1
        
        if status in ['chembl_validated', 'pubchem_validated', 'uniprot_validated']:
            summary['successfully_enhanced'] += 1
        
        # Quality assessment for compounds
        if 'molecular_properties' in item:
            validation_report = validate_compound_data(item)
            quality_level = validation_report.get('quality_level', 'Low')
            
            if quality_level == 'High':
                summary['quality_distribution']['high_quality'] += 1
            elif quality_level == 'Medium':
                summary['quality_distribution']['medium_quality'] += 1
            else:
                summary['quality_distribution']['low_quality'] += 1
    
    summary['enhancement_rate'] = (summary['successfully_enhanced'] / summary['total_processed']) * 100 if summary['total_processed'] > 0 else 0
    
    return summary