"""Main log analyzer orchestrator."""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path
import time

from .log_parser import LogParser
from .elasticsearch_client import ElasticsearchClient
from .ml_models import MLModelManager
from .alerting import AlertManager
from .config import config

logger = logging.getLogger(__name__)


class LogAnalyzer:
    """Main log analyzer orchestrator."""
    
    def __init__(self):
        """Initialize log analyzer."""
        # Initialize components
        parser_config = config.get('log_parser', {})
        self.parser = LogParser(
            timezone=parser_config.get('default_timezone', 'UTC')
        )
        
        es_config = config.get_elasticsearch_config()
        self.es_client = ElasticsearchClient(es_config)
        
        ml_config = config.get('ml_models', {})
        self.ml_manager = MLModelManager(ml_config)
        
        alert_config = config.get_alerting_config()
        self.alert_manager = AlertManager(alert_config)
        
        self.batch_size = parser_config.get('batch_size', 1000)
    
    def analyze_log_file(self, file_path: str, log_format: str = 'auto') -> Dict[str, Any]:
        """Analyze a log file."""
        logger.info(f"Analyzing log file: {file_path}")
        
        # Parse logs
        parsed_logs = self.parser.parse_file(file_path, log_format)
        logger.info(f"Parsed {len(parsed_logs)} log entries")
        
        if not parsed_logs:
            return {
                'status': 'success',
                'parsed_count': 0,
                'indexed_count': 0,
                'errors': 0
            }
        
        # Index to ElasticSearch
        indexed_count = self.es_client.bulk_index_logs(parsed_logs)
        logger.info(f"Indexed {indexed_count} logs to ElasticSearch")
        
        # Run ML analysis
        anomaly_scores, cluster_ids = self.ml_manager.predict(parsed_logs)
        
        # Update logs with ML scores
        for i, log in enumerate(parsed_logs):
            log['anomaly_score'] = anomaly_scores[i]
            log['cluster_id'] = cluster_ids[i]
        
        # Re-index with ML scores
        if indexed_count > 0:
            self.es_client.bulk_index_logs(parsed_logs)
        
        # Get statistics
        error_count = sum(1 for log in parsed_logs if log.get('is_error', False))
        
        return {
            'status': 'success',
            'parsed_count': len(parsed_logs),
            'indexed_count': indexed_count,
            'errors': error_count,
            'anomalies': sum(1 for score in anomaly_scores if score >= 0.7)
        }
    
    def analyze_logs_batch(self, logs: List[str], log_format: str = 'auto') -> Dict[str, Any]:
        """Analyze a batch of log lines."""
        parsed_logs = []
        
        for line in logs:
            parsed = self.parser.parse_line(line, log_format)
            if parsed:
                parsed_logs.append(parsed)
        
        if not parsed_logs:
            return {'status': 'success', 'parsed_count': 0}
        
        # Index to ElasticSearch
        indexed_count = self.es_client.bulk_index_logs(parsed_logs)
        
        # Run ML analysis
        anomaly_scores, cluster_ids = self.ml_manager.predict(parsed_logs)
        
        # Update with ML scores
        for i, log in enumerate(parsed_logs):
            log['anomaly_score'] = anomaly_scores[i]
            log['cluster_id'] = cluster_ids[i]
        
        # Re-index
        if indexed_count > 0:
            self.es_client.bulk_index_logs(parsed_logs)
        
        return {
            'status': 'success',
            'parsed_count': len(parsed_logs),
            'indexed_count': indexed_count
        }
    
    def monitor_and_alert(self) -> Dict[str, Any]:
        """Monitor logs and send alerts if needed."""
        logger.info("Running monitoring and alerting check")
        
        # Get recent statistics
        time_window = config.get('alerting', {}).get('thresholds', {}).get('time_window_minutes', 5)
        statistics = self.es_client.get_error_statistics(time_window_minutes=time_window)
        
        # Get anomalies
        anomaly_threshold = config.get('alerting', {}).get('thresholds', {}).get('anomaly_score_threshold', 0.7)
        anomalies = self.es_client.get_anomalies(threshold=anomaly_threshold, limit=50)
        
        # Check and send alerts
        self.alert_manager.check_and_alert(statistics, anomalies)
        
        return {
            'statistics': statistics,
            'anomalies_count': len(anomalies),
            'alerts_sent': len(self.alert_manager.alert_history)
        }
    
    def retrain_models(self) -> Dict[str, Any]:
        """Retrain ML models with recent logs."""
        logger.info("Retraining ML models")
        
        # Get logs from last 24 hours
        time_window = 24 * 60  # 24 hours in minutes
        errors = self.es_client.get_errors(time_window_minutes=time_window, limit=10000)
        
        if len(errors) < 100:
            logger.warning(f"Not enough logs for retraining (got {len(errors)})")
            return {'status': 'insufficient_data', 'logs_count': len(errors)}
        
        # Train models
        self.ml_manager.train_models(errors)
        
        logger.info("Models retrained successfully")
        return {
            'status': 'success',
            'logs_used': len(errors),
            'patterns_detected': len(self.ml_manager.get_patterns())
        }
    
    def get_statistics(self, time_window_minutes: int = 60) -> Dict[str, Any]:
        """Get log statistics."""
        return self.es_client.get_error_statistics(time_window_minutes=time_window_minutes)
    
    def get_anomalies(self, threshold: float = 0.7, limit: int = 100) -> List[Dict[str, Any]]:
        """Get anomalies."""
        return self.es_client.get_anomalies(threshold=threshold, limit=limit)
    
    def get_error_patterns(self) -> Dict[int, Dict[str, Any]]:
        """Get detected error patterns."""
        return self.ml_manager.get_patterns()
    
    def health_check(self) -> Dict[str, Any]:
        """Check system health."""
        es_healthy = self.es_client.health_check()
        
        return {
            'elasticsearch': 'healthy' if es_healthy else 'unhealthy',
            'ml_models': {
                'anomaly_detector': 'trained' if self.ml_manager.anomaly_detector.is_trained else 'not_trained',
                'pattern_detector': 'trained' if self.ml_manager.pattern_detector.is_trained else 'not_trained'
            },
            'alerting': 'enabled' if self.alert_manager.enabled else 'disabled'
        }

