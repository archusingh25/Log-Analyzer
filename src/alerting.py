"""Alerting system for sending notifications."""

import logging
import requests
from typing import Dict, List, Any, Optional
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)


class AlertManager:
    """Manages alerting channels and notifications."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize alert manager."""
        self.config = config
        self.enabled = config.get('enabled', True)
        self.channels = config.get('channels', {})
        self.thresholds = config.get('thresholds', {})
        self.alert_history = []
    
    def check_and_alert(self, statistics: Dict[str, Any], anomalies: List[Dict[str, Any]]) -> None:
        """Check thresholds and send alerts if needed."""
        if not self.enabled:
            return
        
        alerts = []
        
        # Check error rate threshold
        error_rate = statistics.get('error_rate', 0)
        error_rate_threshold = self.thresholds.get('error_rate_percentage', 5.0)
        if error_rate > error_rate_threshold:
            alerts.append({
                'type': 'error_rate',
                'severity': 'high',
                'message': f"Error rate {error_rate:.2f}% exceeds threshold {error_rate_threshold}%",
                'value': error_rate,
                'threshold': error_rate_threshold
            })
        
        # Check anomaly threshold
        anomaly_threshold = self.thresholds.get('anomaly_score_threshold', 0.7)
        high_anomalies = [a for a in anomalies if a.get('anomaly_score', 0) >= anomaly_threshold]
        if high_anomalies:
            alerts.append({
                'type': 'anomaly',
                'severity': 'medium',
                'message': f"Found {len(high_anomalies)} high-scoring anomalies",
                'count': len(high_anomalies),
                'threshold': anomaly_threshold
            })
        
        # Check consecutive errors
        consecutive_threshold = self.thresholds.get('consecutive_errors', 10)
        error_logs = statistics.get('error_logs', 0)
        if error_logs >= consecutive_threshold:
            alerts.append({
                'type': 'consecutive_errors',
                'severity': 'high',
                'message': f"Detected {error_logs} errors in time window",
                'count': error_logs,
                'threshold': consecutive_threshold
            })
        
        # Send alerts
        for alert in alerts:
            self.send_alert(alert, statistics, anomalies)
    
    def send_alert(self, alert: Dict[str, Any], statistics: Dict[str, Any], anomalies: List[Dict[str, Any]]) -> None:
        """Send alert through configured channels."""
        alert['timestamp'] = datetime.now().isoformat()
        self.alert_history.append(alert)
        
        # Format alert message
        message = self._format_alert_message(alert, statistics, anomalies)
        
        # Send through each enabled channel
        if self.channels.get('telegram', {}).get('enabled', False):
            self._send_telegram(message, alert)
        
        if self.channels.get('webhook', {}).get('enabled', False):
            self._send_webhook(message, alert, statistics, anomalies)
        
        if self.channels.get('email', {}).get('enabled', False):
            self._send_email(message, alert)
        
        logger.info(f"Alert sent: {alert['type']} - {alert['message']}")
    
    def _format_alert_message(self, alert: Dict[str, Any], statistics: Dict[str, Any], anomalies: List[Dict[str, Any]]) -> str:
        """Format alert message."""
        lines = [
            f"🚨 ALERT: {alert['type'].upper()}",
            f"Severity: {alert['severity']}",
            f"Message: {alert['message']}",
            "",
            "Statistics:",
            f"  Total Logs: {statistics.get('total_logs', 0)}",
            f"  Error Logs: {statistics.get('error_logs', 0)}",
            f"  Error Rate: {statistics.get('error_rate', 0):.2f}%",
            ""
        ]
        
        if anomalies:
            lines.append(f"Top Anomalies ({min(5, len(anomalies))}):")
            for i, anomaly in enumerate(anomalies[:5], 1):
                lines.append(f"  {i}. Score: {anomaly.get('anomaly_score', 0):.3f}")
                msg = str(anomaly.get('message', ''))[:100]
                lines.append(f"     {msg}...")
        
        return "\n".join(lines)
    
    def _send_telegram(self, message: str, alert: Dict[str, Any]) -> None:
        """Send alert via Telegram."""
        try:
            telegram_config = self.channels.get('telegram', {})
            bot_token = telegram_config.get('bot_token', '')
            chat_id = telegram_config.get('chat_id', '')
            
            if not bot_token or not chat_id:
                logger.warning("Telegram bot token or chat ID not configured")
                return
            
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {
                'chat_id': chat_id,
                'text': message,
                'parse_mode': 'Markdown'
            }
            
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info("Telegram alert sent successfully")
        except Exception as e:
            logger.error(f"Error sending Telegram alert: {e}")
    
    def _send_webhook(self, message: str, alert: Dict[str, Any], statistics: Dict[str, Any], anomalies: List[Dict[str, Any]]) -> None:
        """Send alert via webhook."""
        try:
            webhook_config = self.channels.get('webhook', {})
            url = webhook_config.get('url', '')
            headers = webhook_config.get('headers', {})
            
            if not url:
                logger.warning("Webhook URL not configured")
                return
            
            payload = {
                'alert': alert,
                'statistics': statistics,
                'anomalies': anomalies[:10],  # Limit to top 10
                'message': message,
                'timestamp': datetime.now().isoformat()
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            logger.info("Webhook alert sent successfully")
        except Exception as e:
            logger.error(f"Error sending webhook alert: {e}")
    
    def _send_email(self, message: str, alert: Dict[str, Any]) -> None:
        """Send alert via email."""
        try:
            email_config = self.channels.get('email', {})
            smtp_server = email_config.get('smtp_server', '')
            smtp_port = email_config.get('smtp_port', 587)
            from_email = email_config.get('from_email', '')
            to_emails = email_config.get('to_emails', [])
            
            if not smtp_server or not from_email or not to_emails:
                logger.warning("Email configuration incomplete")
                return
            
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = f"Log Analyzer Alert: {alert['type']}"
            msg.attach(MIMEText(message, 'plain'))
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                # Note: In production, use environment variables for credentials
                server.send_message(msg)
            
            logger.info("Email alert sent successfully")
        except Exception as e:
            logger.error(f"Error sending email alert: {e}")
    
    def get_alert_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent alert history."""
        return self.alert_history[-limit:]

