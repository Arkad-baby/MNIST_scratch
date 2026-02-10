from typing import List, Optional
from pydantic import BaseModel
from PIL import Image
import base64
import io
from fastapi import APIRouter, HTTPException, UploadFile, File, Form


# Response Models
class ImageResponse(BaseModel):
    id: int
    name: str
    image_data: str
    size: str
    user_id: int
    created_at: Optional[str] = None

# Helper function to resize and convert image to 28x28 grayscale
def resize_image_to_28x28(image_data: str) -> str:
    """
    Resize image to 28x28 pixels, convert to grayscale, and return as base64 string.
    Accepts base64 encoded image data.
    """
    try:
        # Remove data URL prefix if present (e.g., "data:image/png;base64,")
        if 'base64,' in image_data:
            image_data = image_data.split('base64,')[1]
        
        # Remove any whitespace or newlines
        image_data = image_data.strip().replace('\n', '').replace('\r', '').replace(' ', '')
        
        # Decode base64 to bytes
        try:
            image_bytes = base64.b64decode(image_data)
        except Exception as e:
            raise ValueError(f"Invalid base64 encoding: {str(e)}")
        
        # Validate that we have actual data
        if len(image_bytes) == 0:
            raise ValueError("Decoded image data is empty")
        
        # Open image with PIL
        try:
            image = Image.open(io.BytesIO(image_bytes))
        except Exception as e:
            raise ValueError(f"Cannot open image: {str(e)}")
        
        # Convert to grayscale (L mode)
        grayscale_image = image.convert('L')
        
        # Resize to 28x28 using LANCZOS resampling (high quality)
        resized_image = grayscale_image.resize((28, 28), Image.Resampling.LANCZOS)
        
        # Convert back to base64
        buffered = io.BytesIO()
        resized_image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    except ValueError as ve:
        raise ve
    except Exception as e:
        raise ValueError(f"Invalid image data: {str(e)}")

# Helper function to process uploaded file
async def process_uploaded_file(file: UploadFile) -> str:
    """
    Process uploaded file, convert to grayscale, resize to 28x28, and return as base64 image.
    """
    try:
        # Read file content
        contents = await file.read()
        
        if len(contents) == 0:
            raise ValueError("Uploaded file is empty")
        
        # Open image with PIL
        try:
            image = Image.open(io.BytesIO(contents))
        except Exception as e:
            raise ValueError(f"Cannot open image file: {str(e)}")
        
        # Convert to grayscale (L mode)
        grayscale_image = image.convert('L')
        
        # Resize to 28x28
        resized_image = grayscale_image.resize((28, 28), Image.Resampling.LANCZOS)
        
        # Convert to base64
        buffered = io.BytesIO()
        resized_image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    except ValueError as ve:
        raise ve
    except Exception as e:
        raise ValueError(f"Invalid image file: {str(e)}")