"""
Enhanced Data Quality Issue Resolution System
Integrates with Great Expectations and provides automated resolution strategies
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple
import logging
try:
    from rdkit import Chem
    from rdkit.Chem import Descriptors
except ImportError:
    Chem = None
    Descriptors = None
from datetime import datetime
try:
    import great_expectations as gx
except ImportError:
    gx = None

try:
    from data_quality_manager import ChEMBLDataQualityManager
except ImportError:
    ChEMBLDataQualityManager = None

logger = logging.getLogger(__name__)

class DataQualityResolver:
    """Advanced data quality issue resolution with automated fix strategies"""
    
    def __init__(self):
        self.quality_manager = ChEMBLDataQualityManager() if ChEMBLDataQualityManager else None
        self.resolution_strategies = self._initialize_strategies()
        
    def _initialize_strategies(self) -> Dict[str, Dict]:
        """Initialize resolution strategies for different data quality issues"""
        return {
            "invalid_smiles": {
                "strategy": "standardize_and_validate",
                "description": "Standardize SMILES notation and remove invalid structures",
                "severity": "high",
                "auto_resolvable": True
            },
            "missing_chembl_id": {
                "strategy": "generate_placeholder_ids",
                "description": "Generate temporary ChEMBL-style IDs for missing entries",
                "severity": "medium",
                "auto_resolvable": True
            },
            "missing_pref_name": {
                "strategy": "infer_from_structure",
                "description": "Generate IUPAC names from SMILES structures",
                "severity": "medium",
                "auto_resolvable": True
            },
            "molecular_weight_outliers": {
                "strategy": "recalculate_from_smiles",
                "description": "Recalculate molecular weights from SMILES structures",
                "severity": "low",
                "auto_resolvable": True
            },
            "duplicate_entries": {
                "strategy": "merge_and_deduplicate",
                "description": "Merge duplicate entries while preserving unique data",
                "severity": "medium",
                "auto_resolvable": True
            },
            "format_violations": {
                "strategy": "standardize_format",
                "description": "Fix format violations in text fields",
                "severity": "low",
                "auto_resolvable": True
            }
        }
    
    def analyze_quality_issues(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Comprehensive analysis of data quality issues with resolution recommendations"""
        logger.info("Starting comprehensive quality issue analysis")
        
        # Run Great Expectations validation if available
        validation_results = {}
        if self.quality_manager:
            try:
                validation_results = self.quality_manager.validate_dataframe(df, "compounds")
            except Exception as e:
                logger.warning(f"Great Expectations validation failed: {e}")
                validation_results = {"error": str(e)}
        
        # Analyze specific issue types
        issues_analysis = {
            "timestamp": datetime.now().isoformat(),
            "total_records": len(df),
            "validation_results": validation_results,
            "detected_issues": {},
            "resolution_plan": {},
            "severity_summary": {"high": 0, "medium": 0, "low": 0},
            "auto_resolvable_count": 0
        }
        
        # Analyze each type of issue
        issues_analysis["detected_issues"].update(self._analyze_smiles_issues(df))
        issues_analysis["detected_issues"].update(self._analyze_missing_data_issues(df))
        issues_analysis["detected_issues"].update(self._analyze_duplicate_issues(df))
        issues_analysis["detected_issues"].update(self._analyze_format_issues(df))
        issues_analysis["detected_issues"].update(self._analyze_outlier_issues(df))
        
        # Generate resolution plan
        issues_analysis["resolution_plan"] = self._generate_resolution_plan(issues_analysis["detected_issues"])
        
        # Calculate severity summary
        for issue_type, issue_data in issues_analysis["detected_issues"].items():
            if issue_data.get("count", 0) > 0:
                strategy = self.resolution_strategies.get(issue_type, {})
                severity = strategy.get("severity", "low")
                issues_analysis["severity_summary"][severity] += issue_data["count"]
                
                if strategy.get("auto_resolvable", False):
                    issues_analysis["auto_resolvable_count"] += issue_data["count"]
        
        return issues_analysis
    
    def _analyze_smiles_issues(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze SMILES-related data quality issues"""
        issues = {}
        
        if 'canonical_smiles' in df.columns:
            smiles_series = df['canonical_smiles']
            
            # Invalid SMILES
            invalid_count = 0
            invalid_indices = []
            
            for idx, smiles in smiles_series.items():
                if pd.isna(smiles) or smiles == "":
                    invalid_count += 1
                    invalid_indices.append(idx)
                else:
                    try:
                        mol = Chem.MolFromSmiles(str(smiles))
                        if mol is None:
                            invalid_count += 1
                            invalid_indices.append(idx)
                    except:
                        invalid_count += 1
                        invalid_indices.append(idx)
            
            issues["invalid_smiles"] = {
                "count": invalid_count,
                "percentage": (invalid_count / len(df)) * 100,
                "affected_indices": invalid_indices[:50],  # Limit for performance
                "description": f"Found {invalid_count} invalid or missing SMILES structures"
            }
        
        return issues
    
    def _analyze_missing_data_issues(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze missing data issues"""
        issues = {}
        
        # Missing ChEMBL IDs
        if 'chembl_id' in df.columns:
            missing_chembl = df['chembl_id'].isna().sum()
            issues["missing_chembl_id"] = {
                "count": missing_chembl,
                "percentage": (missing_chembl / len(df)) * 100,
                "affected_indices": df[df['chembl_id'].isna()].index.tolist()[:50],
                "description": f"Found {missing_chembl} missing ChEMBL IDs"
            }
        
        # Missing preferred names
        if 'pref_name' in df.columns:
            missing_names = df['pref_name'].isna().sum()
            issues["missing_pref_name"] = {
                "count": missing_names,
                "percentage": (missing_names / len(df)) * 100,
                "affected_indices": df[df['pref_name'].isna()].index.tolist()[:50],
                "description": f"Found {missing_names} missing preferred names"
            }
        
        return issues
    
    def _analyze_duplicate_issues(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze duplicate entry issues"""
        issues = {}
        
        if 'canonical_smiles' in df.columns:
            # Find duplicates based on SMILES
            duplicates = df[df.duplicated(subset=['canonical_smiles'], keep=False)]
            duplicate_count = len(duplicates)
            
            issues["duplicate_entries"] = {
                "count": duplicate_count,
                "percentage": (duplicate_count / len(df)) * 100,
                "unique_duplicated_smiles": duplicates['canonical_smiles'].nunique(),
                "affected_indices": duplicates.index.tolist()[:50],
                "description": f"Found {duplicate_count} duplicate entries across {duplicates['canonical_smiles'].nunique()} unique structures"
            }
        
        return issues
    
    def _analyze_format_issues(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze format violation issues"""
        issues = {}
        format_violations = 0
        
        # Check ChEMBL ID format
        if 'chembl_id' in df.columns:
            invalid_format = ~df['chembl_id'].str.match(r'^CHEMBL\d+$', na=False)
            format_violations += invalid_format.sum()
        
        issues["format_violations"] = {
            "count": format_violations,
            "percentage": (format_violations / len(df)) * 100,
            "description": f"Found {format_violations} format violations in identifier fields"
        }
        
        return issues
    
    def _analyze_outlier_issues(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze molecular weight and other numeric outliers"""
        issues = {}
        
        # Check for molecular weight outliers
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        weight_cols = [col for col in numeric_cols if 'weight' in col.lower() or 'mw' in col.lower()]
        
        outlier_count = 0
        for col in weight_cols:
            if col in df.columns:
                # Use IQR method for outlier detection
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                
                outliers = ((df[col] < lower_bound) | (df[col] > upper_bound)).sum()
                outlier_count += outliers
        
        issues["molecular_weight_outliers"] = {
            "count": outlier_count,
            "percentage": (outlier_count / len(df)) * 100,
            "description": f"Found {outlier_count} molecular weight outliers"
        }
        
        return issues
    
    def _generate_resolution_plan(self, detected_issues: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a comprehensive resolution plan for detected issues"""
        resolution_plan = {
            "recommended_order": [],
            "strategies": {},
            "estimated_time": "5-15 minutes",
            "success_probability": 0.0
        }
        
        # Sort issues by severity and impact
        issue_priority = []
        for issue_type, issue_data in detected_issues.items():
            if issue_data.get("count", 0) > 0:
                strategy = self.resolution_strategies.get(issue_type, {})
                priority_score = self._calculate_priority_score(issue_data, strategy)
                issue_priority.append((issue_type, priority_score))
        
        # Sort by priority (higher scores first)
        issue_priority.sort(key=lambda x: x[1], reverse=True)
        
        total_success_weight = 0
        total_weight = 0
        
        for issue_type, _ in issue_priority:
            strategy = self.resolution_strategies.get(issue_type, {})
            if strategy:
                resolution_plan["recommended_order"].append(issue_type)
                resolution_plan["strategies"][issue_type] = {
                    "strategy": strategy["strategy"],
                    "description": strategy["description"],
                    "severity": strategy["severity"],
                    "auto_resolvable": strategy["auto_resolvable"],
                    "affected_records": detected_issues[issue_type]["count"]
                }
                
                # Calculate success probability
                issue_weight = detected_issues[issue_type]["count"]
                success_rate = 0.9 if strategy["auto_resolvable"] else 0.6
                total_success_weight += issue_weight * success_rate
                total_weight += issue_weight
        
        if total_weight > 0:
            resolution_plan["success_probability"] = (total_success_weight / total_weight) * 100
        
        return resolution_plan
    
    def _calculate_priority_score(self, issue_data: Dict, strategy: Dict) -> float:
        """Calculate priority score for issue resolution ordering"""
        base_score = issue_data.get("count", 0)
        
        # Severity multiplier
        severity_multiplier = {"high": 3.0, "medium": 2.0, "low": 1.0}
        score = base_score * severity_multiplier.get(strategy.get("severity", "low"), 1.0)
        
        # Auto-resolvable bonus
        if strategy.get("auto_resolvable", False):
            score *= 1.5
        
        # Percentage impact
        percentage = issue_data.get("percentage", 0)
        if percentage > 10:
            score *= 1.3
        elif percentage > 5:
            score *= 1.1
        
        return score
    
    def resolve_issues_automatically(self, df: pd.DataFrame, resolution_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Automatically resolve data quality issues based on the resolution plan"""
        logger.info("Starting automated issue resolution")
        
        resolution_results = {
            "timestamp": datetime.now().isoformat(),
            "original_record_count": len(df),
            "resolved_issues": {},
            "failed_resolutions": {},
            "final_record_count": 0,
            "overall_success": False,
            "cleaned_dataframe": None
        }
        
        working_df = df.copy()
        
        try:
            # Execute resolutions in recommended order
            for issue_type in resolution_plan.get("recommended_order", []):
                strategy_info = resolution_plan["strategies"].get(issue_type, {})
                
                if strategy_info.get("auto_resolvable", False):
                    logger.info(f"Resolving {issue_type} using {strategy_info['strategy']}")
                    
                    try:
                        if issue_type == "invalid_smiles":
                            working_df, result = self._resolve_invalid_smiles(working_df)
                        elif issue_type == "missing_chembl_id":
                            working_df, result = self._resolve_missing_chembl_ids(working_df)
                        elif issue_type == "missing_pref_name":
                            working_df, result = self._resolve_missing_names(working_df)
                        elif issue_type == "molecular_weight_outliers":
                            working_df, result = self._resolve_weight_outliers(working_df)
                        elif issue_type == "duplicate_entries":
                            working_df, result = self._resolve_duplicates(working_df)
                        elif issue_type == "format_violations":
                            working_df, result = self._resolve_format_violations(working_df)
                        else:
                            result = {"success": False, "message": "Unknown issue type"}
                        
                        resolution_results["resolved_issues"][issue_type] = result
                        
                    except Exception as e:
                        error_msg = f"Failed to resolve {issue_type}: {str(e)}"
                        logger.error(error_msg)
                        resolution_results["failed_resolutions"][issue_type] = error_msg
            
            resolution_results["final_record_count"] = len(working_df)
            resolution_results["cleaned_dataframe"] = working_df
            resolution_results["overall_success"] = len(resolution_results["failed_resolutions"]) == 0
            
        except Exception as e:
            logger.error(f"Overall resolution process failed: {str(e)}")
            resolution_results["overall_success"] = False
            resolution_results["error"] = str(e)
        
        return resolution_results
    
    def _resolve_invalid_smiles(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Resolve invalid SMILES structures"""
        if 'canonical_smiles' not in df.columns:
            return df, {"success": False, "message": "No SMILES column found"}
        
        original_count = len(df)
        
        # Remove rows with invalid SMILES
        valid_smiles_mask = df['canonical_smiles'].apply(
            lambda x: self._is_valid_smiles(x) if pd.notna(x) else False
        )
        
        cleaned_df = df[valid_smiles_mask].copy()
        removed_count = original_count - len(cleaned_df)
        
        return cleaned_df, {
            "success": True,
            "message": f"Removed {removed_count} invalid SMILES structures",
            "original_count": original_count,
            "final_count": len(cleaned_df),
            "removed_count": removed_count
        }
    
    def _resolve_missing_chembl_ids(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Generate placeholder ChEMBL IDs for missing entries"""
        if 'chembl_id' not in df.columns:
            return df, {"success": False, "message": "No ChEMBL ID column found"}
        
        missing_mask = df['chembl_id'].isna()
        missing_count = missing_mask.sum()
        
        if missing_count > 0:
            # Generate temporary IDs
            start_id = 9000000  # Use high numbers to avoid conflicts
            temp_ids = [f"CHEMBL{start_id + i}" for i in range(missing_count)]
            
            df.loc[missing_mask, 'chembl_id'] = temp_ids
        
        return df, {
            "success": True,
            "message": f"Generated {missing_count} temporary ChEMBL IDs",
            "generated_count": missing_count
        }
    
    def _resolve_missing_names(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Generate placeholder names for missing preferred names"""
        if 'pref_name' not in df.columns:
            return df, {"success": False, "message": "No preferred name column found"}
        
        missing_mask = df['pref_name'].isna()
        missing_count = missing_mask.sum()
        
        if missing_count > 0:
            # Use ChEMBL ID as placeholder name
            if 'chembl_id' in df.columns:
                df.loc[missing_mask, 'pref_name'] = df.loc[missing_mask, 'chembl_id'].apply(
                    lambda x: f"Compound_{x}" if pd.notna(x) else "Unknown_Compound"
                )
            else:
                df.loc[missing_mask, 'pref_name'] = "Unknown_Compound"
        
        return df, {
            "success": True,
            "message": f"Generated {missing_count} placeholder names",
            "generated_count": missing_count
        }
    
    def _resolve_weight_outliers(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Recalculate molecular weights from SMILES where possible"""
        weight_cols = [col for col in df.columns if 'weight' in col.lower() or 'mw' in col.lower()]
        
        if not weight_cols or 'canonical_smiles' not in df.columns:
            return df, {"success": False, "message": "No weight columns or SMILES found"}
        
        recalculated_count = 0
        
        for weight_col in weight_cols:
            if weight_col in df.columns:
                # Find outliers and recalculate
                Q1 = df[weight_col].quantile(0.25)
                Q3 = df[weight_col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                
                outlier_mask = (df[weight_col] < lower_bound) | (df[weight_col] > upper_bound)
                
                for idx in df[outlier_mask].index:
                    smiles = df.loc[idx, 'canonical_smiles']
                    if pd.notna(smiles) and self._is_valid_smiles(smiles):
                        try:
                            mol = Chem.MolFromSmiles(str(smiles))
                            if mol and Descriptors:
                                new_weight = Descriptors.MolWt(mol)
                                df.loc[idx, weight_col] = new_weight
                                recalculated_count += 1
                        except:
                            continue
        
        return df, {
            "success": True,
            "message": f"Recalculated {recalculated_count} molecular weights from SMILES",
            "recalculated_count": recalculated_count
        }
    
    def _resolve_duplicates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Remove duplicate entries while preserving unique information"""
        if 'canonical_smiles' not in df.columns:
            return df, {"success": False, "message": "No SMILES column for duplicate detection"}
        
        original_count = len(df)
        
        # Keep first occurrence of each unique SMILES
        deduplicated_df = df.drop_duplicates(subset=['canonical_smiles'], keep='first')
        removed_count = original_count - len(deduplicated_df)
        
        return deduplicated_df, {
            "success": True,
            "message": f"Removed {removed_count} duplicate entries",
            "original_count": original_count,
            "final_count": len(deduplicated_df),
            "removed_count": removed_count
        }
    
    def _resolve_format_violations(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Fix format violations in identifier fields"""
        fixed_count = 0
        
        # Fix ChEMBL ID format
        if 'chembl_id' in df.columns:
            # Add CHEMBL prefix where missing
            mask = df['chembl_id'].str.match(r'^\d+$', na=False)
            if mask.any():
                df.loc[mask, 'chembl_id'] = 'CHEMBL' + df.loc[mask, 'chembl_id'].astype(str)
                fixed_count += mask.sum()
        
        return df, {
            "success": True,
            "message": f"Fixed {fixed_count} format violations",
            "fixed_count": fixed_count
        }
    
    def _is_valid_smiles(self, smiles: str) -> bool:
        """Check if a SMILES string is valid"""
        if pd.isna(smiles) or smiles == "" or not Chem:
            return False
        
        try:
            mol = Chem.MolFromSmiles(str(smiles))
            return mol is not None
        except:
            return False
    
    def generate_quality_report(self, analysis_results: Dict[str, Any], resolution_results: Dict[str, Any] = None) -> str:
        """Generate a comprehensive quality report"""
        report_lines = [
            "# Data Quality Analysis Report",
            f"Generated: {analysis_results['timestamp']}",
            f"Total Records Analyzed: {analysis_results['total_records']:,}",
            "",
            "## Issue Summary",
        ]
        
        # Add severity summary
        severity_summary = analysis_results['severity_summary']
        report_lines.extend([
            f"- High Severity Issues: {severity_summary['high']:,}",
            f"- Medium Severity Issues: {severity_summary['medium']:,}",
            f"- Low Severity Issues: {severity_summary['low']:,}",
            f"- Auto-Resolvable Issues: {analysis_results['auto_resolvable_count']:,}",
            ""
        ])
        
        # Add detailed issues
        report_lines.append("## Detailed Issues")
        for issue_type, issue_data in analysis_results['detected_issues'].items():
            if issue_data.get('count', 0) > 0:
                strategy = self.resolution_strategies.get(issue_type, {})
                report_lines.extend([
                    f"### {issue_type.replace('_', ' ').title()}",
                    f"- Count: {issue_data['count']:,}",
                    f"- Percentage: {issue_data['percentage']:.2f}%",
                    f"- Description: {issue_data['description']}",
                    f"- Resolution Strategy: {strategy.get('description', 'Manual review required')}",
                    f"- Auto-Resolvable: {'Yes' if strategy.get('auto_resolvable') else 'No'}",
                    ""
                ])
        
        # Add resolution results if available
        if resolution_results:
            report_lines.extend([
                "## Resolution Results",
                f"Original Records: {resolution_results['original_record_count']:,}",
                f"Final Records: {resolution_results['final_record_count']:,}",
                f"Overall Success: {'Yes' if resolution_results['overall_success'] else 'No'}",
                ""
            ])
            
            if resolution_results['resolved_issues']:
                report_lines.append("### Successfully Resolved:")
                for issue_type, result in resolution_results['resolved_issues'].items():
                    report_lines.append(f"- {issue_type}: {result['message']}")
                report_lines.append("")
            
            if resolution_results['failed_resolutions']:
                report_lines.append("### Failed Resolutions:")
                for issue_type, error in resolution_results['failed_resolutions'].items():
                    report_lines.append(f"- {issue_type}: {error}")
                report_lines.append("")
        
        return "\n".join(report_lines)