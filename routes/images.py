from db.db import supabase
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from utils.image_resize import ImageResponse,resize_image_to_28x28,process_uploaded_file


router = APIRouter(prefix="/images", tags=["Images"])

# Request Models
class ImageCreate(BaseModel):
    name: str
    image_data: str  # Base64 encoded image
    user_id: int

class ImageUpdate(BaseModel):
    name: Optional[str] = None


# 1. CREATE IMAGE (with base64 data)
@router.post("/", response_model=ImageResponse, status_code=201)
async def create_image(image: ImageCreate):
    """
    Create a new image (automatically resized to 28x28).
    Accepts base64 encoded image data.
    """
    try:
        # Check if user exists
        user_check = supabase.table("users").select("id").eq("id", image.user_id).execute()
        if not user_check.data:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Resize image to 28x28
        try:
            resized_image_data = resize_image_to_28x28(image.image_data)
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        
        # Prepare image data
        image_data = {
            "name": image.name,
            "image_data": resized_image_data,
            "size": "28x28",
            "user_id": image.user_id,
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Insert image into database
        response = supabase.table("images").insert(image_data).execute()
        
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to create image")
        
        return response.data[0]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating image: {str(e)}")

# 2. CREATE IMAGE (with file upload)
@router.post("/upload", response_model=ImageResponse, status_code=201)
async def upload_image(
    name: str = Form(...),
    user_id: int = Form(...),
    file: UploadFile = File(...)
):
    """
    Upload an image file (automatically resized to 28x28).
    Accepts image file upload (jpg, png, etc.).
    """
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Check if user exists
        user_check = supabase.table("users").select("id").eq("id", user_id).execute()
        if not user_check.data:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Process and resize image
        try:
            resized_image_data = await process_uploaded_file(file)
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))
        
        # Prepare image data
        image_data = {
            "name": name,
            "image_data": resized_image_data,
            "size": "28x28",
            "user_id": user_id,
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Insert image into database
        response = supabase.table("images").insert(image_data).execute()
        
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to upload image")
        
        return response.data[0]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading image: {str(e)}")

# 3. GET ALL IMAGES
@router.get("/", response_model=List[ImageResponse])
async def get_all_images():
    """
    Retrieve all images from the database.
    """
    try:
        response = supabase.table("images").select("*").execute()
        return response.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching images: {str(e)}")

# 4. GET IMAGE BY ID
@router.get("/{image_id}", response_model=ImageResponse)
async def get_image_by_id(image_id: int):
    """
    Retrieve a specific image by its ID.
    """
    try:
        response = supabase.table("images").select("*").eq("id", image_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Image not found")
        
        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching image: {str(e)}")

# 5. GET ALL IMAGES BY USER ID
@router.get("/user/{user_id}", response_model=List[ImageResponse])
async def get_images_by_user(user_id: int):
    """
    Retrieve all images for a specific user.
    """
    try:
        # Check if user exists
        user_check = supabase.table("users").select("id").eq("id", user_id).execute()
        if not user_check.data:
            raise HTTPException(status_code=404, detail="User not found")
        
        response = supabase.table("images").select("*").eq("user_id", user_id).execute()
        return response.data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching images: {str(e)}")

# 6. UPDATE IMAGE (name only, image_data cannot be updated)
@router.put("/{image_id}", response_model=ImageResponse)
async def update_image(image_id: int, image_update: ImageUpdate):
    """
    Update image name.
    """
    try:
        # Check if image exists
        existing_image = supabase.table("images").select("*").eq("id", image_id).execute()
        if not existing_image.data:
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Prepare update data
        update_data = {}
        if image_update.name is not None:
            update_data["name"] = image_update.name
        
        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        # Update image
        response = supabase.table("images").update(update_data).eq("id", image_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=500, detail="Failed to update image")
        
        return response.data[0]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating image: {str(e)}")

# 7. DELETE IMAGE
@router.delete("/{image_id}", status_code=200)
async def delete_image(image_id: int):
    """
    Delete an image by its ID.
    """
    try:
        # Check if image exists
        existing_image = supabase.table("images").select("*").eq("id", image_id).execute()
        if not existing_image.data:
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Delete image
        response = supabase.table("images").delete().eq("id", image_id).execute()
        
        return {
            "message": "Image deleted successfully",
            "deleted_image_id": image_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting image: {str(e)}")

