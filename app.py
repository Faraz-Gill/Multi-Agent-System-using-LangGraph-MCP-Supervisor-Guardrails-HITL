import traceback
import uvicorn
import logfire

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from backend.backend import run_travel_agent, resume_travel_agent

import nest_asyncio

nest_asyncio.apply()



# FASTAPI APPLICATION


app = FastAPI(
    title="TripMate AI",
    description="LangGraph Multi-Agent Travel Planner API",
    version="1.0.0",
)


# LOGFIRE CONFIGURATION


logfire.configure(
    service_name="tripmate-ai-backend",
    environment="production",
)

logfire.instrument_system_metrics()
logfire.instrument_fastapi(app)



# REQUEST & RESPONSE MODELS


class TravelRequest(BaseModel):
    message: str
    thread_id: str | None = None


class TravelResumeRequest(BaseModel):
    thread_id: str
    approved: bool
    feedback: str = ""


class TravelResponse(BaseModel):
    success: bool
    thread_id: str
    answer: str
    flight_results: str
    hotel_results: str
    weather_results: str
    itinerary: str
    llm_calls: int
    requires_approval: bool = False
    approval_request: str = ""
    budget_results: str = ""


def _build_travel_response(result: dict) -> TravelResponse:
    weather_results = result.get("weather_results", "")

    if not weather_results:
        print("WARNING: WEATHER RESULTS ARE EMPTY!")
    else:
        print("SUCCESS: WEATHER RESULTS RECEIVED!")

    return TravelResponse(
        success=True,
        thread_id=result["thread_id"],
        answer=result["answer"],
        flight_results=result.get("flight_results", ""),
        hotel_results=result.get("hotel_results", ""),
        weather_results=weather_results,
        itinerary=result.get("itinerary", ""),
        llm_calls=result.get("llm_calls", 0),
        requires_approval=bool(result.get("requires_approval", False)),
        approval_request=result.get("approval_request", ""),
        budget_results=result.get("budget_results", ""),
    )



# MAIN TRAVEL ENDPOINT


@app.post("/api/travel", response_model=TravelResponse)
async def travel_planner(request_data: TravelRequest):
    try:
        user_message = request_data.message.strip()

        if not user_message:
            raise HTTPException(
                status_code=400,
                detail="Message cannot be empty.",
            )

        with logfire.span(
            "TripMate Travel Agent Execution",
            thread_id=request_data.thread_id,
        ):
            result = run_travel_agent(
                user_input=user_message,
                thread_id=request_data.thread_id,
            )

        # print("\n====================================")
        # print("TRIPMATE FASTAPI RESPONSE DEBUG")
        # print("====================================")
        # print("\nFLIGHT RESULTS:\n", result.get("flight_results"))
        # print("\nHOTEL RESULTS:\n", result.get("hotel_results"))
        # print("\nWEATHER RESULTS:\n", result.get("weather_results"))
        # print("\nBUDGET RESULTS:\n", result.get("budget_results"))
        # print("\nITINERARY:\n", result.get("itinerary"))
        # print("\nREQUIRES APPROVAL:\n", result.get("requires_approval"))
        # print("\nLLM CALLS:\n", result.get("llm_calls"))
        # print("====================================\n")

        logfire.info(
            "Travel plan generated successfully",
            thread_id=result["thread_id"],
            llm_calls=result["llm_calls"],
            weather_available=bool(result.get("weather_results", "")),
            requires_approval=bool(result.get("requires_approval", False)),
        )

        return _build_travel_response(result)

    except HTTPException:
        raise

    except Exception as e:
        logfire.exception("Travel planning failed")
        print("\nTRAVEL PLANNING ERROR:", repr(e))
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))



# RESUME ENDPOINT (HITL APPROVAL)


@app.post("/api/travel/resume", response_model=TravelResponse)
async def resume_travel_planner(request_data: TravelResumeRequest):
    try:
        thread_id = request_data.thread_id.strip()
        if not thread_id:
            raise HTTPException(
                status_code=400,
                detail="thread_id cannot be empty.",
            )

        with logfire.span(
            "TripMate Travel Agent Resume",
            thread_id=thread_id,
            approved=request_data.approved,
        ):
            result = resume_travel_agent(
                thread_id=thread_id,
                approved=request_data.approved,
                feedback=request_data.feedback,
            )

        logfire.info(
            "Travel plan resumed successfully",
            thread_id=result["thread_id"],
            llm_calls=result["llm_calls"],
        )

        return _build_travel_response(result)

    except HTTPException:
        raise

    except Exception as e:
        logfire.exception("Travel plan resume failed")
        print("\nTRAVEL RESUME ERROR:", repr(e))
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))



# HEALTH CHECK


@app.get("/health")
async def health_check():
    with logfire.span("Health Endpoint"):
        return {
            "status": "ok",
            "message": "TripMate AI API is running",
        }



# LOGFIRE TEST


@app.get("/logfire-test")
async def logfire_test():

    with logfire.span("Logfire test"):
        logfire.info("TripMate AI Logfire test successful")

        return {
            "status": "success",
            "message": "Logfire test event sent",
        }



# RUN SERVER


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )
