"""
src/api/models.py
Pydantic models for API request/response validation
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class RiskLevel(str, Enum):
    """Risk level enumeration"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class TransactionRequest(BaseModel):
    """Request model for single transaction prediction"""
    transaction_id: str = Field(..., description="Unique transaction identifier")
    user_id: str = Field(..., description="User identifier")
    amount: float = Field(..., gt=0, description="Transaction amount")
    merchant_id: str = Field(..., description="Merchant identifier")
    timestamp: datetime = Field(default_factory=datetime.now, description="Transaction timestamp")
    
    # Optional fields
    merchant_category: Optional[str] = Field(None, description="Merchant category code")
    location: Optional[str] = Field(None, description="Transaction location")
    device_id: Optional[str] = Field(None, description="Device identifier")
    device_type: Optional[str] = Field(None, description="Device type (mobile/desktop/tablet)")
    ip_address: Optional[str] = Field(None, description="IP address")
    country: Optional[str] = Field(None, description="Country code")
    
    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be positive')
        if v > 1000000:
            raise ValueError('Amount exceeds maximum allowed value')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "transaction_id": "TXN_123456",
                "user_id": "USER_789",
                "amount": 250.50,
                "merchant_id": "MERCHANT_ABC",
                "timestamp": "2024-01-15T14:30:00",
                "merchant_category": "retail",
                "location": "New York",
                "device_type": "mobile"
            }
        }


class PredictionResponse(BaseModel):
    """Response model for fraud prediction"""
    transaction_id: str
    fraud_probability: float = Field(..., ge=0, le=1, description="Probability of fraud (0-1)")
    risk_level: RiskLevel
    timestamp: datetime
    model_version: str
    
    class Config:
        schema_extra = {
            "example": {
                "transaction_id": "TXN_123456",
                "fraud_probability": 0.75,
                "risk_level": "HIGH",
                "timestamp": "2024-01-15T14:30:05",
                "model_version": "1.0.0"
            }
        }


class BatchPredictionRequest(BaseModel):
    """Request model for batch predictions"""
    transactions: List[TransactionRequest] = Field(..., min_items=1, max_items=1000)
    
    @validator('transactions')
    def validate_batch_size(cls, v):
        if len(v) > 1000:
            raise ValueError('Batch size cannot exceed 1000 transactions')
        return v


class BatchPredictionResponse(BaseModel):
    """Response model for batch predictions"""
    predictions: List[PredictionResponse]
    total_processed: int
    timestamp: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "predictions": [
                    {
                        "transaction_id": "TXN_123456",
                        "fraud_probability": 0.75,
                        "risk_level": "HIGH",
                        "timestamp": "2024-01-15T14:30:05",
                        "model_version": "1.0.0"
                    }
                ],
                "total_processed": 1,
                "timestamp": "2024-01-15T14:30:05"
            }
        }


class ExplanationResponse(BaseModel):
    """Response model with SHAP explanation"""
    transaction_id: str
    fraud_probability: float
    risk_level: RiskLevel
    explanation: Dict[str, Any]
    timestamp: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "transaction_id": "TXN_123456",
                "fraud_probability": 0.75,
                "risk_level": "HIGH",
                "explanation": {
                    "top_risk_factors": [
                        {
                            "feature": "amount",
                            "value": 250.5,
                            "contribution": 0.15,
                            "impact": "increases risk"
                        }
                    ],
                    "model_confidence": 0.85
                },
                "timestamp": "2024-01-15T14:30:05"
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    model_loaded: bool
    timestamp: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "model_loaded": True,
                "timestamp": "2024-01-15T14:30:00"
            }
        }


class TransactionHistoryResponse(BaseModel):
    """Transaction history response"""
    transactions: List[Dict[str, Any]]
    total_count: int
    page: int
    page_size: int


class StatisticsResponse(BaseModel):
    """Statistics response"""
    total_predictions: int
    fraud_rate: float
    risk_distribution: Dict[str, int]
    avg_fraud_probability: float
    last_updated: datetime