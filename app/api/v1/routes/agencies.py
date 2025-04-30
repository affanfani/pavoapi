from types import SimpleNamespace

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware

from app.db.database import session_scope

from app.schemas.agency import AgencyDataDTO, InviteRequestDTO, UserUpdateRequestDTO
from app.services.agency import AgencyService

router = APIRouter()


@router.post("")
async def create_agency(
    agencyData: AgencyDataDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)

    response = await agencyService.create(agencyData)

    return response

@router.post("/{agency_uid}/generate_signup_file")
async def generate_signup_file(
    agency_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    await agencyService.generate_signup_pdf(agency_uid)

    return Response(status_code=200)

@router.post("/users")
async def create_user(
    invites: InviteRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    agencyService.create_user(invites)

    return Response(status_code=200)


@router.get("/{agency_uid}/users")
async def get_users(
    agency_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    response = agencyService.get_users(agency_uid)

    return response


@router.patch("/users")
async def patch_user(
    data: UserUpdateRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    response = agencyService.update_user(data)

    return response

@router.post("/seed")
async def seed_agencies(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    response = agencyService.seed_agencies()

    return response


@router.get("/{agency_uid}/file")
async def upload_logo(
    agency_uid: str,
    file_name: str = None,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):

    applicationService = AgencyService(db)
    logo_url = await applicationService.upload_logo(agency_uid, file_name)
    return {"logo_url": logo_url}

@router.get("/{agency_uid}/logo")
async def get_logo(
    agency_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = AgencyService(db)
    logo_url = await applicationService.get_logo_url(agency_uid)
    return {"logo_url": logo_url}


@router.get("")
async def all_agencies_with_agents(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Fetch all agencies along with their associated agents.

    This endpoint retrieves a list of all agencies and their corresponding agents
    from the database.

    Args:
        db (Session): Database session dependency, used to interact with the database.
        session_data (SimpleNamespace): Session data dependency, provided by the OAuth middleware.

    Returns:
        List[Dict]: A list of dictionaries containing agency and agent information.
    """

    agencyService = AgencyService(db)
    response = await agencyService.all_agencies_with_agents()

    return response