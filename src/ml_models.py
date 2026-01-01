"""Machine Learning models for anomaly detection and error pattern recognition."""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from sklearn.ensemble import IsolationForest
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import PCA
import joblib
import logging
from pathlib import Path
import pickle

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Isolation Forest based anomaly detector."""
    
    def __init__(self, contamination: float = 0.1, n_estimators: int = 100, random_state: int = 42):
        """Initialize anomaly detector."""
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.random_state = random_state
        self.model = IsolationForest(
            contamination=contamination,
            n_estimators=n_estimators,
            random_state=random_state,
            n_jobs=-1
        )
        self.scaler = StandardScaler()
        self.feature_names = []
        self.is_trained = False
    
    def _extract_features(self, logs: List[Dict[str, Any]]) -> np.ndarray:
        """Extract features from log entries."""
        features = []
        
        for log in logs:
            feature_vector = []
            
            # Numeric features
            feature_vector.append(log.get('status_code', 0) or 0)
            feature_vector.append(1 if log.get('is_error', False) else 0)
            feature_vector.append(len(str(log.get('message', ''))))
            feature_vector.append(log.get('line_number', 0) or 0)
            
            # Error type encoding
            error_type = log.get('error_type', '')
            error_types = ['client_error', 'server_error', 'timeout', 'authorization', 'exception', 'critical']
            for et in error_types:
                feature_vector.append(1 if error_type == et else 0)
            
            # Time-based features (hour, day of week)
            try:
                from dateutil import parser
                timestamp = parser.parse(log.get('timestamp', ''))
                feature_vector.append(timestamp.hour)
                feature_vector.append(timestamp.weekday())
            except:
                feature_vector.extend([0, 0])
            
            # Message characteristics
            message = str(log.get('message', '')).lower()
            feature_vector.append(message.count('error'))
            feature_vector.append(message.count('exception'))
            feature_vector.append(message.count('failed'))
            
            features.append(feature_vector)
        
        self.feature_names = [
            'status_code', 'is_error', 'message_length', 'line_number',
            'error_client', 'error_server', 'error_timeout', 'error_auth',
            'error_exception', 'error_critical',
            'hour', 'day_of_week',
            'error_count', 'exception_count', 'failed_count'
        ]
        
        return np.array(features)
    
    def train(self, logs: List[Dict[str, Any]]) -> None:
        """Train the anomaly detection model."""
        if not logs:
            logger.warning("No logs provided for training")
            return
        
        logger.info(f"Training anomaly detector with {len(logs)} logs")
        features = self._extract_features(logs)
        
        # Scale features
        features_scaled = self.scaler.fit_transform(features)
        
        # Train model
        self.model.fit(features_scaled)
        self.is_trained = True
        logger.info("Anomaly detector trained successfully")
    
    def predict(self, logs: List[Dict[str, Any]]) -> List[float]:
        """Predict anomaly scores for logs."""
        if not self.is_trained:
            logger.warning("Model not trained, returning default scores")
            return [0.5] * len(logs)
        
        features = self._extract_features(logs)
        features_scaled = self.scaler.transform(features)
        
        # Get anomaly scores (negative scores are anomalies)
        scores = self.model.score_samples(features_scaled)
        
        # Normalize to 0-1 range (higher = more anomalous)
        scores_normalized = 1 / (1 + np.exp(-scores))
        
        return scores_normalized.tolist()
    
    def save(self, filepath: str) -> None:
        """Save model to file."""
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'is_trained': self.is_trained,
            'contamination': self.contamination,
            'n_estimators': self.n_estimators,
            'random_state': self.random_state
        }
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    def load(self, filepath: str) -> None:
        """Load model from file."""
        if Path(filepath).exists():
            model_data = joblib.load(filepath)
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.feature_names = model_data['feature_names']
            self.is_trained = model_data['is_trained']
            logger.info(f"Model loaded from {filepath}")
        else:
            logger.warning(f"Model file not found: {filepath}")


class ErrorPatternDetector:
    """DBSCAN clustering based error pattern detector."""
    
    def __init__(self, min_samples: int = 10, eps: float = 0.5):
        """Initialize error pattern detector."""
        self.min_samples = min_samples
        self.eps = eps
        self.model = DBSCAN(min_samples=min_samples, eps=eps, metric='cosine', n_jobs=-1)
        self.vectorizer = TfidfVectorizer(max_features=100, stop_words='english', ngram_range=(1, 2))
        self.pca = PCA(n_components=50)
        self.is_trained = False
        self.patterns = {}
    
    def _extract_text_features(self, logs: List[Dict[str, Any]]) -> np.ndarray:
        """Extract text features from error messages."""
        messages = [str(log.get('message', '')) for log in logs]
        
        # Vectorize text
        if not self.is_trained:
            tfidf_matrix = self.vectorizer.fit_transform(messages)
        else:
            tfidf_matrix = self.vectorizer.transform(messages)
        
        # Convert to dense array and apply PCA
        tfidf_dense = tfidf_matrix.toarray()
        
        if not self.is_trained:
            tfidf_reduced = self.pca.fit_transform(tfidf_dense)
        else:
            tfidf_reduced = self.pca.transform(tfidf_dense)
        
        return tfidf_reduced
    
    def train(self, logs: List[Dict[str, Any]]) -> None:
        """Train the error pattern detector."""
        # Filter only error logs
        error_logs = [log for log in logs if log.get('is_error', False)]
        
        if len(error_logs) < self.min_samples:
            logger.warning(f"Not enough error logs for clustering (need {self.min_samples}, got {len(error_logs)})")
            return
        
        logger.info(f"Training error pattern detector with {len(error_logs)} error logs")
        
        # Extract features
        features = self._extract_text_features(error_logs)
        
        # Train clustering model
        cluster_labels = self.model.fit_predict(features)
        
        # Identify patterns
        self.patterns = {}
        for idx, label in enumerate(cluster_labels):
            if label != -1:  # -1 is noise in DBSCAN
                if label not in self.patterns:
                    self.patterns[label] = {
                        'count': 0,
                        'sample_messages': [],
                        'error_types': set()
                    }
                self.patterns[label]['count'] += 1
                if len(self.patterns[label]['sample_messages']) < 5:
                    self.patterns[label]['sample_messages'].append(error_logs[idx].get('message', ''))
                error_type = error_logs[idx].get('error_type')
                if error_type:
                    self.patterns[label]['error_types'].add(error_type)
        
        # Convert sets to lists for JSON serialization
        for pattern_id in self.patterns:
            self.patterns[pattern_id]['error_types'] = list(self.patterns[pattern_id]['error_types'])
        
        self.is_trained = True
        logger.info(f"Error pattern detector trained, found {len(self.patterns)} patterns")
    
    def predict(self, logs: List[Dict[str, Any]]) -> List[int]:
        """Predict cluster assignments for logs."""
        if not self.is_trained:
            return [-1] * len(logs)
        
        # Only predict for error logs
        error_indices = [i for i, log in enumerate(logs) if log.get('is_error', False)]
        error_logs = [logs[i] for i in error_indices]
        
        if not error_logs:
            return [-1] * len(logs)
        
        features = self._extract_text_features(error_logs)
        cluster_labels = self.model.fit_predict(features)
        
        # Map back to all logs
        result = [-1] * len(logs)
        for idx, label in zip(error_indices, cluster_labels):
            result[idx] = int(label)
        
        return result
    
    def get_patterns(self) -> Dict[int, Dict[str, Any]]:
        """Get detected error patterns."""
        return self.patterns
    
    def save(self, filepath: str) -> None:
        """Save model to file."""
        model_data = {
            'model': self.model,
            'vectorizer': self.vectorizer,
            'pca': self.pca,
            'patterns': self.patterns,
            'is_trained': self.is_trained,
            'min_samples': self.min_samples,
            'eps': self.eps
        }
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    def load(self, filepath: str) -> None:
        """Load model from file."""
        if Path(filepath).exists():
            model_data = joblib.load(filepath)
            self.model = model_data['model']
            self.vectorizer = model_data['vectorizer']
            self.pca = model_data['pca']
            self.patterns = model_data['patterns']
            self.is_trained = model_data['is_trained']
            logger.info(f"Model loaded from {filepath}")
        else:
            logger.warning(f"Model file not found: {filepath}")


class MLModelManager:
    """Manager for ML models."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize ML model manager."""
        self.config = config
        self.models_dir = Path('models')
        self.models_dir.mkdir(exist_ok=True)
        
        # Initialize models
        anomaly_config = config.get('anomaly_detection', {})
        self.anomaly_detector = AnomalyDetector(
            contamination=anomaly_config.get('contamination', 0.1),
            n_estimators=anomaly_config.get('n_estimators', 100),
            random_state=anomaly_config.get('random_state', 42)
        )
        
        pattern_config = config.get('error_pattern_detection', {})
        self.pattern_detector = ErrorPatternDetector(
            min_samples=pattern_config.get('min_samples', 10),
            eps=pattern_config.get('eps', 0.5)
        )
        
        # Try to load existing models
        self._load_models()
    
    def _load_models(self) -> None:
        """Load existing models if available."""
        anomaly_path = self.models_dir / 'anomaly_detector.joblib'
        pattern_path = self.models_dir / 'pattern_detector.joblib'
        
        if anomaly_path.exists():
            self.anomaly_detector.load(str(anomaly_path))
        
        if pattern_path.exists():
            self.pattern_detector.load(str(pattern_path))
    
    def train_models(self, logs: List[Dict[str, Any]]) -> None:
        """Train both models."""
        logger.info(f"Training ML models with {len(logs)} logs")
        
        # Train anomaly detector
        self.anomaly_detector.train(logs)
        
        # Train pattern detector
        self.pattern_detector.train(logs)
        
        # Save models
        self.save_models()
    
    def predict(self, logs: List[Dict[str, Any]]) -> Tuple[List[float], List[int]]:
        """Predict anomalies and patterns for logs."""
        anomaly_scores = self.anomaly_detector.predict(logs)
        cluster_ids = self.pattern_detector.predict(logs)
        return anomaly_scores, cluster_ids
    
    def save_models(self) -> None:
        """Save all models."""
        anomaly_path = self.models_dir / 'anomaly_detector.joblib'
        pattern_path = self.models_dir / 'pattern_detector.joblib'
        
        self.anomaly_detector.save(str(anomaly_path))
        self.pattern_detector.save(str(pattern_path))
    
    def get_patterns(self) -> Dict[int, Dict[str, Any]]:
        """Get detected error patterns."""
        return self.pattern_detector.get_patterns()

