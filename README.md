# Multi-Agent-System-using-LangGraph-MCP-Supervisor-Guardrails-HITL
🚀 Build an End-to-End Multi-Agent AI System with LangGraph, MCP, Supervisor Agents, Guardrails, Observability, and Human-in-the-Loop!


An end-to-end Agentic AI travel planning application built using LangGraph, MCP, Supervisor Architecture, Guardrails, and Human-in-the-Loop (HITL).

TripMate AI is an intelligent travel planning assistant that helps users plan trips by coordinating multiple specialized AI agents. Instead of relying on a single LLM to handle everything, the system distributes tasks among specialized agents, gathers relevant travel information, generates personalized itineraries, and allows users to review and approve plans before finalization.

🌐 Live Demo: https://tripmate-ai-frontend-vqyq.onrender.com/

📂 GitHub Repository: https://github.com/Faraz-Gill/Multi-Agent-System-using-LangGraph-MCP-Supervisor-Guardrails-HITL

🚀 What Does TripMate AI Do?

TripMate AI simplifies travel planning through an intelligent multi-agent workflow.

Users can describe their travel requirements, such as:

Destination and departure location.

Travel duration and dates.

Budget and accommodation preferences.

Flight and hotel requirements.

Activities and places they want to explore.

The system processes the request through multiple AI agents that collaborate to generate a comprehensive travel plan.

Key Capabilities

Flight Research: Retrieves and organizes relevant flight information.

Hotel Recommendations: Helps identify suitable accommodation options.

Weather Information: Provides destination weather information when available.

Budget Planning: Helps estimate and organize travel expenses.

Itinerary Generation: Creates structured day-by-day travel plans.

Human Approval: Allows users to review, approve, or request modifications to generated itineraries.

Conversation Persistence: Maintains workflow state across interactions.

🏗️ System Architecture

TripMate AI uses a multi-agent architecture orchestrated through LangGraph.

Rather than executing every task through one large LLM call, a supervisor coordinates specialized agents and manages the overall workflow.

Architecture Components

1. Supervisor Agent

Acts as the central coordinator of the system.

Responsibilities:

Analyzes incoming travel requests.

Determines which specialized agents are required.

Routes tasks to appropriate agents.

Coordinates agent execution.

Collects results and manages workflow progression.

2. Specialized Agents

The system uses specialized agents for different travel-planning responsibilities:

Agent

Responsibility

Flight Agent

Flight research and information

Hotel Agent

Accommodation research

Weather Agent

Destination weather information

Budget Agent

Travel budget estimation

Itinerary Agent

Day-by-day itinerary generation

Final Response Agent

Combines results into a final response

3. MCP (Model Context Protocol)

MCP provides a standardized way for AI agents to interact with external tools and data sources.

It extends the capabilities of the agents beyond basic language generation by enabling tool-based interactions.

4. Guardrails

Input and output guardrails help maintain safe and relevant interactions.

They are designed to:

Detect irrelevant travel requests.

Handle potentially unsafe inputs.

Validate generated responses.

Prevent inappropriate workflow execution.

5. Human-in-the-Loop (HITL)

The system incorporates a human approval mechanism using LangGraph.

Before finalizing the travel plan:

The workflow pauses for human review.

The user receives a draft itinerary.

The user can approve the itinerary.

Alternatively, the user can provide feedback and request revisions.

The workflow resumes based on the user's decision.

6. Persistence

PostgreSQL is used for persistent workflow state management, helping preserve conversation context and support workflow resumption.

7. Observability

Logfire is integrated into the FastAPI backend to provide application instrumentation, tracing, logging, and system monitoring.

⚙️ How Does It Work?

The application follows a structured multi-agent workflow.

Step 1: User Input

The user interacts with the Streamlit dashboard and submits a travel request.

Example:

"Plan a 7-day trip to Japan from Pakistan with flights, hotels, sightseeing, weather, and an estimated budget."

The frontend sends the request to the FastAPI backend.

Step 2: Supervisor Orchestration

The request enters the LangGraph workflow.

The supervisor analyzes the request and determines how to distribute tasks among the specialized agents.

Step 3: Specialized Agent Execution

The supervisor coordinates the relevant agents.

Flight Agent researches flight information.

Hotel Agent gathers accommodation information.

Weather Agent retrieves weather information.

Budget Agent estimates travel expenses.

Itinerary Agent organizes the travel schedule.

Agents can use MCP-connected tools and external data sources where required.

Step 4: Result Aggregation

The supervisor coordinates the results returned by the specialized agents.

The itinerary and supporting travel information are assembled into a structured draft response.

Step 5: Human-in-the-Loop Approval

Before the workflow finalizes the plan, execution pauses for human approval.

The user can:

Approve the generated itinerary.

Request changes with additional feedback.

Step 6: Workflow Resumption

If the user requests changes, the workflow resumes using the existing thread state and incorporates the feedback.

If the user approves the itinerary, the workflow proceeds toward finalization.

Step 7: Final Response

The final travel plan is returned to the Streamlit interface, where the user can review the generated results.



🛠️ Technology Stack

Technology

Purpose

Python

Core programming language

LangGraph

Multi-agent orchestration and workflow management

LangChain

LLM and tool integration

MCP

External tool connectivity

FastAPI

Backend API development

Streamlit

Interactive frontend

PostgreSQL

Persistent workflow state

Logfire

Observability and application monitoring

Pydantic

Request and response validation

Uvicorn

ASGI server

Render

Cloud deployment

🔌 API Endpoints

The FastAPI backend exposes the following endpoints:

Method

Endpoint

Description

POST

/api/travel

Starts or continues a travel-planning workflow

POST

/api/travel/resume

Resumes the workflow after approval or revision feedback

GET

/health

Checks backend availability

GET

/logfire-test

Tests Logfire event logging

Example Travel Request

{
  "message": "Plan a 7-day trip to Japan from Pakistan",
  "thread_id": null
}

Example Approval Request

{
  "thread_id": "your-thread-id",
  "approved": true,
  "feedback": ""
}

☁️ Deployment

TripMate AI is deployed on Render, making the application accessible through a live web interface.

The architecture separates the frontend and backend responsibilities:

Frontend: Streamlit provides the user-facing travel planning interface.

Backend: FastAPI handles incoming requests and communicates with the LangGraph workflow.

Persistence: PostgreSQL manages persistent workflow state.

Observability: Logfire provides backend instrumentation and monitoring.

🎯 Key Engineering Concepts Demonstrated

This project explores several important concepts in modern AI engineering:

Agentic AI and autonomous workflows.

Multi-agent orchestration.

Supervisor-based routing.

Model Context Protocol (MCP).

Tool calling and external integrations.

Input and output guardrails.

Human-in-the-Loop workflows.

Stateful AI applications.

Persistent conversation memory.

API development and integration.

Observability and tracing.

Cloud deployment.

Key ideas:
- Multi-agent coordination using LangGraph and MCP
- Supervisor agent to manage complex workflows
- Input guardrails to validate user requests
- Human-in-the-loop approval for generated plans

Contents
- `app.py`: FastAPI web frontend and API endpoints
- `backend.py`: core agent orchestration / travel-planner logic
- `mcp_client.py`: client helpers to interact with the MCP server
- `custom_weather_mcp_server.py`: example MCP server for weather checks
- `streamlit_app`: frontend UI

Features
- Interactive web UI for sending travel planning prompts
- Endpoint for drafting travel plans and separate approval endpoint
- Example MCP server demonstrating domain adapters (weather, checkpoints)

Prerequisites
- Python 3.12+ (recommended)
- Git (to clone the repo)
- A virtual environment tool (venv) or similar


Project Structure

Multi-Agent-System-using-LangGraph-MCP-Supervisor-Guardrails-HITL/
├── backend/
│   ├── backend.py
│   ├── custom_weather_mcp_server.py
│   ├── mcp_client_test.py
│   └── mcp_client.py
│
├── app.py
├── dockerfile.backend
├── dockerfile.frontend
├── README.md
├── requirements.txt
├── streamlit_app.py
└── test.py



Quick start (Windows)

1. Create and activate a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1    # PowerShell
```

2. Install dependencies

```powershell
pip install -r requirements.txt
```

3. Run the FastAPI app (development)

```powershell
# option A (run module)
python app.py

# option B (uvicorn)
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

4. Run the Streamlit app (UI)

```powershell
# run streamlit_app
streamlit run stremalit_app.py


5. Open the web UI

Visit http://127.0.0.1:8000 in your browser to use the TripMate frontend.

Running the MCP server (example)
- The repository includes `custom_weather_mcp_server.py` as an example MCP server. Run it in a separate terminal if you want to experiment with custom adapters used by the demo.

```powershell
# start example MCP server (if needed)
python custom_weather_mcp_server.py
```

API Endpoints
- `POST /api/travel` — create or resume a travel planning thread. JSON: `{ "message": "<user prompt>", "thread_id": "optional-thread-id" }`
- `POST /api/travel/resume` — approve or request revisions for a draft. JSON: `{ "thread_id": "<id>", "approved": true|false, "feedback": "optional" }`
- `GET /health` — basic health check and features list
- `GET //logfire-test` — basic lorfir test 


Configuration & environment
- Secrets and API keys are not included in the repo. Use environment variables or a `.env` file for any required keys consumed by `langgraph`, `langchain`, or other adapters.

Development notes
- The project keeps synchronous convenience wrappers in `backend.py` while running an async FastAPI server — `nest_asyncio` is applied in `app.py` to allow the sync helpers to call async MCP helpers.
- Tests are not included; to experiment, interact with the web UI or call the API endpoints directly.

