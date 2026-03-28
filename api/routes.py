from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from pathlib import Path
from .models import StartSessionRequest, SendMessageRequest, FeedbackRequest
from orchestrator.orchestrator_service import OrchestratorService
from orchestrator.models import OrchestratorResponse
from puzzle.puzzle_service import PuzzleService
from session.session_service import SessionService

router = APIRouter()


_FEEDBACK_LOG = Path(__file__).parent.parent / "feedback.log"


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/feedback")
def submit_feedback(body: FeedbackRequest):
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with open(_FEEDBACK_LOG, "a") as f:
        f.write(f"[{timestamp}]\n{body.message}\n---\n")
    return {"status": "received"}


# shared service instances
_puzzle_service = PuzzleService()
_session_service = SessionService()
_orchestrator = OrchestratorService(_puzzle_service, _session_service)


@router.get("/daily")
def get_daily():
    easy = _puzzle_service.get_today_puzzle(mode="easy")
    hard = _puzzle_service.get_today_puzzle(mode="hard")
    return {
        "easy": {
            "id": easy.id,
            "title": easy.title,
            "description": easy.description,
            "language": easy.language,
            "tags": easy.tags,
        },
        "hard": {
            "id": hard.id,
            "title": hard.title,
            "description": hard.description,
            "language": hard.language,
            "tags": hard.tags,
        },
    }


@router.post("/session")
def start_session(body: StartSessionRequest):
    session = _orchestrator.start_session(mode=body.mode)
    puzzle = _puzzle_service.get_puzzle_by_id(session.puzzle_id)
    return {
        "session_id": session.session_id,
        "mode": session.mode,
        "puzzle": {
            "title": puzzle.title,
            "description": puzzle.description,
            "code_snippet": puzzle.code_snippet,
            "hints": puzzle.hints,
            "concepts": [c.model_dump() for c in puzzle.concepts],
        },
        "prompt_count": session.prompt_count,
        "status": session.status,
        "expires_at": session.expires_at,
    }


@router.post("/session/{session_id}/message")
def send_message(session_id: str, body: SendMessageRequest) -> OrchestratorResponse:
    try:
        return _orchestrator.handle_message(session_id, body.message)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/session/{session_id}/hint")
def request_hint(session_id: str) -> OrchestratorResponse:
    try:
        return _orchestrator.request_hint(session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))



@router.get("/session/{session_id}")
def get_session(session_id: str):
    try:
        return _session_service.get_session(session_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/session/{session_id}/summary")
def get_summary(session_id: str):
    try:
        session = _session_service.get_session(session_id)
        if session.status == "active":
            raise HTTPException(status_code=400, detail="Session is still active.")
        puzzle = _puzzle_service.get_puzzle_by_id(session.puzzle_id)
        return {"summary": puzzle.summary}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
