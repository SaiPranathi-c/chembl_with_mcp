"""
Comprehensive Data Quality Engine for ChEMBL Database
Integrated quality assessment without external API dependencies
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Any, Optional
from rdkit import Chem
# from rdkit.Chem import Descriptors
# from rdkit.Chem import rdMolDescriptors
import streamlit as st
from database.database_manager import DatabaseManager
# from direct_ngrok_client import get_ngrok_client

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
class DataQualityEngine:
    """Core engine for comprehensive data quality checks"""

    def __init__(self):
        self.db = None

    def get_database_connection(self):
        """Get local ChEMBL database connection"""
        try:
            # Use local ChEMBL database
            
            import os
            db_url = os.getenv("DATABASE_URL")
            self.db = DatabaseManager(
                use_local_db=True,
                local_db_url=db_url,
                use_chembl_schema=True
            )
            if self.db.connect():
                return True
            else:
                logger.error("Failed to connect to local ChEMBL database.")
                return False
        except Exception as e:
            logger.error(f"Local ChEMBL database connection failed: {e}")
            return False

    def get_compound_data(self, limit: int = 2000) -> pd.DataFrame:
        """Fetch compound data from local ChEMBL for quality analysis"""
        try:
            if self.db:
                # Query molecule_dictionary for compound data
                query = """
                    SELECT md.chembl_id, md.pref_name, cs.canonical_smiles, md.molregno
                    FROM molecule_dictionary md
                    LEFT JOIN compound_structures cs ON md.molregno = cs.molregno
                    WHERE md.pref_name IS NOT NULL
                    LIMIT %s
                """
                results = self.db.execute_query(query, (limit,))
                return pd.DataFrame(results)
            else:
                return pd.DataFrame()
        except Exception as e:
            logger.error(f"Failed to fetch compound data: {e}")
            return pd.DataFrame()
# class DataQualityEngine:
#     """Core engine for comprehensive data quality checks"""
    
#     def __init__(self):
#         self.db = None
#         self.ngrok_client = None
        
#     def get_database_connection(self):
#         """Get local ChEMBL database connection"""
#         try:
#             # Always use local ChEMBL database
#             self.ngrok_client = get_ngrok_client()
#             return True
#         except Exception as e:
#             logger.error(f"Local ChEMBL database connection failed: {e}")
#             return False
    
#     def get_compound_data(self, limit: int = 2000) -> pd.DataFrame:
#         """Fetch compound data from local ChEMBL for quality analysis"""
#         try:
#             # Always use local ChEMBL database
#             if self.ngrok_client:
#                 compounds = self.ngrok_client.get_compounds_direct(limit=limit)
#                 return pd.DataFrame(compounds)
#             else:
#                 return pd.DataFrame()
#         except Exception as e:
#             logger.error(f"Failed to fetch compound data: {e}")
#             return pd.DataFrame()
    
    def validate_smiles_structures(self, smiles_list: List[str]) -> Dict[str, Any]:
        """Validate SMILES structures using RDKit"""
        results = {
            "total_smiles": len(smiles_list),
            "valid_smiles": 0,
            "invalid_smiles": 0,
            "invalid_records": [],
            "validity_percentage": 0.0,
            "empty_count": 0,
            "structure_errors": 0,
            "rdkit_errors": 0
        }
        
        # Keep track of error types to limit examples
        empty_examples = 0
        structure_error_examples = 0
        rdkit_error_examples = 0
        max_examples_per_type = 5
        
        for i, smiles in enumerate(smiles_list):
            if pd.isna(smiles) or smiles == "" or smiles is None:
                results["empty_count"] += 1
                results["invalid_smiles"] += 1
                # Only store a few examples of empty SMILES
                if empty_examples < max_examples_per_type:
                    results["invalid_records"].append({
                        "index": i,
                        "smiles": str(smiles) if smiles is not None else "None",
                        "error": "Empty or null SMILES"
                    })
                    empty_examples += 1
                continue
                
            try:
                mol = Chem.MolFromSmiles(str(smiles))
                if mol is not None:
                    results["valid_smiles"] += 1
                else:
                    results["structure_errors"] += 1
                    results["invalid_smiles"] += 1
                    if structure_error_examples < max_examples_per_type:
                        results["invalid_records"].append({
                            "index": i,
                            "smiles": str(smiles),
                            "error": "Invalid SMILES structure"
                        })
                        structure_error_examples += 1
            except Exception as e:
                results["rdkit_errors"] += 1
                results["invalid_smiles"] += 1
                if rdkit_error_examples < max_examples_per_type:
                    results["invalid_records"].append({
                        "index": i,
                        "smiles": str(smiles),
                        "error": f"RDKit error: {str(e)}"
                    })
                    rdkit_error_examples += 1
        
        if results["total_smiles"] > 0:
            results["validity_percentage"] = (results["valid_smiles"] / results["total_smiles"]) * 100
        
        return results
    
    def check_missing_values(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Check for missing values in key fields"""
        key_fields = ['chembl_id', 'canonical_smiles', 'pref_name']
        available_fields = [field for field in key_fields if field in df.columns]
        
        missing_analysis = {
            "total_records": len(df),
            "fields_analyzed": available_fields,
            "missing_by_field": {},
            "records_with_missing": [],
            "overall_missing_percentage": 0.0
        }
        
        total_missing = 0
        total_possible = len(df) * len(available_fields)
        
        for field in available_fields:
            missing_count = df[field].isna().sum()
            missing_percentage = (missing_count / len(df)) * 100 if len(df) > 0 else 0
            
            missing_analysis["missing_by_field"][field] = {
                "count": int(missing_count),
                "percentage": round(missing_percentage, 2)
            }
            total_missing += missing_count
            
            # Collect records with missing values in this field
            missing_indices = df[df[field].isna()].index.tolist()
            for idx in missing_indices:
                missing_analysis["records_with_missing"].append({
                    "index": int(idx),
                    "field": field,
                    "chembl_id": df.iloc[idx].get('chembl_id', 'Unknown')
                })
        
        if total_possible > 0:
            missing_analysis["overall_missing_percentage"] = round((total_missing / total_possible) * 100, 2)
        
        return missing_analysis
    
    def detect_duplicates(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect duplicate SMILES structures"""
        if 'canonical_smiles' not in df.columns:
            return {"error": "canonical_smiles column not found", "total_duplicates": 0, "duplicate_groups": []}
        
        # Remove null SMILES for duplicate detection
        valid_smiles_df = df.dropna(subset=['canonical_smiles'])
        
        duplicate_analysis = {
            "total_records": len(df),
            "records_analyzed": len(valid_smiles_df),
            "unique_smiles": valid_smiles_df['canonical_smiles'].nunique() if len(valid_smiles_df) > 0 else 0,
            "duplicate_groups": [],
            "total_duplicates": 0
        }
        
        # Find duplicates
        if len(valid_smiles_df) > 0:
            duplicate_smiles = valid_smiles_df[valid_smiles_df.duplicated(subset=['canonical_smiles'], keep=False)]
            
            if not duplicate_smiles.empty:
                # Group duplicates by SMILES
                grouped = duplicate_smiles.groupby('canonical_smiles')
                for smiles, group in grouped:
                    if len(group) > 1:
                        chembl_ids = []
                        if 'chembl_id' in group.columns:
                            chembl_ids = group['chembl_id'].tolist()
                        else:
                            chembl_ids = group.index.tolist()
                            
                        duplicate_analysis["duplicate_groups"].append({
                            "smiles": smiles,
                            "count": len(group),
                            "chembl_ids": chembl_ids
                        })
                        duplicate_analysis["total_duplicates"] += len(group) - 1  # Count extras as duplicates
        
        return duplicate_analysis
    
    def detect_outliers(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect outliers in bioactivity data"""
        outlier_analysis = {
            "method": "IQR (Interquartile Range)",
            "fields_analyzed": [],
            "outliers_found": [],
            "total_outliers": 0,
            "summary": {}
        }
        
        # Look for numeric fields that might contain bioactivity data
        numeric_fields = df.select_dtypes(include=[np.number]).columns.tolist()
        bioactivity_fields = [col for col in numeric_fields if any(term in col.lower() for term in ['ic50', 'activity', 'value', 'pchembl', 'standard'])]
        
        # If no bioactivity fields found, check for any numeric fields
        if not bioactivity_fields and numeric_fields:
            bioactivity_fields = numeric_fields[:3]  # Take first 3 numeric fields
        
        for field in bioactivity_fields:
            if field in df.columns:
                field_data = df[field].dropna()
                if len(field_data) > 4:  # Need at least 5 points for IQR
                    outlier_analysis["fields_analyzed"].append(field)
                    
                    # Calculate IQR
                    Q1 = field_data.quantile(0.25)
                    Q3 = field_data.quantile(0.75)
                    IQR = Q3 - Q1
                    lower_bound = Q1 - 1.5 * IQR
                    upper_bound = Q3 + 1.5 * IQR
                    
                    # Find outliers
                    outliers = df[(df[field] < lower_bound) | (df[field] > upper_bound)]
                    outlier_count = len(outliers)
                    
                    outlier_analysis["summary"][field] = {
                        "count": outlier_count,
                        "percentage": round((outlier_count / len(field_data)) * 100, 2),
                        "lower_bound": float(lower_bound),
                        "upper_bound": float(upper_bound),
                        "median": float(field_data.median()),
                        "mean": float(field_data.mean())
                    }
                    
                    outlier_analysis["total_outliers"] += outlier_count
                    
                    # Add outlier records (limit to first 20 for performance)
                    for _, record in outliers.head(20).iterrows():
                        outlier_analysis["outliers_found"].append({
                            "field": field,
                            "value": float(record[field]),
                            "chembl_id": record.get('chembl_id', 'Unknown'),
                            "index": int(record.name)
                        })
        
        return outlier_analysis
    
    def run_comprehensive_quality_check(self) -> Dict[str, Any]:
        """Run all quality checks and return comprehensive results"""
        logger.info("Starting comprehensive data quality check")
        
        if not self.get_database_connection():
            return {"error": "Failed to connect to database"}
        
        # Fetch data
        df = self.get_compound_data(limit=2000)  # Analyze up to 2000 records for performance
        
        if df.empty:
            return {"error": "No data available for analysis"}
        
        # Run all checks
        results = {
            "timestamp": datetime.now().isoformat(),
            "data_shape": df.shape,
            "missing_values": self.check_missing_values(df),
            "duplicates": self.detect_duplicates(df),
            "outliers": self.detect_outliers(df),
            "smiles_validation": {},
            "summary": {}
        }
        
        # SMILES validation
        if 'canonical_smiles' in df.columns:
            smiles_list = df['canonical_smiles'].fillna('').tolist()
            results["smiles_validation"] = self.validate_smiles_structures(smiles_list)
        
        # Generate summary
        total_records = df.shape[0]
        missing_pct = results["missing_values"].get("overall_missing_percentage", 0)
        invalid_smiles_pct = 100 - results["smiles_validation"].get("validity_percentage", 100)
        duplicates_count = results["duplicates"].get("total_duplicates", 0)
        outliers_count = results["outliers"].get("total_outliers", 0)
        
        # Calculate overall clean data percentage using weighted scoring
        # Base score starts at 100 and deducts for various issues
        base_score = 100
        
        # Missing values impact (weight: 25%)
        missing_penalty = min(missing_pct * 2.5, 25)  # Max 25 point penalty
        
        # Invalid SMILES impact (weight: 30%)
        smiles_penalty = min(invalid_smiles_pct * 3, 30)  # Max 30 point penalty
        
        # Duplicates impact (weight: 15%)
        duplicate_pct = (duplicates_count / total_records) * 100 if total_records > 0 else 0
        duplicate_penalty = min(duplicate_pct * 1.5, 15)  # Max 15 point penalty
        
        # Outliers impact (weight: 10%)
        outlier_pct = (outliers_count / total_records) * 100 if total_records > 0 else 0
        outlier_penalty = min(outlier_pct * 0.5, 10)  # Max 10 point penalty
        
        # Calculate preliminary score
        preliminary_score = base_score - missing_penalty - smiles_penalty - duplicate_penalty - outlier_penalty
        
        # Store preliminary score for reference
        data_consistency_score = max(0, preliminary_score)
        
        results["summary"] = {
            "total_records": total_records,
            "clean_data_percentage": round(data_consistency_score, 2),
            "missing_values_percentage": round(missing_pct, 2),
            "invalid_smiles_percentage": round(invalid_smiles_pct, 2),
            "duplicates_found": duplicates_count,
            "outliers_count": outliers_count,
            "data_freshness": "Current",
            "last_update": datetime.now().isoformat(),
            "great_expectations_score": None,  # Will be updated if GE results available
            "validation_details": {
                "missing_penalty": round(missing_penalty, 1),
                "smiles_penalty": round(smiles_penalty, 1),
                "duplicate_penalty": round(duplicate_penalty, 1),
                "outlier_penalty": round(outlier_penalty, 1)
            }
        }
        
        # Close database connection
        if self.db:
            self.db.disconnect()
        
        return results