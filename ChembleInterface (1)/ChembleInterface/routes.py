from flask import Flask, request, jsonify
import psycopg2
import psycopg2.extras
from typing import List, Dict, Any
import logging
import os
from dotenv import load_dotenv
app = Flask(__name__)

# Database configuration
load_dotenv()

# Get database configuration from environment variables
DB_CONFIG = {
    'host': os.getenv("PGHOST", "localhost"),
    'port': int(os.getenv("PGPORT", "5432")),
    'database': os.getenv("PGDATABASE", "chembl"),
    'user': os.getenv("PGUSER", "postgres"),
    'password': os.getenv("PGPASSWORD", "")
}

# Alternative: Use DATABASE_URL if provided
DATABASE_URL = os.getenv("DATABASE_URL")

# Legacy environment variables (keeping for compatibility)
PGUSER = os.getenv("PGUSER")
PGPASSWORD = os.getenv("PGPASSWORD")
PGDATABASE = os.getenv("PGDATABASE")
PGHOST = os.getenv("PGHOST")
PGPORT = os.getenv("PGPORT")
def get_db_connection():
    """Get database connection"""
    try:
        # If DATABASE_URL is provided, use it directly
        if DATABASE_URL:
            return psycopg2.connect(DATABASE_URL)
        else:
            # Otherwise, use individual configuration parameters
            return psycopg2.connect(
                host=DB_CONFIG['host'],
                port=DB_CONFIG['port'],
                database=DB_CONFIG['database'],
                user=DB_CONFIG['user'],
                password=DB_CONFIG['password']
            )
    except Exception as e:
        logging.error(f"Database connection error: {e}")
        return None

def execute_query(query: str, params: tuple = None) -> List[Dict[str, Any]]:
    """Execute SQL query and return results"""
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cursor.execute(query, params)
        
        if query.strip().upper().startswith('SELECT'):
            result = cursor.fetchall()
            return [dict(row) for row in result]
        else:
            conn.commit()
            return []
            
    except Exception as e:
        logging.error(f"Query error: {e}")
        return []
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

# Test endpoint
@app.route('/api/test', methods=['GET'])
def test_connection():
    """Test database connection"""
    try:
        result = execute_query('SELECT version(), NOW() as timestamp')
        if result:
            return jsonify({
                'status': 'connected',
                'version': result[0]['version'],
                'timestamp': str(result[0]['timestamp'])
            })
        else:
            return jsonify({'error': 'No response from database'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Generic query endpoint
@app.route('/api/query', methods=['POST'])
def execute_raw_query():
    """Execute raw SQL query"""
    try:
        data = request.get_json()
        query = data.get('query', '')
        params = tuple(data.get('params', []))
        
        result = execute_query(query, params)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Compounds endpoint
@app.route('/api/compounds', methods=['GET'])
def get_compounds():
    """Get compounds with SMILES data"""
    try:
        limit = int(request.args.get('limit', 100))
        offset = int(request.args.get('offset', 0))
        search = request.args.get('search', '')
        
        query = """
            SELECT 
                md.chembl_id, 
                md.pref_name, 
                md.molecule_type,
                cs.canonical_smiles
            FROM molecule_dictionary md
            LEFT JOIN compound_structures cs ON md.molregno = cs.molregno
            WHERE md.pref_name IS NOT NULL
        """
        params = []
        
        if search:
            query += " AND (md.chembl_id ILIKE %s OR md.pref_name ILIKE %s)"
            params.extend([f"%{search}%", f"%{search}%"])
        
        query += " ORDER BY md.chembl_id LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        result = execute_query(query, tuple(params))
        
        # Format for UI compatibility
        formatted_compounds = []
        for compound in result:
            formatted_compounds.append({
                'chembl_id': compound.get('chembl_id', ''),
                'pref_name': compound.get('pref_name', ''),
                'canonical_smiles': compound.get('canonical_smiles', '') or '',
                'molecule_type': compound.get('molecule_type', '')
            })
        
        return jsonify(formatted_compounds)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Compound count endpoint
@app.route('/api/compounds/count', methods=['GET'])
def get_compound_count():
    """Get total compound count"""
    try:
        search = request.args.get('search', '')
        
        query = 'SELECT COUNT(*) as count FROM molecule_dictionary WHERE pref_name IS NOT NULL'
        params = []
        
        if search:
            query += " AND (chembl_id ILIKE %s OR pref_name ILIKE %s)"
            params.extend([f"%{search}%", f"%{search}%"])
        
        result = execute_query(query, tuple(params))
        count = result[0]['count'] if result else 0
        
        return jsonify({'count': count})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Targets endpoint
@app.route('/api/targets', methods=['GET'])
def get_targets():
    """Get targets"""
    try:
        query = """
            SELECT 
                chembl_id,
                pref_name, 
                target_type, 
                organism
            FROM target_dictionary 
            WHERE pref_name IS NOT NULL
            ORDER BY chembl_id
            LIMIT 1000
        """
        
        result = execute_query(query)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Relationships endpoint (FIXED)
@app.route('/api/relationships', methods=['GET'])
def get_relationships():
    """Get compound-target relationships"""
    try:
        query = """
            SELECT 
                md.chembl_id as compound_id,
                md.pref_name as compound_name,
                td.chembl_id as target_id,
                td.pref_name as target_name,
                a.standard_type,
                a.standard_value,
                a.standard_units,
                COUNT(*) as activity_count
            FROM activities a
            JOIN molecule_dictionary md ON a.molregno = md.molregno
            JOIN target_dictionary td ON a.tid = td.tid
            WHERE md.pref_name IS NOT NULL 
            AND td.pref_name IS NOT NULL
            AND a.standard_value IS NOT NULL
            GROUP BY md.chembl_id, md.pref_name, td.chembl_id, td.pref_name, a.standard_type, a.standard_value, a.standard_units
            ORDER BY md.chembl_id, td.tid
            LIMIT 10000
        """
        
        result = execute_query(query)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Database stats endpoint
@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get database statistics"""
    try:
        stats = {}
        
        # Get compound count
        compound_result = execute_query('SELECT COUNT(*) as count FROM molecule_dictionary WHERE pref_name IS NOT NULL')
        stats['compound_count'] = compound_result[0]['count'] if compound_result else 0
        
        # Get target count
        target_result = execute_query('SELECT COUNT(*) as count FROM target_dictionary WHERE pref_name IS NOT NULL')
        stats['target_count'] = target_result[0]['count'] if target_result else 0
        
        # Get activity count
        activity_result = execute_query('SELECT COUNT(*) as count FROM activities WHERE standard_value IS NOT NULL')
        stats['activity_count'] = activity_result[0]['count'] if activity_result else 0
        
        # Get molecule types distribution
        type_result = execute_query("""
            SELECT molecule_type, COUNT(*) as count 
            FROM molecule_dictionary 
            WHERE molecule_type IS NOT NULL 
            GROUP BY molecule_type 
            ORDER BY count DESC 
            LIMIT 10
        """)
        stats['molecule_types'] = {row['molecule_type']: row['count'] for row in type_result} if type_result else {}
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        conn = get_db_connection()
        if conn:
            conn.close()
            return jsonify({'status': 'healthy', 'database': 'connected'})
        else:
            return jsonify({'status': 'unhealthy', 'database': 'disconnected'}), 500
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=3000)