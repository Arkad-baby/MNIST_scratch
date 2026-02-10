import re
from typing import  Optional
from pydantic import BaseModel, validator

# 2. Regex Patterns
EMAIL_REGEX = r'^[a-z0-9]+[\._]?[a-z0-9]+[@]\w+[.]\w{2,3}$'
# Password: Min 8 chars, 1 uppercase, 1 lowercase, 1 number
PWD_REGEX = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[A-Za-z\d@$!%*?&]{8,}$"


class UserCreate(BaseModel):
    email: str
    name: str
    password: str  # User sends plain password
    profile_pic: Optional[str] = None
    has_profile_pic: Optional[bool] = False
    
    @validator('email')
    def validate_email(cls, v):
        if not re.match(EMAIL_REGEX, v):
            raise ValueError('Invalid email format')
        return v.lower()
    
    @validator('password')
    def validate_password(cls, v):
        if not re.match(PWD_REGEX, v):
            raise ValueError(
                'Password must be at least 8 characters long, '
                'contain at least one uppercase letter, '
                'one lowercase letter, and one number'
            )
        return v
    
    
# Request Models
class UserLogin(BaseModel):
    email: str
    password: str
    
    @validator('email')
    def validate_email(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Email is required')
        if not re.match(EMAIL_REGEX, v.lower()):
            raise ValueError('Invalid email format')
        return v.lower().strip()
    
    @validator('password')
    def validate_password(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Password is required')
        return v