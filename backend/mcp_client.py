import os
import sys
from pathlib import Path
from typing import Any

import certifi
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq


# ==========================================
# Environment configuration
# ==========================================

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# Automatically find the current project folder.
# This replaces hard-coded paths.
PROJECT_DIR = Path(__file__).resolve().parent
WEATHER_SERVER_PATH = PROJECT_DIR / "custom_weather_mcp_server.py"


# Preserve the full environment when starting local stdio MCP servers.
AVIATION_ENV = os.environ.copy()
AVIATION_ENV["AVIATION_STACK_API_KEY"] = AVIATION_STACK_API_KEY or ""

WEATHER_ENV = os.environ.copy()
WEATHER_ENV["OPENWEATHER_API_KEY"] = OPENWEATHER_API_KEY or ""


# ==========================================
# LLM
# ==========================================

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=GROQ_API_KEY,
)


def _content_to_str(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return str(content or "")


# ==========================================
# MCP client configuration
# ==========================================

client = MultiServerMCPClient(
    {
        "tavily": {
            "transport": "streamable_http",
            "url": (
                "https://mcp.tavily.com/mcp/"
                f"?tavilyApiKey={TAVILY_API_KEY or ''}"
            ),
        },
        "aviationstack": {
            "transport": "stdio",
            "command": "uvx",
            "args": ["aviationstack-mcp"],
            "env": AVIATION_ENV,
        },
        "weather": {
            "transport": "stdio",
            # Use the same Python environment that runs the app.
            "command": sys.executable,
            # Automatically use custom_weather_mcp_server.py
            # from the current project directory.
            "args": [str(WEATHER_SERVER_PATH)],
            "env": WEATHER_ENV,
        },
    }
)


# ==========================================
# Diagnostic function
# ==========================================

async def get_all_tools():
    """
    Load each MCP server separately.

    A broken server will no longer prevent the other
    working servers from loading.
    """
    all_tools = []

    for server_name in ("tavily", "aviationstack", "weather"):
        try:
            tools = await client.get_tools(server_name=server_name)
            all_tools.extend(tools)

            print(f"\nAvailable tools from {server_name} MCP:\n")
            for tool in tools:
                print(tool.name)

        except Exception as error:
            print(f"\nCould not connect to {server_name} MCP:\n{error}\n")

    return all_tools


# ==========================================
# Tavily MCP tool
# ==========================================

search_tool = None


async def initialize_mcp():
    """Initialize only Tavily."""
    global search_tool

    if search_tool is not None:
        return

    if not TAVILY_API_KEY:
        raise RuntimeError("TAVILY_API_KEY is missing from environment/.env.")

    tools = await client.get_tools(server_name="tavily")
    tools_by_name = {tool.name: tool for tool in tools}
    found = tools_by_name.get("tavily_search")

    if found is None:
        available_tools = ", ".join(tools_by_name.keys())
        raise RuntimeError(
            "Tavily MCP connected, but the 'tavily_search' tool was not found. "
            f"Available tools: {available_tools or 'none'}"
        )

    search_tool = found


async def tavily_mcp_search(query: str):
    await initialize_mcp()
    return await search_tool.ainvoke({"query": query})


# ==========================================
# AviationStack MCP tools
# ==========================================

aviation_tools: dict[str, Any] = {}


async def initialize_aviation_tools():
    """Load only AviationStack."""
    global aviation_tools

    if aviation_tools:
        return

    if not AVIATION_STACK_API_KEY:
        raise RuntimeError(
            "AVIATIONSTACK_API_KEY is missing from environment/.env."
        )

    tools = await client.get_tools(server_name="aviationstack")
    loaded = {tool.name: tool for tool in tools}

    if not loaded:
        raise RuntimeError("AviationStack MCP connected but returned no tools.")

    aviation_tools = loaded


async def aviation_mcp_call(
    tool_name: str,
    tool_args: dict[str, Any] | None = None,
):
    await initialize_aviation_tools()

    tool = aviation_tools.get(tool_name)
    if tool is None:
        available_tools = ", ".join(sorted(aviation_tools.keys()))
        raise ValueError(
            f"AviationStack tool '{tool_name}' was not found. "
            f"Available tools: {available_tools or 'none'}"
        )

    return await tool.ainvoke(tool_args or {})


# ==========================================
# Weather MCP tools
# ==========================================

weather_tool = None
forecast_tool = None


async def initialize_weather_tools():
    """Load only Weather."""
    global weather_tool
    global forecast_tool

    if weather_tool is not None and forecast_tool is not None:
        return

    weather_tool = None
    forecast_tool = None

    if not OPENWEATHER_API_KEY:
        raise RuntimeError(
            "OPENWEATHER_API_KEY is missing from environment/.env."
        )

    if not WEATHER_SERVER_PATH.exists():
        raise FileNotFoundError(
            f"Weather MCP server file was not found: {WEATHER_SERVER_PATH}"
        )

    tools = await client.get_tools(server_name="weather")
    tools_by_name = {tool.name: tool for tool in tools}

    found_weather = tools_by_name.get("get_current_weather")
    found_forecast = tools_by_name.get("get_forecast")

    missing_tools = []
    if found_weather is None:
        missing_tools.append("get_current_weather")
    if found_forecast is None:
        missing_tools.append("get_forecast")

    if missing_tools:
        available_tools = ", ".join(tools_by_name.keys())
        raise RuntimeError(
            f"Missing Weather MCP tools: {', '.join(missing_tools)}. "
            f"Available tools: {available_tools or 'none'}"
        )

    weather_tool = found_weather
    forecast_tool = found_forecast


async def weather_mcp_search(city: str):
    await initialize_weather_tools()
    return await weather_tool.ainvoke({"city": city})


async def forecast_mcp_search(city: str):
    await initialize_weather_tools()
    return await forecast_tool.ainvoke({"city": city})


# ==========================================
# Destination extractor
# ==========================================

def extract_destination(query: str) -> str:
    prompt = f"""
Extract only the destination city or country.

Query:
{query}

Return only destination name.
"""
    response = llm.invoke(prompt)
    return _content_to_str(response.content).strip()