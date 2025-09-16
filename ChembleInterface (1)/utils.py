import pandas as pd
import numpy as np
from typing import Any, List, Dict, Optional, Union
import io
import base64
from datetime import datetime
import re
import json

def format_number(value: Any) -> str:
    """Format numeric values for display"""
    if pd.isna(value) or value is None:
        return "N/A"
    
    try:
        num_value = float(value)
        
        # Handle very small numbers
        if abs(num_value) < 1e-3 and num_value != 0:
            return f"{num_value:.2e}"
        
        # Handle very large numbers
        if abs(num_value) >= 1e6:
            return f"{num_value:.2e}"
        
        # Regular formatting
        if num_value == int(num_value):
            return str(int(num_value))
        else:
            return f"{num_value:.3f}"
            
    except (ValueError, TypeError):
        return str(value)

def format_percentage(value: Any, decimal_places: int = 1) -> str:
    """Format values as percentages"""
    if pd.isna(value) or value is None:
        return "N/A"
    
    try:
        num_value = float(value) * 100
        return f"{num_value:.{decimal_places}f}%"
    except (ValueError, TypeError):
        return str(value)

def export_to_excel(df: pd.DataFrame, sheet_name: str = "ChEMBL_Data") -> bytes:
    """Export DataFrame to Excel format"""
    try:
        output = io.BytesIO()
        
        # Create Excel writer
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets[sheet_name]
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        cell_length = len(str(cell.value))
                        if cell_length > max_length:
                            max_length = cell_length
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        return output.getvalue()
        
    except Exception as e:
        raise Exception(f"Excel export error: {str(e)}")

def export_to_csv(df: pd.DataFrame) -> str:
    """Export DataFrame to CSV format"""
    try:
        return df.to_csv(index=False)
    except Exception as e:
        raise Exception(f"CSV export error: {str(e)}")

def clean_chembl_id(chembl_id: str) -> str:
    """Clean and validate ChEMBL ID format"""
    if not chembl_id:
        return ""
    
    # Remove whitespace and convert to uppercase
    cleaned = chembl_id.strip().upper()
    
    # Check if it already has CHEMBL prefix
    if not cleaned.startswith("CHEMBL"):
        cleaned = "CHEMBL" + cleaned
    
    # Validate format (CHEMBL followed by digits)
    if not re.match(r'^CHEMBL\d+$', cleaned):
        raise ValueError(f"Invalid ChEMBL ID format: {chembl_id}")
    
    return cleaned

def validate_smiles(smiles: str) -> bool:
    """Validate SMILES string format (basic validation)"""
    if not smiles or not isinstance(smiles, str):
        return False
    
    # Basic SMILES validation - check for common invalid characters
    invalid_chars = set('!"#$%&\'*+/:;<=>?@[\\]^_`{|}~')
    if any(char in smiles for char in invalid_chars):
        return False
    
    # Check for balanced brackets
    bracket_pairs = {'(': ')', '[': ']'}
    stack = []
    
    for char in smiles:
        if char in bracket_pairs:
            stack.append(bracket_pairs[char])
        elif char in bracket_pairs.values():
            if not stack or stack.pop() != char:
                return False
    
    return len(stack) == 0

def calculate_basic_statistics(values: List[Union[int, float]]) -> Dict[str, Any]:
    """Calculate basic statistics for a list of numeric values"""
    try:
        # Filter out None and NaN values
        clean_values = [v for v in values if v is not None and not pd.isna(v)]
        
        if not clean_values:
            return {
                'count': 0,
                'mean': None,
                'median': None,
                'std': None,
                'min': None,
                'max': None,
                'q25': None,
                'q75': None
            }
        
        clean_values = [float(v) for v in clean_values]
        
        return {
            'count': len(clean_values),
            'mean': np.mean(clean_values),
            'median': np.median(clean_values),
            'std': np.std(clean_values),
            'min': np.min(clean_values),
            'max': np.max(clean_values),
            'q25': np.percentile(clean_values, 25),
            'q75': np.percentile(clean_values, 75)
        }
        
    except Exception as e:
        raise Exception(f"Statistics calculation error: {str(e)}")

def paginate_data(data: List[Dict[str, Any]], page: int, per_page: int = 20) -> Dict[str, Any]:
    """Paginate data for display"""
    try:
        total_items = len(data)
        total_pages = (total_items + per_page - 1) // per_page
        
        start_index = (page - 1) * per_page
        end_index = start_index + per_page
        
        paginated_data = data[start_index:end_index]
        
        return {
            'data': paginated_data,
            'current_page': page,
            'total_pages': total_pages,
            'total_items': total_items,
            'per_page': per_page,
            'start_index': start_index + 1,
            'end_index': min(end_index, total_items)
        }
        
    except Exception as e:
        raise Exception(f"Pagination error: {str(e)}")

def search_data(data: List[Dict[str, Any]], search_term: str, search_columns: List[str]) -> List[Dict[str, Any]]:
    """Search data based on search term and columns"""
    try:
        if not search_term:
            return data
        
        search_term = search_term.lower()
        filtered_data = []
        
        for item in data:
            for column in search_columns:
                if column in item and item[column]:
                    value = str(item[column]).lower()
                    if search_term in value:
                        filtered_data.append(item)
                        break
        
        return filtered_data
        
    except Exception as e:
        raise Exception(f"Search error: {str(e)}")

def filter_data(data: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Filter data based on multiple criteria"""
    try:
        filtered_data = data
        
        for column, filter_value in filters.items():
            if filter_value is None:
                continue
                
            if isinstance(filter_value, dict):
                # Range filter
                if 'min' in filter_value or 'max' in filter_value:
                    filtered_data = [
                        item for item in filtered_data
                        if column in item and item[column] is not None
                        and (filter_value.get('min') is None or item[column] >= filter_value['min'])
                        and (filter_value.get('max') is None or item[column] <= filter_value['max'])
                    ]
            elif isinstance(filter_value, list):
                # Multiple values filter
                filtered_data = [
                    item for item in filtered_data
                    if column in item and item[column] in filter_value
                ]
            else:
                # Single value filter
                filtered_data = [
                    item for item in filtered_data
                    if column in item and item[column] == filter_value
                ]
        
        return filtered_data
        
    except Exception as e:
        raise Exception(f"Filter error: {str(e)}")

def sort_data(data: List[Dict[str, Any]], sort_column: str, ascending: bool = True) -> List[Dict[str, Any]]:
    """Sort data by a specific column"""
    try:
        def sort_key(item):
            value = item.get(sort_column)
            if value is None:
                return float('inf') if ascending else float('-inf')
            return value
        
        return sorted(data, key=sort_key, reverse=not ascending)
        
    except Exception as e:
        raise Exception(f"Sort error: {str(e)}")

def get_unique_values(data: List[Dict[str, Any]], column: str) -> List[Any]:
    """Get unique values from a column"""
    try:
        unique_values = set()
        
        for item in data:
            if column in item and item[column] is not None:
                unique_values.add(item[column])
        
        return sorted(list(unique_values))
        
    except Exception as e:
        raise Exception(f"Unique values error: {str(e)}")

def generate_download_link(data: bytes, filename: str, mime_type: str) -> str:
    """Generate a download link for binary data"""
    try:
        b64 = base64.b64encode(data).decode()
        return f'<a href="data:{mime_type};base64,{b64}" download="{filename}">Download {filename}</a>'
        
    except Exception as e:
        raise Exception(f"Download link error: {str(e)}")

def safe_divide(numerator: Any, denominator: Any, default: Any = 0) -> Any:
    """Safely divide two numbers with error handling"""
    try:
        if denominator == 0 or denominator is None:
            return default
        return numerator / denominator
    except (TypeError, ZeroDivisionError):
        return default

def convert_units(value: float, from_unit: str, to_unit: str) -> float:
    """Convert between common units used in ChEMBL"""
    # Unit conversion factors (to base unit)
    unit_factors = {
        'M': 1e6,      # Molar to nM
        'mM': 1e3,     # Millimolar to nM
        'uM': 1,       # Micromolar to nM
        'nM': 1e-3,    # Nanomolar to nM
        'pM': 1e-6,    # Picomolar to nM
        'mg/ml': 1,    # Base unit for concentrations
        'ug/ml': 1e-3, # Microgram/ml to mg/ml
        'ng/ml': 1e-6, # Nanogram/ml to mg/ml
    }
    
    try:
        from_factor = unit_factors.get(from_unit, 1)
        to_factor = unit_factors.get(to_unit, 1)
        
        return value * from_factor / to_factor
        
    except Exception as e:
        raise Exception(f"Unit conversion error: {str(e)}")

def format_scientific_notation(value: float, precision: int = 2) -> str:
    """Format numbers in scientific notation"""
    try:
        if value == 0:
            return "0"
        
        exponent = int(np.floor(np.log10(abs(value))))
        mantissa = value / (10 ** exponent)
        
        if exponent == 0:
            return f"{mantissa:.{precision}f}"
        else:
            return f"{mantissa:.{precision}f} × 10^{exponent}"
            
    except Exception as e:
        return str(value)

def validate_data_integrity(data: List[Dict[str, Any]], required_columns: List[str]) -> Dict[str, Any]:
    """Validate data integrity and completeness"""
    try:
        total_records = len(data)
        validation_report = {
            'total_records': total_records,
            'missing_columns': [],
            'column_completeness': {},
            'data_types': {},
            'issues': []
        }
        
        if total_records == 0:
            validation_report['issues'].append("No data provided")
            return validation_report
        
        # Check for missing required columns
        first_record = data[0]
        for column in required_columns:
            if column not in first_record:
                validation_report['missing_columns'].append(column)
        
        # Check column completeness
        for column in first_record.keys():
            non_null_count = sum(1 for record in data if record.get(column) is not None)
            completeness = non_null_count / total_records
            validation_report['column_completeness'][column] = {
                'non_null_count': non_null_count,
                'completeness_percentage': completeness * 100
            }
        
        return validation_report
        
    except Exception as e:
        raise Exception(f"Data validation error: {str(e)}")

def create_data_summary(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Create a comprehensive data summary"""
    try:
        if not data:
            return {'error': 'No data provided'}
        
        summary = {
            'total_records': len(data),
            'columns': list(data[0].keys()),
            'column_count': len(data[0].keys()),
            'memory_usage_mb': 0,  # Placeholder
            'data_types': {},
            'numeric_columns': [],
            'text_columns': [],
            'missing_data': {}
        }
        
        # Analyze each column
        for column in summary['columns']:
            values = [record.get(column) for record in data]
            non_null_values = [v for v in values if v is not None]
            
            # Missing data
            summary['missing_data'][column] = len(values) - len(non_null_values)
            
            # Data types
            if non_null_values:
                sample_value = non_null_values[0]
                if isinstance(sample_value, (int, float)):
                    summary['data_types'][column] = 'numeric'
                    summary['numeric_columns'].append(column)
                else:
                    summary['data_types'][column] = 'text'
                    summary['text_columns'].append(column)
        
        return summary
        
    except Exception as e:
        raise Exception(f"Data summary error: {str(e)}")
