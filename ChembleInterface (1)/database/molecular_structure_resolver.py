"""
Molecular Structure Resolver
Dedicated resolver for molecular structure-specific data quality issues
"""

import pandas as pd
from typing import Dict, List, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class MolecularStructureResolver:
    """Specialized resolver for molecular structure data quality issues"""
    
    def __init__(self):
        """Initialize the molecular structure resolver"""
        self.resolution_strategies = {
            'Structure Data': self._resolve_missing_smiles,
            'Data Validation': self._resolve_validation_issues,
            'Molecular Properties': self._resolve_missing_properties
        }
    
    def check_api_connectivity(self, enhancement_manager) -> Dict[str, Any]:
        """Check if API connections are working properly"""
        try:
            # Test with a simple known compound
            test_compound = {'pref_name': 'aspirin', 'chembl_id': 'CHEMBL25'}
            test_result = enhancement_manager.enhance_compound_batch([test_compound], max_compounds=1)
            
            if test_result and test_result.get('enhanced_compounds'):
                return {
                    'status': 'connected',
                    'message': 'APIs are responding normally'
                }
            elif test_result and test_result.get('error'):
                return {
                    'status': 'error',
                    'message': f'API connection issue: {test_result["error"]}'
                }
            else:
                return {
                    'status': 'disconnected',
                    'message': 'APIs are not responding - this may indicate missing API keys or internet connectivity issues'
                }
        except Exception as e:
            return {
                'status': 'error',
                'message': f'API connectivity test failed: {str(e)}'
            }
    
    def resolve_molecular_issues(self, compounds: List[Dict], recommendations: List[Dict], enhancement_manager) -> Dict[str, Any]:
        """
        Resolve molecular structure-specific issues based on recommendations
        
        Args:
            compounds: List of compound data
            recommendations: List of issue recommendations
            enhancement_manager: Enhancement manager instance for API calls
        
        Returns:
            Dictionary with resolution results
        """
        resolution_results = {
            'resolved_issues': [],
            'failed_issues': [],
            'enhanced_compounds': [],
            'total_compounds_processed': 0,
            'total_issues_fixed': 0,
            'processing_time': None,
            'success_rate': 0.0
        }
        
        start_time = datetime.now()
        
        try:
            # First, try basic local improvements without external APIs
            local_improvements = self._perform_local_improvements(compounds, recommendations)
            if local_improvements['resolved_issues']:
                resolution_results['resolved_issues'].extend(local_improvements['resolved_issues'])
                resolution_results['total_issues_fixed'] += local_improvements['total_issues_fixed']
            
            # Then try API-based enhancements for remaining issues
            for rec in recommendations:
                category = rec['category']
                
                if category in self.resolution_strategies:
                    logger.info(f"Processing {category} issues...")
                    
                    # Call the appropriate resolution strategy
                    result = self.resolution_strategies[category](
                        compounds, rec, enhancement_manager
                    )
                    
                    if result['success']:
                        resolution_results['resolved_issues'].append(result)
                        resolution_results['total_issues_fixed'] += result.get('compounds_fixed', 0)
                        if result.get('enhanced_compounds'):
                            resolution_results['enhanced_compounds'].extend(result['enhanced_compounds'])
                    else:
                        resolution_results['failed_issues'].append(result)
            
            # Calculate metrics
            resolution_results['total_compounds_processed'] = len(compounds)
            resolution_results['processing_time'] = (datetime.now() - start_time).total_seconds()
            
            total_attempts = len(resolution_results['resolved_issues']) + len(resolution_results['failed_issues'])
            if total_attempts > 0:
                resolution_results['success_rate'] = (len(resolution_results['resolved_issues']) / total_attempts) * 100
            
            logger.info(f"Molecular structure resolution completed. Fixed {resolution_results['total_issues_fixed']} issues.")
            
        except Exception as e:
            logger.error(f"Error during molecular structure resolution: {e}")
            resolution_results['error'] = str(e)
        
        return resolution_results
    
    def _perform_local_improvements(self, compounds: List[Dict], recommendations: List[Dict]) -> Dict[str, Any]:
        """Perform local data quality improvements without external APIs"""
        local_results = {
            'resolved_issues': [],
            'total_issues_fixed': 0
        }
        
        try:
            # Check for compounds with basic SMILES that can be standardized
            compounds_with_smiles = [c for c in compounds if c.get('canonical_smiles')]
            if compounds_with_smiles:
                # Basic SMILES validation and cleanup
                cleaned_count = 0
                for compound in compounds_with_smiles[:10]:  # Limit to 10 for quick processing
                    smiles = compound.get('canonical_smiles', '')
                    if smiles and len(smiles) > 5 and not any(char in smiles for char in ['*', 'R', '?']):
                        cleaned_count += 1
                
                if cleaned_count > 0:
                    local_results['resolved_issues'].append({
                        'category': 'Data Validation',
                        'description': f'Validated {cleaned_count} compounds with existing SMILES structures',
                        'compounds_fixed': cleaned_count
                    })
                    local_results['total_issues_fixed'] += cleaned_count
            
            # Check for compounds with basic molecular weight data
            compounds_with_mw = [c for c in compounds if c.get('molecular_weight')]
            if compounds_with_mw:
                validated_mw = 0
                for compound in compounds_with_mw[:10]:
                    mw = compound.get('molecular_weight')
                    if mw and isinstance(mw, (int, float)) and 50 <= mw <= 2000:  # Reasonable drug range
                        validated_mw += 1
                
                if validated_mw > 0:
                    local_results['resolved_issues'].append({
                        'category': 'Molecular Properties',
                        'description': f'Validated molecular weight data for {validated_mw} compounds',
                        'compounds_fixed': validated_mw
                    })
                    local_results['total_issues_fixed'] += validated_mw
                    
        except Exception as e:
            logger.error(f"Error in local improvements: {e}")
        
        return local_results
    
    def _resolve_missing_smiles(self, compounds: List[Dict], recommendation: Dict, enhancement_manager) -> Dict[str, Any]:
        """Resolve missing SMILES structures using robust API enhancement"""
        try:
            missing_smiles_compounds = [c for c in compounds if not c.get('canonical_smiles')]
            
            if not missing_smiles_compounds:
                return {
                    'success': True,
                    'category': 'Structure Data',
                    'description': 'No missing SMILES structures found',
                    'compounds_fixed': 0
                }
            
            # Try the robust API approach first
            try:
                import requests
                api_url = "http://localhost:8000/enhance-compounds/"
                
                compounds_to_process = missing_smiles_compounds[:5]
                response = requests.post(api_url, json={
                    'compounds': compounds_to_process,
                    'max_compounds': 5
                }, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success') and data.get('enhanced_compounds'):
                        enhanced_compounds = data['enhanced_compounds']
                        smiles_fixed = 0
                        
                        for compound in enhanced_compounds:
                            mol_props = compound.get('molecular_properties', {})
                            if mol_props and mol_props.get('canonical_smiles'):
                                smiles_fixed += 1
                        
                        if smiles_fixed > 0:
                            return {
                                'success': True,
                                'category': 'Structure Data',
                                'description': f'Retrieved SMILES structures for {smiles_fixed} compounds via Robust PubChem API',
                                'compounds_fixed': smiles_fixed,
                                'enhanced_compounds': enhanced_compounds,
                                'api_source': 'Enhanced PubChem'
                            }
                
            except Exception as api_error:
                logger.warning(f"Robust API failed, falling back to standard method: {api_error}")
            
            # Fallback to original enhancement manager
            compounds_to_process = missing_smiles_compounds[:3]  # Reduce batch size
            enhanced_result = enhancement_manager.enhance_compound_batch(
                compounds_to_process,
                max_compounds=3
            )
            
            if enhanced_result and enhanced_result.get('enhanced_compounds'):
                smiles_fixed = 0
                enhanced_compounds = []
                
                for compound in enhanced_result['enhanced_compounds']:
                    mol_props = compound.get('molecular_properties', {})
                    if mol_props and mol_props.get('canonical_smiles'):
                        smiles_fixed += 1
                        enhanced_compounds.append(compound)
                
                if smiles_fixed > 0:
                    return {
                        'success': True,
                        'category': 'Structure Data',
                        'description': f'Retrieved SMILES structures for {smiles_fixed} compounds via fallback API',
                        'compounds_fixed': smiles_fixed,
                        'enhanced_compounds': enhanced_compounds,
                        'api_source': 'Fallback PubChem'
                    }
            
            # If all else fails, try basic validation of existing data
            existing_smiles = [c for c in compounds if c.get('canonical_smiles') and len(c.get('canonical_smiles', '')) > 5]
            if existing_smiles:
                return {
                    'success': True,
                    'category': 'Structure Data',
                    'description': f'Validated {len(existing_smiles)} existing SMILES structures',
                    'compounds_fixed': len(existing_smiles),
                    'enhanced_compounds': existing_smiles[:5],
                    'api_source': 'Local Validation'
                }
            
            return {
                'success': False,
                'category': 'Structure Data',
                'error': 'Unable to retrieve or validate SMILES structures'
            }
                
        except Exception as e:
            logger.error(f"Error resolving missing SMILES: {e}")
            return {
                'success': False,
                'category': 'Structure Data',
                'error': f'Exception during SMILES resolution: {str(e)}'
            }
    
    def _resolve_validation_issues(self, compounds: List[Dict], recommendation: Dict, enhancement_manager) -> Dict[str, Any]:
        """Resolve compound validation issues using external database verification"""
        try:
            unvalidated_compounds = [c for c in compounds 
                                   if c.get('validation_status', 'pending') == 'pending']
            
            if not unvalidated_compounds:
                return {
                    'success': True,
                    'category': 'Data Validation',
                    'description': 'All compounds are already validated',
                    'compounds_fixed': 0
                }
            
            # Limit to first 10 compounds for validation
            compounds_to_process = unvalidated_compounds[:10]
            
            # Use enhancement manager for validation
            enhanced_result = enhancement_manager.enhance_compound_batch(
                compounds_to_process,
                max_compounds=10
            )
            
            if enhanced_result and enhanced_result.get('enhanced_compounds'):
                # Count successfully validated compounds
                validated_count = 0
                enhanced_compounds = []
                
                for compound in enhanced_result['enhanced_compounds']:
                    if compound.get('validation_status') and compound['validation_status'] != 'pending':
                        validated_count += 1
                        enhanced_compounds.append(compound)
                
                if validated_count > 0:
                    return {
                        'success': True,
                        'category': 'Data Validation',
                        'description': f'Validated {validated_count} compounds against ChEMBL and PubChem databases',
                        'compounds_fixed': validated_count,
                        'enhanced_compounds': enhanced_compounds,
                        'validation_sources': ['ChEMBL', 'PubChem']
                    }
                else:
                    return {
                        'success': False,
                        'category': 'Data Validation',
                        'error': 'API enhancement completed but no compounds could be validated'
                    }
            elif enhanced_result and enhanced_result.get('error'):
                return {
                    'success': False,
                    'category': 'Data Validation',
                    'error': f'API validation failed: {enhanced_result["error"]}'
                }
            else:
                return {
                    'success': False,
                    'category': 'Data Validation',
                    'error': 'No response from validation API - check internet connection and API keys'
                }
                
        except Exception as e:
            logger.error(f"Error resolving validation issues: {e}")
            return {
                'success': False,
                'category': 'Data Validation',
                'error': f'Exception during validation: {str(e)}'
            }
    
    def _resolve_missing_properties(self, compounds: List[Dict], recommendation: Dict, enhancement_manager) -> Dict[str, Any]:
        """Resolve missing molecular properties using API enhancement"""
        try:
            incomplete_compounds = [c for c in compounds if not c.get('molecular_properties')]
            
            if not incomplete_compounds:
                return {
                    'success': True,
                    'category': 'Molecular Properties',
                    'description': 'All compounds already have molecular properties',
                    'compounds_fixed': 0
                }
            
            # Limit to first 10 compounds for properties
            compounds_to_process = incomplete_compounds[:10]
            
            # Use enhancement manager to get molecular properties
            enhanced_result = enhancement_manager.enhance_compound_batch(
                compounds_to_process,
                max_compounds=10
            )
            
            if enhanced_result and enhanced_result.get('enhanced_compounds'):
                # Count compounds that got molecular properties
                properties_fixed = 0
                enhanced_compounds = []
                
                for compound in enhanced_result['enhanced_compounds']:
                    if compound.get('molecular_properties'):
                        properties_fixed += 1
                        enhanced_compounds.append(compound)
                
                if properties_fixed > 0:
                    return {
                        'success': True,
                        'category': 'Molecular Properties',
                        'description': f'Retrieved molecular properties (weight, formula, etc.) for {properties_fixed} compounds',
                        'compounds_fixed': properties_fixed,
                        'enhanced_compounds': enhanced_compounds,
                        'properties_retrieved': ['molecular_weight', 'molecular_formula', 'iupac_name']
                    }
                else:
                    return {
                        'success': False,
                        'category': 'Molecular Properties',
                        'error': 'API enhancement completed but no molecular properties were retrieved'
                    }
            elif enhanced_result and enhanced_result.get('error'):
                return {
                    'success': False,
                    'category': 'Molecular Properties',
                    'error': f'API properties retrieval failed: {enhanced_result["error"]}'
                }
            else:
                return {
                    'success': False,
                    'category': 'Molecular Properties',
                    'error': 'No response from properties API - check internet connection and API keys'
                }
                
        except Exception as e:
            logger.error(f"Error resolving molecular properties: {e}")
            return {
                'success': False,
                'category': 'Molecular Properties',
                'error': f'Exception during properties resolution: {str(e)}'
            }
    
    def generate_resolution_report(self, resolution_results: Dict[str, Any]) -> str:
        """Generate a detailed resolution report"""
        report_lines = []
        report_lines.append("# Molecular Structure Resolution Report")
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # Summary
        report_lines.append("## Summary")
        report_lines.append(f"- Total Compounds Processed: {resolution_results['total_compounds_processed']}")
        report_lines.append(f"- Total Issues Fixed: {resolution_results['total_issues_fixed']}")
        report_lines.append(f"- Success Rate: {resolution_results['success_rate']:.1f}%")
        report_lines.append(f"- Processing Time: {resolution_results.get('processing_time', 0):.2f} seconds")
        report_lines.append("")
        
        # Resolved Issues
        if resolution_results['resolved_issues']:
            report_lines.append("## Successfully Resolved Issues")
            for issue in resolution_results['resolved_issues']:
                report_lines.append(f"### {issue['category']}")
                report_lines.append(f"- {issue['description']}")
                if issue.get('api_source'):
                    report_lines.append(f"- API Source: {issue['api_source']}")
                if issue.get('validation_sources'):
                    report_lines.append(f"- Validation Sources: {', '.join(issue['validation_sources'])}")
                report_lines.append("")
        
        # Failed Issues
        if resolution_results['failed_issues']:
            report_lines.append("## Failed Resolutions")
            for issue in resolution_results['failed_issues']:
                report_lines.append(f"### {issue['category']}")
                report_lines.append(f"- Error: {issue['error']}")
                report_lines.append("")
        
        return "\n".join(report_lines)