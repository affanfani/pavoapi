# from types import SimpleNamespace

from fastapi import APIRouter, Depends, responses, exceptions
from sqlalchemy.orm import Session

from app.models.users import User


from app.db.database import session_scope
from app.templates.unsubscribe_notification import unsubscribe_template

router = APIRouter()


@router.get("/mails/{user_id}", response_class=responses.HTMLResponse)
async def unsubscribe_mail(
    user_id: int,
    db: Session = Depends(session_scope),
):
    # Fetch the user's current mails_flag
    user = db.query(User).filter(User.id == user_id, User.deleted_at.is_(None)).first()

    if not user:
        # Return 404 if the user doesn't exist or has been soft-deleted
        raise exceptions.HTTPException(status_code=404, detail="User not found.")

    if not user.mails_flag:
        # If mails_flag is already False, return "Already Unsubscribed" template
        return responses.HTMLResponse(
            content="<h3>You have already unsubscribed from our mailing list.</h3>",
            status_code=200,
        )

    # Update the user's mails_flag to False
    user.mails_flag = False
    db.commit()

    # Render the unsubscribe success page
    return responses.HTMLResponse(content=unsubscribe_template, status_code=200)