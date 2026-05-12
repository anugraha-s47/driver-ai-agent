from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.app.agent import DriveAgent
from backend.app.drive_service import get_drive_service
from backend.app.models import ChatRequest, ChatResponse


app = FastAPI(title="TailorTalk Drive Discovery Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    agent = DriveAgent()
    plan = agent.plan_search(payload.message, payload.history)
    try:
        drive_service = get_drive_service()
        results = drive_service.search(plan.q, plan.page_size)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Google Drive search failed: {exc}") from exc

    return ChatResponse(
        answer=agent.build_answer(plan, results),
        query=plan.q,
        results=results,
    )
