from fastapi import FastAPI
from app.core.config import settings
from app.api.routes import script, image, audio, video, factory, animation

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Backend for the Automated Content Factory Platform"
)

# Register our script router with a v1 prefix
app.include_router(script.router, prefix="/api/v1/scripts", tags=["Scripts"])
app.include_router(image.router, prefix="/api/v1/images", tags=["Images"])
app.include_router(audio.router, prefix="/api/v1/audio", tags=["Audio"])
app.include_router(video.router, prefix="/api/v1/video", tags=["Video"])
app.include_router(factory.router, prefix="/api/v1/factory", tags=["Factory"])
app.include_router(animation.router, prefix="/api/v1/animation", tags=["Animation"])

# A simple health check endpoint
@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "version": settings.VERSION}

if __name__ == "__main__":
    import uvicorn
    # When running directly, we start the uvicorn server
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)