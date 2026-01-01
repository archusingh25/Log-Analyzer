"""Example usage of the Log Analyzer system."""

from src.analyzer import LogAnalyzer
from src.config import config

# Example log lines (Apache format)
example_logs = [
    '127.0.0.1 - - [25/Dec/2023:10:15:30 +0000] "GET /index.html HTTP/1.1" 200 1234',
    '192.168.1.1 - - [25/Dec/2023:10:15:31 +0000] "GET /api/users HTTP/1.1" 200 5678',
    '10.0.0.1 - - [25/Dec/2023:10:15:32 +0000] "POST /api/login HTTP/1.1" 401 123',
    '172.16.0.1 - - [25/Dec/2023:10:15:33 +0000] "GET /api/data HTTP/1.1" 500 0',
    '192.168.1.2 - - [25/Dec/2023:10:15:34 +0000] "GET /api/users HTTP/1.1" 200 5678',
    '10.0.0.2 - - [25/Dec/2023:10:15:35 +0000] "GET /api/status HTTP/1.1" 503 0',
    '127.0.0.1 - - [25/Dec/2023:10:15:36 +0000] "GET /index.html HTTP/1.1" 200 1234',
    '192.168.1.3 - - [25/Dec/2023:10:15:37 +0000] "POST /api/upload HTTP/1.1" 500 0',
]


def main():
    """Example usage."""
    print("Initializing Log Analyzer...")
    analyzer = LogAnalyzer()
    
    # Check health
    print("\n=== Health Check ===")
    health = analyzer.health_check()
    print(f"ElasticSearch: {health['elasticsearch']}")
    print(f"ML Models: {health['ml_models']}")
    print(f"Alerting: {health['alerting']}")
    
    # Analyze example logs
    print("\n=== Analyzing Logs ===")
    result = analyzer.analyze_logs_batch(example_logs, log_format='apache')
    print(f"Parsed: {result['parsed_count']} logs")
    print(f"Indexed: {result['indexed_count']} logs")
    
    # Get statistics
    print("\n=== Statistics ===")
    stats = analyzer.get_statistics(time_window_minutes=60)
    print(f"Total Logs: {stats['total_logs']}")
    print(f"Error Logs: {stats['error_logs']}")
    print(f"Error Rate: {stats['error_rate']:.2f}%")
    
    if stats['error_types']:
        print("\nError Types:")
        for error_type, count in stats['error_types'].items():
            print(f"  {error_type}: {count}")
    
    # Get anomalies
    print("\n=== Anomalies ===")
    anomalies = analyzer.get_anomalies(threshold=0.5, limit=10)
    print(f"Found {len(anomalies)} anomalies")
    for i, anomaly in enumerate(anomalies[:5], 1):
        print(f"{i}. Score: {anomaly.get('anomaly_score', 0):.3f}")
        print(f"   Message: {str(anomaly.get('message', ''))[:80]}...")
    
    # Get error patterns
    print("\n=== Error Patterns ===")
    patterns = analyzer.get_error_patterns()
    print(f"Detected {len(patterns)} error patterns")
    for pattern_id, pattern_info in patterns.items():
        print(f"\nPattern {pattern_id}:")
        print(f"  Count: {pattern_info['count']}")
        print(f"  Error Types: {pattern_info.get('error_types', [])}")
        if pattern_info.get('sample_messages'):
            print(f"  Sample: {pattern_info['sample_messages'][0][:60]}...")
    
    # Run monitoring
    print("\n=== Monitoring ===")
    monitor_result = analyzer.monitor_and_alert()
    print(f"Statistics: {monitor_result['statistics']}")
    print(f"Anomalies: {monitor_result['anomalies_count']}")
    
    print("\n=== Example Complete ===")


if __name__ == "__main__":
    main()

