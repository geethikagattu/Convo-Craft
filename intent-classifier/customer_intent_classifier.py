# Customer Intent Classification System
# Multi-class NLP model for customer support query classification

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.pipeline import Pipeline
import joblib
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# PART 1: DATA PREPARATION
# ============================================================================

def create_sample_dataset():
    """
    Create a sample dataset for customer support queries.
    In production, replace this with your actual data.
    """
    data = {
        'query': [
            # Payment Issues
            "My payment failed but money was deducted",
            "Card declined, what should I do?",
            "Payment not going through",
            "Transaction failed error",
            "Can't complete checkout payment issue",
            "Payment processing error occurred",
            "Credit card payment rejected",
            "Unable to pay with my card",
            "Payment gateway timeout",
            "Debit card not working for payment",
            
            # Refund Requests
            "I want my money back",
            "How do I get a refund?",
            "Need to cancel and refund my order",
            "Requesting refund for cancelled service",
            "Can I get refunded for this?",
            "Refund not received yet",
            "When will I get my refund?",
            "How long does refund take?",
            "Want to return and get refund",
            "Need refund for defective product",
            
            # Fraud Concerns
            "Unauthorized transaction on my account",
            "Someone used my card without permission",
            "Suspicious activity on my account",
            "I didn't make this purchase",
            "Fraudulent charge detected",
            "My account was hacked",
            "Strange transactions I didn't authorize",
            "Identity theft concern",
            "Unauthorized access to account",
            "Someone is using my payment info",
            
            # More Payment Issues
            "Payment method not accepted",
            "Billing error on my statement",
            "Double charged for same order",
            "Payment stuck in pending",
            "Can't update payment information",
            
            # More Refund Requests
            "Cancel subscription and refund",
            "Partial refund request",
            "Refund policy question",
            "Request chargeback",
            "Money back guarantee",
            
            # More Fraud Concerns
            "Account security breach",
            "Unusual login detected",
            "Phishing attempt reported",
            "Scam transaction alert",
            "Need to freeze my account"
        ],
        'intent': [
            'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue',
            'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue',
            'refund_request', 'refund_request', 'refund_request', 'refund_request', 'refund_request',
            'refund_request', 'refund_request', 'refund_request', 'refund_request', 'refund_request',
            'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern',
            'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern',
            'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue',
            'refund_request', 'refund_request', 'refund_request', 'refund_request', 'refund_request',
            'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern'
        ]
    }
    return pd.DataFrame(data)

# ============================================================================
# PART 2: MODEL TRAINING WITH TF-IDF + SVM
# ============================================================================

def train_tfidf_svm_model(df):
    """
    Train a TF-IDF + LinearSVC pipeline optimized for macro-F1.
    """
    print("=" * 60)
    print("TRAINING TF-IDF + SVM MODEL")
    print("=" * 60)
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        df['query'], df['intent'], test_size=0.2, random_state=42, stratify=df['intent']
    )
    
    # Create pipeline
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.9
        )),
        ('classifier', LinearSVC(class_weight='balanced', random_state=42))
    ])
    
    # Hyperparameter tuning
    param_grid = {
        'tfidf__max_features': [3000, 5000],
        'tfidf__ngram_range': [(1, 2), (1, 3)],
        'classifier__C': [0.1, 1.0, 10.0]
    }
    
    print("\n🔍 Performing Grid Search for hyperparameter optimization...")
    grid_search = GridSearchCV(
        pipeline,
        param_grid,
        cv=3,
        scoring='f1_macro',
        n_jobs=-1,
        verbose=1
    )
    
    grid_search.fit(X_train, y_train)
    
    print(f"\n✅ Best parameters: {grid_search.best_params_}")
    print(f"✅ Best CV macro-F1 score: {grid_search.best_score_:.4f}")
    
    # Evaluate on test set
    best_model = grid_search.best_estimator_
    y_pred = best_model.predict(X_test)
    
    print("\n" + "=" * 60)
    print("TEST SET PERFORMANCE")
    print("=" * 60)
    print(classification_report(y_test, y_pred))
    
    macro_f1 = f1_score(y_test, y_pred, average='macro')
    print(f"📊 Test Macro-F1 Score: {macro_f1:.4f}")
    
    return best_model, macro_f1

# ============================================================================
# PART 3: MODEL TRAINING WITH TF-IDF + LOGISTIC REGRESSION
# ============================================================================

def train_tfidf_logreg_model(df):
    """
    Train a TF-IDF + Logistic Regression pipeline.
    """
    print("\n" + "=" * 60)
    print("TRAINING TF-IDF + LOGISTIC REGRESSION MODEL")
    print("=" * 60)
    
    X_train, X_test, y_train, y_test = train_test_split(
        df['query'], df['intent'], test_size=0.2, random_state=42, stratify=df['intent']
    )
    
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.9
        )),
        ('classifier', LogisticRegression(
            class_weight='balanced',
            max_iter=1000,
            random_state=42
        ))
    ])
    
    param_grid = {
        'tfidf__max_features': [3000, 5000],
        'classifier__C': [0.1, 1.0, 10.0],
        'classifier__penalty': ['l2']
    }
    
    print("\n🔍 Performing Grid Search...")
    grid_search = GridSearchCV(
        pipeline,
        param_grid,
        cv=3,
        scoring='f1_macro',
        n_jobs=-1,
        verbose=1
    )
    
    grid_search.fit(X_train, y_train)
    
    print(f"\n✅ Best parameters: {grid_search.best_params_}")
    print(f"✅ Best CV macro-F1 score: {grid_search.best_score_:.4f}")
    
    best_model = grid_search.best_estimator_
    y_pred = best_model.predict(X_test)
    
    print("\n" + "=" * 60)
    print("TEST SET PERFORMANCE")
    print("=" * 60)
    print(classification_report(y_test, y_pred))
    
    macro_f1 = f1_score(y_test, y_pred, average='macro')
    print(f"📊 Test Macro-F1 Score: {macro_f1:.4f}")
    
    return best_model, macro_f1

# ============================================================================
# PART 4: SAVE MODEL
# ============================================================================

def save_model(model, filename='intent_classifier_model.pkl'):
    """Save the trained model to disk."""
    joblib.dump(model, filename)
    print(f"\n💾 Model saved to {filename}")

def load_model(filename='intent_classifier_model.pkl'):
    """Load a trained model from disk."""
    return joblib.load(filename)

# ============================================================================
# PART 5: PREDICTION FUNCTION
# ============================================================================

def predict_intent(model, queries):
    """
    Predict intent for new queries.
    
    Args:
        model: Trained sklearn pipeline
        queries: String or list of strings
        
    Returns:
        Predictions and confidence scores
    """
    if isinstance(queries, str):
        queries = [queries]
    
    predictions = model.predict(queries)
    
    # Get probability scores if available
    if hasattr(model.named_steps['classifier'], 'decision_function'):
        scores = model.decision_function(queries)
    else:
        scores = model.predict_proba(queries)
    
    return predictions, scores

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("🚀 Customer Intent Classification System")
    print("=" * 60)
    
    # Step 1: Load/Create dataset
    print("\n📊 Loading dataset...")
    df = create_sample_dataset()
    print(f"Dataset size: {len(df)} samples")
    print(f"Classes: {df['intent'].unique()}")
    print(f"\nClass distribution:\n{df['intent'].value_counts()}")
    
    # Step 2: Train models
    svm_model, svm_f1 = train_tfidf_svm_model(df)
    logreg_model, logreg_f1 = train_tfidf_logreg_model(df)
    
    # Step 3: Select best model
    print("\n" + "=" * 60)
    print("MODEL COMPARISON")
    print("=" * 60)
    print(f"SVM Macro-F1: {svm_f1:.4f}")
    print(f"LogReg Macro-F1: {logreg_f1:.4f}")
    
    best_model = svm_model if svm_f1 >= logreg_f1 else logreg_model
    best_model_name = "SVM" if svm_f1 >= logreg_f1 else "Logistic Regression"
    print(f"\n🏆 Best model: {best_model_name}")
    
    # Step 4: Save best model
    save_model(best_model, 'best_intent_classifier.pkl')
    
    # Step 5: Test predictions
    print("\n" + "=" * 60)
    print("TESTING PREDICTIONS")
    print("=" * 60)
    
    test_queries = [
        "My credit card was charged twice",
        "I need to cancel my order and get money back",
        "Someone hacked my account and made purchases"
    ]
    
    for query in test_queries:
        predictions, _ = predict_intent(best_model, query)
        print(f"\nQuery: '{query}'")
        print(f"Predicted Intent: {predictions[0]}")
    
    print("\n" + "=" * 60)
    print("✅ TRAINING COMPLETE!")
    print("=" * 60)
    print("Next step: Deploy with FastAPI (see fastapi_deployment.py)")