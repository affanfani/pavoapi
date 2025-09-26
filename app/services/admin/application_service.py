import os
from datetime import datetime
from app.repository.application_repository import ApplicationRepository
from app.schemas.application import ApplicationDTORefreshQuote, ApplicationRequestDTO, ApplicationResponseDTO
import uuid
from app.core.log import logger
from app.constants import constants


class ApplicationAdminService:
    """
    Service class for managing ApplicationAdminService.
    """
    def __init__(self, repository: ApplicationRepository):
        """
        Initializes the ApplicationAdminService service with the given repository.
        Args:
            repository (ApplicationRepository): The repository instance used to interact
                with the line of business data.
        """
        self.repository = repository
    
    def refrest_application_quote(self, quote_uid: str, quote_info: ApplicationDTORefreshQuote):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the application UID and the new quote data.
        The session data is used to validate the user's roles.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        """

        quote_info = quote_info.dict()


        return self.repository.refrest_application_quote(quote_uid, quote_info)
    

    def create_new_application_for_requote(self, application: ApplicationRequestDTO):
        """
        Create a new application for requote.
        This endpoint allows an admin to create a new application for requote.
        It requires the application data and a flag indicating if the provider is Firstlink.
        :param application: The application data for the new application.   
        :param
        firstlink_provider: A boolean flag indicating if the provider is Firstlink.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        """
        application_uid = application.uid

        body_data = self.create_application_body_data(application, application_uid)
        body_data["firstlink_provider"] = application.firstlink_provider

        logger.info("Creating new application for requote", extra={"application_uid": application_uid, "body_data": body_data})

        return self.repository.update_application_for_create_new_quote(body_data)


    def create_application_body_data(self, application: ApplicationRequestDTO, application_uid: str = None):
        """
        Generates a structured dictionary representing the body data for an application request,
        suitable for submission to an external API.

        Generates a structured dictionary representing the body data for an application request,
        suitable for submission to an external API.

        Args:
            application (ApplicationRequestDTO): The application data transfer object containing 
                all relevant information about the insured, policies, and agency.
            application_uid (str, optional): The unique identifier of the application. If provided, 
                it will be included in the generated body data. Defaults to None.
        Returns:
            dict: A dictionary containing the application data in the format required by the API, 
                including:
                - partnerUid: Retrieved from environment variables.
                - agencyUid: UID of the agency submitting the application.
                - type: Type of the application.
                - insured: Details of the insured, including name, addresses, and contact information.
                - policies: A list of policy objects, each including:
                    - carrier and intermediary information
                    - policy number, term, effective and expiration dates
                    - premium, fees (taxStampFee, policyFee, brokerFee)
                    - minimum earned percent, cancellation days
                    - audit and filing information
                    - direct appointment and custom GUID
                - confirmationDate (if provided)
                - isEndorsement (if provided)
        Notes:
            - The function calculates the expiration date for each policy based on the effective date 
            and policy term.
            - Fees for each policy are grouped into taxStampFee, policyFee, and brokerFee.
            - Carrier and intermediary information includes addresses and placement order.
            - Optional fields are only added if they exist in the input DTO.
        """
        body_data = {
            "partnerUid": os.environ.get("PAVO_API_PARTNER"),
            "agencyUid": application.agency_uid,
            "type": application.type,
            "insured": {
                "name": application.insured.name,
                "addresses": {
                    "business": {
                        "address1": application.insured.address.address1,
                        "city": application.insured.address.city,
                        "state": application.insured.address.state,
                        "zip": application.insured.address.zip
                    },
                    "riskMatchesBusinessAddress": True
                },
                "contact": {
                    "name": application.insured.contact.name,
                    "phone": application.insured.contact.phone,
                    "email": application.insured.contact.email
                }
            },
            "policies": []
        }

        if application_uid is not None:
            body_data["uid"] = application_uid
        
        if application.is_endorsement is not None:
            body_data["isEndorsement"] = application.is_endorsement
        
        # Add confirmationDate if present
        if application.confirmation_date:
            body_data["confirmationDate"] = application.confirmation_date.isoformat()

        for policy in application.policies:
            effective_date = datetime.strptime(policy.effective_date, "%Y-%m-%d")
            total_months = effective_date.month + policy.policy_term
            year = effective_date.year + (total_months - 1) // 12
            month = (total_months - 1) % 12 + 1
            expiration_date = effective_date.replace(year=year, month=month)
            policy.expiration_date = expiration_date.strftime("%Y-%m-%d")
            
            policy_data = {
                "carrier": [],
                "intermediaries": [],
                "policyNumber": policy.policy_number,
                "lobUid": policy.lob_uid,
                "policyTerm": policy.policy_term,
                "effectiveDate": policy.effective_date,
                "expirationDate": policy.expiration_date,
                "premium": policy.premium,
                "fees": [],
                "minimumEarnedPercent": policy.minimum_earned_percent,
                "daysToCancel": policy.days_to_cancel,
                "hasShortRateTerms": policy.has_short_rate_terms,
                "hasFilings": policy.has_filings,
                "directAppointment": policy.direct_appointment,
                "auditablePolicy": policy.auditable_policy,
                "customGuid": policy.custom_guid
            }

            policy_data["fees"] = {
                "taxStampFee": {
                    "amount": policy.fees.taxStampFee
                },
                "policyFee": {
                    "amount": policy.fees.policyFee
                },
                "brokerFee": {
                    "amount": policy.fees.brokerFee
                }
            }

            policy_data["intermediaries"].append(
                {
                    "uid": policy.intermediary_uid,
                    "name": policy.intermediary.name if policy.intermediary else None,
                    "address": (
                        {
                            "address1": policy.intermediary.address.address1,
                            "city": policy.intermediary.address.city,
                            "state": policy.intermediary.address.state,
                            "zip": policy.intermediary.address.zip,
                        }
                        if policy.intermediary
                        else None
                    ),
                    "placement": 1,
                }
            )

            policy_data["carrier"].append(
                {
                    "uid": policy.carrier_uid,
                    "name": policy.carrier.name if policy.carrier else None,
                    "address": (
                        {
                            "address1": policy.carrier.address.address1,
                            "city": policy.carrier.address.city,
                            "state": policy.carrier.address.state,
                            "zip": policy.carrier.address.zip,
                        }
                        if policy.carrier
                        else None
                    ),
                    "placement": 1,
                }
            )
            body_data["policies"].append(policy_data)

        return body_data
    
    def update_application(self, application_uid, application: ApplicationRequestDTO):
        """
        Updates an existing application in the external system.

        Args:
            application_uid (str): The unique identifier of the application to be updated.
            application (ApplicationRequestDTO): The application data transfer object containing 
                updated information for the application, including insured details, policies, and agency.

        Returns:
            Response: The response returned by the repository's `update_application` method 
                after submitting the updated application data.

        Description:
            - Sets the `uid` of the application DTO to the provided `application_uid`.
            - Generates the request body by calling `create_application_body_data`.
            - Adds an "Idempotency-Key" header with a unique UUID to ensure idempotent updates.
            - Calls the repository method `update_application` with the prepared body and headers.
        """
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_SERVICE,
            extra={"application_uid": application_uid}
        )
        application.uid = application_uid

        body_data = self.create_application_body_data(application, application_uid)
        
        extra_headers = {"Idempotency-Key": str(uuid.uuid4())}

        return self.repository.update_application(body_data, extra_headers=extra_headers)
