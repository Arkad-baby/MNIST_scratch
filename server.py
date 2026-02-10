from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware  # Add this import
from routes.users import router as user_router 
from routes.images import router as images_router 
from predict import router as predict_router

app = FastAPI(title="Simple Server")

# Include user API router
app.include_router(user_router)
app.include_router(images_router)
app.include_router(predict_router)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)


@app.get("/")
async def root():
    return JSONResponse({
        "message": "Server is running on port 8080",
        "status": "active"
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
