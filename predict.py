from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
import numpy as np
from PIL import Image
import io
import base64

# Import your model
from main import load_trained_model

router = APIRouter(prefix="/predict", tags=["Predictions"])

# Load model once when server starts
try:
    model = load_trained_model("weights/mnist_weights.npz")
    print("✓ MNIST model loaded successfully!")
except Exception as e:
    print(f"✗ Failed to load model: {e}")
    model = None

def softmax(x):
    """Convert raw scores to probabilities"""
    exp_x = np.exp(x - np.max(x))  # Subtract max for numerical stability
    return exp_x / np.sum(exp_x)


# Request/Response Models
class PredictionRequest(BaseModel):
    image_data: str  # Base64 encoded image

class PredictionResponse(BaseModel):
    predicted_digit: int
    confidence: float
    all_probabilities: list

def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """Convert image to 28x28 grayscale and normalize to 0-1"""
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img = img.convert('L')
        img = img.resize((28, 28), Image.Resampling.LANCZOS)
        img_array = np.array(img)
        
        # Invert if needed (MNIST is white on black)
        if np.mean(img_array) > 127:
            img_array = 255 - img_array
        
        # Normalize
        img_array = img_array / 255.0
        
        # Debug info
        print(f"[DEBUG] Image stats - Min: {np.min(img_array):.3f}, Max: {np.max(img_array):.3f}, Mean: {np.mean(img_array):.3f}")
        
        return img_array.flatten()
        
    except Exception as e:
        raise ValueError(f"Error preprocessing image: {str(e)}")

# Endpoint 1: Predict from base64 image
@router.post("/base64", response_model=PredictionResponse)
async def predict_from_base64(request: PredictionRequest):
    """
    Predict digit from base64 encoded image
    """
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    
    try:
        # Decode base64
        if 'base64,' in request.image_data:
            image_data = request.image_data.split('base64,')[1]
        else:
            image_data = request.image_data
        
        image_bytes = base64.b64decode(image_data)
        
        # Preprocess
        processed_image = preprocess_image(image_bytes)
        
        # Predict
        output = model.predict(processed_image.reshape(1, -1))
        
        # Get prediction
        predicted_digit = int(np.argmax(output))
        probabilities = output[0].tolist()
        confidence = float(np.max(output))
        
        return {
            "predicted_digit": predicted_digit,
            "confidence": confidence,
            "all_probabilities": probabilities
        }
        
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

@router.post("/upload", response_model=PredictionResponse)
async def predict_from_upload(file: UploadFile = File(...)):
    """
    Predict digit from uploaded image file
    """
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Read file
        contents = await file.read()
        
        # Preprocess
        processed_image = preprocess_image(contents)
        
        # Predict
        output = model.predict(processed_image.reshape(1, -1))
        
        # Apply softmax to get probabilities
        probabilities = softmax(output[0])
        
        # Get prediction
        predicted_digit = int(np.argmax(probabilities))
        confidence = float(np.max(probabilities))
        
        print(f"Debug - Raw output: {output[0]}")
        print(f"Debug - Probabilities: {probabilities}")
        print(f"Debug - Predicted: {predicted_digit}, Confidence: {confidence:.4f}")
        
        return {
            "predicted_digit": predicted_digit,
            "confidence": confidence,
            "all_probabilities": probabilities.tolist()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


# Endpoint 3: Predict from image stored in database
@router.get("/image/{image_id}", response_model=PredictionResponse)
async def predict_from_database_image(image_id: int):
    """
    Predict digit from image already stored in database
    """
    from db.db import supabase
    
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    
    try:
        # Get image from database
        response = supabase.table("images").select("*").eq("id", image_id).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Image not found")
        
        img_data = response.data[0]
        
        # Extract base64 data
        base64_str = img_data['image_data']
        if 'base64,' in base64_str:
            base64_str = base64_str.split('base64,')[1]
        
        image_bytes = base64.b64decode(base64_str)
        
        # Preprocess
        processed_image = preprocess_image(image_bytes)
        
        # Predict
        output = model.predict(processed_image.reshape(1, -1))
        
        # Get prediction
        predicted_digit = int(np.argmax(output))
        probabilities = output[0].tolist()
        confidence = float(np.max(output))
        
        return {
            "predicted_digit": predicted_digit,
            "confidence": confidence,
            "all_probabilities": probabilities
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

# Endpoint 4: Health check
@router.get("/health")
async def health_check():
    """
    Check if model is loaded and ready
    """
    if model is None:
        return {
            "status": "error",
            "message": "Model not loaded"
        }
    return {
        "status": "healthy",
        "message": "Model is loaded and ready for predictions"
    }