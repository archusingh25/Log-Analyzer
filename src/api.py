"""FastAPI application for log analyzer."""

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
import logging
import uvicorn

from .analyzer import LogAnalyzer
from .config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Intelligent Log Analyzer & Alerting System",
    description="ML-based log analysis with anomaly detection and alerting",
    version="1.0.0"
)

# Initialize analyzer
analyzer = LogAnalyzer()


# Request/Response models
class LogAnalysisRequest(BaseModel):
    logs: List[str]
    log_format: Optional[str] = 'auto'


class StatisticsResponse(BaseModel):
    total_logs: int
    error_logs: int
    error_rate: float
    error_types: Dict[str, int]
    status_codes: Dict[str, int]


class HealthResponse(BaseModel):
    elasticsearch: str
    ml_models: Dict[str, str]
    alerting: str


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Intelligent Log Analyzer & Alerting System",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    health_status = analyzer.health_check()
    return health_status


@app.post("/analyze/file")
async def analyze_file(
    file_path: str,
    log_format: str = 'auto',
    background_tasks: BackgroundTasks = None
):
    """Analyze a log file."""
    try:
        result = analyzer.analyze_log_file(file_path, log_format)
        
        # Trigger monitoring in background
        if background_tasks:
            background_tasks.add_task(analyzer.monitor_and_alert)
        
        return result
    except Exception as e:
        logger.error(f"Error analyzing file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/logs")
async def analyze_logs(
    request: LogAnalysisRequest,
    background_tasks: BackgroundTasks = None
):
    """Analyze a batch of log lines."""
    try:
        result = analyzer.analyze_logs_batch(request.logs, request.log_format)
        
        # Trigger monitoring in background
        if background_tasks:
            background_tasks.add_task(analyzer.monitor_and_alert)
        
        return result
    except Exception as e:
        logger.error(f"Error analyzing logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/upload")
async def analyze_upload(
    file: UploadFile = File(...),
    log_format: str = 'auto',
    background_tasks: BackgroundTasks = None
):
    """Upload and analyze a log file."""
    try:
        # Read file content
        content = await file.read()
        lines = content.decode('utf-8').split('\n')
        
        result = analyzer.analyze_logs_batch(lines, log_format)
        
        # Trigger monitoring in background
        if background_tasks:
            background_tasks.add_task(analyzer.monitor_and_alert)
        
        return result
    except Exception as e:
        logger.error(f"Error analyzing uploaded file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/statistics", response_model=StatisticsResponse)
async def get_statistics(time_window_minutes: int = 60):
    """Get log statistics."""
    try:
        stats = analyzer.get_statistics(time_window_minutes)
        return stats
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/anomalies")
async def get_anomalies(threshold: float = 0.7, limit: int = 100):
    """Get detected anomalies."""
    try:
        anomalies = analyzer.get_anomalies(threshold, limit)
        return {
            'count': len(anomalies),
            'anomalies': anomalies
        }
    except Exception as e:
        logger.error(f"Error getting anomalies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/patterns")
async def get_patterns():
    """Get detected error patterns."""
    try:
        patterns = analyzer.get_error_patterns()
        return {
            'count': len(patterns),
            'patterns': patterns
        }
    except Exception as e:
        logger.error(f"Error getting patterns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/monitor")
async def trigger_monitoring():
    """Manually trigger monitoring and alerting."""
    try:
        result = analyzer.monitor_and_alert()
        return result
    except Exception as e:
        logger.error(f"Error in monitoring: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/retrain")
async def retrain_models():
    """Retrain ML models."""
    try:
        result = analyzer.retrain_models()
        return result
    except Exception as e:
        logger.error(f"Error retraining models: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/alerts/history")
async def get_alert_history(limit: int = 100):
    """Get alert history."""
    try:
        history = analyzer.alert_manager.get_alert_history(limit)
        return {
            'count': len(history),
            'alerts': history
        }
    except Exception as e:
        logger.error(f"Error getting alert history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

