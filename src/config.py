"""Configuration management for the log analyzer system."""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings from environment variables."""
    
    elasticsearch_host: str = os.getenv("ELASTICSEARCH_HOST", "localhost")
    elasticsearch_port: int = int(os.getenv("ELASTICSEARCH_PORT", "9200"))
    elasticsearch_username: str = os.getenv("ELASTICSEARCH_USERNAME", "")
    elasticsearch_password: str = os.getenv("ELASTICSEARCH_PASSWORD", "")
    
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")
    webhook_url: str = os.getenv("WEBHOOK_URL", "")
    
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    environment: str = os.getenv("ENVIRONMENT", "development")


class Config:
    """Configuration manager that loads from YAML and environment variables."""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self.settings = Settings()
        self._config: Dict[str, Any] = {}
        self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from YAML file."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value using dot notation."""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        return value
    
    def get_elasticsearch_config(self) -> Dict[str, Any]:
        """Get ElasticSearch configuration."""
        es_config = self.get('elasticsearch', {})
        return {
            'hosts': [f"{self.settings.elasticsearch_host}:{self.settings.elasticsearch_port}"],
            'index_name': es_config.get('index_name', 'log_analyzer'),
            'use_ssl': es_config.get('use_ssl', False),
            'verify_certs': es_config.get('verify_certs', False),
            'basic_auth': (
                self.settings.elasticsearch_username,
                self.settings.elasticsearch_password
            ) if self.settings.elasticsearch_username else None
        }
    
    def get_alerting_config(self) -> Dict[str, Any]:
        """Get alerting configuration."""
        alert_config = self.get('alerting', {})
        channels = alert_config.get('channels', {})
        
        # Override with environment variables if available
        if self.settings.telegram_bot_token:
            channels['telegram']['bot_token'] = self.settings.telegram_bot_token
        if self.settings.telegram_chat_id:
            channels['telegram']['chat_id'] = self.settings.telegram_chat_id
        if self.settings.webhook_url:
            channels['webhook']['url'] = self.settings.webhook_url
        
        return {
            'enabled': alert_config.get('enabled', True),
            'channels': channels,
            'thresholds': alert_config.get('thresholds', {})
        }


# Global configuration instance
config = Config()

