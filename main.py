"""Main entry point for the log analyzer system."""

import logging
import sys
from pathlib import Path
import argparse
import schedule
import time
from typing import List

from src.analyzer import LogAnalyzer
from src.config import config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('log_analyzer.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def analyze_files(file_paths: List[str], log_format: str = 'auto'):
    """Analyze log files."""
    analyzer = LogAnalyzer()
    
    for file_path in file_paths:
        logger.info(f"Analyzing file: {file_path}")
        result = analyzer.analyze_log_file(file_path, log_format)
        logger.info(f"Analysis result: {result}")


def run_monitoring():
    """Run continuous monitoring."""
    analyzer = LogAnalyzer()
    
    # Check health
    health = analyzer.health_check()
    if health['elasticsearch'] != 'healthy':
        logger.error("ElasticSearch is not healthy. Please check connection.")
        return
    
    logger.info("Starting continuous monitoring...")
    
    # Schedule tasks
    check_interval = config.get('monitoring', {}).get('check_interval_seconds', 60)
    retrain_interval_anomaly = config.get('ml_models', {}).get('anomaly_detection', {}).get('retrain_interval_hours', 24)
    retrain_interval_pattern = config.get('ml_models', {}).get('error_pattern_detection', {}).get('retrain_interval_hours', 12)
    
    # Schedule monitoring
    schedule.every(check_interval).seconds.do(analyzer.monitor_and_alert)
    
    # Schedule model retraining
    schedule.every(retrain_interval_anomaly).hours.do(analyzer.retrain_models)
    
    # Initial model training if needed
    if not analyzer.ml_manager.anomaly_detector.is_trained:
        logger.info("Training initial models...")
        analyzer.retrain_models()
    
    # Run scheduled tasks
    while True:
        schedule.run_pending()
        time.sleep(1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Intelligent Log Analyzer & Alerting System')
    parser.add_argument('--files', nargs='+', help='Log files to analyze')
    parser.add_argument('--format', default='auto', help='Log format (auto, apache, nginx, json, syslog)')
    parser.add_argument('--monitor', action='store_true', help='Run continuous monitoring')
    parser.add_argument('--retrain', action='store_true', help='Retrain ML models')
    parser.add_argument('--statistics', action='store_true', help='Show statistics')
    parser.add_argument('--time-window', type=int, default=60, help='Time window in minutes for statistics')
    
    args = parser.parse_args()
    
    analyzer = LogAnalyzer()
    
    if args.monitor:
        run_monitoring()
    elif args.retrain:
        logger.info("Retraining ML models...")
        result = analyzer.retrain_models()
        logger.info(f"Retraining result: {result}")
    elif args.statistics:
        stats = analyzer.get_statistics(args.time_window)
        print(f"\nStatistics (last {args.time_window} minutes):")
        print(f"  Total Logs: {stats['total_logs']}")
        print(f"  Error Logs: {stats['error_logs']}")
        print(f"  Error Rate: {stats['error_rate']:.2f}%")
        print(f"\nError Types:")
        for error_type, count in stats['error_types'].items():
            print(f"  {error_type}: {count}")
        print(f"\nStatus Codes:")
        for status_code, count in stats['status_codes'].items():
            print(f"  {status_code}: {count}")
    elif args.files:
        analyze_files(args.files, args.format)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

