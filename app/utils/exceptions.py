import ast
import json
from fastapi import HTTPException

class BadRequestException(HTTPException):
    def __init__(self, detail: str = None):
        super().__init__(status_code=400, detail=detail)

class PassthroughException(HTTPException):
    def __init__(self, status_code: int = 400, detail: str = None):
        try:
            detail_dict = json.loads(detail)
            parsed_detail = detail_dict.get("detail", detail)
        except json.JSONDecodeError:
            parsed_detail = detail
        super().__init__(status_code=status_code, detail=parsed_detail)

class UnauthorizedException(HTTPException):
    def __init__(self, detail: str = None):
        super().__init__(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})

class ExistsException(HTTPException):
    def __init__(self, detail: str = None):
        super().__init__(status_code=409, detail=detail)

class InternalException(HTTPException):
    def __init__(self, detail: str = None):
        error_message = "Something went wrong on our end. Please contact us if the issue persists."
        super().__init__(status_code=500, detail=error_message)
