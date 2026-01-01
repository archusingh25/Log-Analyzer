# Quick Start Guide

Get up and running with the Log Analyzer in 5 minutes!

## Prerequisites

- Python 3.8+
- ElasticSearch running (or Docker)

## Step 1: Install Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install packages
pip install -r requirements.txt
```

## Step 2: Start ElasticSearch

**Option A: Using Docker**
```bash
docker run -d -p 9200:9200 -p 9300:9300 -e "discovery.type=single-node" elasticsearch:8.11.0
```

**Option B: Local Installation**
- Download from https://www.elastic.co/downloads/elasticsearch
- Start ElasticSearch service

Verify it's running:
```bash
curl http://localhost:9200
```

## Step 3: Configure (Optional)

Copy environment template:
```bash
cp env.example .env
```

Edit `.env` if you need custom ElasticSearch settings or alerting.

## Step 4: Run Example

```bash
python example_usage.py
```

This will:
- Parse example logs
- Index them to ElasticSearch
- Run ML analysis
- Show statistics and anomalies

## Step 5: Start API Server

```bash
python run_api.py
```

Or:
```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000
```

Visit http://localhost:8000/docs for interactive API documentation.

## Step 6: Analyze Your Logs

**Via CLI:**
```bash
python main.py --files /path/to/your/logfile.log --format apache
```

**Via API:**
```bash
curl -X POST "http://localhost:8000/analyze/file?file_path=/path/to/logfile.log&log_format=apache"
```

**Via Python:**
```python
from src.analyzer import LogAnalyzer

analyzer = LogAnalyzer()
result = analyzer.analyze_log_file('/path/to/logfile.log', 'apache')
print(result)
```

## Step 7: Monitor Continuously

```bash
python main.py --monitor
```

This will:
- Continuously check for new logs
- Run anomaly detection
- Send alerts when thresholds are exceeded
- Retrain models periodically

## Next Steps

- Configure alerting channels (Telegram, Webhook, Email) in `config.yaml`
- Adjust ML model parameters for your use case
- Set up log file monitoring paths in `config.yaml`
- Explore the API at http://localhost:8000/docs

## Troubleshooting

**ElasticSearch connection error:**
- Ensure ElasticSearch is running: `curl http://localhost:9200`
- Check `config.yaml` for correct host/port

**No logs parsed:**
- Verify log format matches your file
- Try `--format auto` for auto-detection
- Check log file permissions

**ML models not training:**
- Ensure you have at least 100 log entries
- Check that some logs are marked as errors
- Review logs in `log_analyzer.log`

For more details, see [README.md](README.md)

