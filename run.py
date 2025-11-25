import uvicorn
from src.config import settings

if __name__ == "__main__":
    # This entry point solves all import path issues
    uvicorn.run(
        "src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False  # False is best for production/PM2
    )