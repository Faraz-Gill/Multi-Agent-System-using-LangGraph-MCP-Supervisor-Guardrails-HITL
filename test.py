# from backend.tools.tavily_tool import tavily_search
# from backend.tools.flight_tool import search_flights
# from backend.backend import run_travel_agent

# # res = tavily_search("Best hotels in Pakistan")
# # print(res)

# # res = search_flights("Plan a 7 days Japan Japan trip from Pakistan")
# # print(res)

# user_input = input("Enter travel request: ")
# response = run_travel_agent(
#     user_input,
#     thread_id="test_user"
# )
# print("\nFINAL RESPONSE\n")
# print(response["answer"])

# import asyncio
# # from backend.mcp_client_test import get_all_tools, tavily_mcp_search
# from backend.mcp_client import get_all_tools

# if __name__ == "__main__":
#     query = "latest news about AI"
#     asyncio.run(get_all_tools())
import os
import sys
from pathlib import Path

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
# This replaces the hard-coded Windows paths.
PROJECT_DIR = Path(__file__).resolve().parent
WEATHER_SERVER_PATH = PROJECT_DIR / "custom_weather_mcp_server.py"


# Preserve the complete Windows environment when starting
# local stdio MCP servers.
AVIATION_ENV = os.environ.copy()
AVIATION_ENV["AVIATION_STACK_API_KEY"] = (
    AVIATION_STACK_API_KEY or ""
)

WEATHER_ENV = os.environ.copy()
WEATHER_ENV["OPENWEATHER_API_KEY"] = (
    OPENWEATHER_API_KEY or ""
)

print("\n========== MCP CONFIGURATION ==========")

print("Python executable:", sys.executable)

print("Weather server path:", WEATHER_SERVER_PATH)

print("Weather server exists:", WEATHER_SERVER_PATH.exists())

print("OpenWeather API key loaded:", bool(OPENWEATHER_API_KEY))

print("Groq API key loaded:", bool(GROQ_API_KEY))

print("=======================================\n")



