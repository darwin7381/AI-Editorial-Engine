"""
AI Editorial Engine FastAPI 主應用
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import uvicorn
from typing import Dict, Any

from ..core.config import settings
from ..core.logging import setup_logging, get_logger
from ..workflows.filter_workflow import FilterWorkflow
from ..models.workflow import FilterWorkflowState, WorkflowStatus

# 設置日誌
setup_logging()
logger = get_logger(__name__)

# 全域工作流程實例
filter_workflow = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """應用生命週期管理"""
    global filter_workflow
    
    logger.info("Starting AI Editorial Engine...")
    
    try:
        # 初始化工作流程
        filter_workflow = FilterWorkflow()
        logger.info("Filter workflow initialized successfully")
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}")
        raise
    finally:
        # 清理資源
        logger.info("Shutting down AI Editorial Engine...")
        if filter_workflow:
            await filter_workflow.cleanup()


# 創建 FastAPI 應用
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered content filtering and editorial system for Kripto Saat",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# 添加 CORS 中間件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生產環境中應該限制來源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全域異常處理"""
    logger.error(f"Global exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


@app.get("/")
async def root():
    """根端點"""
    return {
        "message": "AI Editorial Engine is running",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """健康檢查"""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "timestamp": "2024-01-01T00:00:00Z"  # 實際應該使用 datetime.now()
    }


@app.get("/health/workflows")
async def workflow_health():
    """工作流程健康檢查"""
    global filter_workflow
    
    health_status = {
        "filter_workflow": {
            "status": "healthy" if filter_workflow else "not_initialized",
            "workflow_id": filter_workflow.workflow_id if filter_workflow else None
        }
    }
    
    return health_status


@app.post("/filter/process")
async def process_filter_workflow(background_tasks: BackgroundTasks):
    """執行過濾工作流程"""
    global filter_workflow
    
    if not filter_workflow:
        raise HTTPException(status_code=503, detail="Filter workflow not initialized")
    
    try:
        logger.info("Starting filter workflow processing")
        
        # 執行工作流程
        result = await filter_workflow.process()
        
        return {
            "workflow_id": result["workflow_id"],
            "status": result["status"],
            "progress": result["progress"],
            "current_step": result["current_step"],
            "statistics": {
                "total_raw_events": result.get("total_raw_events", 0),
                "total_aggregated_events": result.get("total_aggregated_events", 0),
                "total_filtered_events": result.get("total_filtered_events", 0),
                "events_for_flash": result.get("events_for_flash", 0),
                "events_for_article": result.get("events_for_article", 0),
                "events_for_both": result.get("events_for_both", 0)
            },
            "messages": result.get("messages", [])[-5:],  # 只返回最後5條訊息
            "completed_at": result.get("completed_at"),
            "error_message": result.get("error_message")
        }
        
    except Exception as e:
        logger.error(f"Filter workflow processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Workflow processing failed: {str(e)}")


@app.get("/filter/stats")
async def get_filter_stats():
    """獲取過濾工作流程統計資訊"""
    global filter_workflow
    
    if not filter_workflow:
        raise HTTPException(status_code=503, detail="Filter workflow not initialized")
    
    try:
        stats = filter_workflow.get_workflow_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get filter stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@app.post("/test/filter-agents")
async def test_filter_agents():
    """測試過濾代理功能"""
    global filter_workflow
    
    if not filter_workflow:
        raise HTTPException(status_code=503, detail="Filter workflow not initialized")
    
    try:
        # 創建測試資料
        from ..models.event import RawEvent, EventCategory, ProcessingStatus
        from datetime import datetime
        
        test_events = [
            RawEvent(
                id=1,
                title="Bitcoin 價格突破 $50,000",
                content="Bitcoin 今日突破 $50,000 大關，創下新高記錄...",
                source="CoinDesk",
                url="https://example.com/bitcoin-50k",
                published_time=datetime.now(),
                crawled_time=datetime.now(),
                content_hash="test_hash_1",
                category=EventCategory.BITCOIN,
                processing_status=ProcessingStatus.PENDING
            ),
            RawEvent(
                id=2,
                title="以太坊 2.0 升級完成",
                content="以太坊成功完成 2.0 升級，轉向 PoS 共識機制...",
                source="CoinTelegraph",
                url="https://example.com/eth-upgrade",
                published_time=datetime.now(),
                crawled_time=datetime.now(),
                content_hash="test_hash_2",
                category=EventCategory.ETHEREUM,
                processing_status=ProcessingStatus.PENDING
            )
        ]
        
        # 測試事件聚合
        aggregation_result = await filter_workflow.event_aggregator._execute_with_tracking({
            "raw_events": test_events
        })
        
        # 測試內容篩選
        filter_result = await filter_workflow.content_filter._execute_with_tracking({
            "aggregated_events": aggregation_result["aggregated_events"]
        })
        
        # 測試策略決定
        strategy_result = await filter_workflow.strategy_decider._execute_with_tracking({
            "filtered_events": filter_result["filtered_events"]
        })
        
        return {
            "message": "Filter agents test completed successfully",
            "results": {
                "aggregation": {
                    "input_events": len(test_events),
                    "output_events": len(aggregation_result["aggregated_events"]),
                    "token_usage": aggregation_result.get("token_usage", 0)
                },
                "filtering": {
                    "input_events": len(aggregation_result["aggregated_events"]),
                    "output_events": len(filter_result["filtered_events"]),
                    "token_usage": filter_result.get("token_usage", 0)
                },
                "strategy": {
                    "input_events": len(filter_result["filtered_events"]),
                    "output_events": len(strategy_result["filtered_events"]),
                    "strategy_stats": strategy_result.get("strategy_statistics", {}),
                    "token_usage": strategy_result.get("token_usage", 0)
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Filter agents test failed: {e}")
        raise HTTPException(status_code=500, detail=f"Test failed: {str(e)}")


if __name__ == "__main__":
    uvicorn.run(
        "ai_editorial_engine.api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
