"""
src/api/main.py
FastAPI application for fraud detection service
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
import numpy as np
import pandas as pd
import joblib
from contextlib import asynccontextmanager

from .database import DatabaseManager, init_db
from .models import (
    TransactionRequest, 
    PredictionResponse, 
    BatchPredictionRequest,
    BatchPredictionResponse,
    HealthResponse
)

# Global variables for model and components
model_components = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup and shutdown events
    """
    # Startup: Load model
    print("Loading fraud detection model...")
    try:
        model_data = joblib.load('models/fraud_model.pkl')
        model_components['model'] = model_data['model']
        model_components['feature_names'] = model_data['feature_names']
        model_components['model_type'] = model_data['model_type']
        print(f"✓ Model loaded: {model_data['model_type']}")
        
        # Initialize database
        init_db()
        print("✓ Database initialized")
        
    except Exception as e:
        print(f"Error loading model: {e}")
        model_components['model'] = None
    
    yield
    
    # Shutdown
    print("Shutting down...")


# Initialize FastAPI app
app = FastAPI(
    title="Fraud Detection & Risk Scoring API",
    description="End-to-end transaction intelligence system with anomaly detection and explainability",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database manager
db = DatabaseManager()


@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint"""
    return {
        "message": "Fraud Detection API",
        "version": "1.0.0",
        "status": "active"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    model_loaded = model_components.get('model') is not None
    return HealthResponse(
        status="healthy" if model_loaded else "degraded",
        model_loaded=model_loaded,
        timestamp=datetime.now()
    )


@app.post("/predict", response_model=PredictionResponse)
async def predict_fraud(
    request: TransactionRequest,
    background_tasks: BackgroundTasks
):
    """
    Predict fraud probability for a single transaction
    """
    model = model_components.get('model')
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        # Prepare features
        features = prepare_features(request)
        
        # Make prediction
        fraud_probability = float(model.predict_proba(features)[0, 1])
        
        # Determine risk level
        if fraud_probability >= 0.7:
            risk_level = "HIGH"
        elif fraud_probability >= 0.3:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        # Create response
        response = PredictionResponse(
            transaction_id=request.transaction_id,
            fraud_probability=fraud_probability,
            risk_level=risk_level,
            timestamp=datetime.now(),
            model_version="1.0.0"
        )
        
        # Log prediction to database (async)
        background_tasks.add_task(
            log_prediction,
            request=request,
            prediction=fraud_probability,
            risk_level=risk_level
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@app.post("/predict/batch", response_model=BatchPredictionResponse)
async def predict_fraud_batch(
    request: BatchPredictionRequest,
    background_tasks: BackgroundTasks
):
    """
    Predict fraud probability for multiple transactions
    """
    model = model_components.get('model')
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        predictions = []
        
        for transaction in request.transactions:
            # Prepare features
            features = prepare_features(transaction)
            
            # Make prediction
            fraud_probability = float(model.predict_proba(features)[0, 1])
            
            # Determine risk level
            if fraud_probability >= 0.7:
                risk_level = "HIGH"
            elif fraud_probability >= 0.3:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"
            
            predictions.append(
                PredictionResponse(
                    transaction_id=transaction.transaction_id,
                    fraud_probability=fraud_probability,
                    risk_level=risk_level,
                    timestamp=datetime.now(),
                    model_version="1.0.0"
                )
            )
            
            # Log each prediction
            background_tasks.add_task(
                log_prediction,
                request=transaction,
                prediction=fraud_probability,
                risk_level=risk_level
            )
        
        return BatchPredictionResponse(
            predictions=predictions,
            total_processed=len(predictions),
            timestamp=datetime.now()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch prediction error: {str(e)}")


@app.post("/predict/explain", response_model=Dict[str, Any])
async def predict_with_explanation(request: TransactionRequest):
    """
    Predict fraud with SHAP-based explanation
    """
    model = model_components.get('model')
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        # Prepare features
        features = prepare_features(request)
        
        # Make prediction
        fraud_probability = float(model.predict_proba(features)[0, 1])
        
        # Get feature importance (simplified - would use SHAP in production)
        feature_names = model_components.get('feature_names', [])
        feature_importance = get_top_features(model, features, feature_names, top_n=5)
        
        return {
            "transaction_id": request.transaction_id,
            "fraud_probability": fraud_probability,
            "risk_level": "HIGH" if fraud_probability >= 0.7 else "MEDIUM" if fraud_probability >= 0.3 else "LOW",
            "explanation": {
                "top_risk_factors": feature_importance,
                "model_confidence": abs(fraud_probability - 0.5) * 2
            },
            "timestamp": datetime.now()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Explanation error: {str(e)}")


@app.get("/transactions/history", response_model=List[Dict[str, Any]])
async def get_transaction_history(
    user_id: Optional[str] = None,
    limit: int = 100,
    risk_level: Optional[str] = None
):
    """
    Retrieve transaction prediction history
    """
    try:
        history = db.get_predictions(
            user_id=user_id,
            limit=limit,
            risk_level=risk_level
        )
        return history
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@app.get("/statistics", response_model=Dict[str, Any])
async def get_statistics():
    """
    Get fraud detection statistics
    """
    try:
        stats = db.get_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Statistics error: {str(e)}")


# Helper functions

def prepare_features(transaction: TransactionRequest) -> np.ndarray:
    """
    Prepare transaction features for model prediction
    """
    # Create feature dictionary
    feature_dict = {
        'amount': transaction.amount,
        'hour': transaction.timestamp.hour,
        'day_of_week': transaction.timestamp.weekday(),
        'is_weekend': 1 if transaction.timestamp.weekday() >= 5 else 0,
        'is_night': 1 if transaction.timestamp.hour < 6 or transaction.timestamp.hour > 22 else 0,
    }
    
    # Add optional features
    if hasattr(transaction, 'merchant_category'):
        feature_dict['merchant_category_encoded'] = hash(transaction.merchant_category) % 100
    
    if hasattr(transaction, 'device_type'):
        feature_dict['device_type_encoded'] = hash(transaction.device_type) % 10
    
    # Get expected feature names
    feature_names = model_components.get('feature_names', [])
    
    # Fill missing features with zeros
    features = []
    for feat_name in feature_names:
        features.append(feature_dict.get(feat_name, 0))
    
    return np.array([features])


def get_top_features(model, features: np.ndarray, feature_names: List[str], top_n: int = 5) -> List[Dict]:
    """
    Get top contributing features (simplified version)
    """
    # Get feature importances from model
    importances = model.feature_importances_
    
    # Combine with feature values
    feature_contributions = []
    for i, (name, importance) in enumerate(zip(feature_names, importances)):
        if i < len(features[0]):
            feature_contributions.append({
                'feature': name,
                'value': float(features[0][i]),
                'importance': float(importance)
            })
    
    # Sort by importance and return top N
    feature_contributions.sort(key=lambda x: x['importance'], reverse=True)
    return feature_contributions[:top_n]


async def log_prediction(request: TransactionRequest, prediction: float, risk_level: str):
    """
    Log prediction to database
    """
    try:
        db.log_prediction(
            transaction_id=request.transaction_id,
            user_id=request.user_id,
            amount=request.amount,
            prediction=prediction,
            risk_level=risk_level,
            timestamp=request.timestamp
        )
    except Exception as e:
        print(f"Error logging prediction: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)