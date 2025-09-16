# #!/usr/bin/env python3
# """
# Fixed MCP Client for Drug Discovery Server
# """

# import asyncio
# import json
# import logging
# from typing import Dict, List, Any, Optional
# from mcp.client.stdio import stdio_client
# from mcp import StdioServerParameters

# logger = logging.getLogger(__name__)

# class DrugDiscoveryMCPClient:
#     """Client to interact with the Drug Discovery MCP Server"""
    
#     def __init__(self, server_cmd: str = "python server_main.py"):
#         self.server_cmd = server_cmd
#         self.session = None
#         self._client_ctx = None
#         self.available_tools = {}
    
#     async def connect(self):
#         """Connect to the MCP server"""
#         try:
#             # Parse command into parts
#             cmd_parts = self.server_cmd.split()
#             command = cmd_parts[0]
#             args = cmd_parts[1:] if len(cmd_parts) > 1 else []
            
#             # Create proper StdioServerParameters
#             server_params = StdioServerParameters(
#                 command=command,
#                 args=args
#             )
            
#             # Create stdio client connection
#             self._client_ctx = stdio_client(server=server_params)
#             read, write = await self._client_ctx.__aenter__()
            
#             # Import ClientSession here to avoid circular imports
#             from mcp import ClientSession
            
#             # Create session
#             self.session = ClientSession(read, write)
#             await self.session.initialize()
            
#             # Get available tools
#             tools_result = await self.session.list_tools()
#             self.available_tools = {
#                 tool.name: {
#                     'name': tool.name,
#                     'description': tool.description,
#                     'inputSchema': tool.inputSchema
#                 }
#                 for tool in tools_result.tools
#             }
            
#             logger.info(f"Connected to MCP server. Available tools: {list(self.available_tools.keys())}")
            
#         except Exception as e:
#             logger.error(f"Failed to connect to MCP server: {e}")
#             raise
    
#     async def search_compounds(self, query: str, source: str = "both", limit: int = 20) -> List[Dict]:
#         """Search for compounds"""
#         if not self.session:
#             raise RuntimeError("Not connected to MCP server")
        
#         try:
#             result = await self.session.call_tool("search_compounds", {
#                 "query": query,
#                 "source": source,
#                 "limit": limit
#             })
            
#             if result.content and result.content[0].text:
#                 return json.loads(result.content[0].text)
#             return []
            
#         except Exception as e:
#             logger.error(f"Error searching compounds: {e}")
#             return []
    
#     async def get_compound_activities(self, compound_id: str, target_id: Optional[str] = None) -> List[Dict]:
#         """Get bioactivity data for a compound"""
#         if not self.session:
#             raise RuntimeError("Not connected to MCP server")
        
#         try:
#             args = {"compound_id": compound_id}
#             if target_id:
#                 args["target_id"] = target_id
                
#             result = await self.session.call_tool("get_compound_activities", args)
            
#             if result.content and result.content[0].text:
#                 return json.loads(result.content[0].text)
#             return []
            
#         except Exception as e:
#             logger.error(f"Error getting compound activities: {e}")
#             return []
    
#     async def perform_sar_analysis(self, compound_ids: List[str], target_id: str) -> Dict:
#         """Perform Structure-Activity Relationship analysis"""
#         if not self.session:
#             raise RuntimeError("Not connected to MCP server")
        
#         try:
#             result = await self.session.call_tool("perform_sar_analysis", {
#                 "compound_ids": compound_ids,
#                 "target_id": target_id
#             })
            
#             if result.content and result.content[0].text:
#                 return json.loads(result.content[0].text)
#             return {}
            
#         except Exception as e:
#             logger.error(f"Error performing SAR analysis: {e}")
#             return {}
    
#     def get_available_tools(self) -> Dict[str, Dict]:
#         """Get list of available tools and their descriptions"""
#         return self.available_tools
    
#     async def close(self):
#         """Close the connection"""
#         if self._client_ctx:
#             await self._client_ctx.__aexit__(None, None, None)


# class DrugDiscoveryLLMInterface:
#     """High-level interface for LLM integration"""
    
#     def __init__(self, client: DrugDiscoveryMCPClient):
#         self.client = client
    
#     async def process_natural_language_query(self, query: str) -> Dict[str, Any]:
#         """
#         Process natural language queries and route to appropriate tools
#         """
#         query_lower = query.lower()
        
#         try:
#             # Route queries to appropriate tools based on keywords
#             if any(keyword in query_lower for keyword in ["search", "find compounds", "look for", "compounds"]):
#                 # Extract compound name (simple heuristic)
#                 potential_compound = self._extract_compound_name(query)
#                 if potential_compound:
#                     results = await self.client.search_compounds(potential_compound)
#                     return {
#                         "query_type": "compound_search",
#                         "query": query,
#                         "results": results,
#                         "summary": f"Found {len(results)} compounds matching '{potential_compound}'"
#                     }
            
#             elif any(keyword in query_lower for keyword in ["activity", "bioactivity", "ic50", "ki", "kd"]):
#                 # Extract compound ID
#                 compound_id = self._extract_compound_id(query)
#                 if compound_id:
#                     results = await self.client.get_compound_activities(compound_id)
#                     return {
#                         "query_type": "activity_data",
#                         "query": query,
#                         "results": results,
#                         "summary": f"Found {len(results)} activity records for {compound_id}"
#                     }
            
#             elif any(keyword in query_lower for keyword in ["sar", "structure-activity", "compare"]):
#                 return {
#                     "query_type": "sar_analysis",
#                     "query": query,
#                     "results": [],
#                     "summary": "SAR analysis requires compound IDs and target ID. Please specify them."
#                 }
            
#             else:
#                 # Default to compound search
#                 potential_compound = self._extract_compound_name(query)
#                 if potential_compound:
#                     results = await self.client.search_compounds(potential_compound)
#                     return {
#                         "query_type": "compound_search",
#                         "query": query,
#                         "results": results,
#                         "summary": f"Found {len(results)} compounds matching '{potential_compound}'"
#                     }
                
#                 return {
#                     "query_type": "unknown",
#                     "query": query,
#                     "results": [],
#                     "summary": "Could not understand the query. Available operations: search compounds, get activities, SAR analysis"
#                 }
                
#         except Exception as e:
#             return {
#                 "query_type": "error",
#                 "query": query,
#                 "results": [],
#                 "error": str(e),
#                 "summary": f"Error processing query: {str(e)}"
#             }
    
#     def _extract_compound_name(self, query: str) -> Optional[str]:
#         """Extract compound name from query (simple heuristic)"""
#         # Look for quoted strings first
#         import re
#         quoted_match = re.search(r'"([^"]+)"', query)
#         if quoted_match:
#             return quoted_match.group(1)
        
#         # Look for common compound names
#         common_compounds = [
#             "aspirin", "ibuprofen", "paracetamol", "acetaminophen", 
#             "morphine", "caffeine", "penicillin", "insulin", "prmt5"
#         ]
        
#         query_lower = query.lower()
#         for compound in common_compounds:
#             if compound in query_lower:
#                 return compound.title()
        
#         # Look for ChEMBL IDs
#         chembl_match = re.search(r'CHEMBL\d+', query.upper())
#         if chembl_match:
#             return chembl_match.group(0)
        
#         # Simple heuristic: take the last word that might be a compound name
#         words = query.split()
#         for word in reversed(words):
#             if len(word) > 2 and word.replace('-', '').replace('_', '').isalnum():
#                 return word.title()
        
#         return None
    
#     def _extract_compound_id(self, query: str) -> Optional[str]:
#         """Extract compound ID from query"""
#         import re
#         # Look for ChEMBL IDs
#         chembl_match = re.search(r'CHEMBL\d+', query.upper())
#         if chembl_match:
#             return chembl_match.group(0)
        
#         return None


# # Test function
# async def test_client():
#     """Test the MCP client connection"""
#     client = DrugDiscoveryMCPClient("python server_main.py")
    
#     try:
#         print("Connecting to MCP server...")
#         await client.connect()
#         print("Connected successfully!")
        
#         print("Available tools:", list(client.get_available_tools().keys()))
        
#         # Test compound search
#         print("\nTesting compound search...")
#         results = await client.search_compounds("aspirin", limit=3)
#         print(f"Found {len(results)} compounds")
#         for i, compound in enumerate(results):
#             print(f"{i+1}. {compound}")
        
#         # Test with LLM interface
#         print("\nTesting LLM interface...")
#         interface = DrugDiscoveryLLMInterface(client)
#         response = await interface.process_natural_language_query("search for aspirin compounds")
#         print(f"Response: {response}")
        
#     except Exception as e:
#         print(f"Error: {e}")
#     finally:
#         await client.close()

# if __name__ == "__main__":
#     asyncio.run(test_client())


# mcp_client.py
# mcp_client.py
# import asyncio
# from mcp.client.stdio import stdio_client, StdioServerParameters


# class DrugDiscoveryMCPClient:
#     def __init__(self, server_cmd="python", server_args=None):
#         if server_args is None:
#             server_args = ["server_main.py"]

#         # Store params for launching the MCP server
#         self._params = StdioServerParameters(command=server_cmd, args=server_args)
#         self._client_ctx = None
#         self.session = None

#     async def connect(self):
#         """Start the MCP server as subprocess and connect to it"""
#         self._client_ctx = stdio_client(self._params)
#         result = await self._client_ctx.__aenter__()

#         # Handle both tuple (new versions) and single object (old versions)
#         if isinstance(result, tuple):
#             self.session, self.protocol = result
#         else:
#             self.session = result
#             self.protocol = None

#         return self.session


#     async def close(self):
#         """Close the MCP connection and stop the server"""
#         if self._client_ctx:
#             await self._client_ctx.__aexit__(None, None, None)

#     def get_available_tools(self):
#         """List tools from the server (requires connection)"""
#         if not self.session:
#             return {}
#         return getattr(self.session, "tools", {})



# # mcp_client.py
# import logging
# from mcp.client.stdio import stdio_client
# from mcp import ClientSession, StdioServerParameters

# logger = logging.getLogger(__name__)

# class DrugDiscoveryMCPClient:
#     def __init__(self, command: str, args: list = None):
#         self.command = command
#         self.args = args or []
#         self.context = None
#         self.session = None

#     async def connect(self):
#         params = StdioServerParameters(command=self.command, args=self.args)
#         self.context = stdio_client(params)
#         read, write = await self.context.__aenter__()
#         self.session = await ClientSession(read, write).__aenter__()
#         await self.session.initialize()
#         logger.info("MCP client connected")

#     async def close(self):
#         if self.session:
#             await self.session.__aexit__(None, None, None)
#         if self.context:
#             await self.context.__aexit__(None, None, None)

#     async def list_tools(self):
#         return await self.session.list_tools()

#     async def run_tool(self, tool_name: str, arguments: dict):
#         result = await self.session.call_tool(tool_name, arguments)
#         return "\n".join(item.text if hasattr(item, "text") else str(item) for item in result)
#     def get_available_tools(self):
#         """List tools from the server (requires connection)"""
#         if not self.session:
#             return {}
#         return getattr(self.session, "tools", {})



# mcp_client.py
import json
import logging
from mcp.client.stdio import stdio_client
from mcp import ClientSession, StdioServerParameters

logger = logging.getLogger(__name__)

class DrugDiscoveryMCPClient:
    def __init__(self, command: str, args: list = None):
        self.command = command
        self.args = args or []
        self.context = None
        self.session = None

    async def connect(self):
        params = StdioServerParameters(command=self.command, args=self.args)
        self.context = stdio_client(params)
        read, write = await self.context.__aenter__()
        self.session = await ClientSession(read, write).__aenter__()
        await self.session.initialize()
        logger.info("MCP client connected")

    async def close(self):
        if self.session:
            await self.session.__aexit__(None, None, None)
        if self.context:
            await self.context.__aexit__(None, None, None)

    async def list_tools(self):
        return await self.session.list_tools()

    async def run_tool(self, tool_name: str, arguments: dict):
        # IMPORTANT: return raw list[TextContent] so callers can parse .text JSON
        return await self.session.call_tool(tool_name, arguments)
