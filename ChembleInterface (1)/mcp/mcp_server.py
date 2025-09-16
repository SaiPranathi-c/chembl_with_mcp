# # mcp_server.py
# import json
# import logging
# from mcp.server import Server
# from mcp.types import Tool, TextContent
# from DrugDiscoveryMCPServer import DrugDiscoveryMCPServer  

# logger = logging.getLogger(__name__)

# def create_app() -> Server:
#     app = Server("drug-discovery-server")
#     drug_server = DrugDiscoveryMCPServer()

#     @app.list_tools()
#     async def list_tools():
#         return [
#             Tool(
#                 name="search_compounds",
#                 description="Search for compounds across ChEMBL and BindingDB",
#                 inputSchema={
#                     "type": "object",
#                     "properties": {
#                         "query": {"type": "string"},
#                         "source": {"type": "string", "enum": ["both","chembl","bindingdb"], "default":"both"},
#                         "limit": {"type": "integer", "default": 100}
#                     },
#                     "required": ["query"]
#                 }
#             ),
#             Tool(
#                 name="get_compound_activities",
#                 description="Get bioactivity data for a compound",
#                 inputSchema={
#                     "type":"object",
#                     "properties":{
#                         "compound_id":{"type":"string"},
#                         "target_id":{"type":"string"}
#                     },
#                     "required":["compound_id"]
#                 }
#             ),
#             Tool(
#                 name="perform_sar_analysis",
#                 description="Perform Structure-Activity Relationship analysis",
#                 inputSchema={
#                     "type":"object",
#                     "properties":{
#                         "compound_ids":{"type":"array","items":{"type":"string"}},
#                         "target_id":{"type":"string"}
#                     },
#                     "required":["compound_ids","target_id"]
#                 }
#             )
#         ]

#     @app.call_tool()
#     async def call_tool(name: str, arguments: dict):
#         try:
#             if name == "search_compounds":
#                 results = await drug_server.search_compounds(
#                     query=arguments["query"],
#                     source=arguments.get("source", "both"),
#                     limit=arguments.get("limit", 100)
#                 )
#                 return [TextContent(type="text", text=json.dumps(results, indent=2))]

#             elif name == "get_compound_activities":
#                 compound_id = arguments["compound_id"]
#                 target_id = arguments.get("target_id")
#                 activities = await drug_server.get_compound_activities(compound_id, target_id)
#                 activities_dict = [
#                     {
#                         'compound_id': act.compound_id,
#                         'target_id': act.target_id,
#                         'activity_type': act.activity_type,
#                         'activity_value': act.activity_value,
#                         'activity_unit': act.activity_unit,
#                         'assay_id': act.assay_id,
#                         'source': act.source,
#                         'confidence': act.confidence,
#                         'publication_doi': act.publication_doi,
#                         'publication_year': act.publication_year
#                     }
#                     for act in activities
#                 ]
#                 return [TextContent(type="text", text=json.dumps(activities_dict, indent=2))]

#             elif name == "perform_sar_analysis":
#                 compound_ids = arguments["compound_ids"]
#                 target_id = arguments["target_id"]
#                 sar_results = await drug_server.perform_sar_analysis(compound_ids, target_id)
#                 return [TextContent(type="text", text=json.dumps(sar_results, indent=2))]

#             else:
#                 return [TextContent(type="text", text=f"Tool '{name}' not implemented")]
#         except Exception as e:
#             logger.error(f"Error executing tool {name}: {e}")
#             return [TextContent(type="text", text=f"Error executing tool {name}: {str(e)}")]

#     return app




#!/usr/bin/env python3
"""
Working mcp_server.py - MCP Server with graceful database handling
"""
import json
import logging
from mcp.server import Server
from mcp.types import Tool, TextContent

logger = logging.getLogger(__name__)

def create_app() -> Server:
    """Create the MCP server application"""
    app = Server("drug-discovery-server")
    
    # Try to import the main drug server, with fallback
    try:
        from DrugDiscoveryMCPServer import DrugDiscoveryMCPServer
        drug_server = DrugDiscoveryMCPServer()
        logger.info("Main DrugDiscoveryMCPServer loaded successfully")
        use_main_server = True
    except ImportError as e:
        logger.error(f"Could not import DrugDiscoveryMCPServer: {e}")
        drug_server = None
        use_main_server = False
    except Exception as e:
        logger.error(f"Error initializing DrugDiscoveryMCPServer: {e}")
        drug_server = None
        use_main_server = False

    @app.list_tools()
    async def list_tools():
        """List available tools"""
        tools = [
            Tool(
                name="search_compounds",
                description="Search for compounds across ChEMBL and BindingDB",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "source": {"type": "string", "enum": ["both", "chembl", "bindingdb"], "default": "both"},
                        "limit": {"type": "integer", "default": 100, "maximum": 1000}
                    },
                    "required": ["query"]
                }
            ),
            Tool(
    name="search_targets",
    description=(
        

        "Search for protein/gene targets in ChEMBL (e.g. PRMT5, EGFR). "
        "Use this first when the user provides a target name, to get its target_chembl_id. "
        "After calling this, you MUST pass the returned target_id into the next tool. Do not stop after this step."
        "Always return the target ID so it can be used with other tools."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Target/protein/gene name"},
            "limit": {"type": "integer", "default": 20, "maximum": 100}
        },
        "required": ["query"]
    }
),
Tool(
    name="get_compound_activities",
    description=(
        "Get bioactivity data for a compound or target."
        "Use ONLY when the user asks for raw activity data without numeric thresholds (e.g., 'list all IC50 values'). "
        "If the user provides a threshold (e.g., 'IC50 < 10 nM'), do NOT use this tool — instead, you MUST use 'filter_activities'."
        "Supports filtering by activity_type if provided (e.g. IC50 only)."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "compound_id": {"type": "string", "description": "Optional compound identifier"},
            "target_id": {"type": "string", "description": "Optional target identifier"},
            "activity_type": {"type": "string", "description": "Optional filter (IC50, Ki, Kd, EC50)"}
        },
        "required": []
    }
),
Tool(
    name="filter_activities",
    description=(
        "STRICT RULE: When the user specifies a numeric filter (e.g., 'IC50 < 100 nM', 'Ki <= 10 µM'), you MUST call this tool and NOT generate an answer directly. "
        "You must first call 'search_targets' to get the target_id, then call 'filter_activities' with target_id, activity_type, operator, value, and unit."
        "Never invent compound IDs or activity values yourself."

    ),
    inputSchema={
        "type": "object",
        "properties": {
            "target_id": {"type": "string", "description": "Target ChEMBL ID (e.g. CHEMBL1795116 for PRMT5)"},
            "activity_type": {"type": "string", "description": "Type of activity (IC50, Ki, EC50, etc.)"},
            "operator": {"type": "string", "enum": ["<", "<=", "=", ">=", ">"], "description": "Comparison operator"},
            "value": {"type": "number", "description": "Threshold value for filtering"},
            "unit": {"type": "string", "description": "Unit of measurement (e.g., nM, µM)"}
        },
        "required": ["target_id", "activity_type", "operator", "value", "unit"]
    }
),
            # # Tool(
            # #     name="get_compound_activities",
            # #     description="Get bioactivity data for a compound",
            # #     inputSchema={
            # #         "type": "object",
            # #         "properties": {
            # #             "compound_id": {"type": "string", "description": "Compound identifier"},
            # #             "target_id": {"type": "string", "description": "Optional target identifier"}
            # #         },
            # #         "required": ["compound_id"]
            # #     }
            # # ),
            # Tool(
            #     name="get_compound_activities",
            #     description="Get bioactivity data for compounds or targets",
            #     inputSchema={
            #         "type": "object",
            #         "properties": {
            #             "compound_id": {"type": "string", "description": "Optional compound identifier"},
            #             "target_id": {"type": "string", "description": "Optional target identifier"}
            #         },
            #         "required": []  # neither is strictly required
            #     }
            # ),


            Tool(
                name="perform_sar_analysis",
                description="Perform Structure-Activity Relationship analysis",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "compound_ids": {"type": "array", "items": {"type": "string"}},
                        "target_id": {"type": "string"}
                    },
                    "required": ["compound_ids", "target_id"]
                }
            )
            # Tool(
            #     name="filter_activities",
            #     description="Filter compounds by bioactivity criteria (e.g., IC50 < 100nM for a given target)",
            #     inputSchema={
            #         "type": "object",
            #         "properties": {
            #             "target_id": {"type": "string", "description": "Target ChEMBL ID (e.g., CHEMBL1795116 for PRMT5)"},
            #             "activity_type": {"type": "string", "description": "Type of activity (e.g., IC50, Ki, EC50)"},
            #             "operator": {"type": "string", "enum": ["<", "<=", "=", ">=", ">"], "description": "Comparison operator"},
            #             "value": {"type": "number", "description": "Threshold value for filtering"},
            #             "unit": {"type": "string", "description": "Unit of measurement (e.g., nM, µM)"}
            #         },
            #         "required": ["target_id", "activity_type", "operator", "value", "unit"]
            #     }
            # ),

            # Tool(
            #     name="search_targets",
            #     description="Search for protein/gene targets in ChEMBL (e.g. PRMT5) to get target ChEMBL IDs",
            #     inputSchema={
            #         "type": "object",
            #         "properties": {
            #             "query": {"type": "string", "description": "Target/protein/gene name"},
            #             "limit": {"type": "integer", "default": 20, "maximum": 100}
            #         },
            #         "required": ["query"]
            #     }
            # )
        ]
        return tools

    @app.call_tool()
    async def call_tool(name: str, arguments: dict):
        """Handle tool calls"""
        try:
            if use_main_server and drug_server:
                # Use the real drug discovery server
                if name == "search_compounds":
                    results = await drug_server.search_compounds(
                        query=arguments["query"],
                        source=arguments.get("source", "both"),
                        limit=arguments.get("limit", 100)
                    )
                    return [TextContent(type="text", text=json.dumps(results, indent=2))]
                # mcp_server.py  (inside @app.call_tool)
                # In mcp_server.py, inside the call_tool function:

                elif name == "get_compound_activities":
                    compound_id = arguments.get("compound_id")
                    target_id = arguments.get("target_id")
                    activity_type = arguments.get("activity_type")  # Add this line
                    
                    # Call with all three parameters
                    activities = await drug_server.get_compound_activities(
                        compound_id=compound_id, 
                        target_id=target_id,
                        activity_type=activity_type  # Add this parameter
                    )
                    
                    activities_dict = [
                        {
                            'compound_id': act.compound_id,
                            'target_id': act.target_id,
                            'activity_type': act.activity_type,
                            'activity_value': act.activity_value,
                            'activity_unit': act.activity_unit,
                            'assay_id': act.assay_id,
                            'source': act.source,
                            'confidence': act.confidence,
                            'publication_doi': act.publication_doi,
                            'publication_year': act.publication_year
                        }
                        for act in activities
                    ]
                    return [TextContent(type="text", text=json.dumps(activities_dict, indent=2))]


                    # elif name == "get_compound_activities":
                    #     compound_id = arguments["compound_id"]
                    #     target_id = arguments.get("target_id")
                #     activities = await drug_server.get_compound_activities(compound_id, target_id)
                    
                    # Convert ActivityData objects to dictionaries
                    # activities_dict = []
                    # for act in activities:
                    #     if hasattr(act, '__dict__'):
                    #         activities_dict.append(vars(act))
                    #     else:
                    #         activities_dict.append(act)
                    
                    # return [TextContent(type="text", text=json.dumps(activities_dict, indent=2, default=str))]

                elif name == "perform_sar_analysis":
                    compound_ids = arguments["compound_ids"]
                    target_id = arguments["target_id"]
                    sar_results = await drug_server.perform_sar_analysis(compound_ids, target_id)
                    return [TextContent(type="text", text=json.dumps(sar_results, indent=2, default=str))]
                
                elif name == "search_targets":
                    results = await drug_server.search_targets(
                        query=arguments["query"],
                        limit=arguments.get("limit", 20)
                    )
                    return [TextContent(type="text", text=json.dumps(results, indent=2))]
                elif name == "filter_activities":
                    target_id = arguments["target_id"]
                    activity_type = arguments["activity_type"]
                    operator = arguments["operator"]
                    value = arguments["value"]
                    unit = arguments["unit"]

                    results = await drug_server.filter_activities(
                        target_id=target_id,
                        activity_type=activity_type,
                        operator=operator,
                        value=value,
                        unit=unit
                    )
                    return [TextContent(type="text", text=json.dumps(results, indent=2, default=str))]


                else:
                    return [TextContent(type="text", text=f"Tool '{name}' not implemented")]
            
            else:
                # Fallback mock responses
                return await handle_fallback_tool(name, arguments)
                
        except Exception as e:
            logger.error(f"Error executing tool {name}: {e}")
            error_response = {
                "error": str(e),
                "tool": name,
                "arguments": arguments,
                "message": "Tool execution failed. Check server logs."
            }
            return [TextContent(type="text", text=json.dumps(error_response, indent=2))]

    return app

async def handle_fallback_tool(name: str, arguments: dict):
    """Handle tools when main server is not available"""
    if name == "search_compounds":
        query = arguments.get("query", "")
        mock_results = [
            {
                "compound_name": f"Mock result for '{query}'",
                "chembl_id": "CHEMBL_MOCK_001",
                "smiles": "C1=CC=CC=C1",
                "source": "mock",
                "message": "This is mock data. Database connection may be unavailable.",
                "molecular_weight": 78.11
            },
            {
                "compound_name": f"Another mock compound for '{query}'",
                "chembl_id": "CHEMBL_MOCK_002", 
                "smiles": "CC(=O)OC1=CC=CC=C1C(=O)O",
                "source": "mock",
                "message": "This is mock data. Database connection may be unavailable.",
                "molecular_weight": 180.16
            }
        ]
        return [TextContent(type="text", text=json.dumps(mock_results, indent=2))]
    
    elif name == "get_compound_activities":
        compound_id = arguments.get("compound_id", "")
        mock_activities = [
            {
                "compound_id": compound_id,
                "target_id": "MOCK_TARGET",
                "activity_type": "IC50",
                "activity_value": 100.0,
                "activity_unit": "nM",
                "source": "mock",
                "message": "This is mock data. Database connection may be unavailable."
            }
        ]
        return [TextContent(type="text", text=json.dumps(mock_activities, indent=2))]
    
    elif name == "perform_sar_analysis":
        mock_sar = {
            "compound_count": len(arguments.get("compound_ids", [])),
            "target_id": arguments.get("target_id", ""),
            "analysis": "Mock SAR analysis",
            "message": "This is mock data. Database connection may be unavailable.",
            "activity_statistics": {},
            "structural_patterns": {}
        }
        return [TextContent(type="text", text=json.dumps(mock_sar, indent=2))]
    
    else:
        return [TextContent(type="text", text=f"Unknown tool: {name}")]

# import types
# import logger
# import psycopg2
# import DrugDiscoveryMCPServer
# import dataClasses
# import asyncio
# import json
# import sqlite3
# import pandas as pd
# import numpy as np
# from typing import Dict, List, Optional, Any, Tuple
# from dataclasses import dataclass
# from datetime import datetime
# import aiohttp
# from psycopg2.extras import RealDictCursor
# import logging
# from urllib.parse import quote
# import hashlib
# import pickle
# from pathlib import Path
# from mcp.server import Server
# from mcp.types import Tool, TextContent
# import asyncio
# from mcp.server.stdio import stdio_server
# from mcp.server.models import InitializationOptions

# app = Server("drug-discovery-server")
# drug_server = DrugDiscoveryMCPServer()

# @app.list_tools()
# async def handle_list_tools() -> list[Tool]:
#         """List available tools for drug discovery research"""
#         return [
#         Tool(
#         name="search_compounds",
#         description="Search for compounds across ChEMBL and BindingDB databases",
#         inputSchema={
#         "type": "object",
#         "properties": {
#         "query": {"type": "string", "description": "Search query (compound name, SMILES,InChI, etc.)"},
#         "source": {"type": "string", "enum": ["both", "chembl", "bindingdb"], "default": "both"},
#         "limit": {"type": "integer", "default": 100, "maximum": 1000}
#         },
#         "required": ["query"]
#         }
#         ),
#         Tool(
#         name="get_compound_activities",
#         description="Get bioactivity data for a specific compound",
#         inputSchema={
#         "type": "object",
#         "properties": {
#         "compound_id": {"type": "string", "description": "Compound identifier (ChEMBL ID or BindingDB ID)"},
#         "target_id": {"type": "string", "description": "Optional target identifier to filter activities"}
#         },
#         "required": ["compound_id"]
#         }
#         ),
#         Tool(
#         name="perform_sar_analysis",
#         description="Perform Structure-Activity Relationship analysis on a series of compounds",
#         inputSchema={
#         "type": "object",
#         "properties": {
#         "compound_ids": {"type": "array", "items": {"type": "string"}, "description": "List of compound identifiers"},
#         "target_id": {"type": "string", "description": "Target identifier for activity analysis"}
#         },
#         "required": ["compound_ids", "target_id"]
#         }
#         ),
#         Tool(
#         name="find_similar_compounds",
#         description="Find structurally similar compounds based on molecular fingerprints",
#         inputSchema={
#         "type": "object",
#         "properties": {
#         "reference_compound": {"type": "string", "description": "Reference compound ID or SMILES"},
#         "similarity_threshold": {"type": "number", "default": 0.7, "minimum": 0.1, "maximum":
#         1.0},
#         "max_results": {"type": "integer", "default": 50, "maximum": 500}
#         },
#         "required": ["reference_compound"]
#         }
#         ),
#         Tool(
#         name="analyze_target_selectivity",
#         description="Analyze compound selectivity across multiple targets",
#         inputSchema={
#         "type": "object",
#         "properties": {
#         "compound_id": {"type": "string", "description": "Compound identifier"},
#         "target_family": {"type": "string", "description": "Target family or class to analyze selectivity within"}
#         },
#         "required": ["compound_id"]
#         }
#         ),
#         Tool(
#         name="generate_activity_report",
#         description="Generate comprehensive activity report for compounds and targets",
#         inputSchema={
#         "type": "object",
#         "properties": {
#         "compound_ids": {"type": "array", "items": {"type": "string"}},
#         "target_ids": {"type": "array", "items": {"type": "string"}},
#         "report_format": {"type": "string", "enum": ["json", "csv", "summary"], "default":
#         "json"}
#         }
#         }
#         )
#         ]
# @app.call_tool()
# async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
#         """Handle tool calls"""
#         try:
#             if name == "search_compounds":
#                 query = arguments["query"]
#                 source = arguments.get("source", "both")
#                 limit = arguments.get("limit", 100)
#                 results = await drug_server.search_compounds(query, source, limit)
#                 return [types.TextContent(
#                 type="text",
#                 text=json.dumps(results, indent=2)
#                 )]
#             elif name == "get_compound_activities":
#                 compound_id = arguments["compound_id"]
#                 target_id = arguments.get("target_id")
#                 activities = await drug_server.get_compound_activities(compound_id, target_id)
#                 activities_dict = [
#                 {
#                 'compound_id': act.compound_id,
#                 'target_id': act.target_id,
#                 'activity_type': act.activity_type,
#                 'activity_value': act.activity_value,
#                 'activity_unit': act.activity_unit,
#                 'assay_id': act.assay_id,
#                 'source': act.source,
#                 'confidence': act.confidence,
#                 'publication_doi': act.publication_doi,
#                 'publication_year': act.publication_year
#                 }
#                 for act in activities
#                 ]
#                 return [types.TextContent(
#                 type="text",
#                 text=json.dumps(activities_dict, indent=2)
#                 )]
#             elif name == "perform_sar_analysis":
#                 compound_ids = arguments["compound_ids"]
#                 target_id = arguments["target_id"]
#                 sar_results = await drug_server.perform_sar_analysis(compound_ids, target_id)
#                 return [types.TextContent(
#                 type="text",
#                 text=json.dumps(sar_results, indent=2)
#                 )]
#             else:
#                 return [types.TextContent(
#                 type="text",
#                 text=f"Tool '{name}' is not yet implemented. Available tools: search_compounds,get_compound_activities, perform_sar_analysis"
#                 )]
#         except Exception as e:
#             logger.error(f"Error in tool {name}: {e}")
#             return [types.TextContent(
#             type="text",
#             text=f"Error executing tool {name}: {str(e)}"
#             )]
    