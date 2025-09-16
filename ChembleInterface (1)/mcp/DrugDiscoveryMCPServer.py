import logger
import psycopg2
import dataClasses
import asyncio
import psycopg2.extras
import json
import sqlite3
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import aiohttp
from psycopg2.extras import RealDictCursor
import logging
from urllib.parse import quote
import hashlib
import asyncpg
import pickle
from pathlib import Path
# MCP imports (assuming standard MCP Python library)
from mcp.server import Server
from mcp.types import Tool, TextContent, EmbeddedResource
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types
import os
import os
from dotenv import load_dotenv
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)
class DrugDiscoveryMCPServer:
    def __init__(self, cache_dir: str = "./cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.session = None
        self.compound_mappings = {}
        self.activity_cache = {}

    
        # Load env
        load_dotenv()
        self.db_config = os.getenv("DATABASE_URL")
        # Load DB credentials from .env
        # self.db_config = {
        #     "dbname": os.getenv("DB_NAME"),
        #     "user": os.getenv("DB_USER"),
        #     "password": os.getenv("DB_PASSWORD"),
        #     "host": os.getenv("DB_HOST", "localhost"),
        #     "port": os.getenv("DB_PORT", "5432"),
        # }
        # Initialize database
        self._init_database()
        # API endpoints
        self.chembl_base_url = "https://www.ebi.ac.uk/chembl/api/data"
        # self.bindingdb_base_url = "https://bindingdb.org/bind/chemsearch/marvin"
    
    def _get_connection(self):
        """Helper: open PostgreSQL connection"""
        return psycopg2.connect(self.db_config, cursor_factory=RealDictCursor)
    def _init_database(self):
        """Initialize PostgreSQL database schema for caching and analysis"""
        conn = self._get_connection()
        cursor = conn.cursor()
        # Compounds table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS compounds_res (
        id SERIAL PRIMARY KEY,
        chembl_id TEXT,
        bindingdb_id TEXT,
        inchi_key TEXT UNIQUE,
        smiles TEXT,
        molecular_weight REAL,
        logp REAL,
        hbd INTEGER,
        hba INTEGER,
        psa REAL,
        rotatable_bonds INTEGER,
        aromatic_rings INTEGER,
        mapping_confidence REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        # Targets table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS targets_res (
        id SERIAL PRIMARY KEY,
        chembl_id TEXT,
        bindingdb_id TEXT,
        target_name TEXT,
        target_type TEXT,
        organism TEXT,
        uniprot_id TEXT,
        gene_name TEXT,
        protein_class TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        # Activities table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS activities_res (
        id SERIAL PRIMARY KEY,
        compound_id INTEGER,
        target_id INTEGER,
        activity_type TEXT,
        activity_value REAL,
        activity_unit TEXT,
        assay_id TEXT,
        source TEXT,
        confidence TEXT,
        publication_doi TEXT,
        publication_year INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (compound_id) REFERENCES compounds (id),
        FOREIGN KEY (target_id) REFERENCES targets (id)
        )
        ''')
        # SAR analysis cache
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS sar_analysis (
        id SERIAL PRIMARY KEY,
        compound_series_hash TEXT,
        target_id INTEGER,
        analysis_type TEXT,
        results TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (target_id) REFERENCES targets (id)
        )
        ''')
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS compound_mapping (
        id SERIAL PRIMARY KEY,
        bindingdb_id TEXT,
        chembl_id TEXT,
        pubchem_cid BIGINT,
        inchi_key TEXT,
        smiles TEXT,
        match_level TEXT,       -- 'chembl_id', 'pubchem_cid', 'inchi_key', 'smiles'
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(bindingdb_id, chembl_id)
            )
        ''')

        # Create indexes for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_compounds_chembl ON compounds_res(chembl_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_compounds_inchi ON compounds_res(inchi_key)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_activities_compound ON activities_res(compound_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_activities_target ON activities_res(target_id)')
        conn.commit()
        conn.close()
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def _fetch_chembl_data(self, endpoint: str, params: Dict = None) -> Dict:
        """Fetch data from ChEMBL API with timeout and retry logic"""
        session = await self._get_session()
        url = f"{self.chembl_base_url}/{endpoint}"
        headers = {"Accept": "application/json"}
        
        # Add timeout
        timeout = aiohttp.ClientTimeout(total=30)
        
        for attempt in range(3):  # 3 retries
            try:
                logger.info(f"ChEMBL API attempt {attempt + 1}: {url}")
                logger.info(f"Parameters: {params}")
                
                async with session.get(url, params=params, headers=headers, timeout=timeout) as response:
                    logger.info(f"Response status: {response.status}")
                    logger.info(f"Response URL: {response.url}")
                    
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"Response data keys: {list(data.keys()) if isinstance(data, dict) else 'not a dict'}")
                        return data
                    else:
                        logger.error(f"ChEMBL API error: {response.status}")
                        
            except asyncio.TimeoutError:
                logger.warning(f"ChEMBL API timeout on attempt {attempt + 1}")
                if attempt == 2:  # Last attempt
                    logger.error("All ChEMBL API attempts timed out")
                    return {}
            except Exception as e:
                logger.error(f"ChEMBL API error on attempt {attempt + 1}: {e}")
                if attempt == 2:  # Last attempt
                    return {}
            
            # Wait before retry
            if attempt < 2:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        return {}

    # async def _fetch_chembl_data(self, endpoint: str, params: Dict = None) -> Dict:
    #         """Fetch data from ChEMBL API"""
    #         session = await self._get_session()
    #         url = f"{self.chembl_base_url}/{endpoint}"
    #         try:
    #             async with session.get(url, params=params) as response:
    #                 if response.status == 200:
    #                     return await response.json()
    #                 else:
    #                     logger.error(f"ChEMBL API error: {response.status}")
    #             return {}
    #         except Exception as e:
    #             logger.error(f"Error fetching ChEMBL data: {e}")
    #             return {}
    # async def search_compounds(self, query: str, source: str = "both", limit: int = 100) -> List[Dict]:
    #     """Search for compounds across ChEMBL and BindingDB"""
    #     results = []
    #     if source in ["both", "chembl"]:
    #         chembl_results = await self._search_chembl_compounds(query, limit)
    #         results.extend(chembl_results)
    #     if source in ["both", "bindingdb"]:
    #         bindingdb_results = self._search_bindingdb_compounds(query, limit)
    #         results.extend(bindingdb_results)
    #         # Deduplicate based on InChI Key
    #         seen_inchi = set()
    #         unique_results = []
    #         for compound in results:
    #             inchi_key = compound.get('inchi_key')
    #         if inchi_key and inchi_key not in seen_inchi:
    #             seen_inchi.add(inchi_key)
    #             unique_results.append(compound)
    #         return unique_results[:limit]
    async def search_compounds(self, query: str, source: str = "both", limit: int = 100) -> list:
        """
        Search compounds across ChEMBL (async) and BindingDB (sync).
        """
        results = []

        # ChEMBL search
        if source in ["both", "chembl"]:
            chembl_results = await self._search_chembl_compounds(query, limit)
            results.extend(chembl_results)

        # BindingDB search (synchronous)
        if source in ["both", "bindingdb"]:
            bindingdb_results = self._search_bindingdb_compounds(query, limit)
            results.extend(bindingdb_results)

        # Deduplicate by InChI key or SMILES
        seen = set()
        unique_results = []
        for cmp in results:
            key = cmp.get("smiles") or cmp.get("chembl_id") or cmp.get("pubchem_cid")
            if key and key not in seen:
                seen.add(key)
                unique_results.append(cmp)

        return unique_results[:limit]

    async def _search_chembl_compounds(self, query: str, limit: int) -> List[Dict]:
        """Search ChEMBL for compounds"""
        params = {
        'q': query,
        'limit': limit,
        'format': 'json'
        }
        data = await self._fetch_chembl_data('molecule/search', params)
        compounds = []
        if 'molecules' in data:
            for mol in data['molecules']:
                compounds.append({
                'chembl_id': mol.get('molecule_chembl_id'),
                'smiles': mol.get('molecule_structures', {}).get('canonical_smiles'),
                'inchi_key': mol.get('molecule_structures', {}).get('standard_inchi_key'),
                'molecular_weight': mol.get('molecule_properties', {}).get('mw_freebase'),
                'logp': mol.get('molecule_properties', {}).get('alogp'),
                'source': 'chembl',
                'compound_name': mol.get('pref_name')
                })
        return compounds
    # async def _search_bindingdb_compounds(self, query: str, limit: int) -> List[Dict]:
    import psycopg2
    from psycopg2.extras import RealDictCursor

    def _search_bindingdb_compounds(self, query: str, limit: int = 10) -> list:
        """
        Search the local bindingdb_core table in PostgreSQL.
        """
        conn = self._get_connection()  # synchronous
        cursor = conn.cursor(cursor_factory=RealDictCursor)  # returns dicts

        cursor.execute("""
            SELECT line_num, ligand_name, chembl_id, pubchem_cid, ligand_smiles, target_name, ki_raw, ic50_raw, kd_raw
            FROM bindingdb_core
            WHERE ligand_name ILIKE %s
            OR chembl_id ILIKE %s
            OR pubchem_cid::text ILIKE %s
            LIMIT %s
        """, (f"%{query}%", f"%{query}%", f"%{query}%", limit))

        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            mapping = self.map_bindingdb_to_chembl(row)
            results.append({
                "id": row["line_num"],
                "name": row["ligand_name"],
                "chembl_id": row["chembl_id"],
                "pubchem_cid": row["pubchem_cid"],
                "smiles": row["ligand_smiles"],
                "inchi_key": row.get("ligand_inchi_key"),
                "target": row["target_name"],
                "ki": row["ki_raw"],
                "ic50": row["ic50_raw"],
                "kd": row["kd_raw"],
                "source": "bindingdb",
                "mapped_chembl_id": mapping['chembl_id'] if mapping else None,
                "mapping_level": mapping['match_level'] if mapping else None
            })


        # results = []
        # for row in rows:
        #     results.append({
        #         "id": row["line_num"],
        #         "name": row["ligand_name"],
        #         "chembl_id": row["chembl_id"],
        #         "pubchem_cid": row["pubchem_cid"],
        #         "smiles": row["ligand_smiles"],
        #         "target": row["target_name"],
        #         "ki": row["ki_raw"],
        #         "ic50": row["ic50_raw"],
        #         "kd": row["kd_raw"],
        #         "source": "bindingdb"
        #     })
        return results



    # async def _search_bindingdb_compounds(self, query: str, limit: int = 10):
    #     conn = await self._get_connection()
    #     rows = await conn.fetch("""
    #         SELECT line_num, ligand_name, chembl_id, pubchem_cid, ligand_smiles, target_name, ki_raw, ic50_raw, kd_raw
    #         FROM bindingdb_core
    #         WHERE ligand_name ILIKE $1
    #         OR chembl_id ILIKE $1
    #         OR pubchem_cid::text ILIKE $1
    #         LIMIT $2
    #     """, f"%{query}%", limit)
    #     await conn.close()

    #     results = []
    #     for row in rows:
    #         results.append({
    #             "id": row["line_num"],
    #             "name": row["ligand_name"],
    #             "chembl_id": row["chembl_id"],
    #             "pubchem_cid": row["pubchem_cid"],
    #             "smiles": row["ligand_smiles"],
    #             "target": row["target_name"],
    #             "ki": row["ki_raw"],
    #             "ic50": row["ic50_raw"],
    #             "kd": row["kd_raw"],
    #             "source": "bindingdb"
    #         })
    #     return results

    # def _search_bindingdb_compounds(self, query: str, limit: int = 10):
    #     conn = self._get_connection()
    #     cur = conn.cursor()

    #     cur.execute("""
    #         SELECT line_num, ligand_name, chembl_id, pubchem_cid, ligand_smiles, target_name, ki_raw, ic50_raw, kd_raw
    #         FROM bindingdb_core
    #         WHERE ligand_name ILIKE %s
    #         OR chembl_id ILIKE %s
    #         OR pubchem_cid::text ILIKE %s
    #         LIMIT %s
    #     """, (f"%{query}%", f"%{query}%", f"%{query}%", limit))

    #     rows = cur.fetchall()
    #     cur.close()
    #     conn.close()

    #     results = []
    #     for row in rows:
    #         results.append({
    #             "id": row[0],
    #             "name": row[1],
    #             "chembl_id": row[2],
    #             "pubchem_cid": row[3],
    #             "smiles": row[4],
    #             "target": row[5],
    #             "ki": row[6],
    #             "ic50": row[7],
    #             "kd": row[8],
    #             "source": "bindingdb"
    #         })
    #     return results


        # """Search BindingDB for compounds (mock implementation)"""
        # # Note: BindingDB doesn't have a public REST API like ChEMBL
        # # This would typically require web scraping or direct database access
        # # For now, returning mock data structure
        # compounds = []
        # # Implementation would go here for actual BindingDB integration
        # # This might involve parsing CSV downloads or web scraping
        # return compounds
    # async def get_compound_activities(self, compound_id: str, target_id: str = None) -> List[dataClasses.ActivityData]:
    #     """Get activity data for a compound from both sources"""
    #     cache_key = f"{compound_id}_{target_id or 'all'}"
    #     if cache_key in self.activity_cache:
    #         return self.activity_cache[cache_key]
    #     activities = []
    #     # Get ChEMBL activities
    #     chembl_activities = await self._get_chembl_activities(compound_id, target_id)
    #     activities.extend(chembl_activities)
    #     # Get BindingDB activities
    #     bindingdb_activities = self._get_bindingdb_activities(compound_id, target_id)
    #     activities.extend(bindingdb_activities)
    #     self.activity_cache[cache_key] = activities
    #     return activities

    async def search_targets(self, query: str, limit: int = 20) -> list:
        """
        Search for protein/gene targets in ChEMBL that match a query.
        """
        params = {"q": query, "limit": limit, "format": "json"}
        data = await self._fetch_chembl_data("target/search", params)

        targets = []
        if "targets" in data:
            for t in data["targets"]:
                targets.append({
                    "target_chembl_id": t.get("target_chembl_id"),
                    "pref_name": t.get("pref_name"),
                    "organism": t.get("organism"),
                    "target_type": t.get("target_type"),
                    "synonyms": t.get("target_synonyms"),
                })
        return targets
    def _parse_chembl_activities(self, data, source="ChEMBL"):
        """Parse raw ChEMBL API response into ActivityData objects."""
        results = []
        for activity in data.get("activities", []):
            try:
                results.append(
                    dataClasses.ActivityData(
                        compound_id=activity.get("molecule_chembl_id"),
                        target_id=activity.get("target_chembl_id"),
                        activity_type=activity.get("standard_type"),
                        activity_value=activity.get("standard_value"),
                        activity_units=activity.get("standard_units"),
                        assay_description=activity.get("description", None),
                        source=source,
                    )
                )
            except Exception as e:
                logger.warning(f"Failed to parse activity: {e}")
        return results

    
    async def get_compound_activities(self, compound_id: str = None, target_id: str = None, activity_type: str = None) -> List[dataClasses.ActivityData]:
        """Get activity data for a compound OR target from ChEMBL and BindingDB."""
        logger.info(f"*** get_compound_activities DEBUG START ***")
        logger.info(f"  compound_id: {compound_id}")
        logger.info(f"  target_id: {target_id}")
        logger.info(f"  activity_type: {activity_type}")
        
        # Handle the case where neither is provided
        if not compound_id and not target_id:
            logger.info("Neither compound_id nor target_id provided, returning empty list")
            return []
        
        cache_key = f"{compound_id or 'no_compound'}_{target_id or 'no_target'}_{activity_type or 'all'}"
        if cache_key in self.activity_cache:
            logger.info(f"Found in cache: {len(self.activity_cache[cache_key])} activities")
            return self.activity_cache[cache_key]

        activities = []

        # 1. ChEMBL activities
        logger.info("Calling _get_chembl_activities...")
        chembl_activities = await self._get_chembl_activities(compound_id, target_id, activity_type)
        logger.info(f"_get_chembl_activities returned: {len(chembl_activities)} activities")
        activities.extend(chembl_activities)

        # 2. BindingDB activities (only if compound_id is provided)
        if compound_id:
            logger.info("Calling _get_bindingdb_activities...")
            bindingdb_activities = self._get_bindingdb_activities(compound_id, target_id)
            logger.info(f"_get_bindingdb_activities returned: {len(bindingdb_activities)} activities")
            # ... rest of bindingdb processing
        else:
            logger.info("Skipping BindingDB (no compound_id)")

        # 4. Deduplicate
        seen = set()
        deduped = []
        for act in activities:
            key = (
                act.compound_id,
                act.target_id,
                act.activity_type,
                act.activity_value,
                act.source,
            )
            if key not in seen:
                seen.add(key)
                deduped.append(act)

        logger.info(f"After deduplication: {len(deduped)} activities")
        self.activity_cache[cache_key] = deduped
        logger.info(f"*** get_compound_activities returning {len(deduped)} activities ***")
        return deduped


    async def _get_chembl_activities(self, compound_id: str = None, target_id: str = None, activity_type: str = None) -> List[dataClasses.ActivityData]:
        """Get activities from ChEMBL for either a compound or target"""
        logger.info(f"*** _get_chembl_activities DEBUG START ***")
        logger.info(f"  compound_id: {compound_id}")
        logger.info(f"  target_id: {target_id}")  
        logger.info(f"  activity_type: {activity_type}")
        
        params = {}
        
        # Build params based on what's provided
        if compound_id:
            params['molecule_chembl_id'] = compound_id
        if target_id:
            params['target_chembl_id'] = target_id
        
        # If neither is provided, return empty
        if not params:
            logger.info("No params provided, returning empty list")
            return []
        
        # Add activity type filter if specified
        if activity_type:
            params['standard_type'] = activity_type
        
        # Add format and limit
        params['format'] = 'json'
        params['limit'] = 1000  # Get more results for target queries

        logger.info(f"ChEMBL API params: {params}")

        # Fetch data from ChEMBL
        data = await self._fetch_chembl_data('activity', params)
        logger.info(f"ChEMBL API returned: {type(data)}, keys: {list(data.keys()) if isinstance(data, dict) else 'not a dict'}")
        
        if data and 'activities' in data:
            logger.info(f"Found {len(data['activities'])} activities in response")
        else:
            logger.info(f"No activities found in response: {data}")

        # activities = []
    # ... rest of method with existing logic

        activities: List[dataClasses.ActivityData] = []

        if data and 'activities' in data:
            for act in data['activities']:
                # Only include activities with actual values
                if act.get('standard_value') is not None:
                    activities.append(dataClasses.ActivityData(
                        compound_id=act.get('molecule_chembl_id'),
                        target_id=act.get('target_chembl_id'),
                        activity_type=act.get('standard_type'),
                        activity_value=act.get('standard_value'),
                        activity_unit=act.get('standard_units'),
                        assay_id=act.get('assay_chembl_id'),
                        source='chembl',
                        confidence=act.get('data_validity_comment'),
                        publication_doi=act.get('document_chembl_id'),
                        publication_year=act.get('src_id')
                    ))

        return activities


    # async def _get_chembl_activities(self, compound_id: str = None, target_id: str = None, activity_type: str = None) -> List[dataClasses.ActivityData]:
    #     """Get activities from ChEMBL for either a compound or target"""
    #     params = {}
        
    #     # Build params based on what's provided
    #     if compound_id:
    #         params['molecule_chembl_id'] = compound_id
    #     if target_id:
    #         params['target_chembl_id'] = target_id
        
    #     # If neither is provided, return empty
    #     if not params:
    #         return []
        
    #     # Add activity type filter if specified
    #     if activity_type:
    #         params['standard_type'] = activity_type
        
    #     # Add format and limit
    #     params['format'] = 'json'
    #     params['limit'] = 100  # Reasonable limit for initial results

    #     # Fetch data from ChEMBL
    #     data = await self._fetch_chembl_data('activity', params)

    #     activities: List[dataClasses.ActivityData] = []

    #     if data and 'activities' in data:
    #         for act in data['activities']:
    #             activities.append(dataClasses.ActivityData(
    #                 compound_id=act.get('molecule_chembl_id'),
    #                 target_id=act.get('target_chembl_id'),
    #                 activity_type=act.get('standard_type'),
    #                 activity_value=act.get('standard_value'),
    #                 activity_unit=act.get('standard_units'),
    #                 assay_id=act.get('assay_chembl_id'),
    #                 source='chembl',
    #                 confidence=act.get('data_validity_comment'),
    #                 publication_doi=act.get('document_chembl_id'),
    #                 publication_year=act.get('src_id')
    #             ))

    #     return activities
    # def _get_bindingdb_activities(self, compound_name: str, target_name: str = None):
    #     """Fetch BindingDB activities using ligand name instead of numeric ID."""
    #     conn = self._get_connection()
    #     with conn.cursor() as cur:
    #         if target_name:
    #             cur.execute("""
    #                 SELECT ligand_name, target_name, ki_raw, ic50_raw, kd_raw
    #                 FROM bindingdb_core
    #                 WHERE ligand_name ILIKE %s AND target_name = %s
    #             """, (f"%{compound_name}%", target_name))
    #         else:
    #             cur.execute("""
    #                 SELECT ligand_name, target_name, ki_raw, ic50_raw, kd_raw
    #                 FROM bindingdb_core
    #                 WHERE ligand_name ILIKE %s
    #             """, (f"%{compound_name}%",))

    #         rows = cur.fetchall()

    #     activities = []
    #     for row in rows:
    #         activities.append({
    #             "ligand_name": row[0],
    #             "target_name": row[1],
    #             "ki": row[2],
    #             "ic50": row[3],
    #             "kd": row[4]
    #         })

    #     return activities
    def _get_bindingdb_activities(self, compound_name: str, target_name: str = None):
        conn = self._get_connection()  # psycopg2 sync connection
        activities = []

        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            query = """
                SELECT ligand_name, target_name, ki_raw, ic50_raw, kd_raw
                FROM bindingdb_core
                WHERE ligand_name = %s
            """
            cur.execute(query, (compound_name,))
            rows = cur.fetchall()

            for row in rows:
                activity = dataClasses.ActivityData(
                    compound_id=row['ligand_name'],
                    target_id=row['target_name'],
                    activity_type=None,           # or map if available
                    activity_value=row.get('ki_raw') or row.get('ic50_raw') or row.get('kd_raw'),
                    activity_unit=None,
                    assay_id=None,
                    source='bindingdb',
                    confidence=None,
                    publication_doi=None,
                    publication_year=None
                )
                activities.append(activity)

        return activities

    # def _get_bindingdb_activities(self, compound_name: str, target_name: str = None):
    #     conn = self._get_connection()
    #     with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
    #         if target_name:
    #             cur.execute("""
    #                 SELECT ligand_name, target_name, ki_raw, ic50_raw, kd_raw
    #                 FROM bindingdb_core
    #                 WHERE ligand_name ILIKE %s AND target_name = %s
    #             """, (f"%{compound_name}%", target_name))
    #         else:
    #             cur.execute("""
    #                 SELECT ligand_name, target_name, ki_raw, ic50_raw, kd_raw
    #                 FROM bindingdb_core
    #                 WHERE ligand_name ILIKE %s
    #             """, (f"%{compound_name}%",))

    #         rows = cur.fetchall()

    #     activities = []
    #     for row in rows:
    #         # row is now a dict
    #         activities.append({
    #             "ligand_name": row["ligand_name"],
    #             "target_name": row["target_name"],
    #             "ki": row["ki_raw"],
    #             "ic50": row["ic50_raw"],
    #             "kd": row["kd_raw"]
    #         })

    #     return activities

    

    # async def _get_bindingdb_activities(self, compound_id: str, target_id: str = None) -> List[dataClasses.ActivityData]:
    #     """Fetch activity data from local BindingDB (inside bindingdb_core schema)"""
    #     conn = await asyncpg.connect(self.db_config)

    #     query = """
    #         SELECT
    #             c.compound_id,
    #             t.target_id,
    #             a.activity_type,
    #             a.activity_value,
    #             a.activity_units,
    #             a.assay_id,
    #             'bindingdb' as source
    #         FROM bindingdb_core.activities a
    #         JOIN bindingdb_core.compounds c ON a.compound_id = c.id
    #         JOIN bindingdb_core.targets t   ON a.target_id = t.id
    #         WHERE c.compound_id ILIKE $1
    #         OR c.name ILIKE $1
    #     """
    #     params = [f"%{compound_id}%"]

    #     if target_id:
    #         query += " AND t.target_id ILIKE $2"
    #         params.append(f"%{target_id}%")

    #     rows = await conn.fetch(query, *params)
    #     await conn.close()

    #     return [
    #         dataClasses.ActivityData(
    #             compound_id=row["compound_id"],
    #             target_id=row["target_id"],
    #             activity_type=row["activity_type"],
    #             activity_value=row["activity_value"],
    #             activity_unit=row["activity_units"],
    #             assay_id=row["assay_id"],
    #             source=row["source"]
    #         )
    #         for row in rows
    #     ]
        # conn = await asyncpg.connect(self.db_dsn)

        # # Match activities by compound_id or name
        # rows = await conn.fetch("""
        #     SELECT compound_id, target_id, activity_type, activity_value, activity_unit, assay_id, source
        #     FROM bindingdb_activities
        #     WHERE compound_id ILIKE $1
        #        OR compound_name ILIKE $1
        # """, f"%{compound_id}%")

        # await conn.close()

        # return [
        #     dataClasses.ActivityData(
        #         compound_id=row["compound_id"],
        #         target_id=row["target_id"],
        #         activity_type=row["activity_type"],
        #         activity_value=row["activity_value"],
        #         activity_unit=row["activity_unit"],
        #         assay_id=row["assay_id"],
        #         source=row["source"]
        #     )
        #     for row in rows
        # ]

        # # """Get activities from BindingDB (mock implementation)"""
        # # # Implementation for BindingDB would go here
        # # return []
    
    # ...existing code...
    # async def filter_activities(self, target_id: str, activity_type: str, operator: str, value: float, unit: str):
    #     """Filter compound activities for a given target."""
    #     logger.info(f"filter_activities: {target_id}, {activity_type} {operator} {value} {unit}")
        
    #     query = """
    #         SELECT
    #             a.activity_id,
    #             a.standard_type,
    #             a.standard_relation,
    #             a.standard_value,
    #             a.standard_units,
    #             c.chembl_id,
    #             COALESCE(c.pref_name, 'Unknown') as compound_name,
    #             c.molregno
    #         FROM activities a
    #         JOIN assays s ON a.assay_id = s.assay_id
    #         JOIN target_dictionary t ON s.tid = t.tid
    #         JOIN compound_records r ON a.record_id = r.record_id
    #         JOIN molecule_dictionary c ON r.molregno = c.molregno
    #         WHERE t.chembl_id = %s
    #         AND a.standard_type ILIKE %s
    #         AND a.standard_value IS NOT NULL
    #     """

    #     params = [target_id, activity_type]

    #     if unit:
    #         query += " AND a.standard_units ILIKE %s"
    #         params.append(f"%{unit}%")

    #     query += f" AND a.standard_value {operator} %s"
    #     params.append(value)

    #     query += " ORDER BY a.standard_value ASC LIMIT 50"

    #     try:
    #         conn = self._get_connection()
    #         cursor = conn.cursor()
    #         cursor.execute(query, tuple(params))
    #         rows = cursor.fetchall()
    #         cursor.close()
    #         conn.close()
            
    #         logger.info(f"filter_activities found {len(rows)} compounds")
            
    #         if not rows:
    #             return {
    #                 "message": f"No compounds found for {target_id} with {activity_type} {operator} {value} {unit}",
    #                 "count": 0,
    #                 "compounds": []
    #             }
            
    #         compounds = []
    #         for row in rows:
    #             compound = {
    #                 "compound_id": row[5],
    #                 "compound_name": row[6] or f"Compound_{row[7]}",
    #                 "activity_type": row[1],
    #                 "relation": row[2] or "=",
    #                 "value": float(row[3]) if row[3] else None,
    #                 "unit": row[4] or unit,
    #                 "activity_id": row[0]
    #             }
    #             compounds.append(compound)
            
    #         result = {
    #             "message": f"Found {len(compounds)} compounds for {target_id} with {activity_type} {operator} {value} {unit}",
    #             "target_id": target_id,
    #             "filter_criteria": f"{activity_type} {operator} {value} {unit}",
    #             "count": len(compounds),
    #             "compounds": compounds[:25]  # Limit for LLM context
    #         }
            
    #         logger.info(f"filter_activities returning: {len(compounds)} compounds")
    #         logger.info(f"Sample compound: {compounds[0] if compounds else 'None'}")
            
    #         return result

    #     except Exception as e:
    #         logger.error(f"filter_activities error: {e}")
    #         return {
    #             "error": f"Database query failed: {str(e)}",
    #             "message": "Could not retrieve compound data",
    #             "count": 0,
    #             "compounds": []
    #         }



    async def filter_activities(self, target_id, activity_type, operator, value, unit="nM"):
        """Filter activities using ChEMBL API with retries and fallback"""
        try:
            # Normalize units to nM
            unit = unit.lower()
            if unit in ["µm", "um"]:
                value *= 1000
            elif unit == "mm":
                value *= 1_000_000

            # Map operator
            op_map = {"<": "lt", "<=": "lte", "=": "exact", ">=": "gte", ">": "gt"}
            op_suffix = op_map.get(operator, "lt")

            url = "https://www.ebi.ac.uk/chembl/api/data/activity"
            params = {
                "target_chembl_id": target_id,
                "standard_type": activity_type,
                f"standard_value__{op_suffix}": value,
                "standard_units": "nM",
                "format": "json",
                "limit": 100
            }

            # Retry loop
            for attempt in range(3):
                try:
                    timeout = aiohttp.ClientTimeout(total=20)
                    async with aiohttp.ClientSession(timeout=timeout) as session:
                        async with session.get(url, params=params) as response:
                            text = await response.text()
                            data = await response.json()
                            break  # success, exit retry loop
                except Exception as e:
                    logger.warning(f"Attempt {attempt+1} failed: {e}")
                    if attempt == 2:  # last try
                        raise
                    await asyncio.sleep(2 ** attempt + random.random())

            activities = data.get("activities", [])
            compounds = []
            for act in activities:
                compounds.append({
                    "chembl_id": act.get("molecule_chembl_id"),
                    "name": act.get("molecule_pref_name") or act.get("molecule_chembl_id"),
                    "value": act.get("standard_value"),
                    "unit": act.get("standard_units"),
                    "activity_type": act.get("standard_type")
                })

            return {
                "message": f"Found {len(compounds)} compounds for {target_id} ({activity_type} {operator} {value} nM)",
                "count": len(compounds),
                "compounds": compounds
            }

        except Exception as e:
            logger.error(f"ChEMBL API error: {e} → falling back to local DB query")
            # 🔄 fallback to local DB if available
            try:
                return await self.filter_activities_db(target_id, activity_type, operator, value, unit)
            except Exception as db_e:
                return {"error": str(db_e), "count": 0, "compounds": []}


# 2. Enhanced LLM formatting with stricter instructions
    async def format_final_response(self, prompt: str, tool_name: str, mcp_result) -> str:
        """Format the final response with strict data-only instructions"""
        
        # Check if we have actual data
        if isinstance(mcp_result, dict):
            if "compounds" in mcp_result and len(mcp_result["compounds"]) > 0:
                system_prompt = f"""You are a drug discovery assistant. You MUST present the provided compound data EXACTLY as given.

    CRITICAL RULES:
    1. ONLY use the compound data provided in the function result
    2. NEVER invent, fabricate, or hallucinate compound IDs or names
    3. If no compounds are found, state this clearly
    4. Present data in a clear table format
    5. Include the filter criteria in your response

    The user asked: "{prompt}"
    You have {mcp_result.get('count', 0)} compounds to present."""

                function_content = json.dumps(mcp_result, indent=2)
                
            else:
                system_prompt = """You are a drug discovery assistant. The database query returned no results. 
                Explain this clearly to the user and suggest they try different criteria."""
                function_content = json.dumps({"message": "No compounds found", "data": mcp_result})
        else:
            system_prompt = "Present the provided data clearly. Do not invent any information."
            function_content = json.dumps(mcp_result, default=str)

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                    {"role": "function", "name": tool_name, "content": function_content}
                ],
                temperature=0.1  # Lower temperature for more factual responses
            )
            return response.choices[0].message.content or "No response generated."
        except Exception as e:
            logger.error(f"LLM formatting error: {e}")
            return f"Data retrieved successfully but formatting failed. Raw data: {mcp_result}"



    async def handle_query(self, query: str):
        # Step 1: LLM parses intent
        response = await self.llm.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": query}],
            tools=self.mcp_client.get_tools()
        )
        msg = response.choices[0].message

        if msg.function_call:
            fn_name = msg.function_call.name
            fn_args = json.loads(msg.function_call.arguments)

            # Step 2: If target name given, resolve with search_targets
            if fn_name == "filter_activities" and "target_id" not in fn_args:
                search_res = await self.mcp_client.call_tool("search_targets", {"query": query})
                if search_res and "chembl_id" in search_res[0]:
                    fn_args["target_id"] = search_res[0]["chembl_id"]

            # Step 3: Call tool
            result = await self.mcp_client.call_tool(fn_name, **fn_args)
            return result

    def map_bindingdb_to_chembl(self, bindingdb_entry: dict) -> Optional[dict]:
        """
        Returns the best matching ChEMBL compound based on:
        chembl_id > pubchem_cid > inchi_key > smiles
        """
        conn = self._get_connection()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # 1. Try chembl_id exact match
        if bindingdb_entry.get('chembl_id'):
            cursor.execute("""
                SELECT chembl_id, inchi_key, smiles
                FROM compounds_res
                WHERE chembl_id = %s
            """, (bindingdb_entry['chembl_id'],))
            result = cursor.fetchone()
            if result:
                cursor.close()
                conn.close()
                return {'chembl_id': result['chembl_id'], 'match_level': 'chembl_id'}
        
        # # 2. Try pubchem_cid
        # if bindingdb_entry.get('pubchem_cid'):
        #     cursor.execute("""
        #         SELECT chembl_id, inchi_key, smiles
        #         FROM compounds_res
        #         WHERE pubchem_cid = %s
        #     """, (bindingdb_entry['pubchem_cid'],))
        #     result = cursor.fetchone()
        #     if result:
        #         cursor.close()
        #         conn.close()
        #         return {'chembl_id': result['chembl_id'], 'match_level': 'pubchem_cid'}
        
        # 3. Try inchi_key
        if bindingdb_entry.get('ligand_inchi_key'):
            cursor.execute("""
                SELECT chembl_id, inchi_key, smiles
                FROM compounds_res
                WHERE inchi_key = %s
            """, (bindingdb_entry['ligand_inchi_key'],))
            result = cursor.fetchone()
            if result:
                cursor.close()
                conn.close()
                return {'chembl_id': result['chembl_id'], 'match_level': 'inchi_key'}
        
        # 4. Try canonical SMILES (least reliable)
        if bindingdb_entry.get('ligand_smiles'):
            cursor.execute("""
                SELECT chembl_id, inchi_key, smiles
                FROM compounds_res
                WHERE smiles = %s
            """, (bindingdb_entry['ligand_smiles'],))
            result = cursor.fetchone()
            if result:
                cursor.close()
                conn.close()
                return {'chembl_id': result['chembl_id'], 'match_level': 'smiles'}
        
        cursor.close()
        conn.close()
        return None

    # async def perform_sar_analysis(self, compound_ids: List[str], target_id: str) -> Dict:
    #     """Perform Structure-Activity Relationship analysis"""
    #     # Generate cache key
    #     compound_series_hash = hashlib.md5(''.join(sorted(compound_ids)).encode()).hexdigest()
    #     # Check cache
    #     conn = self._get_connection()
    #     cursor = conn.cursor()
    #     cursor.execute('''
    #     SELECT results FROM sar_analysis
    #     WHERE compound_series_hash = ? AND target_id = ?
    #     ''', (compound_series_hash, target_id))
    #     cached_result = cursor.fetchone()
    #     if cached_result:
    #         conn.close()
    #         return json.loads(cached_result[0])
    #     # Perform analysis
    #     activities = []
    #     compounds_data = {}
    #     for compound_id in compound_ids:
    #         compound_activities = await self.get_compound_activities(compound_id, target_id)
    #         activities.extend(compound_activities)
    #         # Get compound structure data
    #         compounds_data[compound_id] = await self._get_compound_structure_data(compound_id)
    #         # Analyze structure-activity relationships
    #         sar_results = self._analyze_sar(compounds_data, activities)
    #         # Cache results
    #         cursor.execute('''
    #         INSERT INTO sar_analysis (compound_series_hash, target_id, analysis_type, results)
    #         VALUES (?, ?, ?, ?)
    #         ''', (compound_series_hash, target_id, 'full_sar', json.dumps(sar_results)))
    #         conn.commit()
    #         conn.close()
    #     return sar_results
    async def perform_sar_analysis(self, compound_ids: List[str], target_id: str) -> Dict:
        """Perform Structure-Activity Relationship analysis"""
        # Generate cache key
        compound_series_hash = hashlib.md5(''.join(sorted(compound_ids)).encode()).hexdigest()

        # Open DB connection once
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
            SELECT results FROM sar_analysis
            WHERE compound_series_hash = ? AND target_id = ?
            ''', (compound_series_hash, target_id))
            cached_result = cursor.fetchone()
            if cached_result:
                return json.loads(cached_result[0])

            # Fetch all activities and compound structures asynchronously
            activities = []
            compounds_data = {}
            for compound_id in compound_ids:
                compound_activities = await self.get_compound_activities(compound_id, target_id)
                activities.extend(compound_activities)

                # Ensure proper async HTTP session handling
                compounds_data[compound_id] = await self._get_compound_structure_data(compound_id)

            # Perform SAR analysis
            sar_results = self._analyze_sar(compounds_data, activities)

            # Cache results
            cursor.execute('''
            INSERT INTO sar_analysis (compound_series_hash, target_id, analysis_type, results)
            VALUES (?, ?, ?, ?)
            ''', (compound_series_hash, target_id, 'full_sar', json.dumps(sar_results)))
            conn.commit()
            return sar_results

        finally:
            conn.close()
    def _analyze_sar(self, compounds_data: Dict, activities: List[dataClasses.ActivityData]) -> Dict:
        """Analyze structure-activity relationships, including all activity types."""
        # Group activities by compound
        compound_activities = {}
        for activity in activities:
            compound_activities.setdefault(activity.compound_id, []).append(activity)

        # Calculate activity statistics for all types
        activity_stats = {}
        for compound_id, acts in compound_activities.items():
            activity_stats[compound_id] = {}
            for act_type in set(a.activity_type for a in acts):
                values = [float(a.activity_value) for a in acts if a.activity_type == act_type and a.activity_value]
                if values:
                    activity_stats[compound_id][act_type] = {
                        'mean': float(np.mean(values)),
                        'median': float(np.median(values)),
                        'min': float(np.min(values)),
                        'max': float(np.max(values)),
                        'count': len(values)
                    }

        # Identify structural patterns
        structural_patterns = self._identify_structural_patterns(compounds_data, activity_stats)

        return {
            'activity_statistics': activity_stats,
            'structural_patterns': structural_patterns,
            'compound_count': len(compounds_data),
            'activity_data_points': len(activities),
            'analysis_timestamp': datetime.now().isoformat()
        }
    # def _analyze_sar(self, compounds_data: Dict, activities: List[dataClasses.ActivityData]) -> Dict:
       
    #     """Analyze structure-activity relationships"""
    #     # Group activities by compound
    #     compound_activities = {}
    #     for activity in activities:
    #         if activity.compound_id not in compound_activities:
    #             compound_activities[activity.compound_id] = []
    #         compound_activities[activity.compound_id].append(activity)

    #     # Calculate activity statistics
    #     activity_stats = {}
    #     for compound_id, acts in compound_activities.items():
    #         ic50_values = [
    #             float(a.activity_value)
    #             for a in acts if a.activity_type == 'IC50' and a.activity_value
    #         ]
    #         if ic50_values:
    #             activity_stats[compound_id] = {
    #                 'mean_ic50': float(np.mean(ic50_values)),
    #                 'median_ic50': float(np.median(ic50_values)),
    #                 'min_ic50': float(np.min(ic50_values)),
    #                 'max_ic50': float(np.max(ic50_values)),
    #                 'activity_count': len(ic50_values),
    #             }

    #     # Identify structural patterns
    #     structural_patterns = self._identify_structural_patterns(compounds_data, activity_stats)

    #     return {
    #         'activity_statistics': activity_stats,
    #         'structural_patterns': structural_patterns,
    #         'compound_count': len(compounds_data),
    #         'activity_data_points': len(activities),
    #         'analysis_timestamp': datetime.now().isoformat()
    #     }

        # """Analyze structure-activity relationships"""
        # # Group activities by compound
        # compound_activities = {}
        # for activity in activities:
        #     if activity.compound_id not in compound_activities:
        #         compound_activities[activity.compound_id] = []
        #         compound_activities[activity.compound_id].append(activity)
        #         # Calculate activity statistics
        #         activity_stats = {}
        #         for compound_id, acts in compound_activities.items():
        #             ic50_values = [a.activity_value for a in acts if a.activity_type == 'IC50' and
        #             a.activity_value]
        #             if ic50_values:
        #                 activity_stats[compound_id] = {
        #                 'mean_ic50': np.mean(ic50_values),
        #                 'median_ic50': np.median(ic50_values),
        #                 'min_ic50': np.min(ic50_values),
        #                 'max_ic50': np.max(ic50_values),
        #                 'activity_count': len(ic50_values)
        #                 }
        #                 # Identify structural patterns
        #                 structural_patterns = self._identify_structural_patterns(compounds_data, activity_stats)
        #         return {
        #         'activity_statistics': activity_stats,
        #         'structural_patterns': structural_patterns,
        #         'compound_count': len(compounds_data),
        #         'activity_data_points': len(activities),
        #         'analysis_timestamp': datetime.now().isoformat()
        #         }
    # def _identify_structural_patterns(self, compounds_data: Dict, activity_stats: Dict) -> Dict:
    #     """Identify structural patterns associated with activity"""
    #     patterns = {
    #     'molecular_weight_correlation': None,
    #     'logp_correlation': None,
    #     'common_substructures': [],
    #     'activity_cliffs': []
    #     }
    #     # Analyze molecular weight vs activity correlation
    #     mw_activity_pairs = []
    #     for compound_id, compound in compounds_data.items():
    #         if compound_id in activity_stats and compound.get('molecular_weight'):
    #             mw_activity_pairs.append((
    #             compound['molecular_weight'],
    #             activity_stats[compound_id]['mean_ic50']
    #             ))
    #         if len(mw_activity_pairs) > 2:
    #             mw_values, activity_values = zip(*mw_activity_pairs)
    #             correlation = np.corrcoef(mw_values, activity_values)[0, 1]
    #             patterns['molecular_weight_correlation'] = correlation
    #             # Similar analysis for LogP
    #             logp_activity_pairs = []
    #             for compound_id, compound in compounds_data.items():
    #                 if compound_id in activity_stats and compound.get('logp'):
    #                     logp_activity_pairs.append((
    #                     compound['logp'],
    #                     activity_stats[compound_id]['mean_ic50']
    #                 ))
    #                 if len(logp_activity_pairs) > 2:
    #                     logp_values, activity_values = zip(*logp_activity_pairs)
    #                     correlation = np.corrcoef(logp_values, activity_values)[0, 1]
    #                     patterns['logp_correlation'] = correlation
    #             return patterns
    def _identify_structural_patterns(self, compounds_data: Dict, activity_stats: Dict) -> Dict:
        """Identify structural patterns associated with activity"""
        patterns = {
            'molecular_weight_correlation': None,
            'logp_correlation': None,
            'common_substructures': [],
            'activity_cliffs': []
        }

        # --- Molecular weight correlation ---
        mw_activity_pairs = []
        for compound_id, compound in compounds_data.items():
            if compound_id in activity_stats and compound.get('molecular_weight'):
                # Use any activity type with mean value
                stats = activity_stats[compound_id]
                activity_values = [v['mean'] for k, v in stats.items() if isinstance(v, dict) and 'mean' in v]
                if activity_values:
                    mw_activity_pairs.append((compound['molecular_weight'], np.mean(activity_values)))

        if len(mw_activity_pairs) > 2:
            mw_values, activity_values = zip(*mw_activity_pairs)
            patterns['molecular_weight_correlation'] = float(np.corrcoef(mw_values, activity_values)[0, 1])

        # --- LogP correlation ---
        logp_activity_pairs = []
        for compound_id, compound in compounds_data.items():
            if compound_id in activity_stats and compound.get('logp'):
                stats = activity_stats[compound_id]
                activity_values = [v['mean'] for k, v in stats.items() if isinstance(v, dict) and 'mean' in v]
                if activity_values:
                    logp_activity_pairs.append((compound['logp'], np.mean(activity_values)))

        if len(logp_activity_pairs) > 2:
            logp_values, activity_values = zip(*logp_activity_pairs)
            patterns['logp_correlation'] = float(np.corrcoef(logp_values, activity_values)[0, 1])

        # TODO: You can implement 'common_substructures' and 'activity_cliffs' here

        return patterns



    async def _get_compound_structure_data(self, compound_id: str) -> Dict:
        """Get compound structure and property data"""
        # Check local database first
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
        SELECT * FROM compounds WHERE chembl_id = ? OR bindingdb_id = ?
        ''', (compound_id, compound_id))
        result = cursor.fetchone()
        conn.close()
        if result:
            return {
            'chembl_id': result[1],
            'bindingdb_id': result[2],
            'inchi_key': result[3],
            'smiles': result[4],
            'molecular_weight': result[5],
            'logp': result[6],
            'hbd': result[7],
            'hba': result[8],
            'psa': result[9],
            'rotatable_bonds': result[10],
            'aromatic_rings': result[11]
            }
            # Fetch from APIs if not in database
        if compound_id.startswith('CHEMBL'):
                return await self._fetch_chembl_compound_data(compound_id)
        else:
                return await self._fetch_bindingdb_compound_data(compound_id)
    async def _fetch_chembl_compound_data(self, chembl_id: str) -> Dict:
        """Fetch compound data from ChEMBL"""
        data = await self._fetch_chembl_data(f'molecule/{chembl_id}')
        if 'molecule_properties' in data:
            props = data['molecule_properties']
            structures = data.get('molecule_structures', {})
            compound_data = {
            'chembl_id': chembl_id,
            'molecular_weight': props.get('mw_freebase'),
            'logp': props.get('alogp'),
            'hbd': props.get('hbd'),
            'hba': props.get('hba'),
            'psa': props.get('psa'),
            'rotatable_bonds': props.get('rtb'),
            'aromatic_rings': props.get('aromatic_rings'),
            'smiles': structures.get('canonical_smiles'),
            'inchi_key': structures.get('standard_inchi_key')
            }
            # Store in database
            self._store_compound_data(compound_data)
            return compound_data
        return {}
    async def _fetch_bindingdb_compound_data(self, bindingdb_id: str) -> Dict:
        """Fetch compound data from BindingDB (mock implementation)"""
        # Implementation would go here
        return {}
    def _store_compound_data(self, compound_data: Dict):
        """Store compound data in local PostgreSQL database"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO compounds_res (
                chembl_id, bindingdb_id, inchi_key, smiles,
                molecular_weight, logp, hbd, hba, psa,
                rotatable_bonds, aromatic_rings
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (inchi_key) DO UPDATE SET
                chembl_id = EXCLUDED.chembl_id,
                bindingdb_id = EXCLUDED.bindingdb_id,
                smiles = EXCLUDED.smiles,
                molecular_weight = EXCLUDED.molecular_weight,
                logp = EXCLUDED.logp,
                hbd = EXCLUDED.hbd,
                hba = EXCLUDED.hba,
                psa = EXCLUDED.psa,
                rotatable_bonds = EXCLUDED.rotatable_bonds,
                aromatic_rings = EXCLUDED.aromatic_rings
        ''', (
            compound_data.get('chembl_id'),
            compound_data.get('bindingdb_id'),
            compound_data.get('inchi_key'),
            compound_data.get('smiles'),
            compound_data.get('molecular_weight'),
            compound_data.get('logp'),
            compound_data.get('hbd'),
            compound_data.get('hba'),
            compound_data.get('psa'),
            compound_data.get('rotatable_bonds'),
            compound_data.get('aromatic_rings')
        ))

        conn.commit()
        conn.close()

    def _store_activity_data(self, activity: dataClasses.ActivityData):
        """Store activity data in activities_res"""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO activities_res (
                compound_id, target_id, activity_type, activity_value,
                activity_unit, assay_id, source, confidence,
                publication_doi, publication_year
            )
            VALUES (
                (SELECT id FROM compounds_res WHERE chembl_id = %s OR bindingdb_id = %s),
                (SELECT id FROM targets_res WHERE chembl_id = %s OR bindingdb_id = %s),
                %s, %s, %s, %s, %s, %s, %s, %s
            )
        ''', (
            activity.compound_id, activity.compound_id,
            activity.target_id, activity.target_id,
            activity.activity_type, activity.activity_value,
            activity.activity_unit, activity.assay_id,
            activity.source, activity.confidence,
            activity.publication_doi, activity.publication_year
        ))

        conn.commit()
        conn.close()

    async def main():
            """Main function to run the MCP server"""
            async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
                await app.run(
                read_stream,
                write_stream,
                InitializationOptions(
                server_name="drug-discovery-server",
                server_version="1.0.0",
                capabilities=app.get_capabilities(
                notification_options=None,
                experimental_capabilities=None,
                )
                )
            )
    if __name__ == "__main__": 
        asyncio.run(main())

