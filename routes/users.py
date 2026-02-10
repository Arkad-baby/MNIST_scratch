from db.db import supabase
from fastapi import APIRouter,  HTTPException
from passlib.context import CryptContext
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from validation.user_val import UserCreate,UserLogin

router = APIRouter(prefix="/users", tags=["Users"])

# 1. Setup Password Hashing (bcrypt)
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    profile_pic: Optional[str] = None
    has_profile_pic: Optional[bool] = False
    created_at: Optional[str] = None

class LoginResponse(BaseModel):
    message: str
    user: UserResponse



# LOGIN ENDPOINT
@router.post("/login", response_model=LoginResponse, status_code=200)
async def login_user(credentials: UserLogin):
    """
    Authenticate user with email and password.
    Returns user data if credentials are valid.
    """
    try:
        # Fetch user by email
        response = supabase.table("users").select("*").eq("email", credentials.email).execute()
        
        # Check if user exists
        if not response.data or len(response.data) == 0:
            raise HTTPException(
                status_code=401, 
                detail="Invalid email or password"  # Don't reveal which one is wrong for security
            )
        
        user_data = response.data[0]
        
        # Verify password
        if not pwd_context.verify(credentials.password, user_data.get("hashed_password", "")):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )
        
        # Remove sensitive data before returning
        user_data.pop("hashed_password", None)
        
        return {
            "message": "Login successful",
            "user": user_data
        }
        
    except HTTPException:
        raise
    except ValueError as ve:
        # Validation errors from Pydantic
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"An error occurred during login. Please try again later."
        )

# 5. Create User (POST)
@router.post("/register", response_model=UserResponse, status_code=201)
async def create_user(user: UserCreate):
    """
    Create a new user with hashed password.
    """
    try:
        # Check if user already exists
        existing_user = supabase.table("users").select("email").eq("email", user.email).execute()
        if existing_user.data:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Hash the password
        hashed_password = pwd_context.hash(user.password)
        
        # Prepare user data
        user_data = {
            "email": user.email,
            "name": user.name,
            "hashed_password": hashed_password,
            "profile_pic": user.profile_pic,
            "has_profile_pic": user.has_profile_pic,
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Insert user into database
        response = supabase.table("users").insert(user_data).execute()
        
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to create user")
        
        return response.data[0]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating user: {str(e)}")



# 4. Get All Users
@router.get("/", response_model=List[UserResponse])
async def get_all_users():
    """
    Retrieve all users from the database.
    """
    try:
        response = supabase.table("users").select("*").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching users: {str(e)}")

# 5. Get User by ID
@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(user_id: int):
    """
    Retrieve a specific user by their ID.
    """
    try:
        response = supabase.table("users").select("*").eq("id", user_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="User not found")
        
        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching user: {str(e)}")

# 6. Get User by Email (Optional)
@router.get("/email/{email}", response_model=UserResponse)
async def get_user_by_email(email: str):
    """
    Retrieve a specific user by their email.
    """
    try:
        response = supabase.table("users").select("*").eq("email", email).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="User not found")
        
        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching user: {str(e)}")
    
    
