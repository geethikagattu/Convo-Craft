"""
src/api/database.py
PostgreSQL database management for fraud detection logging
"""

import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy import (
    create_engine, 
    Column, 
    Integer, 
    String, 
    Float, 
    DateTime, 
    Boolean,
    Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager

# Database configuration
DATABASE_URL = os.getenv(
    'DATABASE_URL', 
    'postgresql://postgres:password@localhost:5432/fraud_detection'
)

# Create engine
engine = create_engine(DATABASE_URL, pool_pre_ping=True, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# Database Models

class Transaction(Base):
    """Transaction table model"""
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(String, index=True, nullable=False)
    merchant_id = Column(String, index=True)
    amount = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.now, index=True)
    
    # Optional fields
    merchant_category = Column(String)
    location = Column(String)
    device_id = Column(String)
    device_type = Column(String)
    ip_address = Column(String)
    country = Column(String)
    
    # Prediction fields
    fraud_probability = Column(Float)
    risk_level = Column(String)
    predicted_at = Column(DateTime, default=datetime.now)
    model_version = Column(String)
    
    # Ground truth (if available)
    actual_fraud = Column(Boolean, nullable=True)
    fraud_confirmed_at = Column(DateTime, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class PredictionLog(Base):
    """Detailed prediction logging table"""
    __tablename__ = "prediction_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, index=True, nullable=False)
    user_id = Column(String, index=True)
    fraud_probability = Column(Float, nullable=False)
    risk_level = Column(String, nullable=False)
    model_version = Column(String)
    prediction_time_ms = Column(Float)  # Prediction latency
    
    # Feature values (stored as JSON text for flexibility)
    feature_values = Column(Text)  # JSON string of features used
    
    timestamp = Column(DateTime, default=datetime.now, index=True)
    
    class Config:
        arbitrary_types_allowed = True


class ModelMetrics(Base):
    """Model performance metrics tracking"""
    __tablename__ = "model_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    model_version = Column(String, nullable=False)
    metric_name = Column(String, nullable=False)
    metric_value = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.now)
    notes = Column(Text)


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    print("✓ Database tables created")


@contextmanager
def get_db():
    """Database session context manager"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class DatabaseManager:
    """
    Database manager for fraud detection operations
    """
    
    def log_prediction(
        self,
        transaction_id: str,
        user_id: str,
        amount: float,
        prediction: float,
        risk_level: str,
        timestamp: datetime,
        merchant_id: Optional[str] = None,
        model_version: str = "1.0.0",
        **kwargs
    ):
        """
        Log a fraud prediction to the database
        """
        with get_db() as db:
            # Create transaction record
            transaction = Transaction(
                transaction_id=transaction_id,
                user_id=user_id,
                merchant_id=merchant_id,
                amount=amount,
                timestamp=timestamp,
                fraud_probability=prediction,
                risk_level=risk_level,
                model_version=model_version,
                **{k: v for k, v in kwargs.items() if hasattr(Transaction, k)}
            )
            
            db.add(transaction)
            db.commit()
            
            # Also log to prediction_logs for detailed tracking
            log = PredictionLog(
                transaction_id=transaction_id,
                user_id=user_id,
                fraud_probability=prediction,
                risk_level=risk_level,
                model_version=model_version
            )
            
            db.add(log)
            db.commit()
    
    def get_predictions(
        self,
        user_id: Optional[str] = None,
        limit: int = 100,
        risk_level: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve prediction history with filters
        """
        with get_db() as db:
            query = db.query(Transaction)
            
            # Apply filters
            if user_id:
                query = query.filter(Transaction.user_id == user_id)
            
            if risk_level:
                query = query.filter(Transaction.risk_level == risk_level)
            
            if start_date:
                query = query.filter(Transaction.timestamp >= start_date)
            
            if end_date:
                query = query.filter(Transaction.timestamp <= end_date)
            
            # Order by timestamp descending and limit
            query = query.order_by(Transaction.timestamp.desc()).limit(limit)
            
            # Convert to dict
            results = []
            for transaction in query.all():
                results.append({
                    'transaction_id': transaction.transaction_id,
                    'user_id': transaction.user_id,
                    'amount': transaction.amount,
                    'fraud_probability': transaction.fraud_probability,
                    'risk_level': transaction.risk_level,
                    'timestamp': transaction.timestamp.isoformat(),
                    'merchant_id': transaction.merchant_id
                })
            
            return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Calculate fraud detection statistics
        """
        with get_db() as db:
            total_predictions = db.query(Transaction).count()
            
            # Risk level distribution
            high_risk = db.query(Transaction).filter(Transaction.risk_level == 'HIGH').count()
            medium_risk = db.query(Transaction).filter(Transaction.risk_level == 'MEDIUM').count()
            low_risk = db.query(Transaction).filter(Transaction.risk_level == 'LOW').count()
            
            # Average fraud probability
            avg_fraud_prob = db.query(Transaction).with_entities(
                Transaction.fraud_probability
            ).all()
            
            avg_prob = sum(p[0] for p in avg_fraud_prob if p[0]) / len(avg_fraud_prob) if avg_fraud_prob else 0
            
            return {
                'total_predictions': total_predictions,
                'risk_distribution': {
                    'HIGH': high_risk,
                    'MEDIUM': medium_risk,
                    'LOW': low_risk
                },
                'avg_fraud_probability': round(avg_prob, 4),
                'fraud_rate': round(high_risk / total_predictions, 4) if total_predictions > 0 else 0,
                'last_updated': datetime.now().isoformat()
            }
    
    def update_ground_truth(
        self,
        transaction_id: str,
        actual_fraud: bool,
        fraud_confirmed_at: Optional[datetime] = None
    ):
        """
        Update transaction with ground truth label (actual fraud status)
        """
        with get_db() as db:
            transaction = db.query(Transaction).filter(
                Transaction.transaction_id == transaction_id
            ).first()
            
            if transaction:
                transaction.actual_fraud = actual_fraud
                transaction.fraud_confirmed_at = fraud_confirmed_at or datetime.now()
                db.commit()
                return True
            return False
    
    def log_model_metrics(
        self,
        model_version: str,
        metrics: Dict[str, float],
        notes: Optional[str] = None
    ):
        """
        Log model performance metrics
        """
        with get_db() as db:
            for metric_name, metric_value in metrics.items():
                metric = ModelMetrics(
                    model_version=model_version,
                    metric_name=metric_name,
                    metric_value=metric_value,
                    notes=notes
                )
                db.add(metric)
            db.commit()
    
    def get_model_performance(self, model_version: str) -> Dict[str, Any]:
        """
        Retrieve model performance metrics
        """
        with get_db() as db:
            # Get transactions with ground truth
            transactions = db.query(Transaction).filter(
                Transaction.model_version == model_version,
                Transaction.actual_fraud.isnot(None)
            ).all()
            
            if not transactions:
                return {'message': 'No ground truth data available'}
            
            # Calculate actual performance
            true_positives = sum(
                1 for t in transactions 
                if t.actual_fraud and t.fraud_probability >= 0.5
            )
            false_positives = sum(
                1 for t in transactions 
                if not t.actual_fraud and t.fraud_probability >= 0.5
            )
            true_negatives = sum(
                1 for t in transactions 
                if not t.actual_fraud and t.fraud_probability < 0.5
            )
            false_negatives = sum(
                1 for t in transactions 
                if t.actual_fraud and t.fraud_probability < 0.5
            )
            
            precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
            recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
            accuracy = (true_positives + true_negatives) / len(transactions)
            
            return {
                'model_version': model_version,
                'total_evaluated': len(transactions),
                'precision': round(precision, 4),
                'recall': round(recall, 4),
                'accuracy': round(accuracy, 4),
                'confusion_matrix': {
                    'true_positives': true_positives,
                    'false_positives': false_positives,
                    'true_negatives': true_negatives,
                    'false_negatives': false_negatives
                }
            }


# Example usage and testing
if __name__ == "__main__":
    # Initialize database
    init_db()
    
    # Test database operations
    db_manager = DatabaseManager()
    
    # Log a test prediction
    db_manager.log_prediction(
        transaction_id="TEST_001",
        user_id="USER_123",
        amount=500.0,
        prediction=0.75,
        risk_level="HIGH",
        timestamp=datetime.now(),
        merchant_id="MERCHANT_ABC"
    )
    
    print("✓ Test prediction logged")
    
    # Get statistics
    stats = db_manager.get_statistics()
    print(f"\nStatistics: {stats}")