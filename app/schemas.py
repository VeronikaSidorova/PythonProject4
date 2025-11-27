from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List


class OperatorBase(BaseModel):
    name: str
    email: EmailStr
    is_active: bool = True
    load_limit: int = 5


class OperatorCreate(OperatorBase):
    pass


class OperatorUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None
    load_limit: Optional[int] = None


class Operator(OperatorBase):
    id: int
    current_load: int
    created_at: datetime

    class Config:
        from_attributes = True


class LeadBase(BaseModel):
    email: EmailStr
    phone: Optional[str] = None
    name: Optional[str] = None


class LeadCreate(LeadBase):
    pass


class Lead(LeadBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class SourceBase(BaseModel):
    name: str
    description: Optional[str] = None


class SourceCreate(SourceBase):
    pass


class Source(SourceBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class AssignmentBase(BaseModel):
    operator_id: int
    source_id: int
    weight: int = 1


class AssignmentCreate(AssignmentBase):
    pass


class Assignment(AssignmentBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ContactBase(BaseModel):
    source_id: int
    message: Optional[str] = None


class ContactCreate(BaseModel):
    lead_email: EmailStr
    source_id: int
    message: Optional[str] = None
    lead_phone: Optional[str] = None
    lead_name: Optional[str] = None


class Contact(ContactBase):
    id: int
    lead_id: int
    operator_id: Optional[int]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ContactDetail(Contact):
    lead: Optional[Lead] = None
    source: Optional[Source] = None
    operator: Optional[Operator] = None


class ContactWithLead(Contact):
    lead_email: Optional[str] = None
    lead_phone: Optional[str] = None
    lead_name: Optional[str] = None

    class Config:
        from_attributes = True


class DistributionResponse(BaseModel):
    contact: Contact
    assigned_operator: Optional[Operator] = None
    message: str