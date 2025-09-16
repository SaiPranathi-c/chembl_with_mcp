import psycopg2
import os
from typing import List, Dict, Any, Optional
import pandas as pd
from datetime import datetime

class DatabaseManager:
    """Manage PostgreSQL database operations for ChEMBL data"""
    
    # def __init__(self, use_local_db=False, local_db_url=None):
    #     # Check if we should use local database
    #     if use_local_db and local_db_url:
    #         self.database_url = local_db_url
    #     else:
    #         # Check for local DB URL in environment first
    #         local_url = os.getenv('LOCAL_CHEMBL_URL')
    #         if local_url:
    #             self.database_url = local_url
    #         else:
    #             self.database_url = os.getenv('DATABASE_URL')
        
    #     self.connection = None
    #     self.use_local_db = use_local_db
    def __init__(self, use_local_db=False, local_db_url=None, direct_local_config=None, use_chembl_schema=True):
    # Direct connection to local PostgreSQL
        if direct_local_config:
            self.database_url = f"postgresql://{direct_local_config['user']}:{direct_local_config['password']}@{direct_local_config['host']}:{direct_local_config['port']}/{direct_local_config['database']}"
        elif use_local_db and local_db_url:
            self.database_url = local_db_url
        else:
            # Check for local DB URL in environment first
            local_url = os.getenv('LOCAL_CHEMBL_URL')
            if local_url:
                self.database_url = local_url
            else:
                self.database_url = os.getenv('DATABASE_URL')
        
        self.connection = None
        self.use_local_db = use_local_db
        self.use_chembl_schema = use_chembl_schema 
    def connect(self):
        """Connect to the local PostgreSQL database"""
        try:
            self.connection = psycopg2.connect(
                self.database_url,
                connect_timeout=30,
                sslmode='disable'  # Disable SSL for local connections
            )
            # print("Successfully connected to the local PostgreSQL database.")
            return True
        except psycopg2.OperationalError as e:
            print(f"Operational error during connection: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error during database connection: {e}")
            return False

    # def disconnect(self):
    #     """Close the database connection"""
    #     if self.connection:
    #         self.connection.close()
    #         self.connection = None
    #         print("Database connection closed.")  
    # def connect(self):
    #     """Connect to the PostgreSQL database"""
    #     try:
    #         # For HTTPS ngrok tunnels, we need to use HTTP proxy approach
    #         if 'ngrok' in self.database_url and 'https://' in self.database_url:
    #             print("Detected HTTPS ngrok tunnel - this requires TCP ngrok for direct PostgreSQL connection")
    #             return False
            
    #         # Add connection timeout and better error handling
    #         self.connection = psycopg2.connect(
    #             self.database_url,
    #             connect_timeout=30,
    #             sslmode='prefer'
    #         )
    #         return True
    #     except psycopg2.OperationalError as e:
    #         print(f"Database connection error: {e}")
    #         # Try without SSL for ngrok connections
    #         try:
    #             self.connection = psycopg2.connect(
    #                 self.database_url,
    #                 connect_timeout=30,
    #                 sslmode='disable'
    #             )
    #             return True
    #         except Exception as e2:
    #             print(f"Database connection error (no SSL): {e2}")
    #             return False
    #     except Exception as e:
    #         print(f"Database connection error: {e}")
    #         return False
    
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Execute a SELECT query and return results as list of dictionaries"""
        if not self.connection:
            if not self.connect():
                return []
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            results = []
            
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            cursor.close()
            return results
        except Exception as e:
            print(f"Query execution error: {e}")
            return []
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Execute an INSERT, UPDATE, or DELETE query"""
        if not self.connection:
            if not self.connect():
                return 0
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            self.connection.commit()
            affected_rows = cursor.rowcount
            cursor.close()
            return affected_rows
        except Exception as e:
            print(f"Update execution error: {e}")
            self.connection.rollback()
            return 0
    
    def execute_many(self, query: str, params_list: List[tuple]) -> int:
        """Execute a query multiple times with different parameters"""
        if not self.connection:
            if not self.connect():
                return 0
        
        try:
            cursor = self.connection.cursor()
            cursor.executemany(query, params_list)
            self.connection.commit()
            affected_rows = cursor.rowcount
            cursor.close()
            return affected_rows
        except Exception as e:
            print(f"Batch execution error: {e}")
            self.connection.rollback()
            return 0
    
    def populate_compounds(self, compounds_data: List[Dict[str, Any]]) -> int:
        """Insert compound data into the database"""
        query = """
        INSERT INTO compounds (chembl_id, pref_name, canonical_smiles, molregno)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (chembl_id) DO UPDATE SET
        pref_name = EXCLUDED.pref_name,
        canonical_smiles = EXCLUDED.canonical_smiles,
        molregno = EXCLUDED.molregno,
        updated_at = CURRENT_TIMESTAMP
        """
        
        params_list = []
        for compound in compounds_data:
            params_list.append((
                compound['chembl_id'],
                compound['pref_name'],
                compound.get('canonical_smiles'),
                compound.get('molregno')
            ))
        
        return self.execute_many(query, params_list)
    
    def populate_targets(self, targets_data: List[Dict[str, Any]]) -> int:
        """Insert target data into the database"""
        query = """
        INSERT INTO targets (chembl_id, pref_name, target_type)
        VALUES (%s, %s, %s)
        ON CONFLICT (chembl_id) DO UPDATE SET
        pref_name = EXCLUDED.pref_name,
        target_type = EXCLUDED.target_type,
        updated_at = CURRENT_TIMESTAMP
        """
        
        params_list = []
        for target in targets_data:
            params_list.append((
                target['chembl_id'],
                target['pref_name'],
                target.get('target_type')
            ))
        
        return self.execute_many(query, params_list)
    
    def populate_relationships(self, relationships_data: List[Dict[str, Any]]) -> int:
        """Insert compound-target relationship data"""
        query = """
        INSERT INTO compound_target_relationships (compound_chembl_id, target_chembl_id, activity_count)
        VALUES (%s, %s, %s)
        ON CONFLICT (compound_chembl_id, tid) DO UPDATE SET
        activity_count = EXCLUDED.activity_count
        """
        
        params_list = []
        for rel in relationships_data:
            params_list.append((
                rel['compound_id'],
                rel['target_id'],
                rel.get('activity_count', 0)
            ))
        
        return self.execute_many(query, params_list)
    
    # def get_compounds(self, limit: int = 100, offset: int = 0, search_term: str = None) -> List[Dict[str, Any]]:
    #     """Get compounds with optional search and pagination"""
    #     if self.use_local_db:
    #         # Use ChEMBL database schema
    #         base_query = """
    #         SELECT md.chembl_id, md.pref_name, cs.canonical_smiles, md.molregno
    #         FROM molecule_dictionary md
    #         LEFT JOIN compound_structures cs ON md.molregno = cs.molregno
    #         """
            
    #         if search_term:
    #             base_query += """
    #             WHERE LOWER(md.pref_name) LIKE LOWER(%s) 
    #             OR LOWER(md.chembl_id) LIKE LOWER(%s)
    #             OR LOWER(cs.canonical_smiles) LIKE LOWER(%s)
    #             """
    #             params = (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
    #         else:
    #             params = None
            
    #         base_query += " ORDER BY md.pref_name LIMIT %s OFFSET %s"
    #     else:
    #         # Use synthetic data schema
    #         base_query = """
    #         SELECT chembl_id, pref_name, canonical_smiles, molregno, created_at, updated_at
    #         FROM compounds
    #         """
            
    #         if search_term:
    #             base_query += """
    #             WHERE LOWER(pref_name) LIKE LOWER(%s) 
    #             OR LOWER(chembl_id) LIKE LOWER(%s)
    #             OR LOWER(canonical_smiles) LIKE LOWER(%s)
    #             """
    #             params = (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
    #         else:
    #             params = None
            
    #         base_query += " ORDER BY pref_name LIMIT %s OFFSET %s"
        
    #     if params:
    #         params = params + (limit, offset)
    #     else:
    #         params = (limit, offset)
        
    #     return self.execute_query(base_query, params)
    
    def get_compounds(self, limit: int = 100, offset: int = 0, search_term: str = None) -> List[Dict[str, Any]]:
        """Get compounds with optional search and pagination"""
        if self.use_chembl_schema:
            # Use ChEMBL database schema
            base_query = """
            SELECT md.chembl_id, md.pref_name, cs.canonical_smiles, md.molregno
            FROM molecule_dictionary md
            LEFT JOIN compound_structures cs ON md.molregno = cs.molregno
            """
            
            if search_term:
                base_query += """
                WHERE LOWER(md.pref_name) LIKE LOWER(%s) 
                OR LOWER(md.chembl_id) LIKE LOWER(%s)
                OR LOWER(cs.canonical_smiles) LIKE LOWER(%s)
                """
                params = (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
            else:
                params = None
            
            base_query += " ORDER BY md.pref_name LIMIT %s OFFSET %s"
        else:
            # Use synthetic data schema
            base_query = """
            SELECT chembl_id, pref_name, canonical_smiles, molregno, created_at, updated_at
            FROM compounds
            """
            
            if search_term:
                base_query += """
                WHERE LOWER(pref_name) LIKE LOWER(%s) 
                OR LOWER(chembl_id) LIKE LOWER(%s)
                OR LOWER(canonical_smiles) LIKE LOWER(%s)
                """
                params = (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
            else:
                params = None
            
            base_query += " ORDER BY pref_name LIMIT %s OFFSET %s"
        
        if params:
            params = params + (limit, offset)
        else:
            params = (limit, offset)
        
        return self.execute_query(base_query, params)

    def get_compound_count(self, search_term: str = None) -> int:
        """Get total count of compounds with optional search"""
        if self.use_local_db:
            # Use ChEMBL database schema
            base_query = """
            SELECT COUNT(*) as count 
            FROM molecule_dictionary md
            LEFT JOIN compound_structures cs ON md.molregno = cs.molregno
            """
            
            if search_term:
                base_query += """
                WHERE LOWER(md.pref_name) LIKE LOWER(%s) 
                OR LOWER(md.chembl_id) LIKE LOWER(%s)
                OR LOWER(cs.canonical_smiles) LIKE LOWER(%s)
                """
                params = (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
            else:
                params = None
        else:
            # Use synthetic data schema
            base_query = "SELECT COUNT(*) as count FROM compounds"
            
            if search_term:
                base_query += """
                WHERE LOWER(pref_name) LIKE LOWER(%s) 
                OR LOWER(chembl_id) LIKE LOWER(%s)
                OR LOWER(canonical_smiles) LIKE LOWER(%s)
                """
                params = (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
            else:
                params = None
        
        result = self.execute_query(base_query, params)
        return result[0]['count'] if result else 0
    
    # def get_targets(self) -> List[Dict[str, Any]]:
    #     """Get all targets"""
    #     query = "SELECT chembl_id, pref_name, target_type FROM targets ORDER BY pref_name"
    #     return self.execute_query(query)
    def get_targets(self) -> List[Dict[str, Any]]:
        """Get all targets"""
        if self.use_chembl_schema:
            query = """
                SELECT tid as chembl_id, pref_name, target_type, organism
                FROM target_dictionary 
                WHERE pref_name IS NOT NULL
                ORDER BY tid
                LIMIT 1000
            """
        else:
            query = "SELECT chembl_id, pref_name, target_type FROM targets ORDER BY pref_name"
        
        return self.execute_query(query)
    # def get_compound_target_relationships(self) -> List[Dict[str, Any]]:
    #     """Get compound-target relationships with names"""
    #     query = """
    #     SELECT 
    #         ctr.compound_chembl_id as compound_id,
    #         c.pref_name as compound_name,
    #         ctr.target_chembl_id as target_id,
    #         t.pref_name as target_name,
    #         ctr.activity_count
    #     FROM compound_target_relationships ctr
    #     JOIN compounds c ON c.chembl_id = ctr.compound_chembl_id
    #     JOIN targets t ON t.chembl_id = ctr.target_chembl_id
    #     ORDER BY ctr.activity_count DESC
    #     """
    #     return self.execute_query(query)
    
    # def save_search_results(self, search_term: str, search_type: str, results: List[Dict[str, Any]]) -> int:
    #     """Save search results to database"""
    #     # Clear old search results for this term
    #     self.execute_update(
    #         "DELETE FROM search_results WHERE search_term = %s AND search_type = %s",
    #         (search_term, search_type)
    #     )
        
    #     # Insert new search results
    #     query = """
    #     INSERT INTO search_results (search_term, search_type, compound_chembl_id, relevance_score)
    #     VALUES (%s, %s, %s, %s)
    #     """
        
    #     params_list = []
    #     for i, result in enumerate(results):
    #         # Calculate relevance score based on position
    #         relevance_score = max(0.1, 1.0 - (i / len(results)))
    #         params_list.append((
    #             search_term,
    #             search_type,
    #             result['chembl_id'],
    #             relevance_score
    #         ))
        
    #     return self.execute_many(query, params_list)
    def get_compound_target_relationships(self) -> List[Dict[str, Any]]:
        """Get compound-target relationships with names"""
        if self.use_chembl_schema:
            # Use actual ChEMBL database schema
            query = """
                SELECT 
                    md.chembl_id as compound_id,
                    md.pref_name as compound_name,
                    td.tid as target_id,
                    td.pref_name as target_name,
                    a.standard_type,
                    a.standard_value,
                    a.standard_units,
                    COUNT(*) as activity_count
                FROM activities a
                JOIN molecule_dictionary md ON a.molregno = md.molregno
                JOIN target_dictionary td ON a.toid = td.tid
                WHERE md.pref_name IS NOT NULL 
                AND td.pref_name IS NOT NULL
                AND a.standard_value IS NOT NULL
                GROUP BY md.chembl_id, md.pref_name, td.tid, td.pref_name, a.standard_type, a.standard_value, a.standard_units
                ORDER BY activity_count DESC
                LIMIT 10000
            """
        else:
            # Use synthetic data schema
            query = """
            SELECT 
                ctr.compound_chembl_id as compound_id,
                c.pref_name as compound_name,
                ctr.target_chembl_id as target_id,
                t.pref_name as target_name,
                ctr.activity_count
            FROM compound_target_relationships ctr
            JOIN compounds c ON c.chembl_id = ctr.compound_chembl_id
            JOIN targets t ON t.chembl_id = ctr.target_chembl_id
            ORDER BY ctr.activity_count DESC
            """
        return self.execute_query(query)
    def get_search_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent search history"""
        query = """
        SELECT DISTINCT search_term, search_type, created_at
        FROM search_results
        ORDER BY created_at DESC
        LIMIT %s
        """
        return self.execute_query(query, (limit,))
    
    # def get_database_stats(self) -> Dict[str, Any]:
    #     """Get database statistics"""
    #     stats = {}
        
    #     # Get table counts
    #     stats['compounds_count'] = self.execute_query("SELECT COUNT(*) as count FROM compounds")[0]['count']
    #     stats['targets_count'] = self.execute_query("SELECT COUNT(*) as count FROM targets")[0]['count']
    #     stats['relationships_count'] = self.execute_query("SELECT COUNT(*) as count FROM compound_target_relationships")[0]['count']
    #     stats['search_results_count'] = self.execute_query("SELECT COUNT(*) as count FROM search_results")[0]['count']
        
    #     # Get recent activity
    #     recent_compounds = self.execute_query(
    #         "SELECT COUNT(*) as count FROM compounds WHERE created_at >= NOW() - INTERVAL '1 day'"
    #     )
    #     stats['recent_compounds'] = recent_compounds[0]['count'] if recent_compounds else 0
        
    #     return stats
    

    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        stats = {}
        
        if self.use_chembl_schema:
            # Get compound count
            result = self.execute_query("SELECT COUNT(*) as count FROM molecule_dictionary")
            stats['compound_count'] = result[0]['count'] if result else 0
            
            # Get target count
            result = self.execute_query("SELECT COUNT(*) as count FROM target_dictionary")
            stats['target_count'] = result[0]['count'] if result else 0
            
            # Get activity count
            result = self.execute_query("SELECT COUNT(*) as count FROM activities")
            stats['activity_count'] = result[0]['count'] if result else 0
        else:
            # Get table counts from synthetic schema
            stats['compounds_count'] = self.execute_query("SELECT COUNT(*) as count FROM compounds")[0]['count']
            stats['targets_count'] = self.execute_query("SELECT COUNT(*) as count FROM targets")[0]['count']
            stats['relationships_count'] = self.execute_query("SELECT COUNT(*) as count FROM compound_target_relationships")[0]['count']
            stats['search_results_count'] = self.execute_query("SELECT COUNT(*) as count FROM search_results")[0]['count']
            
            # Get recent activity
            recent_compounds = self.execute_query(
                "SELECT COUNT(*) as count FROM compounds WHERE created_at >= NOW() - INTERVAL '1 day'"
            )
            stats['recent_compounds'] = recent_compounds[0]['count'] if recent_compounds else 0
        
        return stats
    def __del__(self):
        """Cleanup database connection when object is destroyed"""
        self.disconnect()