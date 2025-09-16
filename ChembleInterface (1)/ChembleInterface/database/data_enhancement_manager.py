"""
Data Enhancement Manager for ChEMBL Database
Integrates API-based data enhancement with the main application
"""

import streamlit as st
import pandas as pd
from typing import Dict, List, Optional, Any
import json
import time
from datetime import datetime
import logging

from data_fetcher.api_integrations import DataEnhancer, validate_compound_data, create_enhancement_summary
from database.database_manager import DatabaseManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataEnhancementManager:
    """Manages data enhancement operations for the ChEMBL application"""
    
    def __init__(self):
        try:
            self.enhancer = DataEnhancer()
            self.db_manager = DatabaseManager()
        except Exception as e:
            logger.error(f"Failed to initialize DataEnhancementManager: {e}")
            self.enhancer = None
            self.db_manager = None
    
    def enhance_compound_batch(self, compounds: List[Dict], max_compounds: int = 20) -> Dict[str, Any]:
        """Enhance a batch of compounds with progress tracking"""
        
        # Check if enhancer is properly initialized
        if self.enhancer is None:
            return {
                'enhanced_compounds': [],
                'stats': {
                    'total_processed': 0,
                    'successful_enhancements': 0,
                    'failed_enhancements': 0,
                    'validation_stats': {},
                    'duration': 0
                },
                'error': 'Data enhancer not properly initialized'
            }
        
        # Validate compounds input
        if not compounds or not isinstance(compounds, list):
            return {
                'enhanced_compounds': [],
                'stats': {
                    'total_processed': 0,
                    'successful_enhancements': 0,
                    'failed_enhancements': 0,
                    'validation_stats': {},
                    'duration': 0
                },
                'error': 'No valid compounds provided for enhancement'
            }
        
        # Create progress tracking
        progress_container = st.container()
        with progress_container:
            st.info(f"🔄 Enhancing {min(len(compounds), max_compounds)} compounds with external APIs...")
            progress_bar = st.progress(0)
            status_text = st.empty()
        
        enhanced_compounds = []
        enhancement_stats = {
            'total_processed': 0,
            'successful_enhancements': 0,
            'failed_enhancements': 0,
            'validation_stats': {},
            'start_time': datetime.now()
        }
        
        try:
            for i, compound in enumerate(compounds[:max_compounds]):
                # Validate individual compound
                if compound is None or not isinstance(compound, dict):
                    logger.warning(f"Skipping invalid compound at index {i}: {compound}")
                    continue
                    
                # Update progress
                progress = (i + 1) / min(len(compounds), max_compounds)
                progress_bar.progress(progress)
                status_text.text(f"Processing {compound.get('pref_name', 'Unknown')} ({i+1}/{min(len(compounds), max_compounds)})")
                
                try:
                    # Enhance compound
                    enhanced_data = self.enhancer.enhance_compound_data(
                        compound.get('pref_name', ''),
                        compound.get('chembl_id', '')
                    )
                    
                    # Check if enhancement returned valid data
                    if enhanced_data is None:
                        enhanced_data = {
                            'validation_status': 'error',
                            'validation_errors': ['Enhancement failed - no data returned'],
                            'molecular_properties': {},
                            'pubchem_data': None,
                            'chembl_data': None
                        }
                    
                    # Merge with original data, ensuring we don't overwrite with None values
                    enhanced_compound = compound.copy()
                    for key, value in enhanced_data.items():
                        if value is not None:
                            enhanced_compound[key] = value
                        elif key == 'molecular_properties' and key not in enhanced_compound:
                            # Ensure molecular_properties is always a dict, never None
                            enhanced_compound[key] = {}
                    
                    enhanced_compounds.append(enhanced_compound)
                    
                    # Update stats
                    enhancement_stats['total_processed'] += 1
                    if enhanced_data and enhanced_data.get('validation_status') in ['chembl_validated', 'pubchem_validated']:
                        enhancement_stats['successful_enhancements'] += 1
                    else:
                        enhancement_stats['failed_enhancements'] += 1
                    
                    # Track validation status
                    status = enhanced_data.get('validation_status', 'error') if enhanced_data else 'error'
                    enhancement_stats['validation_stats'][status] = enhancement_stats['validation_stats'].get(status, 0) + 1
                
                except Exception as e:
                    logger.error(f"Error processing compound {compound.get('pref_name', 'Unknown')}: {e}")
                    # Create error compound entry
                    error_compound = compound.copy()
                    error_compound.update({
                        'validation_status': 'error',
                        'validation_errors': [f'Processing error: {str(e)}'],
                        'molecular_properties': {},
                        'pubchem_data': None,
                        'chembl_data': None
                    })
                    enhanced_compounds.append(error_compound)
                    enhancement_stats['total_processed'] += 1
                    enhancement_stats['failed_enhancements'] += 1
                    enhancement_stats['validation_stats']['error'] = enhancement_stats['validation_stats'].get('error', 0) + 1
                
                # Rate limiting
                time.sleep(0.5)
            
            # Complete progress
            progress_bar.progress(1.0)
            status_text.text("Enhancement complete!")
            time.sleep(1)
            
            # Clear progress indicators
            progress_container.empty()
            
            enhancement_stats['end_time'] = datetime.now()
            enhancement_stats['duration'] = (enhancement_stats['end_time'] - enhancement_stats['start_time']).total_seconds()
            
            return {
                'enhanced_compounds': enhanced_compounds,
                'stats': enhancement_stats,
                'summary': create_enhancement_summary(enhanced_compounds)
            }
            
        except Exception as e:
            progress_container.empty()
            st.error(f"Enhancement error: {str(e)}")
            logger.error(f"Enhancement batch error: {e}")
            return {
                'enhanced_compounds': [],
                'stats': enhancement_stats,
                'error': str(e)
            }
    
    def enhance_targets_batch(self, target_names: List[str], max_targets: int = 15) -> Dict[str, Any]:
        """Enhance a batch of targets with progress tracking"""
        
        # Create progress tracking
        progress_container = st.container()
        with progress_container:
            st.info(f"🔄 Enhancing {min(len(target_names), max_targets)} targets with UniProt API...")
            progress_bar = st.progress(0)
            status_text = st.empty()
        
        enhanced_targets = []
        enhancement_stats = {
            'total_processed': 0,
            'successful_enhancements': 0,
            'failed_enhancements': 0,
            'start_time': datetime.now()
        }
        
        try:
            for i, target_name in enumerate(target_names[:max_targets]):
                # Update progress
                progress = (i + 1) / min(len(target_names), max_targets)
                progress_bar.progress(progress)
                status_text.text(f"Processing {target_name} ({i+1}/{min(len(target_names), max_targets)})")
                
                # Enhance target
                enhanced_data = self.enhancer.enhance_target_data(target_name)
                enhanced_targets.append(enhanced_data)
                
                # Update stats
                enhancement_stats['total_processed'] += 1
                if enhanced_data['validation_status'] == 'uniprot_validated':
                    enhancement_stats['successful_enhancements'] += 1
                else:
                    enhancement_stats['failed_enhancements'] += 1
                
                # Rate limiting
                time.sleep(0.5)
            
            # Complete progress
            progress_bar.progress(1.0)
            status_text.text("Target enhancement complete!")
            time.sleep(1)
            
            # Clear progress indicators
            progress_container.empty()
            
            enhancement_stats['end_time'] = datetime.now()
            enhancement_stats['duration'] = (enhancement_stats['end_time'] - enhancement_stats['start_time']).total_seconds()
            
            return {
                'enhanced_targets': enhanced_targets,
                'stats': enhancement_stats
            }
            
        except Exception as e:
            progress_container.empty()
            st.error(f"Target enhancement error: {str(e)}")
            logger.error(f"Target enhancement batch error: {e}")
            return {
                'enhanced_targets': [],
                'stats': enhancement_stats,
                'error': str(e)
            }
    
    def validate_compound_quality(self, compounds: List[Dict]) -> Dict[str, Any]:
        """Validate compound data quality"""
        validation_results = []
        
        for compound in compounds:
            validation_report = validate_compound_data(compound)
            validation_results.append(validation_report)
        
        # Create summary
        quality_summary = {
            'total_compounds': len(validation_results),
            'high_quality': len([r for r in validation_results if r.get('quality_level') == 'High']),
            'medium_quality': len([r for r in validation_results if r.get('quality_level') == 'Medium']),
            'low_quality': len([r for r in validation_results if r.get('quality_level') == 'Low']),
            'common_issues': self._get_common_issues(validation_results),
            'average_quality_score': sum(r.get('quality_score', 0) for r in validation_results) / len(validation_results) if validation_results else 0
        }
        
        return {
            'validation_results': validation_results,
            'quality_summary': quality_summary
        }
    
    def _get_common_issues(self, validation_results: List[Dict]) -> List[Dict]:
        """Extract common issues from validation results"""
        issue_counts = {}
        
        for result in validation_results:
            for issue in result.get('issues', []):
                issue_counts[issue] = issue_counts.get(issue, 0) + 1
        
        # Sort by frequency
        common_issues = [
            {'issue': issue, 'count': count, 'percentage': (count / len(validation_results)) * 100}
            for issue, count in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)
        ]
        
        return common_issues[:5]  # Top 5 most common issues
    
    def create_enhancement_report(self, enhanced_data: Dict) -> pd.DataFrame:
        """Create a detailed enhancement report"""
        if 'enhanced_compounds' in enhanced_data:
            compounds = enhanced_data['enhanced_compounds']
            
            report_data = []
            for compound in compounds:
                report_row = {
                    'ChEMBL ID': compound.get('chembl_id', 'N/A'),
                    'Compound Name': compound.get('pref_name', 'N/A'),
                    'Validation Status': compound.get('validation_status', 'N/A'),
                    'Has SMILES': 'Yes' if compound.get('canonical_smiles') else 'No',
                    'Molecular Weight': compound.get('molecular_properties', {}).get('molecular_weight', 'N/A'),
                    'Molecular Formula': compound.get('molecular_properties', {}).get('molecular_formula', 'N/A'),
                    'PubChem Validated': 'Yes' if compound.get('pubchem_data') else 'No',
                    'ChEMBL Validated': 'Yes' if compound.get('chembl_data') else 'No',
                    'SMILES Valid': compound.get('smiles_valid', 'N/A'),
                    'Validation Errors': '; '.join(compound.get('validation_errors', []))
                }
                report_data.append(report_row)
            
            return pd.DataFrame(report_data)
        
        elif 'enhanced_targets' in enhanced_data:
            targets = enhanced_data['enhanced_targets']
            
            report_data = []
            for target in targets:
                protein_info = target.get('protein_info', {})
                report_row = {
                    'Target Name': target.get('original_name', 'N/A'),
                    'Validation Status': target.get('validation_status', 'N/A'),
                    'UniProt ID': protein_info.get('accession', 'N/A'),
                    'Protein Name': protein_info.get('protein_name', 'N/A'),
                    'Gene Name': protein_info.get('gene_name', 'N/A'),
                    'Organism': protein_info.get('organism', 'N/A'),
                    'Protein Length': protein_info.get('length', 'N/A'),
                    'Validation Errors': '; '.join(target.get('validation_errors', []))
                }
                report_data.append(report_row)
            
            return pd.DataFrame(report_data)
        
        return pd.DataFrame()
    
    def export_enhanced_data(self, enhanced_data: Dict, filename_prefix: str = "enhanced_data") -> str:
        """Export enhanced data to CSV format"""
        try:
            report_df = self.create_enhancement_report(enhanced_data)
            
            if not report_df.empty:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"{filename_prefix}_{timestamp}.csv"
                csv_data = report_df.to_csv(index=False)
                return csv_data
            else:
                return "No data to export"
                
        except Exception as e:
            logger.error(f"Export error: {e}")
            return f"Export error: {str(e)}"
    
    def get_enhancement_recommendations(self, compounds: List[Dict]) -> List[Dict]:
        """Get recommendations for improving data quality"""
        recommendations = []
        
        # Analyze compounds for improvement opportunities
        missing_smiles = [c for c in compounds if not c.get('canonical_smiles')]
        if missing_smiles:
            recommendations.append({
                'priority': 'High',
                'category': 'Structure Data',
                'issue': f'{len(missing_smiles)} compounds missing SMILES structures',
                'recommendation': 'Use PubChem API to retrieve canonical SMILES',
                'affected_compounds': len(missing_smiles)
            })
        
        # Check for unvalidated compounds
        unvalidated = [c for c in compounds if c.get('validation_status', 'pending') == 'pending']
        if unvalidated:
            recommendations.append({
                'priority': 'Medium',
                'category': 'Data Validation',
                'issue': f'{len(unvalidated)} compounds not validated externally',
                'recommendation': 'Validate against ChEMBL and PubChem databases',
                'affected_compounds': len(unvalidated)
            })
        
        # Check for incomplete molecular data
        incomplete_mol_data = [c for c in compounds if not c.get('molecular_properties')]
        if incomplete_mol_data:
            recommendations.append({
                'priority': 'Medium',
                'category': 'Molecular Properties',
                'issue': f'{len(incomplete_mol_data)} compounds missing molecular properties',
                'recommendation': 'Retrieve molecular weight, formula, and other properties',
                'affected_compounds': len(incomplete_mol_data)
            })
        
        return recommendations