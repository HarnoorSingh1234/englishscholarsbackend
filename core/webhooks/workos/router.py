"""Routes for receiving WorkOS webhook events."""

from __future__ import annotations

import logging

from core.users.profile.schemas import SuccessResponse
from core.webhooks.workos import schemas, service
from database import get_db
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post(
    "/workos",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=SuccessResponse[schemas.WorkOSWebhookAck],
)
async def workos_webhook(
    request: Request,
    workos_signature: str = Header(..., alias="workos-signature"),
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse[schemas.WorkOSWebhookAck]:
    """Verify and process inbound WorkOS webhook notifications."""

    try:
        payload = await request.body()
        event = service.verify_event(payload, workos_signature)
        await service.handle_event(db, event)
        ack = schemas.WorkOSWebhookAck()
        return SuccessResponse(data=ack)
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - unexpected handler failure
        logger.exception("Failed to process WorkOS webhook")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process WorkOS webhook",
        ) from exc
