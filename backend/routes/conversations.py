from fastapi import APIRouter, Depends, Request

from schemas import ConversationOut, ConversationSummary
from utils.errors import ApiError
from utils.security import require_session_id

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationSummary])
async def list_conversations(request: Request, session_id: str = Depends(require_session_id)):
    return [c.summary() for c in request.app.state.store.list(session_id)]


@router.get("/{conversation_id}", response_model=ConversationOut)
async def get_conversation(conversation_id: str, request: Request, session_id: str = Depends(require_session_id)):
    conv = request.app.state.store.get(session_id, conversation_id)
    if conv is None:
        raise ApiError(404, "conversation_not_found", "Conversation not found in this session.")
    return conv.to_out()


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str, request: Request, session_id: str = Depends(require_session_id)):
    if not request.app.state.store.delete(session_id, conversation_id):
        raise ApiError(404, "conversation_not_found", "Conversation not found in this session.")
    return {"deleted": True, "conversation_id": conversation_id}


@router.delete("/{conversation_id}/messages", response_model=ConversationOut)
async def clear_conversation(conversation_id: str, request: Request, session_id: str = Depends(require_session_id)):
    conv = request.app.state.store.clear_messages(session_id, conversation_id)
    if conv is None:
        raise ApiError(404, "conversation_not_found", "Conversation not found in this session.")
    return conv.to_out()
