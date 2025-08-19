#!/usr/bin/env python3
"""
AI Editorial Engine 啟動腳本
"""
if __name__ == "__main__":
    import uvicorn
    from core.config import settings
    
    uvicorn.run(
        "api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level="info"
    )