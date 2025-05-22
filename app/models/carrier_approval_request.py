# Puedes poner esto en el mismo archivo del router si es algo simple

class CarrierApprovalRequest(BaseModel):
    carrier_id: int
    approved: bool
