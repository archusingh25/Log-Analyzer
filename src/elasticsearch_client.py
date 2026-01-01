"""ElasticSearch client for log storage and retrieval."""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk
from elasticsearch_dsl import Document, Text, Keyword, Integer, Date, Float, Boolean, connections
from elasticsearch_dsl.query import Q
import logging

logger = logging.getLogger(__name__)


class LogDocument(Document):
    """ElasticSearch document mapping for log entries."""
    
    timestamp = Date()
    log_format = Keyword()
    message = Text(analyzer='standard')
    source_file = Keyword()
    line_number = Integer()
    
    # Error fields
    is_error = Boolean()
    error_type = Keyword()
    
    # HTTP fields
    status_code = Integer()
    remote_host = Keyword()
    request = Text()
    
    # Parsed fields
    parsed_at = Date()
    
    # ML fields
    anomaly_score = Float()
    cluster_id = Integer()
    
    class Index:
        name = 'log_analyzer'
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 0
        }


class ElasticsearchClient:
    """Client for ElasticSearch operations."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize ElasticSearch client."""
        self.config = config
        self.index_name = config.get('index_name', 'log_analyzer')
        
        # Create Elasticsearch client
        es_config = {
            'hosts': config['hosts'],
            'verify_certs': config.get('verify_certs', False),
            'use_ssl': config.get('use_ssl', False)
        }
        
        if config.get('basic_auth'):
            es_config['basic_auth'] = config['basic_auth']
        
        self.client = Elasticsearch(**es_config)
        connections.add_connection('default', self.client)
        
        # Initialize index
        self._create_index()
    
    def _create_index(self) -> None:
        """Create ElasticSearch index with mapping."""
        try:
            if not self.client.indices.exists(index=self.index_name):
                LogDocument.init(index=self.index_name)
                logger.info(f"Created ElasticSearch index: {self.index_name}")
            else:
                logger.info(f"ElasticSearch index already exists: {self.index_name}")
        except Exception as e:
            logger.error(f"Error creating index: {e}")
            raise
    
    def index_log(self, log_entry: Dict[str, Any]) -> bool:
        """Index a single log entry."""
        try:
            doc = LogDocument(
                _index=self.index_name,
                **log_entry
            )
            doc.save()
            return True
        except Exception as e:
            logger.error(f"Error indexing log: {e}")
            return False
    
    def bulk_index_logs(self, log_entries: List[Dict[str, Any]]) -> int:
        """Bulk index log entries."""
        if not log_entries:
            return 0
        
        actions = []
        for entry in log_entries:
            action = {
                '_index': self.index_name,
                '_source': entry
            }
            actions.append(action)
        
        try:
            success, failed = bulk(self.client, actions, raise_on_error=False)
            logger.info(f"Indexed {success} logs, {len(failed)} failed")
            return success
        except Exception as e:
            logger.error(f"Error bulk indexing: {e}")
            return 0
    
    def search_logs(self, query: Dict[str, Any], size: int = 100) -> List[Dict[str, Any]]:
        """Search logs with query."""
        try:
            response = self.client.search(
                index=self.index_name,
                body=query,
                size=size
            )
            return [hit['_source'] for hit in response['hits']['hits']]
        except Exception as e:
            logger.error(f"Error searching logs: {e}")
            return []
    
    def get_errors(self, time_window_minutes: int = 60, limit: int = 1000) -> List[Dict[str, Any]]:
        """Get error logs within time window."""
        time_threshold = datetime.now() - timedelta(minutes=time_window_minutes)
        
        query = {
            'query': {
                'bool': {
                    'must': [
                        {'term': {'is_error': True}},
                        {'range': {'timestamp': {'gte': time_threshold.isoformat()}}}
                    ]
                }
            },
            'sort': [{'timestamp': {'order': 'desc'}}],
            'size': limit
        }
        
        return self.search_logs(query, size=limit)
    
    def get_error_statistics(self, time_window_minutes: int = 60) -> Dict[str, Any]:
        """Get error statistics within time window."""
        time_threshold = datetime.now() - timedelta(minutes=time_window_minutes)
        
        query = {
            'query': {
                'range': {'timestamp': {'gte': time_threshold.isoformat()}}
            },
            'aggs': {
                'error_count': {
                    'filter': {'term': {'is_error': True}},
                    'aggs': {
                        'error_types': {
                            'terms': {'field': 'error_type', 'size': 20}
                        },
                        'status_codes': {
                            'terms': {'field': 'status_code', 'size': 20}
                        }
                    }
                },
                'total_count': {
                    'value_count': {'field': '_id'}
                }
            },
            'size': 0
        }
        
        try:
            response = self.client.search(index=self.index_name, body=query)
            aggs = response.get('aggregations', {})
            
            error_count = aggs.get('error_count', {}).get('doc_count', 0)
            total_count = aggs.get('total_count', {}).get('value', 0)
            error_rate = (error_count / total_count * 100) if total_count > 0 else 0
            
            return {
                'total_logs': total_count,
                'error_logs': error_count,
                'error_rate': error_rate,
                'error_types': {
                    bucket['key']: bucket['doc_count']
                    for bucket in aggs.get('error_count', {}).get('error_types', {}).get('buckets', [])
                },
                'status_codes': {
                    str(bucket['key']): bucket['doc_count']
                    for bucket in aggs.get('error_count', {}).get('status_codes', {}).get('buckets', [])
                }
            }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {
                'total_logs': 0,
                'error_logs': 0,
                'error_rate': 0,
                'error_types': {},
                'status_codes': {}
            }
    
    def get_anomalies(self, threshold: float = 0.7, limit: int = 100) -> List[Dict[str, Any]]:
        """Get logs with anomaly scores above threshold."""
        query = {
            'query': {
                'range': {'anomaly_score': {'gte': threshold}}
            },
            'sort': [{'anomaly_score': {'order': 'desc'}}],
            'size': limit
        }
        
        return self.search_logs(query, size=limit)
    
    def update_ml_scores(self, log_ids: List[str], scores: Dict[str, float], cluster_ids: Optional[Dict[str, int]] = None) -> int:
        """Update ML scores for log entries."""
        if not log_ids:
            return 0
        
        actions = []
        for log_id in log_ids:
            update_doc = {'anomaly_score': scores.get(log_id, 0.0)}
            if cluster_ids and log_id in cluster_ids:
                update_doc['cluster_id'] = cluster_ids[log_id]
            
            action = {
                '_op_type': 'update',
                '_index': self.index_name,
                '_id': log_id,
                'doc': update_doc
            }
            actions.append(action)
        
        try:
            success, failed = bulk(self.client, actions, raise_on_error=False)
            return success
        except Exception as e:
            logger.error(f"Error updating ML scores: {e}")
            return 0
    
    def health_check(self) -> bool:
        """Check ElasticSearch connection health."""
        try:
            return self.client.ping()
        except:
            return False

