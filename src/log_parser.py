"""Log parsing module for various log formats."""

import re
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
from dateutil import parser as date_parser
import pytz


class LogParser:
    """Parser for various log formats."""
    
    # Common log patterns
    APACHE_COMMON_PATTERN = re.compile(
        r'(?P<remote_host>\S+) '
        r'(?P<remote_logname>\S+) '
        r'(?P<remote_user>\S+) '
        r'\[(?P<time>[^\]]+)\] '
        r'"(?P<request>[^"]*)" '
        r'(?P<status>\d+) '
        r'(?P<size>\S+)'
    )
    
    APACHE_COMBINED_PATTERN = re.compile(
        r'(?P<remote_host>\S+) '
        r'(?P<remote_logname>\S+) '
        r'(?P<remote_user>\S+) '
        r'\[(?P<time>[^\]]+)\] '
        r'"(?P<request>[^"]*)" '
        r'(?P<status>\d+) '
        r'(?P<size>\S+) '
        r'"(?P<referer>[^"]*)" '
        r'"(?P<user_agent>[^"]*)"'
    )
    
    NGINX_PATTERN = re.compile(
        r'(?P<remote_addr>\S+) - '
        r'(?P<remote_user>\S+) '
        r'\[(?P<time>[^\]]+)\] '
        r'"(?P<request>[^"]*)" '
        r'(?P<status>\d+) '
        r'(?P<body_bytes_sent>\S+) '
        r'"(?P<http_referer>[^"]*)" '
        r'"(?P<http_user_agent>[^"]*)"'
    )
    
    SYSLOG_PATTERN = re.compile(
        r'<(?P<priority>\d+)>'
        r'(?P<version>\d+) '
        r'(?P<timestamp>\S+) '
        r'(?P<hostname>\S+) '
        r'(?P<app_name>\S+) '
        r'(?P<proc_id>\S+) '
        r'(?P<msg_id>\S+) '
        r'(?P<message>.*)'
    )
    
    ERROR_KEYWORDS = [
        'error', 'exception', 'failed', 'failure', 'critical',
        'fatal', 'alert', 'emergency', 'panic', 'traceback',
        'stack', 'timeout', 'denied', 'unauthorized', 'forbidden'
    ]
    
    def __init__(self, timezone: str = 'UTC'):
        """Initialize log parser."""
        self.timezone = pytz.timezone(timezone)
    
    def parse_line(self, line: str, log_format: str = 'auto') -> Optional[Dict[str, Any]]:
        """Parse a single log line."""
        line = line.strip()
        if not line:
            return None
        
        parsed = None
        
        if log_format == 'auto':
            log_format = self._detect_format(line)
        
        if log_format == 'json':
            parsed = self._parse_json(line)
        elif log_format == 'apache':
            parsed = self._parse_apache(line)
        elif log_format == 'nginx':
            parsed = self._parse_nginx(line)
        elif log_format == 'syslog':
            parsed = self._parse_syslog(line)
        elif log_format == 'common':
            parsed = self._parse_common(line)
        
        if parsed:
            parsed['log_format'] = log_format
            parsed['is_error'] = self._is_error(parsed)
            parsed['error_type'] = self._classify_error(parsed) if parsed['is_error'] else None
            parsed['parsed_at'] = datetime.now(self.timezone).isoformat()
        
        return parsed
    
    def _detect_format(self, line: str) -> str:
        """Auto-detect log format."""
        if line.startswith('{') or line.startswith('['):
            try:
                json.loads(line)
                return 'json'
            except:
                pass
        
        if self.APACHE_COMBINED_PATTERN.match(line) or self.APACHE_COMMON_PATTERN.match(line):
            return 'apache'
        
        if self.NGINX_PATTERN.match(line):
            return 'nginx'
        
        if self.SYSLOG_PATTERN.match(line):
            return 'syslog'
        
        return 'common'
    
    def _parse_json(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse JSON format logs."""
        try:
            data = json.loads(line)
            if isinstance(data, dict):
                # Ensure timestamp is parsed
                if 'timestamp' in data:
                    data['timestamp'] = self._parse_timestamp(data['timestamp'])
                elif 'time' in data:
                    data['timestamp'] = self._parse_timestamp(data['time'])
                else:
                    data['timestamp'] = datetime.now(self.timezone).isoformat()
                return data
        except json.JSONDecodeError:
            pass
        return None
    
    def _parse_apache(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse Apache log format."""
        match = self.APACHE_COMBINED_PATTERN.match(line)
        if not match:
            match = self.APACHE_COMMON_PATTERN.match(line)
        
        if match:
            data = match.groupdict()
            data['timestamp'] = self._parse_timestamp(data.get('time', ''))
            data['status_code'] = int(data.get('status', 0))
            data['message'] = line
            return data
        return None
    
    def _parse_nginx(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse Nginx log format."""
        match = self.NGINX_PATTERN.match(line)
        if match:
            data = match.groupdict()
            data['timestamp'] = self._parse_timestamp(data.get('time', ''))
            data['status_code'] = int(data.get('status', 0))
            data['message'] = line
            return data
        return None
    
    def _parse_syslog(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse Syslog format."""
        match = self.SYSLOG_PATTERN.match(line)
        if match:
            data = match.groupdict()
            data['timestamp'] = self._parse_timestamp(data.get('timestamp', ''))
            data['message'] = data.get('message', line)
            return data
        return None
    
    def _parse_common(self, line: str) -> Dict[str, Any]:
        """Parse common/unstructured log format."""
        return {
            'message': line,
            'timestamp': datetime.now(self.timezone).isoformat(),
            'raw': line
        }
    
    def _parse_timestamp(self, timestamp_str: str) -> str:
        """Parse timestamp string to ISO format."""
        try:
            # Try parsing common formats
            dt = date_parser.parse(timestamp_str)
            if dt.tzinfo is None:
                dt = self.timezone.localize(dt)
            return dt.isoformat()
        except:
            return datetime.now(self.timezone).isoformat()
    
    def _is_error(self, parsed_log: Dict[str, Any]) -> bool:
        """Check if log entry is an error."""
        message = str(parsed_log.get('message', '')).lower()
        status_code = parsed_log.get('status_code', parsed_log.get('status', 0))
        
        # Check status codes
        if isinstance(status_code, (int, str)):
            try:
                code = int(status_code)
                if code >= 400:
                    return True
            except:
                pass
        
        # Check for error keywords
        for keyword in self.ERROR_KEYWORDS:
            if keyword in message:
                return True
        
        return False
    
    def _classify_error(self, parsed_log: Dict[str, Any]) -> str:
        """Classify error type."""
        message = str(parsed_log.get('message', '')).lower()
        status_code = parsed_log.get('status_code', parsed_log.get('status', 0))
        
        # HTTP status code classification
        if isinstance(status_code, (int, str)):
            try:
                code = int(status_code)
                if 400 <= code < 500:
                    return 'client_error'
                elif code >= 500:
                    return 'server_error'
            except:
                pass
        
        # Keyword-based classification
        if any(kw in message for kw in ['timeout', 'timed out']):
            return 'timeout'
        elif any(kw in message for kw in ['unauthorized', 'forbidden', 'denied']):
            return 'authorization'
        elif any(kw in message for kw in ['exception', 'traceback', 'stack']):
            return 'exception'
        elif any(kw in message for kw in ['critical', 'fatal', 'panic']):
            return 'critical'
        
        return 'general_error'
    
    def parse_file(self, file_path: str, log_format: str = 'auto') -> List[Dict[str, Any]]:
        """Parse entire log file."""
        parsed_logs = []
        file_path = Path(file_path)
        
        if not file_path.exists():
            return parsed_logs
        
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_num, line in enumerate(f, 1):
                parsed = self.parse_line(line, log_format)
                if parsed:
                    parsed['line_number'] = line_num
                    parsed['source_file'] = str(file_path)
                    parsed_logs.append(parsed)
        
        return parsed_logs

