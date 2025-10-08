from fastapi import HTTPException
from app.core.log import logger
from typing import Optional
from app.models.signed_agreement_file_analysis import SignedAgreementFileAnalysis, AnalysisStatus
from app.utils.pavo_api import PavoAPI
from app.constants import constants


class SignedAgreementFileAnalysisRepository:
    def __init__(self, pavo_api: PavoAPI):
        self.api = pavo_api

    def __handle_response(self, response):
        """
        Handles the HTTP response from the Phoenix service.

        If the response status code is 200, the response body is returned as JSON.
        Otherwise, logs the error and raises an HTTPException with relevant details.

        Args:
            response (httpx.Response): The HTTP response object received from the external API.

        Returns:
            dict: The parsed JSON content of the response if the request was successful.

        Raises:
            HTTPException: If the response has a status code other than 200.
        """
        if response.status_code == 200:
            return response.json()
        else:
            logger.error("Error in Phoenix call", extra={
                "status_code": response.status_code,
                "response_text": response.text
            })
            raise HTTPException(
                status_code=response.status_code,
                detail={
                    "message": "Error calling Phoenix",
                    "status_code": response.status_code
                }
            )

    def create(self, uuid: str, s3_key: str, application_id: str) -> SignedAgreementFileAnalysis:
        record = SignedAgreementFileAnalysis(
            uuid=uuid,
            s3_key=s3_key,
            application_id=application_id,
            status=AnalysisStatus.PENDING
        )
        
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        
        return self.__handle_response(record)

    def get_by_uuid(self, uuid: str) -> Optional[SignedAgreementFileAnalysis]:
        response =  self.db.query(SignedAgreementFileAnalysis).filter_by(uuid=uuid).first()
        
        return self.__handle_response(response)

    def update_status(self, uuid: str, status: AnalysisStatus, result: dict = None) -> SignedAgreementFileAnalysis:
        record = self.get_by_uuid(uuid)
        
        if not record:
            return None
        
        record.status = status
        record.result = result
        self.db.commit()
        self.db.refresh(record)
        
        return self.__handle_response(record)