
import traceback
import uvicorn
import logfire

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from starlette.concurrency import run_in_threadpool

from backend.backend import (
    run_travel_agent,
    travel_graph,
)

# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="TripMate AI",
    description="LangGraph Multi-Agent Travel Planner API",
    version="2.0.0"
)


# ==========================================
# LOGFIRE CONFIGURATION
# ==========================================

# Logfire is configured in backend.py.
# Avoid configuring it again here.
logfire.instrument_fastapi(app)


# ==========================================
# REQUEST MODELS
# ==========================================

class TravelRequest(BaseModel):
    message: str = Field(..., min_length=1)
    thread_id: Optional[str] = None


class ApprovalRequest(BaseModel):
    thread_id: str
    approved: bool
    feedback: Optional[str] = ""


# ==========================================
# RESPONSE MODEL
# ==========================================

class TravelResponse(BaseModel):
    success: bool
    thread_id: str
    answer: str = ""
    flight_results: str = ""
    hotel_results: str = ""
    weather_results: str = ""
    budget_results: str = ""
    itinerary: str = ""
    approval_request: str = ""
    approved: Optional[bool] = None
    human_feedback: str = ""
    llm_calls: int = 0
    interrupted: bool = False


# ==========================================
# HELPER: EXTRACT GRAPH RESPONSE
# ==========================================

def extract_graph_response(result, thread_id):

    messages = result.get("messages", [])

    answer = ""

    if messages:
        answer = str(messages[-1].content)

    return {
        "success": True,
        "thread_id": thread_id,
        "answer": answer,
        "flight_results": result.get("flight_results", ""),
        "hotel_results": result.get("hotel_results", ""),
        "weather_results": result.get("weather_results", ""),
        "budget_results": result.get("budget_results", ""),
        "itinerary": result.get("itinerary", ""),
        "approval_request": result.get("approval_request", ""),
        "approved": result.get("approved"),
        "human_feedback": result.get("human_feedback", ""),
        "llm_calls": result.get("llm_calls", 0),
        "interrupted": bool(result.get("__interrupt__", []))
    }


# ==========================================
# MAIN TRAVEL ENDPOINT
# ==========================================

@app.post(
    "/api/travel",
    response_model=TravelResponse
)

async def travel_planner(request_data: TravelRequest):

    try:

        user_message = request_data.message.strip()

        if not user_message:
            raise HTTPException(
                status_code=400,
                detail="Message cannot be empty."
            )

        with logfire.span(
            "TripMate Travel Agent Execution",
            thread_id=request_data.thread_id
        ):

            result = await run_in_threadpool(
                run_travel_agent,
                user_input=user_message,
                thread_id=request_data.thread_id
            )

        # ==================================
        # DEBUG RESULTS
        # ==================================

        print("\n========== TRIPMATE RESULTS ==========")

        print("FLIGHTS:", result.get("flight_results"))
        print("HOTELS:", result.get("hotel_results"))
        print("WEATHER:", result.get("weather_results"))
        print("BUDGET:", result.get("budget_results"))
        print("ITINERARY:", result.get("itinerary"))
        print("ANSWER:", result.get("answer"))
        print("LLM CALLS:", result.get("llm_calls"))

        print("=====================================\n")

        # ==================================
        # LOG SUCCESS
        # ==================================

        logfire.info(
            "Travel plan generated successfully",
            thread_id=result["thread_id"],
            llm_calls=result.get("llm_calls", 0),
            weather_available=bool(
                result.get("weather_results")
            ),
            interrupted=bool(
                result.get("interrupted")
            )
        )

        return extract_graph_response(
            result,
            result["thread_id"]
        )

    except HTTPException:
        raise

    except Exception as e:

        logfire.exception(
            "Travel planning failed"
        )

        print("\nTRAVEL PLANNING ERROR:", repr(e))
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ==========================================
# HUMAN APPROVAL ENDPOINT
# ==========================================

@app.post("/api/travel/approval")

async def approve_travel_plan(
    request_data: ApprovalRequest
):

    try:

        thread_id = request_data.thread_id

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        # ==================================
        # CHECK INTERRUPTED WORKFLOW
        # ==================================

        snapshot = await run_in_threadpool(
            travel_graph.get_state,
            config
        )

        if not snapshot.tasks:
            raise HTTPException(
                status_code=400,
                detail="No pending travel approval found."
            )

        if not any(
            task.interrupts for task in snapshot.tasks
        ):
            raise HTTPException(
                status_code=400,
                detail="The workflow is not waiting for approval."
            )

        # ==================================
        # RESUME LANGGRAPH WORKFLOW
        # ==================================

        from langgraph.types import Command

        review_data = {
            "approved": request_data.approved,
            "feedback": request_data.feedback or ""
        }

        result = await run_in_threadpool(
            travel_graph.invoke,
            Command(resume=review_data),
            config
        )

        # ==================================
        # RETURN FINAL RESULT
        # ==================================

        response = extract_graph_response(
            result,
            thread_id
        )

        logfire.info(
            "Human approval processed",
            thread_id=thread_id,
            approved=request_data.approved
        )

        return response

    except HTTPException:
        raise

    except Exception as e:

        logfire.exception(
            "Human approval processing failed"
        )

        print("\nAPPROVAL ERROR:", repr(e))
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")

async def health_check():

    return {
        "status": "ok",
        "message": "TripMate AI API is running"
    }


# ==========================================
# LOGFIRE TEST
# ==========================================

@app.get("/logfire-test")

async def logfire_test():

    logfire.info(
        "TripMate AI Logfire test successful"
    )

    return {
        "status": "success",
        "message": "Logfire test event sent"
    }


# ==========================================
# RUN SERVER
# ==========================================

if __name__ == "__main__":

    uvicorn.run(
        "app:app",
        host="0.0.0.1",
        port=8000,
        reload=True
    )
