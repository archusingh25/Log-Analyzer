# Intelligent Log Analyzer & Alerting System

A comprehensive log analysis system with ML-based anomaly detection and error pattern recognition, built with Python, ElasticSearch, and machine learning models.

## Features

- **Multi-format Log Parsing**: Supports Apache, Nginx, JSON, Syslog, and common log formats
- **ElasticSearch Integration**: Efficient log storage, indexing, and search capabilities
- **ML-based Anomaly Detection**: Isolation Forest algorithm for detecting unusual patterns
- **Error Pattern Recognition**: DBSCAN clustering to identify recurring error patterns
- **Intelligent Alerting**: Multi-channel alerting (Telegram, Webhook, Email) with configurable thresholds
- **REST API**: FastAPI-based API for programmatic access
- **Real-time Monitoring**: Continuous monitoring with scheduled checks and model retraining

## Architecture

```
┌─────────────┐
│ Log Parser  │ → Parse various log formats
└─────────────┘
       ↓
┌─────────────┐
│ ElasticSearch│ → Store and index logs
└─────────────┘
       ↓
┌─────────────┐
│ ML Models   │ → Anomaly detection & pattern recognition
└─────────────┘
       ↓
┌─────────────┐
│ Alerting    │ → Send notifications
└─────────────┘
```

## Installation

### Prerequisites

- Python 3.8+
- ElasticSearch 7.x or 8.x
- pip

### Setup

1. **Clone the repository**:
```bash
git clone <repository-url>
cd Log-Analyzer
```

2. **Create virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Set up ElasticSearch**:
   - Install and start ElasticSearch (default: localhost:9200)
   - Or update `config.yaml` with your ElasticSearch connection details

5. **Configure the system**:
   - Copy `.env.example` to `.env` and fill in your configuration
   - Update `config.yaml` with your preferences

## Configuration

### config.yaml

Main configuration file with settings for:
- ElasticSearch connection
- Log parser settings
- ML model parameters
- Alerting thresholds and channels

### .env

Environment variables for sensitive data:
- ElasticSearch credentials
- Telegram bot token and chat ID
- Webhook URLs
- Email SMTP settings

## Usage

### Command Line Interface

**Analyze log files**:
```bash
python main.py --files /path/to/logfile.log --format apache
```

**Run continuous monitoring**:
```bash
python main.py --monitor
```

**Retrain ML models**:
```bash
python main.py --retrain
```

**View statistics**:
```bash
python main.py --statistics --time-window 60
```

### REST API

Start the API server:
```bash
python -m src.api
# Or
uvicorn src.api:app --host 0.0.0.0 --port 8000
```

**API Endpoints**:

- `GET /` - Service information
- `GET /health` - Health check
- `POST /analyze/file` - Analyze a log file
- `POST /analyze/logs` - Analyze log lines
- `POST /analyze/upload` - Upload and analyze a log file
- `GET /statistics` - Get log statistics
- `GET /anomalies` - Get detected anomalies
- `GET /patterns` - Get error patterns
- `POST /monitor` - Trigger monitoring
- `POST /retrain` - Retrain ML models
- `GET /alerts/history` - Get alert history

**Example API calls**:

```bash
# Analyze a file
curl -X POST "http://localhost:8000/analyze/file?file_path=/var/log/app.log&log_format=apache"

# Get statistics
curl "http://localhost:8000/statistics?time_window_minutes=60"

# Get anomalies
curl "http://localhost:8000/anomalies?threshold=0.7&limit=50"
```

### Python API

```python
from src.analyzer import LogAnalyzer

# Initialize analyzer
analyzer = LogAnalyzer()

# Analyze a log file
result = analyzer.analyze_log_file('/path/to/logfile.log', 'apache')

# Get statistics
stats = analyzer.get_statistics(time_window_minutes=60)

# Get anomalies
anomalies = analyzer.get_anomalies(threshold=0.7, limit=100)

# Trigger monitoring
analyzer.monitor_and_alert()
```

## ML Models

### Anomaly Detection

Uses **Isolation Forest** algorithm to detect unusual log patterns based on:
- HTTP status codes
- Error types
- Message characteristics
- Temporal features (hour, day of week)
- Error keyword frequency

### Error Pattern Detection

Uses **DBSCAN clustering** to identify recurring error patterns:
- TF-IDF vectorization of error messages
- PCA for dimensionality reduction
- Clustering similar errors together

Models are automatically saved to `models/` directory and can be retrained periodically.

## Alerting

The system supports multiple alerting channels:

### Telegram

1. Create a bot using [@BotFather](https://t.me/botfather)
2. Get your chat ID
3. Configure in `.env`:
```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

### Webhook

Configure webhook URL in `config.yaml` or `.env`:
```yaml
channels:
  webhook:
    enabled: true
    url: https://your-webhook-url.com/alerts
```

### Email

Configure SMTP settings in `config.yaml`:
```yaml
channels:
  email:
    enabled: true
    smtp_server: smtp.gmail.com
    smtp_port: 587
    from_email: your-email@gmail.com
    to_emails: [alert@example.com]
```

## Supported Log Formats

- **Apache Common/Combined**: Standard Apache access logs
- **Nginx**: Nginx access logs
- **JSON**: JSON-structured logs
- **Syslog**: Standard syslog format
- **Common**: Unstructured/common format (auto-detection)

## Project Structure

```
Log-Analyzer/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration management
│   ├── log_parser.py          # Log parsing module
│   ├── elasticsearch_client.py # ElasticSearch integration
│   ├── ml_models.py           # ML models (anomaly & pattern detection)
│   ├── alerting.py            # Alerting system
│   ├── analyzer.py             # Main analyzer orchestrator
│   └── api.py                 # FastAPI REST API
├── models/                    # Saved ML models
├── config.yaml                # Configuration file
├── .env.example               # Environment variables template
├── requirements.txt           # Python dependencies
├── main.py                    # CLI entry point
└── README.md                  # This file
```

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests
pytest tests/
```

### Code Style

```bash
# Install linting tools
pip install black flake8

# Format code
black src/

# Lint code
flake8 src/
```

## Troubleshooting

### ElasticSearch Connection Issues

- Ensure ElasticSearch is running: `curl http://localhost:9200`
- Check connection settings in `config.yaml`
- Verify credentials in `.env`

### ML Model Training Issues

- Ensure sufficient log data (minimum 100 logs recommended)
- Check that error logs exist for pattern detection
- Verify model directory permissions

### Alerting Not Working

- Check channel configuration in `config.yaml`
- Verify credentials/tokens in `.env`
- Check logs for error messages
- Test individual channels manually

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions, please open an issue on GitHub.

