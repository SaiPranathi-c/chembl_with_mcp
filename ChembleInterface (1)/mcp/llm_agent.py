import json, re, logging
from DrugDiscoveryMCPServer import DrugDiscoveryMCPServer
# #!/usr/bin/env python3
# """
# Fixed LLM Agent for Drug Discovery MCP Server
# """

# import os
# import asyncio
# import logging
# from typing import Optional
# from dotenv import load_dotenv

# # Load environment variables
# load_dotenv()

# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger("llm_agent")

# # Import the fixed MCP client
# from mcp_client import DrugDiscoveryMCPClient

# class LLMDrugDiscoveryAgent:
#     """Simple LLM agent that can process drug discovery queries"""
    
#     def __init__(self, mcp_client: DrugDiscoveryMCPClient, llm_provider: str = "openai"):
#         self.mcp_client = mcp_client
#         self.provider = llm_provider
        
#         if self.provider == "openai":
#             self.api_key = os.getenv("OPENAI_API_KEY")
#             if not self.api_key:
#                 logger.warning("OPENAI_API_KEY not set; falling back to 'basic'.")
#                 self.provider = "basic"
        
#         # Create the LLM interface for basic routing
#         self.llm_interface = mcp_client

#     async def process_query(self, prompt: str) -> str:
#         """Process a drug discovery query"""
#         if self.provider == "openai":
#             return await self._query_openai(prompt)
#         else:
#             return await self._basic_response(prompt)

#     async def _query_openai(self, prompt: str) -> str:
#         """Send a prompt to OpenAI ChatCompletion API with drug discovery context"""
#         try:
#             from openai import AsyncOpenAI
#             client = AsyncOpenAI(api_key=self.api_key)
            
#             # Enhanced system prompt for drug discovery
#             system_prompt = """You are an expert drug discovery research assistant with access to ChEMBL and BindingDB databases.

# You can help users with:
# 1. Searching for compounds by name, structure, or identifier
# 2. Finding bioactivity data (IC50, Ki, Kd values)
# 3. Analyzing structure-activity relationships
# 4. Comparing compound properties and activities

# Always provide scientific, accurate information and suggest follow-up analyses when relevant.
# """
            
#             messages = [
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": prompt}
#             ]
            
#             resp = await client.chat.completions.create(
#                 model="gpt-4o-mini",
#                 messages=messages,
#                 temperature=0.1,
#                 max_tokens=1000
#             )
            
#             openai_response = resp.choices[0].message.content
            
#             # Also process with MCP tools for actual data
#             mcp_response = await self.llm_interface.process_natural_language_query(prompt)
            
#             # Combine OpenAI's reasoning with MCP's data
#             if mcp_response.get('results'):
#                 combined_response = f"{openai_response}\n\n**Data from ChEMBL/BindingDB:**\n"
#                 combined_response += f"Query Type: {mcp_response['query_type']}\n"
#                 combined_response += f"Summary: {mcp_response['summary']}\n"
                
#                 if mcp_response['results']:
#                     combined_response += f"Results: Found {len(mcp_response['results'])} items\n"
#                     for i, item in enumerate(mcp_response['results'][:3], 1):
#                         combined_response += f"{i}. {item}\n"
                
#                 return combined_response
#             else:
#                 return openai_response
                
#         except Exception as e:
#             logger.error(f"OpenAI error: {e}")
#             return await self._basic_response(prompt)

#     async def _basic_response(self, prompt: str) -> str:
#         """Fallback using MCP tools without external LLM"""
#         try:
#             result = await self.llm_interface.process_natural_language_query(prompt)
            
#             response_parts = ["**Drug Discovery Query Results**"]
#             response_parts.append(f"Query: {result['query']}")
#             response_parts.append(f"Type: {result['query_type']}")
#             response_parts.append(f"Summary: {result['summary']}")
            
#             if result.get('error'):
#                 response_parts.append(f"Error: {result['error']}")
            
#             if result.get('results'):
#                 response_parts.append(f"\nResults ({len(result['results'])} found):")
#                 for i, item in enumerate(result['results'][:5], 1):
#                     if isinstance(item, dict):
#                         # Format compound results
#                         name = item.get('compound_name') or item.get('name') or item.get('chembl_id') or f"Compound {i}"
#                         response_parts.append(f"{i}. {name}")
#                         if item.get('chembl_id'):
#                             response_parts.append(f"   - ChEMBL ID: {item['chembl_id']}")
#                         if item.get('smiles'):
#                             smiles = item['smiles'][:50] + "..." if len(item['smiles']) > 50 else item['smiles']
#                             response_parts.append(f"   - SMILES: {smiles}")
#                         if item.get('molecular_weight'):
#                             response_parts.append(f"   - MW: {item['molecular_weight']}")
#                     else:
#                         response_parts.append(f"{i}. {item}")
                
#                 if len(result['results']) > 5:
#                     response_parts.append(f"... and {len(result['results']) - 5} more results")
            
#             return "\n".join(response_parts)
            
#         except Exception as e:
#             return f"Error processing query: {str(e)}"


# class InteractiveLLMSession:
#     """Interactive session for testing the LLM agent"""
    
#     def __init__(self, agent: LLMDrugDiscoveryAgent):
#         self.agent = agent

#     async def run(self):
#         print(f"🧬 Drug Discovery Agent ({self.agent.provider.upper()}) ready.")
#         print("Type 'help' for commands, 'quit' to exit.")
#         print("=" * 50)

#         while True:
#             try:
#                 user_input = input("\n🔬 You: ").strip()
                
#                 if not user_input:
#                     continue
                    
#                 if user_input.lower() in ("exit", "quit", "bye"):
#                     print("👋 Goodbye!")
#                     break
                    
#                 elif user_input.lower() == "help":
#                     self._show_help()
#                     continue
                
#                 print("🤖 Assistant: (processing...)")
#                 response = await self.agent.process_query(user_input)
#                 print(f"\n🤖 Assistant:\n{response}")
                
#             except KeyboardInterrupt:
#                 print("\n👋 Interrupted. Goodbye!")
#                 break
#             except Exception as e:
#                 logger.error(f"Interactive error: {e}")
#                 print(f"❌ Error: {e}")
    
#     def _show_help(self):
#         """Show help information"""
#         help_text = """
# 🆘 HELP - Drug Discovery Assistant

# EXAMPLE QUERIES:
# • "Search for compounds similar to aspirin"
# • "Find PRMT5 inhibitors"
# • "Get bioactivity data for CHEMBL25"
# • "What are kinase inhibitors?"
# • "Show me compounds with IC50 < 100nM"

# COMMANDS:
# • help - Show this help
# • quit/exit - Exit the session

# The assistant can search compounds, get bioactivity data, and provide drug discovery insights.
#         """
#         print(help_text)


# # async def demo():
# #     """Demo the drug discovery agent"""
# #     print("🚀 Starting Drug Discovery LLM Agent Demo")
    
# #     try:
# #         # Initialize MCP client
# #         print("🔗 Connecting to MCP server...")
# #         mcp_client = DrugDiscoveryMCPClient("python server_main.py")
# #         await mcp_client.connect()
# #         print("✅ Connected to MCP server")
        
# #         # Show available tools
# #         tools = mcp_client.get_available_tools()
# #         print("Available MCP tools:", list(tools.keys()))
        
# #         # Create LLM agent
# #         provider = os.getenv("LLM_PROVIDER", "basic")  # Use 'basic' as default
# #         agent = LLMDrugDiscoveryAgent(mcp_client, llm_provider=provider)
# #         print(f"🧠 LLM Agent initialized with provider: {agent.provider}")
        
# #         # Run some example queries
# #         example_queries = [
# #             "Search for PRMT5 inhibitors",
# #             "Find compounds similar to aspirin",
# #             "What are the most potent kinase inhibitors?"
# #         ]
        
# #         print("\n" + "="*60)
# #         print("RUNNING EXAMPLE QUERIES")
# #         print("="*60)
        
# #         for i, query in enumerate(example_queries, 1):
# #             print(f"\n[Example {i}] Query: {query}")
# #             print("-" * 40)
# #             try:
# #                 response = await agent.process_query(query)
# #                 print(f"Response:\n{response}")
# #             except Exception as e:
# #                 print(f"Error: {e}")
# #             print("-" * 40)
        
# #         # Start interactive session
# #         print(f"\n🎯 Starting interactive session...")
# #         session = InteractiveLLMSession(agent)
# #         await session.run()
        
# #     except Exception as e:
# #         print(f"❌ Demo failed: {e}")
# #         logger.error(f"Demo error: {e}")
# #     finally:
# #         if 'mcp_client' in locals():
# #             await mcp_client.close()

# async def demo():
#     """Demo the drug discovery agent"""
#     print("🚀 Starting Drug Discovery LLM Agent Demo")
    
#     try:
#         # Initialize MCP client (this will auto-spawn server_main.py)
#         print("🔗 Connecting to MCP server...")
#         mcp_client = DrugDiscoveryMCPClient("python", ["server_main.py"])
#         await mcp_client.connect()
#         print("✅ Connected to MCP server")
        
#         # Show available tools
#         tools = mcp_client.get_available_tools()
#         print("Available MCP tools:", list(tools.keys()))
        
#         # Create LLM agent
#         provider = os.getenv("LLM_PROVIDER", "basic")  # Use 'basic' as default
#         agent = LLMDrugDiscoveryAgent(mcp_client, llm_provider=provider)
#         print(f"🧠 LLM Agent initialized with provider: {agent.provider}")
        
#         # Example queries
#         example_queries = [
#             "Search for PRMT5 inhibitors",
#             "Find compounds similar to aspirin",
#             "What are the most potent kinase inhibitors?"
#         ]
        
#         print("\n" + "="*60)
#         print("RUNNING EXAMPLE QUERIES")
#         print("="*60)
        
#         for i, query in enumerate(example_queries, 1):
#             print(f"\n[Example {i}] Query: {query}")
#             print("-" * 40)
#             try:
#                 response = await agent.process_query(query)
#                 print(f"Response:\n{response}")
#             except Exception as e:
#                 print(f"Error: {e}")
#             print("-" * 40)
        
#         # Start interactive session
#         print(f"\n🎯 Starting interactive session...")
#         session = InteractiveLLMSession(agent)
#         await session.run()
        
#     except Exception as e:
#         print(f"❌ Demo failed: {e}")
#     finally:
#         if 'mcp_client' in locals():
#             await mcp_client.close()


# if __name__ == "__main__":
    
#     asyncio.run(demo())



# #!/usr/bin/env python3
# """
# Fixed LLM Agent for Drug Discovery MCP Server
# """

# llm_agent.py
# import os
# import asyncio
# import logging
# import json
# from dotenv import load_dotenv
# from mcp_client import DrugDiscoveryMCPClient
# from openai import AsyncOpenAI

# # Load environment variables
# load_dotenv()
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger("llm_agent")


# class LLMDrugDiscoveryAgent:
#     """LLM agent that can query OpenAI and dynamically call MCP tools"""

#     def __init__(self, mcp_client: DrugDiscoveryMCPClient, llm_provider: str = "openai"):
#         self.mcp_client = mcp_client
#         self.provider = llm_provider

#         if self.provider == "openai":
#             self.api_key = os.getenv("OPENAI_API_KEY")
#             if not self.api_key:
#                 logger.warning("OPENAI_API_KEY not set; falling back to 'basic'.")
#                 self.provider = "basic"
#             else:
#                 self.client = AsyncOpenAI(api_key=self.api_key)

#         self.functions = []  # Will be populated with MCP tools

#     async def load_tools(self):
#         """Fetch MCP tools and expose them as functions to the LLM"""
#         tools_raw = await self.mcp_client.list_tools()
#         logger.info(f"Tools available from MCP: {tools_raw}")

#         functions = []
#         if hasattr(tools_raw, "tools"):
#             tools = tools_raw.tools
#         elif isinstance(tools_raw, list):
#             tools = tools_raw
#         else:
#             tools = []

#         for tool in tools:
#             schema = getattr(tool, "inputSchema", None)
#             if isinstance(schema, dict):
#                 parameters = schema
#             else:
#                 parameters = {"type": "object", "properties": {}}

#             functions.append({
#                 "name": tool.name,
#                 "description": getattr(tool, "description", ""),
#                 "parameters": parameters
#             })

#         self.functions = functions
#         logger.info(f"Registered {len(functions)} tools with LLM.")

#     async def process_query(self, prompt: str) -> str:
#         """Process user query: let LLM choose tool → run tool → return final answer"""
#         if self.provider != "openai":
#             return "Only OpenAI provider supported for tool calling in this version."

#         try:
#             # Step 1. Ask LLM if it wants to call a function
#             system_prompt = """
# You are a drug discovery assistant connected to an MCP server.

# Available tools:
# 1. search_compounds(query, source, limit) → returns compound IDs and metadata.
# 2. get_compound_activities(compound_id, target_id) → returns IC50, Ki, EC50, etc.
# 3. perform_sar_analysis(compound_ids, target_id) → compares structure-activity relationships.

# Rules:
# - If a user asks about IC50 values, Ki, EC50, or activities:
#     * First call `search_compounds` to get compound IDs.
#     * Then call `get_compound_activities` for those compounds.
# - Always output structured tables (compound, chembl_id, IC50, units).
# - Summarize results if there are too many compounds.
# - If the query is vague, clarify before running expensive searches.
# """

#             response = await self.client.chat.completions.create(
#                     model="gpt-4o-mini",
#                     messages=[
#                         {"role": "system", "content": system_prompt},
#                         {"role": "user", "content": prompt}
#                     ],
#                     functions=self.functions,
#                     function_call="auto"
#                 )


#             message = response.choices[0].message
#             logger.info(f"LLM response: {message}")

#             if message.function_call:
#                 # Step 2. Extract tool + args
#                 tool_name = message.function_call.name
#                 tool_args = json.loads(message.function_call.arguments)

#                 logger.info(f"Calling MCP tool: {tool_name} with args {tool_args}")

#                 # Step 3. Call MCP server tool
#                 mcp_result = await self.mcp_client.run_tool(tool_name, tool_args)

#                 # Step 4. Send tool result back to LLM to format
#                 followup = await self.client.chat.completions.create(
#                     model="gpt-4o-mini",
#                     messages=[
#                         {"role": "system", "content": "You are a drug discovery assistant with access to MCP data."},
#                         {"role": "user", "content": prompt},
#                         {
#                             "role": "function",
#                             "name": tool_name,
#                             "content": json.dumps(mcp_result)
#                         }
#                     ]
#                 )

#                 return followup.choices[0].message.content
#             else:
#                 # If LLM just answers without tool
#                 return message.content or "No response from LLM."

#         except Exception as e:
#             logger.error(f"Error in process_query: {e}")
#             return f"Error: {e}"


# class InteractiveLLMSession:
#     """Interactive session for testing the agent"""

#     def __init__(self, agent: LLMDrugDiscoveryAgent):
#         self.agent = agent

#     async def run(self):
#         print(f"🧬 Drug Discovery Agent ({self.agent.provider.upper()}) ready.")
#         print("Type 'help' for commands, 'quit' to exit.")
#         print("=" * 50)

#         while True:
#             try:
#                 user_input = input("\n🔬 You: ").strip()
#                 if not user_input:
#                     continue
#                 if user_input.lower() in ("exit", "quit", "bye"):
#                     print("👋 Goodbye!")
#                     break
#                 if user_input.lower() == "help":
#                     self._show_help()
#                     continue

#                 print("🤖 Assistant: (processing...)")
#                 response = await self.agent.process_query(user_input)
#                 print(f"\n🤖 Assistant:\n{response}")

#             except KeyboardInterrupt:
#                 print("\n👋 Interrupted. Goodbye!")
#                 break
#             except Exception as e:
#                 logger.error(f"Interactive error: {e}")
#                 print(f"❌ Error: {e}")

#     def _show_help(self):
#         print("""
# 🆘 HELP - Drug Discovery Assistant

# EXAMPLE QUERIES:
# • "Search for compounds similar to aspirin"
# • "Find PRMT5 inhibitors"
# • "Get bioactivity data for CHEMBL25"
# • "Show compounds with IC50 < 100nM"

# COMMANDS:
# • help - Show this help
# • quit/exit - Exit session
# """)


# async def demo():
#     """Demo the drug discovery agent"""
#     print("🚀 Starting Drug Discovery LLM Agent Demo")
#     try:
#         print("🔗 Connecting to MCP server...")
#         mcp_client = DrugDiscoveryMCPClient("python", ["server_main.py"])
#         await mcp_client.connect()
#         print("✅ Connected to MCP server")

#         provider = os.getenv("LLM_PROVIDER", "openai")
#         agent = LLMDrugDiscoveryAgent(mcp_client, llm_provider=provider)
#         await agent.load_tools()
#         print(f"🧠 LLM Agent initialized with provider: {agent.provider}")

#         # Example queries
#         example_queries = [
#             "Search for PRMT5 inhibitors",
#             "Find compounds similar to aspirin",
#             "Provide me compounds for PRMT5 with IC50 values"
#         ]

#         print("\n" + "=" * 60)
#         print("RUNNING EXAMPLE QUERIES")
#         print("=" * 60)

#         for i, query in enumerate(example_queries, 1):
#             print(f"\n[Example {i}] Query: {query}")
#             print("-" * 40)
#             response = await agent.process_query(query)
#             print(f"Response:\n{response}")
#             print("-" * 40)

#         print("\n🎯 Starting interactive session...")
#         session = InteractiveLLMSession(agent)
#         await session.run()

#     except Exception as e:
#         print(f"❌ Demo failed: {e}")
#     finally:
#         if 'mcp_client' in locals():
#             await mcp_client.close()


# if __name__ == "__main__":
#     asyncio.run(demo())



# llm_agent.py
import os
import asyncio
import logging
import json
from click import prompt
from dotenv import load_dotenv
from mcp_client import DrugDiscoveryMCPClient
from openai import AsyncOpenAI

# Load env vars
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("llm_agent")


class LLMDrugDiscoveryAgent:
    """LLM agent that can query OpenAI and dynamically call MCP tools"""

    def __init__(self, mcp_client: DrugDiscoveryMCPClient, llm_provider: str = "openai"):
        self.mcp_client = mcp_client
        self.provider = llm_provider

        if self.provider == "openai":
            self.api_key = os.getenv("OPENAI_API_KEY")
            if not self.api_key:
                logger.warning("OPENAI_API_KEY not set; falling back to 'basic'.")
                self.provider = "basic"
            else:
                self.client = AsyncOpenAI(api_key=self.api_key)

        self.functions = []  # Populated from MCP

    async def load_tools(self):
        """Fetch MCP tools and expose them as functions to the LLM"""
        tools_raw = await self.mcp_client.list_tools()
        logger.info(f"Tools available from MCP: {tools_raw}")

        functions = []
        if hasattr(tools_raw, "tools"):
            tools = tools_raw.tools
        elif isinstance(tools_raw, list):
            tools = tools_raw
        else:
            tools = []

        for tool in tools:
            schema = getattr(tool, "inputSchema", None)
            if isinstance(schema, dict):
                parameters = schema
            else:
                parameters = {"type": "object", "properties": {}}

            functions.append({
                "name": tool.name,
                "description": getattr(tool, "description", ""),
                "parameters": parameters
            })

        self.functions = functions
        logger.info(f"Registered {len(functions)} tools with LLM.")


    # async def process_query(self, prompt: str) -> str:
    #     """Process user query: get targets → fetch IC50 activities → return formatted answer."""
    #     if self.provider != "openai":
    #         return "Only OpenAI provider supported for tool calling in this version."

    #     try:
    #         # Step 1: Ask LLM for initial intent / tool call
    #         response = await self.client.chat.completions.create(
    #             model="gpt-4o-mini",
    #             messages=[
    #                 {"role": "system", "content": "You are a drug discovery assistant with access to ChEMBL and BindingDB tools. Use the provided tools when helpful."},
    #                 {"role": "user", "content": prompt}
    #             ],
    #             functions=self.functions,
    #             function_call="auto"
    #         )

    #         message = response.choices[0].message
    #         logger.info(f"LLM response: {message}")

    #         # If LLM suggested a function call, use it
    #         if message.function_call:
    #             tool_name = message.function_call.name
    #             tool_args = json.loads(message.function_call.arguments)

    #             logger.info(f"Calling MCP tool: {tool_name} with args {tool_args}")
    #             mcp_result = await self.mcp_client.run_tool(tool_name, tool_args)

    #             # ----- AUTO MULTI-STEP CHAINING -----
    #             targets = []
    #             # Extract target list from search_targets
    #             if tool_name == "search_targets":
    #                 try:
    #                     for item in mcp_result:
    #                         if hasattr(item, "text"):
    #                             targets.extend(json.loads(item.text))
    #                 except Exception as e:
    #                     logger.error(f"Error parsing targets: {e}")

    #                 # If targets exist, automatically fetch IC50 activities for the first target
    #                 if targets:
    #                     target_id = targets[0].get("target_chembl_id")
    #                     if target_id:
    #                         logger.info(f"Chaining into filter_activities for target {target_id}")
    #                         mcp_result = await self.mcp_client.run_tool(
    #                             "filter_activities",
    #                             {
    #                                 "target_id": target_id,
    #                                 "activity_type": "IC50",
    #                                 "operator": "<=",
    #                                 "value": 1000,  # 1 µM cutoff
    #                                 "unit": "nM"
    #                             }
    #                         )
    #                         tool_name = "filter_activities"
    #             logger.info(f"Entering followup with tool {tool_name} and result {mcp_result}")
    #             # Step 2: Send results back to LLM for reasoning / formatting
    #             followup = await self.client.chat.completions.create(
    #                 model="gpt-4o-mini",
    #                 messages=[
    #                     {"role": "system", "content": "You are a drug discovery assistant with access to MCP data. Always present structured scientific answers (compound IDs, names, IC50/EC50 values, etc.)."},
    #                     {"role": "user", "content": prompt},
    #                     {"role": "function", "name": tool_name, "content": json.dumps(mcp_result, default=str)}
    #                 ]
    #             )

    #             return followup.choices[0].message.content or "No response from LLM."

    #         else:
    #             # If no tool call, just return LLM response
    #             return message.content or "No response from LLM."

    #     except Exception as e:
    #         logger.error(f"Error in process_query: {e}")
    #         return f"Error: {e}"
    async def process_query(self, prompt: str) -> str:
        """Process user query with smart conditional chaining"""
        if self.provider != "openai":
            return "Only OpenAI provider supported for tool calling in this version."

        try:
            # --- Step 1: Ask LLM for initial intent / tool call ---
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a drug discovery assistant with access to ChEMBL and BindingDB tools. "
                                "Use the provided tools when helpful."
                    },
                    {"role": "user", "content": prompt}
                ],
                functions=self.functions,
                function_call="auto"
            )

            message = response.choices[0].message
            logger.info(f"LLM response: {message}")

            # --- Step 2: Handle tool call ---
            if message.function_call:
                tool_name = message.function_call.name
                tool_args = json.loads(message.function_call.arguments)
                logger.info(f"Calling MCP tool: {tool_name} with args {tool_args}")
                mcp_result = await self.mcp_client.run_tool(tool_name, tool_args)
                logger.info(f"=== INITIAL MCP RESULT ===")
                # --- SMART CONDITIONAL CHAINING ---
                if tool_name == "search_targets":
                    if self.should_chain_after_target_search(prompt):
                        targets = self.extract_targets_from_result(mcp_result)
                        if targets:
                            target_id = targets[0].get("target_chembl_id")
                            if target_id:
                                logger.info(f"Chaining into activity pipeline for target {target_id}")
                                chain_result = await self.execute_activity_chain(prompt, target_id)
                                logger.info(f"=== CHAIN RESULT ===")
                                logger.info(f"Chain result: {chain_result}")
                                if chain_result:
                                    mcp_result = chain_result["result"]
                                    tool_name = chain_result["tool_name"]
                logger.info(f"=== SENDING TO LLM FOR FORMATTING ===")
                logger.info(f"Final tool_name: {tool_name}")
                logger.info(f"Final mcp_result type: {type(mcp_result)}")
                logger.info(f"Final mcp_result: {mcp_result}")
                # --- Step 3: Send results back to LLM for formatting ---
                followup = await self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a drug discovery assistant. "
                                    "Present MCP data clearly (tables, lists). "
                                    "Do not fabricate compound data."
                        },
                        {"role": "user", "content": prompt},
                        {"role": "function", "name": tool_name, "content": json.dumps(mcp_result, default=str)}
                    ]
                )
                
                logger.info(f"=== FINAL LLM RESPONSE ===")
                # logger.info(f"Final response: {final_response}")
                return followup.choices[0].message.content or "No response from LLM."

            else:
                return message.content or "No response from LLM."

        except Exception as e:
            logger.error(f"Error in process_query: {e}")
            return f"Error processing query: {e}"


    async def execute_activity_chain(self, prompt: str, target_id: str) -> dict:
        threshold_match = re.search(r"(below|less\s+than|under|<)\s*([\d\.]+)\s*(nM|µM|uM|mM)?", prompt, re.IGNORECASE)
        activity_match = re.search(r"(IC50|Ki|Kd|EC50)", prompt, re.IGNORECASE)
        activity_type = activity_match.group(1).upper() if activity_match else "IC50"
        
        try:
            if threshold_match:
                groups = threshold_match.groups()
                operator = "<"
                value = float(groups[1])
                unit = groups[2] or "nM"
                
                # CALL THROUGH MCP CLIENT
                result = await self.mcp_client.run_tool("filter_activities", {
                    "target_id": target_id,
                    "activity_type": activity_type,
                    "operator": operator,
                    "value": value,
                    "unit": unit
                })
                return {"result": result, "tool_name": "filter_activities"}
            else:
                # CALL THROUGH MCP CLIENT
                logger.info(f"Executing get_compound_activities with activity_type: {activity_type}")
                result = await self.mcp_client.run_tool("get_compound_activities", {
                    "target_id": target_id,
                    "activity_type": activity_type or "IC50"
                })
                return {"result": result, "tool_name": "get_compound_activities"}
                
        except Exception as e:
            logger.error(f"execute_activity_chain error: {e}")
            return None

    def should_chain_after_target_search(self, prompt: str) -> bool:
        """Determine if we should chain to activity tools after target search"""
        prompt_lower = prompt.lower()
        
        # Keywords that indicate user wants compound/activity data
        compound_keywords = [
            'compounds', 'compound', 'molecules', 'molecule', 'drugs', 'drug',
            'inhibitors', 'inhibitor', 'ligands', 'ligand', 'chemical', 'chemicals'
        ]
        
        activity_keywords = [
            'ic50', 'ki', 'kd', 'ec50', 'activity', 'activities', 'bioactivity',
            'potency', 'binding', 'affinity', 'values', 'data'
        ]
        
        action_keywords = [
            'list', 'show', 'get', 'find', 'search', 'provide', 'give me',
            'what are', 'which', 'how many'
        ]
        
        # Check if user is asking for compound/activity information
        has_compound_intent = any(keyword in prompt_lower for keyword in compound_keywords)
        has_activity_intent = any(keyword in prompt_lower for keyword in activity_keywords)
        has_action_intent = any(keyword in prompt_lower for keyword in action_keywords)
        
        # Keywords that indicate user only wants target information
        target_only_keywords = [
            'what is', 'tell me about', 'describe', 'information about',
            'target only', 'protein info', 'gene info'
        ]
        
        has_target_only_intent = any(keyword in prompt_lower for keyword in target_only_keywords)
        
        # Decision logic
        should_chain = (has_compound_intent or has_activity_intent) and has_action_intent and not has_target_only_intent
        
        logger.info(f"Chain decision - Compound: {has_compound_intent}, Activity: {has_activity_intent}, Action: {has_action_intent}, Target-only: {has_target_only_intent} -> Chain: {should_chain}")
        
        return should_chain

    def extract_targets_from_result(self, mcp_result):
        """Helper to safely extract target list from MCP CallToolResult"""
        logger.info(f"=== EXTRACT_TARGETS_DEBUG ===")
        logger.info(f"mcp_result type: {type(mcp_result)}")
        logger.info(f"mcp_result: {mcp_result}")
        if not mcp_result:
            return []

        try:
            # 1. Handle MCP response object types
            data = None
            if hasattr(mcp_result, "content"):  # CallToolResult usually has .content
                data = mcp_result.content
            elif hasattr(mcp_result, "result"):
                data = mcp_result.result
            else:
                data = mcp_result

            # 2. Handle TextContent case
            if isinstance(data, list) and len(data) > 0:
                # Some MCP clients wrap JSON as a list of TextContent objects
                if hasattr(data[0], "text"):
                    data = data[0].text

            # 3. If it's a string, try JSON parse
            if isinstance(data, str):
                try:
                    data = json.loads(data)
                    logger.info(f"JSON parsed data: {data}")
                except Exception:
                    logger.warning(f"extract_targets_from_result: got raw string, not JSON: {data}")
                    return []

            # 4. Extract targets
            if isinstance(data, dict) and "targets" in data:
                logger.info(f"Found targets in dict: {len(data['targets'])} targets")
                return data["targets"]
            if isinstance(data, list):
                logger.info(f"Data is list with {len(data)} items")
                return data
            logger.warning(f"Could not extract targets from data type: {type(data)}")
            return []
        
        except Exception as e:
            logger.error(f"extract_targets_from_result failed: {e}")
            return []


    # async def execute_activity_chain(self, prompt: str, target_id: str) -> dict:
    #     """Execute the appropriate activity tool based on prompt analysis"""
    #     logger.info(f"=== EXECUTE_ACTIVITY_CHAIN DEBUG START ===")
    #     logger.info(f"Prompt: {prompt}")
    #     logger.info(f"Target ID: {target_id}")
    #     # Check for threshold patterns
    #     threshold_patterns = [
    #         r"(IC50|Ki|Kd|EC50)\s*(<|<=|=|>=|>)\s*([\d\.]+)\s*(nM|µM|uM|mM)?",
    #         r"(below|less\s+than|under|<)\s*([\d\.]+)\s*(nM|µM|uM|mM)?",
    #         r"(values?|data)?\s*(below|less\s+than|under|<)\s*([\d\.]+)\s*(nM|µM|uM|mM)?"
    #     ]
        
    #     threshold_match = None
    #     for pattern in threshold_patterns:
    #         match = re.search(pattern, prompt, re.IGNORECASE)
    #         if match:
    #             threshold_match = match
    #             break
        
    #     # Detect activity type
    #     activity_match = re.search(r"(IC50|Ki|Kd|EC50)", prompt, re.IGNORECASE)
    #     activity_type = activity_match.group(1).upper() if activity_match else None
        
    #     try:
    #         if threshold_match:
    #             # Use filter_activities for threshold queries
    #             if len(threshold_match.groups()) >= 3:
    #                 operator = threshold_match.group(1) if threshold_match.group(1) in ['<', '<=', '=', '>=', '>'] else '<'
    #                 value = float(next(g for g in threshold_match.groups()[1:] if g and g.replace('.','').isdigit()))
    #                 unit = next((g for g in threshold_match.groups() if g and g.lower() in ['nm', 'µm', 'um', 'mm']), 'nM')
                    
    #                 logger.info(f"Executing filter_activities: {activity_type or 'IC50'} {operator} {value} {unit}")
                    
    #                 result = await self.mcp_client.run_tool("filter_activities", {
    #                     "target_id": target_id,
    #                     "activity_type": activity_type or "IC50",
    #                     "operator": operator,
    #                     "value": value,
    #                     "unit": unit
    #                 })
    #                 logger.info(f"=== FILTER_ACTIVITIES RESULT ===")
    #                 logger.info(f"Result type: {type(result)}")
    #                 logger.info(f"Result: {result}")
    #                 return {"result": result, "tool_name": "filter_activities"}
            
    #         else:
    #             # Use get_compound_activities for general activity queries
    #             logger.info(f"Executing get_compound_activities with activity_type: {activity_type}")
                
    #             result = await self.mcp_client.run_tool("get_compound_activities", {
    #                 "target_id": target_id,
    #                 "activity_type": activity_type
    #             })
                
    #             return {"result": result, "tool_name": "get_compound_activities"}
                
    #     except Exception as e:
    #         logger.error(f"Error in activity chain: {e}")
    #         return None

# Updated pipeline detection for reference
    def detect_pipeline_smart(prompt: str) -> list:
        """Smart pipeline detection that only chains when necessary"""
        prompt_lower = prompt.lower()
        
        # Check if user wants target info only
        target_only_patterns = [
            r"what\s+is\s+\w+",
            r"tell\s+me\s+about\s+\w+", 
            r"describe\s+\w+",
            r"information\s+about\s+\w+"
        ]
        
        is_target_only = any(re.search(pattern, prompt_lower) for pattern in target_only_patterns)
        
        if is_target_only:
            return ["search_targets"]  # Stop here
        
        # Check for compound/activity requests
        has_compound_request = any(word in prompt_lower for word in ['compounds', 'molecules', 'drugs', 'inhibitors'])
        has_activity_request = any(word in prompt_lower for word in ['ic50', 'ki', 'kd', 'ec50', 'activity'])
        
        if has_compound_request or has_activity_request:
            # Check for thresholds
            has_threshold = bool(re.search(r"(ic50|ki|kd|ec50)\s*(<|<=|=|>=|>)\s*\d+", prompt_lower))
            has_activity_type = bool(re.search(r"(ic50|ki|kd|ec50)", prompt_lower))

            if has_threshold:
                return ["search_targets", "filter_activities"]
            elif has_activity_type:
                return ["search_targets", "get_compound_activities"]
        
        # Default: just search targets
        return ["search_targets"]
    
    # async def process_query(self, prompt: str) -> str:
    #     """Process user query: let LLM choose tool → run tool → return final answer"""
    #     if self.provider != "openai":
    #         return "Only OpenAI provider supported for tool calling in this version."

    #     try:
    #         # Step 1. Ask LLM how to respond / whether to call tools
    #         response = await self.client.chat.completions.create(
    #             model="gpt-4o-mini",
    #             messages=[
    #                 {
    #                     "role": "system",
    #                     "content": (
    #                         "You are a drug discovery assistant with access to ChEMBL and BindingDB tools.\n"
    #                         "USE TOOLS as follows:\n"
    #                         "- If query is about a compound name → use `search_compounds`.\n"
    #                         "- If query is about a protein/target (e.g. PRMT5, EGFR) → first call `search_targets` "
    #                         "to get its ChEMBL ID, then use `get_compound_activities` with that target ID.\n"
    #                         "- If multiple targets are found → return top few and ask user to refine.\n"
    #                         "- For IC50/Ki/bioactivity data → always use `get_compound_activities` after resolving target.\n"
    #                     )
    #                 },
    #                 {"role": "user", "content": prompt}
    #             ],
    #             functions=self.functions,
    #             function_call="auto"
    #         )

    #         message = response.choices[0].message
    #         logger.info(f"LLM response: {message}")

    #         if message.function_call:
    #             # Step 2. Extract tool + args
    #             tool_name = message.function_call.name
    #             tool_args = json.loads(message.function_call.arguments)

    #             logger.info(f"Calling MCP tool: {tool_name} with args {tool_args}")

    #             # Step 3. Call MCP tool
    #             mcp_result = await self.mcp_client.run_tool(tool_name, tool_args)

    #             # Step 4. Send tool result back to LLM
    #             followup = await self.client.chat.completions.create(
    #                 model="gpt-4o-mini",
    #                 messages=[
    #                     {"role": "system", "content": "You are a drug discovery assistant with access to MCP data."},
    #                     {"role": "user", "content": prompt},
    #                     {
    #                         "role": "function",
    #                         "name": tool_name,
    #                         "content": json.dumps(mcp_result)
    #                     }
    #                 ]
    #             )

    #             return followup.choices[0].message.content
    #         else:
    #             return message.content or "No response from LLM."

    #     except Exception as e:
    #         logger.error(f"Error in process_query: {e}")
    #         return f"Error: {e}"


class InteractiveLLMSession:
    def __init__(self, agent: LLMDrugDiscoveryAgent):
        self.agent = agent

    async def run(self):
        print(f"🧬 Drug Discovery Agent ({self.agent.provider.upper()}) ready.")
        print("Type 'help' for commands, 'quit' to exit.")
        print("=" * 50)

        while True:
            try:
                user_input = input("\n🔬 You: ").strip()
                if not user_input:
                    continue
                if user_input.lower() in ("exit", "quit", "bye"):
                    print("👋 Goodbye!")
                    break
                if user_input.lower() == "help":
                    self._show_help()
                    continue

                print("🤖 Assistant: (processing...)")
                response = await self.agent.process_query(user_input)
                print(f"\n🤖 Assistant:\n{response}")

            except KeyboardInterrupt:
                print("\n👋 Interrupted. Goodbye!")
                break
            except Exception as e:
                logger.error(f"Interactive error: {e}")
                print(f"❌ Error: {e}")

    def _show_help(self):
        print("""
🆘 HELP - Drug Discovery Assistant

EXAMPLES:
• "Search for compounds similar to aspirin"
• "Find PRMT5 inhibitors"
• "Get bioactivity data for CHEMBL25"
• "Show compounds with IC50 < 100nM"

COMMANDS:
• help - Show this help
• quit/exit - Exit session
""")


async def demo():
    print("🚀 Starting Drug Discovery LLM Agent Demo")
    try:
        print("🔗 Connecting to MCP server...")
        mcp_client = DrugDiscoveryMCPClient("python", ["server_main.py"])
        await mcp_client.connect()
        print("✅ Connected to MCP server")

        provider = os.getenv("LLM_PROVIDER", "openai")
        agent = LLMDrugDiscoveryAgent(mcp_client, llm_provider=provider)
        await agent.load_tools()
        print(f"🧠 LLM Agent initialized with provider: {agent.provider}")

        print("\n🎯 Starting interactive session...")
        session = InteractiveLLMSession(agent)
        await session.run()

    except Exception as e:
        print(f"❌ Demo failed: {e}")
    finally:
        if 'mcp_client' in locals():
            await mcp_client.close()


if __name__ == "__main__":
    asyncio.run(demo())