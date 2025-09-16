"""
Data Quality Manager using Great Expectations for ChEMBL Database
Validates compound data, SMILES structures, and bioactivity values
"""

# import great_expectations as gx
import pandas as pd
import streamlit as st
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChEMBLDataQualityManager:
    """
    Comprehensive data quality management for ChEMBL pharmaceutical data
    """
    
    def __init__(self):
        """Initialize Great Expectations context"""
        try:
            # Create Great Expectations context
            self.context = gx.get_context()
            self.data_source_name = "chembl_postgres"
            self.asset_name = "compounds_table"
            
            # Quality check results storage
            self.quality_results = {}
            self.last_validation_time = None
            
            logger.info("Great Expectations Data Quality Manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Great Expectations: {e}")
            self.context = None
    
    def setup_data_source(self, database_url: str):
        """
        Set up PostgreSQL data source for Great Expectations
        """
        try:
            if not self.context:
                return False
                
            # Add PostgreSQL datasource
            datasource = self.context.sources.add_postgres(
                name=self.data_source_name,
                connection_string=database_url
            )
            
            # Add table asset
            table_asset = datasource.add_table_asset(
                name=self.asset_name,
                table_name="compounds"
            )
            
            logger.info("Data source configured successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup data source: {e}")
            return False
    
    def create_compound_expectations(self) -> List[Dict[str, Any]]:
        """
        Define comprehensive expectations for pharmaceutical compound data
        """
        expectations = [
            # Basic data completeness
            {
                "expectation_type": "expect_column_to_exist",
                "kwargs": {"column": "chembl_id"},
                "meta": {"description": "ChEMBL ID column must exist"}
            },
            {
                "expectation_type": "expect_column_values_to_not_be_null",
                "kwargs": {"column": "chembl_id"},
                "meta": {"description": "ChEMBL ID cannot be null"}
            },
            {
                "expectation_type": "expect_column_values_to_not_be_null",
                "kwargs": {"column": "pref_name"},
                "meta": {"description": "Preferred name cannot be null"}
            },
            
            # ChEMBL ID format validation
            {
                "expectation_type": "expect_column_values_to_match_regex",
                "kwargs": {
                    "column": "chembl_id",
                    "regex": r"^CHEMBL\d+$"
                },
                "meta": {"description": "ChEMBL ID must follow CHEMBL#### format"}
            },
            
            # SMILES validation
            {
                "expectation_type": "expect_column_values_to_not_be_null",
                "kwargs": {"column": "canonical_smiles"},
                "meta": {"description": "SMILES cannot be null for structure analysis"}
            },
            {
                "expectation_type": "expect_column_values_to_match_regex",
                "kwargs": {
                    "column": "canonical_smiles",
                    "regex": r"^[A-Za-z0-9@+\-\[\]()=#\\/\\.%:]+$"
                },
                "meta": {"description": "SMILES must contain valid chemical notation"}
            },
            
            # Molecular weight validation
            {
                "expectation_type": "expect_column_values_to_be_between",
                "kwargs": {
                    "column": "molecular_weight",
                    "min_value": 50,
                    "max_value": 2000
                },
                "meta": {"description": "Molecular weight should be in drug-like range (50-2000 Da)"}
            },
            
            # Data uniqueness
            {
                "expectation_type": "expect_column_values_to_be_unique",
                "kwargs": {"column": "chembl_id"},
                "meta": {"description": "ChEMBL IDs must be unique"}
            },
            
            # Text field length validation
            {
                "expectation_type": "expect_column_value_lengths_to_be_between",
                "kwargs": {
                    "column": "pref_name",
                    "min_value": 1,
                    "max_value": 255
                },
                "meta": {"description": "Compound names should be reasonable length"}
            }
        ]
        
        return expectations
    
    def create_bioactivity_expectations(self) -> List[Dict[str, Any]]:
        """
        Define expectations for bioactivity data validation
        """
        expectations = [
            # IC50 value validation
            {
                "expectation_type": "expect_column_values_to_be_between",
                "kwargs": {
                    "column": "ic50_value",
                    "min_value": 0.001,
                    "max_value": 1000000  # 1M nM
                },
                "meta": {"description": "IC50 values should be in valid range (0.001-1M nM)"}
            },
            
            # Standard type validation
            {
                "expectation_type": "expect_column_values_to_be_in_set",
                "kwargs": {
                    "column": "standard_type",
                    "value_set": ["IC50", "EC50", "Ki", "Kd", "AC50", "CC50"]
                },
                "meta": {"description": "Standard type must be recognized bioactivity measure"}
            },
            
            # Standard units validation
            {
                "expectation_type": "expect_column_values_to_be_in_set",
                "kwargs": {
                    "column": "standard_units",
                    "value_set": ["nM", "uM", "mM", "M", "mg/ml", "%"]
                },
                "meta": {"description": "Standard units must be valid measurement units"}
            }
        ]
        
        return expectations
    
    def validate_dataframe(self, df: pd.DataFrame, data_type: str = "compounds") -> Dict[str, Any]:
        """
        Validate pandas DataFrame using Great Expectations
        
        Args:
            df: DataFrame to validate
            data_type: Type of data ("compounds" or "bioactivity")
            
        Returns:
            Validation results dictionary
        """
        try:
            if self.context is None:
                return {"success": False, "error": "Great Expectations not initialized"}
            
            # Create batch from DataFrame
            batch = gx.from_pandas(df)
            
            # Get appropriate expectations
            if data_type == "compounds":
                expectations = self.create_compound_expectations()
            elif data_type == "bioactivity":
                expectations = self.create_bioactivity_expectations()
            else:
                return {"success": False, "error": f"Unknown data type: {data_type}"}
            
            # Run validations
            results = []
            failed_expectations = []
            
            for expectation in expectations:
                try:
                    expectation_type = expectation.get("expectation_type", "")
                    kwargs = expectation.get("kwargs", {})
                    meta = expectation.get("meta", {})
                    
                    # Execute expectation
                    if hasattr(batch, expectation_type):
                        result = getattr(batch, expectation_type)(**kwargs)
                        
                        results.append({
                            "expectation": expectation_type,
                            "description": meta.get("description", ""),
                            "success": result.success,
                            "observed_value": result.result.get("observed_value"),
                            "details": result.result
                        })
                        
                        if not result.success:
                            failed_expectations.append({
                                "expectation": expectation_type,
                                "description": meta.get("description", ""),
                                "details": result.result
                            })
                    
                except Exception as e:
                    logger.error(f"Error running expectation {expectation_type}: {e}")
                    failed_expectations.append({
                        "expectation": expectation_type,
                        "description": meta.get("description", ""),
                        "error": str(e)
                    })
            
            # Calculate overall success rate
            total_expectations = len(expectations)
            successful_expectations = total_expectations - len(failed_expectations)
            success_rate = successful_expectations / total_expectations if total_expectations > 0 else 0
            
            validation_summary = {
                "success": True,
                "timestamp": datetime.now().isoformat(),
                "data_type": data_type,
                "total_expectations": total_expectations,
                "successful_expectations": successful_expectations,
                "failed_expectations": len(failed_expectations),
                "success_rate": success_rate,
                "results": results,
                "failures": failed_expectations,
                "data_shape": df.shape
            }
            
            # Store results
            self.quality_results[data_type] = validation_summary
            self.last_validation_time = datetime.now()
            
            logger.info(f"Validation completed: {success_rate:.1%} success rate")
            return validation_summary
            
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return {"success": False, "error": str(e)}
    
    def validate_smiles_structure(self, smiles_list: List[str]) -> Dict[str, Any]:
        """
        Validate SMILES structures using RDKit integration
        """
        try:
            from rdkit import Chem
            rdkit_available = True
        except (ImportError, AttributeError):
            rdkit_available = False
            Chem = None
        
        validation_results = {
            "total_smiles": len(smiles_list),
            "valid_smiles": 0,
            "invalid_smiles": 0,
            "molecular_formulas": 0,
            "invalid_examples": [],
            "rdkit_available": rdkit_available
        }
        
        if not rdkit_available:
            validation_results["warning"] = "RDKit not available for SMILES validation"
            return validation_results
        
        for i, smiles in enumerate(smiles_list):
            if not smiles or pd.isna(smiles):
                validation_results["invalid_smiles"] += 1
                continue
            
            # Check if it's a molecular formula (not SMILES)
            if self.is_molecular_formula(smiles):
                validation_results["molecular_formulas"] += 1
                continue
            
            # Validate with RDKit
            try:
                if Chem is not None:
                    mol = Chem.MolFromSmiles(smiles)
                    if mol is not None:
                        validation_results["valid_smiles"] += 1
                    else:
                        validation_results["invalid_smiles"] += 1
                        if len(validation_results["invalid_examples"]) < 10:
                            validation_results["invalid_examples"].append(smiles)
                else:
                    validation_results["invalid_smiles"] += 1
            except Exception:
                validation_results["invalid_smiles"] += 1
                if len(validation_results["invalid_examples"]) < 10:
                    validation_results["invalid_examples"].append(smiles)
        
        validation_results["validity_rate"] = validation_results["valid_smiles"] / validation_results["total_smiles"]
        return validation_results
    
    def is_molecular_formula(self, text: str) -> bool:
        """Check if text is molecular formula rather than SMILES"""
        import re
        molecular_formula_pattern = r'^[A-Z][0-9]+[A-Z][0-9]+.*$'
        smiles_chars = ['(', ')', '=', '#', '[', ']', '@', '/', '\\']
        
        if re.match(molecular_formula_pattern, text) and not any(char in text for char in smiles_chars):
            return True
        return False
    
    def generate_quality_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive data quality report
        """
        if not self.quality_results:
            return {"error": "No validation results available"}
        
        report = {
            "report_timestamp": datetime.now().isoformat(),
            "last_validation": self.last_validation_time.isoformat() if self.last_validation_time else None,
            "summary": {},
            "detailed_results": self.quality_results,
            "recommendations": []
        }
        
        # Generate summary
        for data_type, results in self.quality_results.items():
            if results.get("success"):
                report["summary"][data_type] = {
                    "success_rate": results["success_rate"],
                    "total_expectations": results["total_expectations"],
                    "failed_expectations": results["failed_expectations"],
                    "data_shape": results["data_shape"]
                }
        
        # Generate recommendations
        for data_type, results in self.quality_results.items():
            if results.get("failures"):
                for failure in results["failures"]:
                    report["recommendations"].append({
                        "data_type": data_type,
                        "issue": failure["description"],
                        "severity": "high" if "null" in failure["description"].lower() else "medium"
                    })
        
        return report

def get_data_quality_manager():
    """Factory function to get Data Quality Manager instance"""
    return ChEMBLDataQualityManager()