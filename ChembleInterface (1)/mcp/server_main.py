# # server_main.py
# import asyncio
# from mcp.server.stdio import stdio_server
# from mcp.server.models import InitializationOptions

# # Import your MCP app that defines "app"
# import mcp_server as srv   # <- this is your file that already defines app = Server(...)

# async def main():
#     init = InitializationOptions(
#         server_name="Drug Discovery MCP",
#         version="1.0.0"
#     )
    
#     # Run stdio server with your app
#     async with stdio_server(srv.app, init):
#         await asyncio.Event().wait()  # Keep alive

# if __name__ == "__main__":
#     asyncio.run(main())


# import asyncio
# from mcp.server.stdio import stdio_server
# from mcp.server.models import InitializationOptions, ServerCapabilities
# import mcp_server  # your mcp_server.py

# async def main():
#     # MCP v2 ServerCapabilities
#     capabilities = ServerCapabilities()
#     init = InitializationOptions(
#         server_name="Drug Discovery MCP",
#         server_version="1.0.0",
#         capabilities=capabilities
#     )

#     # stdio_server expects a callable returning the Server instance
#     def get_app():
#         return mcp_server.app

#     async with stdio_server(get_app, init):
#         await asyncio.Event().wait()  # keep server running

# if __name__ == "__main__":
#     asyncio.run(main())

# # server_main.py
# import asyncio
# from mcp.server.stdio import stdio_server
# from mcp.server.models import InitializationOptions
# import mcp.types as types

# # Import your MCP server app from mcp_server.py
# import mcp_server as srv


# async def main():
#     # Initialization options with capabilities
#     init = InitializationOptions(
#         server_name="Drug Discovery MCP",
#         server_version="1.0.0",
#         capabilities=types.ServerCapabilities(
#             tools=types.ToolsCapability(listChanged=False)
#         ),
#     )

#     # Pass the actual server instance, not a function
#     async with stdio_server(srv.app, init):
#         await asyncio.Event().wait()  # keep server alive


# if __name__ == "__main__":
#     asyncio.run(main())

















#!/usr/bin/env python3
"""
Fixed server_main.py - Entry point for Drug Discovery MCP Server
"""
import asyncio
import logging
import sys
from mcp.server.stdio import stdio_server
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('drug_discovery_server.log'),
        logging.StreamHandler(sys.stderr)
    ]
)
logger = logging.getLogger(__name__)

def create_app():
    """Create and configure the MCP server application"""
    try:
        # Import here to catch import errors
        from mcp_server import create_app as create_mcp_app
        return create_mcp_app()
    except ImportError as e:
        logger.error(f"Cannot import mcp_server: {e}")
        # Create a fallback minimal server
        return create_fallback_server()
    except Exception as e:
        logger.error(f"Error creating app: {e}")
        return create_fallback_server()

def create_fallback_server():
    """Create a minimal fallback server if main server fails"""
    from mcp.server import Server
    from mcp.types import Tool, TextContent
    import json
    
    server = Server("drug-discovery-fallback")
    
    @server.list_tools()
    async def list_tools():
        return [
            Tool(
                name="search_compounds",
                description="Search for compounds (fallback mode)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "source": {"type": "string", "default": "both"},
                        "limit": {"type": "integer", "default": 20}
                    },
                    "required": ["query"]
                }
            )
        ]
    
    @server.call_tool()
    async def call_tool(name: str, arguments: dict):
        if name == "search_compounds":
            # Return mock data
            query = arguments.get("query", "")
            mock_results = [
                {
                    "compound_name": f"Mock compound for {query}",
                    "chembl_id": "CHEMBL_MOCK",
                    "source": "fallback",
                    "message": "This is fallback mode. Check your database connection and DrugDiscoveryMCPServer.py"
                }
            ]
            return [TextContent(type="text", text=json.dumps(mock_results, indent=2))]
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    return server

async def main():
    """Main entry point"""
    try:
        logger.info("Starting Drug Discovery MCP Server...")
        
        # Create the application
        app = create_app()
        
        # Set up server options
        notification_options = NotificationOptions()
        experimental_capabilities = {}
        
        init_options = InitializationOptions(
            server_name="Drug Discovery MCP Server",
            server_version="1.0.0",
            capabilities=app.get_capabilities(
                notification_options=notification_options,
                experimental_capabilities=experimental_capabilities
            )
        )
        
        logger.info("MCP Server configured successfully")
        
        # Start the server
        async with stdio_server() as (read, write):
            logger.info("Server started and listening on stdio")
            await app.run(read, write, init_options)
            
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Fatal server error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())










# import asyncio
# import logging
# from mcp.server.stdio import stdio_server
# from mcp.server.models import InitializationOptions
# from mcp.server import NotificationOptions
# import mcp_server  # your file defining create_app()

# logger = logging.getLogger(__name__)

# async def main():
#     app = mcp_server.create_app()

#     notification_options = NotificationOptions()
#     experimental_capabilities = {}

#     init = InitializationOptions(
#         server_name="Drug Discovery MCP",
#         server_version="1.0.0",
#         capabilities=app.get_capabilities(
#             notification_options=notification_options,
#             experimental_capabilities=experimental_capabilities
#         )
#     )

#     # ⚡ Correct form for your MCP version
#     async with stdio_server() as (read_stream, write_stream):
#         await app.run(read_stream, write_stream, init)

# if __name__ == "__main__":
#     logging.basicConfig(level=logging.INFO)
#     asyncio.run(main())