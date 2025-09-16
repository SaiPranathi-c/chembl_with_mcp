"""
Database HTTP Proxy - Bridge for connecting to ChEMBL database through HTTP
This allows connection to databases exposed via HTTP ngrok tunnels
"""
import requests
import json
from typing import List, Dict, Any, Optional
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class DatabaseHTTPProxy:
    """HTTP proxy for database connections through ngrok"""
    def __init__(self, base_url: str = "http://localhost:3000"):
        self.base_url = base_url.rstrip('/')
        self.connected = False
    # def __init__(self, ngrok_url: str, db_name: str, db_user: str, db_password: str):
    #     self.ngrok_url = ngrok_url.rstrip('/')
    #     self.db_name = db_name
    #     self.db_user = db_user
    #     self.db_password = db_password
    #     self.connected = False
        
    # def connect(self):
    #     """Test connection to the database proxy"""
    #     try:
    #         # Test if ngrok endpoint is accessible by checking compound count
    #         response = requests.get(f"{self.ngrok_url}/api/compounds/count", timeout=30)
    #         if response.status_code == 200:
    #             data = response.json()
    #             print(f"Connected to ChEMBL database with {data.get('count', 0)} compounds")
    #             self.connected = True
    #             return True
    #         else:
    #             print(f"Connection failed: HTTP {response.status_code}")
    #             # Try test endpoint as fallback
    #             response = requests.get(f"{self.ngrok_url}/api/test", timeout=30)
    #             if response.status_code == 200:
    #                 self.connected = True
    #                 return True
    #             return False
    #     except Exception as e:
    #         print(f"Connection error: {e}")
    #         return False
    def connect(self) -> bool:
        try:
            response = requests.get(f"{self.base_url}/api/test", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"Connected: {data.get('version')}")
                self.connected = True
                return True
            else:
                print(f"Connection failed: HTTP {response.status_code}")
                return False
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Execute a SQL query via the local Flask HTTP proxy"""
        if not self.connected and not self.connect():
            return []

        try:
            payload = {
                "query": query,
                "params": list(params) if params else []
            }

            response = requests.post(
                f"{self.base_url}/api/query",
                json=payload,
                timeout=60
            )

            if response.status_code == 200:
                return response.json()
            else:
                print(f"Query failed: HTTP {response.status_code}")
                return []
        except Exception as e:
            print(f"Query error: {e}")
            return []

    # def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
    #     """Execute a query through the HTTP proxy"""
    #     if not self.connected:
    #         if not self.connect():
    #             return []
        
    #     try:
    #         payload = {
    #             "query": query,
    #             "params": params or [],
    #             "database": self.db_name,
    #             "user": self.db_user,
    #             "password": self.db_password
    #         }
            
    #         response = requests.post(
    #             f"{self.ngrok_url}/api/query",
    #             json=payload,
    #             timeout=60
    #         )
            
    #         if response.status_code == 200:
    #             return response.json()
    #         else:
    #             print(f"Query failed: HTTP {response.status_code}")
    #             return []
                
    #     except Exception as e:
    #         print(f"Query error: {e}")
    #         return []
    
    # def get_compounds(self, limit: int = 100, offset: int = 0, search_term: str = None) -> List[Dict[str, Any]]:
    #     """Get compounds from ChEMBL database via direct query execution"""
    #     # Since the API endpoints have schema issues, execute query directly
    #     query = """
    #         SELECT chembl_id, pref_name, molecule_type
    #         FROM molecule_dictionary 
    #         WHERE pref_name IS NOT NULL
    #     """
    #     params = []
        
    #     if search_term:
    #         query += " AND (chembl_id ILIKE %s OR pref_name ILIKE %s)"
    #         params.extend([f"%{search_term}%", f"%{search_term}%"])
        
    #     query += " ORDER BY chembl_id LIMIT %s OFFSET %s"
    #     params.extend([limit, offset])
        
    #     result = self.execute_query(query, tuple(params))
        
    #     # Format for UI compatibility
    #     formatted_compounds = []
    #     for compound in result:
    #         formatted_compounds.append({
    #             'chembl_id': compound.get('chembl_id', ''),
    #             'pref_name': compound.get('pref_name', ''),
    #             'canonical_smiles': compound.get('pref_name', compound.get('chembl_id', ''))  # Use pref_name as placeholder
    #         })
    #     return formatted_compounds
    def get_compounds(self, limit: int = 100, offset: int = 0, search_term: str = None) -> List[Dict[str, Any]]:
        """Get compounds from ChEMBL database via direct query execution"""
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
        
        if search_term:
            query += " AND (md.chembl_id ILIKE %s OR md.pref_name ILIKE %s)"
            params.extend([f"%{search_term}%", f"%{search_term}%"])
        
        query += " ORDER BY md.chembl_id LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        result = self.execute_query(query, tuple(params))
        
        # Format for UI compatibility
        formatted_compounds = []
        for compound in result:
            formatted_compounds.append({
                'chembl_id': compound.get('chembl_id', ''),
                'pref_name': compound.get('pref_name', ''),
                'canonical_smiles': compound.get('canonical_smiles', ''),
                'molecule_type': compound.get('molecule_type', '')
            })
        return formatted_compounds
    def get_compound_count(self, search_term: str = None) -> int:
        """Get total compound count via API endpoint"""
        try:
            params = {}
            if search_term:
                params['search'] = search_term
            
            response = requests.get(f"{self.ngrok_url}/api/compounds/count", params=params, timeout=30)
            if response.status_code == 200:
                data = response.json()
                return data.get('count', 0)
            else:
                print(f"Count API request failed: HTTP {response.status_code}")
                return 0
        except Exception as e:
            print(f"Count API error: {e}")
            return 0
    
    def get_targets(self) -> List[Dict[str, Any]]:
        """Get targets from ChEMBL database"""
        query = """
            SELECT tid, pref_name, target_type, organism
            FROM target_dictionary 
            WHERE pref_name IS NOT NULL
            ORDER BY tid
            LIMIT 1000
        """
        return self.execute_query(query)
    def get_compound_target_relationships(self) -> List[Dict[str, Any]]:
        """Get compound-target relationships"""
        query = """
            SELECT 
                md.chembl_id as compound_id,
                md.pref_name as compound_name,
                td.pref_name as target_name,
                a.standard_type,
                a.standard_value,
                a.standard_units
                
            FROM activities a
            JOIN molecule_dictionary md ON a.molregno = md.molregno
            JOIN target_dictionary td ON a.toid = td.tid
            WHERE md.pref_name IS NOT NULL 
            AND td.pref_name IS NOT NULL
            AND a.standard_value IS NOT NULL
            
            ORDER BY md.chembl_id, td.tid
            LIMIT 10000
        """
        return self.execute_query(query)
    # def get_compound_target_relationships(self) -> List[Dict[str, Any]]:
    #     """Get compound-target relationships"""
    #     query = """
    #         SELECT 
    #             md.chembl_id as compound_id,
    #             md.pref_name as compound_name,
               
    #             td.pref_name as target_name,
    #             a.standard_type,
    #             a.standard_value,
    #             a.standard_units
    #         FROM activities a
    #         JOIN molecule_dictionary md ON a.molregno = md.molregno
    #         JOIN target_dictionary td ON a.toid = td.tid
    #         WHERE md.pref_name IS NOT NULL 
    #         AND td.pref_name IS NOT NULL
    #         AND a.standard_value IS NOT NULL
    #         ORDER BY md.chembl_id, td.tid
    #         LIMIT 10000
    #     """
    #     return self.execute_query(query)
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        stats = {}
        
        # Get compound count
        result = self.execute_query("SELECT COUNT(*) as count FROM molecule_dictionary")
        stats['compound_count'] = result[0]['count'] if result else 0
        
        # Get target count
        result = self.execute_query("SELECT COUNT(*) as count FROM target_dictionary")
        stats['target_count'] = result[0]['count'] if result else 0
        
        # Get activity count
        result = self.execute_query("SELECT COUNT(*) as count FROM activities")
        stats['activity_count'] = result[0]['count'] if result else 0
        
        return stats

def create_local_proxy_server():
    """Create a local HTTP proxy server for database access using proxy.py"""

    proxy_code = '''
from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
import psycopg2.extras
import os
from dotenv import load_dotenv

app = Flask(__name__)
CORS(app)

# Load environment variables
load_dotenv()

# Get database config from environment variables
DB_CONFIG = {
    'host': os.getenv('PGHOST', 'localhost'),
    'port': int(os.getenv('PGPORT', '5432')),
    'database': os.getenv('PGDATABASE', 'chembl'),
    'user': os.getenv('PGUSER', 'postgres'),
    'password': os.getenv('PGPASSWORD', '')
}

# Alternative: Use DATABASE_URL if provided
DATABASE_URL = os.getenv('DATABASE_URL')

def get_connection():
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL)
    else:
        return psycopg2.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            dbname=DB_CONFIG['database'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )

@app.route('/api/test', methods=['GET'])
def test_connection():
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute('SELECT version(), NOW() as timestamp')
        row = cur.fetchone()
        cur.close()
        conn.close()
        return jsonify({
            'status': 'connected',
            'version': row['version'],
            'timestamp': row['timestamp']
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/query', methods=['POST'])
def run_query():
    data = request.get_json()
    query = data.get('query')
    params = data.get('params', [])

    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(query, params)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(port=3000, debug=True)
    '''

    with open('routes.py', 'w') as f:
        f.write(proxy_code)

    print("Created proxy.py")
    print("To use this:")
    print("1. Make sure you have Flask and psycopg2 installed: pip install flask flask-cors psycopg2-binary")
    print("2. Run: python proxy.py")
    print("3. Use http://localhost:3000 as your API base URL")

# # Create a simple HTTP server that can be run locally to proxy database requests
# def create_local_proxy_server():
#     """Create a local HTTP proxy server for database access"""
    
#     server_code = '''
# const express = require('express');
# const { Pool } = require('pg');
# const cors = require('cors');

# const app = express();
# app.use(cors());
# app.use(express.json({ limit: '10mb' }));

# // Create a database connection pool
# let pool = null;

# function createPool(config) {
#     return new Pool({
#         host: 'localhost',
#         port: 5432,
#         database: config.database,
#         user: config.user,
#         password: config.password,
#         max: 20,
#         idleTimeoutMillis: 30000,
#         connectionTimeoutMillis: 2000,
#     });
# }

# app.get('/api/test', async (req, res) => {
#     try {
#         if (!pool) {
#             pool = createPool({
#                 database: 'chembl',
#                 user: 'solix',
#                 password: '12345'
#             });
#         }
        
#         const result = await pool.query('SELECT version(), NOW() as timestamp');
#         res.json({ 
#             status: 'connected', 
#             version: result.rows[0].version,
#             timestamp: result.rows[0].timestamp
#         });
#     } catch (error) {
#         res.status(500).json({ error: error.message });
#     }
# });

# app.post('/api/query', async (req, res) => {
#     try {
#         const { query, params, database, user, password } = req.body;
        
#         if (!pool) {
#             pool = createPool({ database, user, password });
#         }
        
#         const result = await pool.query(query, params);
#         res.json(result.rows);
#     } catch (error) {
#         res.status(500).json({ error: error.message });
#     }
# });

# const PORT = 3000;
# app.listen(PORT, () => {
#     console.log(`Database proxy server running on port ${PORT}`);
#     console.log(`Expose this with: ngrok http ${PORT}`);
# });
#     '''
    
#     with open('proxy_server.js', 'w') as f:
#         f.write(server_code)
    
#     print("Created proxy_server.js")
#     print("To use this:")
#     print("1. Install Node.js and npm")
#     print("2. Run: npm install express pg cors")
#     print("3. Run: node proxy_server.js")
#     print("4. Run: ngrok http 3000")
#     print("5. Use the ngrok URL in this application")

# if __name__ == "__main__":
#     create_local_proxy_server()