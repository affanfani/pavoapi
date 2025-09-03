"""
Simple S3 Upload Tracking Service

This service handles optional tracking of S3 uploads to Phoenix database.
It uses a simple tracking table with no constraints, making it safe and flexible.
"""

import os
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class FileRegistrationService:
    """
    Simple service for tracking S3 uploads in Phoenix.
    
    This service is optional and controlled by the ENABLE_PHOENIX_FILE_REGISTRATION
    environment variable. If disabled or if Phoenix is unavailable, it will
    gracefully fail without affecting the main application flow.
    """
    
    def __init__(self):
        """Initialize the tracking service."""
        # Check if tracking is enabled
        self.enabled = os.getenv("ENABLE_PHOENIX_FILE_REGISTRATION", "false").lower() == "true"
        self.api = None
        
        if self.enabled:
            try:
                # Only import PavoAPI if tracking is enabled
                from app.utils.pavo_api import PavoAPI
                self.api = PavoAPI()
                logger.info("S3 tracking service initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize S3 tracking service: {e}")
                self.enabled = False
        else:
            logger.debug("S3 tracking is disabled")
    
    def track_upload(
        self,
        filename: str,
        s3_path: str,
        **kwargs
    ) -> bool:
        """
        Track an S3 upload - simple call to Phoenix tracking endpoint.
        
        Args:
            filename: The name of the file
            s3_path: The full S3 path where the file is stored
            **kwargs: Any additional data to track (file_type, application_id, etc.)
            
        Returns:
            bool: True if tracking succeeded, False otherwise
        """
        # Skip if tracking is disabled
        if not self.enabled or not self.api:
            return False
        
        try:
            # Build tracking data - include everything passed in
            data = {
                "filename": filename,
                "s3_path": s3_path,
                **kwargs  # Include all additional fields
            }
            
            # Call the simple tracking endpoint
            response = self.api.make_request(
                method="POST",
                endpoint="/files/track",
                body_data=data
            )
            
            if response.status_code == 200:
                logger.debug(f"Tracked S3 upload: {filename}")
                return True
            else:
                logger.debug(f"S3 tracking returned {response.status_code} for {filename}")
                return False
                
        except Exception as e:
            # Log at debug level - this is optional functionality
            logger.debug(f"S3 tracking skipped for {filename}: {str(e)}")
            return False
    
    # Compatibility aliases for existing code
    def register_file(self, filename: str, s3_path: str, **kwargs) -> bool:
        """Alias for track_upload for backward compatibility"""
        return self.track_upload(filename, s3_path, **kwargs)
    
    def register_signed_pfa(
        self,
        filename: str,
        s3_path: str,
        application_id: str,
        quote_id: str,
        broker_signature_id: Optional[int] = None,
        insured_signature_id: Optional[int] = None
    ) -> bool:
        """
        Track a signed PFA upload.
        
        Args:
            filename: The filename of the signed PFA
            s3_path: The S3 path where the PFA is stored
            application_id: The application UID
            quote_id: The quote UID
            broker_signature_id: Optional broker signature ID
            insured_signature_id: Optional insured signature ID
            
        Returns:
            bool: True if tracking succeeded, False otherwise
        """
        from datetime import datetime, timezone
        
        metadata = {
            "signed_date": datetime.now(timezone.utc).isoformat(),
            "broker_signature_id": broker_signature_id,
            "insured_signature_id": insured_signature_id
        }
        
        return self.track_upload(
            filename=filename,
            s3_path=s3_path,
            file_type="SIGNED_PFA",
            application_id=application_id,
            quote_id=quote_id,
            metadata=metadata
        )
    
    def register_signature(
        self,
        filename: str,
        s3_path: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None
    ) -> bool:
        """
        Track a signature file upload.
        
        Args:
            filename: The filename of the signature
            s3_path: The S3 path where the signature is stored
            entity_type: Optional entity type
            entity_id: Optional entity ID
            
        Returns:
            bool: True if tracking succeeded, False otherwise
        """
        return self.track_upload(
            filename=filename,
            s3_path=s3_path,
            file_type="signature",
            entity_type=entity_type,
            entity_id=entity_id
        )

# Create a singleton instance
_file_registration_service = None

def get_file_registration_service() -> FileRegistrationService:
    """
    Get the singleton instance of the file registration service.
    
    Returns:
        FileRegistrationService: The file registration service instance
    """
    global _file_registration_service
    if _file_registration_service is None:
        _file_registration_service = FileRegistrationService()
    return _file_registration_service