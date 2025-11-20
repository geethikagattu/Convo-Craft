# FastAPI Deployment for Customer Intent Classification
# Production-ready REST API with proper error handling and documentation

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
import joblib
import numpy as np
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# FASTAPI APP INITIALIZATION
# ============================================================================

app = FastAPI(
    title="Customer Intent Classification API",
    description="Multi-class NLP model for classifying customer support queries",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# ============================================================================
# LOAD MODEL AT STARTUP
# ============================================================================

MODEL_PATH = "best_intent_classifier.pkl"
model = None

@app.on_event("startup")
async def load_model():
    """Load the trained model when the API starts."""
    global model
    try:
        model = joblib.load(MODEL_PATH)
        logger.info(f"✅ Model loaded successfully from {MODEL_PATH}")
    except Exception as e:
        logger.error(f"❌ Error loading model: {str(e)}")
        raise

# ============================================================================
# PYDANTIC MODELS (REQUEST/RESPONSE SCHEMAS)
# ============================================================================

class QueryRequest(BaseModel):
    """Request model for single query classification."""
    query: str = Field(
        ..., 
        description="Customer support query text",
        example="My payment failed but money was deducted"
    )

class BatchQueryRequest(BaseModel):
    """Request model for batch query classification."""
    queries: List[str] = Field(
        ...,
        description="List of customer support queries",
        example=[
            "My payment failed but money was deducted",
            "I want a refund for my order",
            "Someone used my card without permission"
        ]
    )

class PredictionResponse(BaseModel):
    """Response model for classification results."""
    query: str
    predicted_intent: str
    confidence: float
    all_scores: dict
    timestamp: str

class BatchPredictionResponse(BaseModel):
    """Response model for batch predictions."""
    predictions: List[PredictionResponse]
    total_queries: int

class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    model_loaded: bool
    timestamp: str

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_intent_labels():
    """Get the list of intent labels from the model."""
    if hasattr(model.named_steps['classifier'], 'classes_'):
        return model.named_steps['classifier'].classes_
    return ['payment_issue', 'refund_request', 'fraud_concern']

def calculate_confidence_scores(model, query):
    """
    Calculate confidence scores for each intent class.
    
    Returns:
        predicted_intent: The predicted class
        confidence: Confidence score for predicted class
        all_scores: Dictionary of all class scores
    """
    prediction = model.predict([query])[0]
    intent_labels = get_intent_labels()
    
    # Get decision scores or probabilities
    if hasattr(model.named_steps['classifier'], 'decision_function'):
        # For SVM - use decision function
        scores = model.decision_function([query])[0]
        
        # Convert to probabilities using softmax
        exp_scores = np.exp(scores - np.max(scores))
        probabilities = exp_scores / exp_scores.sum()
        
    elif hasattr(model.named_steps['classifier'], 'predict_proba'):
        # For Logistic Regression - use predict_proba
        probabilities = model.predict_proba([query])[0]
    else:
        # Fallback
        probabilities = np.ones(len(intent_labels)) / len(intent_labels)
    
    # Create scores dictionary
    all_scores = {
        label: float(prob) for label, prob in zip(intent_labels, probabilities)
    }
    
    # Get confidence for predicted class
    predicted_idx = list(intent_labels).index(prediction)
    confidence = float(probabilities[predicted_idx])
    
    return prediction, confidence, all_scores

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/", tags=["General"])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Customer Intent Classification API",
        "version": "1.0.0",
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "predict": "/predict",
            "predict_batch": "/predict/batch"
        }
    }

@app.get("/health", response_model=HealthResponse, tags=["General"])
async def health_check():
    """Check if the API and model are working properly."""
    return {
        "status": "healthy" if model is not None else "unhealthy",
        "model_loaded": model is not None,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/predict", response_model=PredictionResponse, tags=["Prediction"])
async def predict_intent(request: QueryRequest):
    """
    Classify a single customer support query.
    
    - **query**: The customer support query text
    
    Returns the predicted intent, confidence score, and all class scores.
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        query = request.query.strip()
        
        if not query:
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Get prediction and confidence
        predicted_intent, confidence, all_scores = calculate_confidence_scores(model, query)
        
        logger.info(f"Prediction for query: '{query[:50]}...' -> {predicted_intent} ({confidence:.3f})")
        
        return {
            "query": query,
            "predicted_intent": predicted_intent,
            "confidence": confidence,
            "all_scores": all_scores,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error during prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

@app.post("/predict/batch", response_model=BatchPredictionResponse, tags=["Prediction"])
async def predict_batch(request: BatchQueryRequest):
    """
    Classify multiple customer support queries at once.
    
    - **queries**: List of customer support query texts
    
    Returns predictions for all queries.
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        queries = [q.strip() for q in request.queries if q.strip()]
        
        if not queries:
            raise HTTPException(status_code=400, detail="No valid queries provided")
        
        predictions = []
        for query in queries:
            predicted_intent, confidence, all_scores = calculate_confidence_scores(model, query)
            
            predictions.append({
                "query": query,
                "predicted_intent": predicted_intent,
                "confidence": confidence,
                "all_scores": all_scores,
                "timestamp": datetime.utcnow().isoformat()
            })
        
        logger.info(f"Batch prediction completed for {len(queries)} queries")
        
        return {
            "predictions": predictions,
            "total_queries": len(queries)
        }
        
    except Exception as e:
        logger.error(f"Error during batch prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch prediction error: {str(e)}")

@app.get("/intents", tags=["Model Info"])
async def get_supported_intents():
    """Get the list of supported intent classes."""
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    intent_labels = get_intent_labels()
    
    return {
        "intents": list(intent_labels),
        "total_intents": len(intent_labels),
        "descriptions": {
            "payment_issue": "Issues related to payment processing, failed transactions, billing errors",
            "refund_request": "Requests for refunds, cancellations, money-back",
            "fraud_concern": "Fraud alerts, unauthorized transactions, security breaches"
        }
    }

# ============================================================================
# RUN THE APP
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Customer Intent Classification API...")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("🔍 Interactive API: http://localhost:8000/redoc")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )