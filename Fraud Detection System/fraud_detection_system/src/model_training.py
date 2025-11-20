"""
src/model_training.py
Model Training with XGBoost/LightGBM and SMOTE for class imbalance
"""

import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any
import joblib
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import (
    classification_report, 
    roc_auc_score, 
    precision_recall_curve,
    confusion_matrix,
    average_precision_score
)
from imblearn.over_sampling import SMOTE
import xgboost as xgb
import lightgbm as lgb


class FraudDetectionTrainer:
    """
    Train and evaluate fraud detection models with XGBoost and LightGBM
    Handles class imbalance with SMOTE
    """
    
    def __init__(self, model_type: str = 'xgboost', use_smote: bool = True):
        """
        Args:
            model_type: 'xgboost' or 'lightgbm'
            use_smote: Whether to apply SMOTE for class balancing
        """
        self.model_type = model_type
        self.use_smote = use_smote
        self.model = None
        self.feature_names = None
        self.smote = None
        
    def prepare_data(self, 
                     df: pd.DataFrame, 
                     target_col: str = 'is_fraud',
                     test_size: float = 0.2,
                     random_state: int = 42) -> Tuple:
        """
        Prepare data for training with train-test split
        """
        # Separate features and target
        exclude_cols = [target_col, 'transaction_id', 'timestamp', 'user_id', 'merchant_id']
        feature_cols = [col for col in df.columns if col not in exclude_cols]
        
        X = df[feature_cols]
        y = df[target_col]
        
        self.feature_names = feature_cols
        
        # Train-test split with stratification
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )
        
        print(f"Training set: {X_train.shape}, Fraud rate: {y_train.mean():.4f}")
        print(f"Test set: {X_test.shape}, Fraud rate: {y_test.mean():.4f}")
        
        return X_train, X_test, y_train, y_test
    
    def apply_smote(self, X_train, y_train, 
                    sampling_strategy: float = 0.5,
                    k_neighbors: int = 5) -> Tuple:
        """
        Apply SMOTE to balance the training dataset
        """
        print(f"\nApplying SMOTE with sampling_strategy={sampling_strategy}...")
        print(f"Before SMOTE - Class distribution: {np.bincount(y_train)}")
        
        self.smote = SMOTE(
            sampling_strategy=sampling_strategy,
            k_neighbors=k_neighbors,
            random_state=42
        )
        
        X_train_resampled, y_train_resampled = self.smote.fit_resample(X_train, y_train)
        
        print(f"After SMOTE - Class distribution: {np.bincount(y_train_resampled)}")
        print(f"New fraud rate: {y_train_resampled.mean():.4f}")
        
        return X_train_resampled, y_train_resampled
    
    def train_xgboost(self, X_train, y_train, X_val=None, y_val=None, 
                      params: Dict = None) -> xgb.XGBClassifier:
        """
        Train XGBoost model
        """
        default_params = {
            'n_estimators': 200,
            'max_depth': 6,
            'learning_rate': 0.1,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'objective': 'binary:logistic',
            'eval_metric': 'auc',
            'random_state': 42,
            'tree_method': 'hist',
            'enable_categorical': False
        }
        
        if params:
            default_params.update(params)
        
        print(f"\nTraining XGBoost with params: {default_params}")
        
        model = xgb.XGBClassifier(**default_params)
        
        # Add early stopping if validation set provided
        eval_set = [(X_train, y_train)]
        if X_val is not None and y_val is not None:
            eval_set.append((X_val, y_val))
        
        model.fit(
            X_train, y_train,
            eval_set=eval_set,
            verbose=50
        )
        
        return model
    
    def train_lightgbm(self, X_train, y_train, X_val=None, y_val=None,
                       params: Dict = None) -> lgb.LGBMClassifier:
        """
        Train LightGBM model
        """
        default_params = {
            'n_estimators': 200,
            'max_depth': 6,
            'learning_rate': 0.1,
            'num_leaves': 31,
            'objective': 'binary',
            'metric': 'auc',
            'random_state': 42,
            'verbose': -1
        }
        
        if params:
            default_params.update(params)
        
        print(f"\nTraining LightGBM with params: {default_params}")
        
        model = lgb.LGBMClassifier(**default_params)
        
        # Add early stopping if validation set provided
        eval_set = [(X_train, y_train)]
        if X_val is not None and y_val is not None:
            eval_set.append((X_val, y_val))
        
        model.fit(
            X_train, y_train,
            eval_set=eval_set,
            eval_metric='auc'
        )
        
        return model
    
    def train(self, X_train, y_train, X_val=None, y_val=None, params: Dict = None):
        """
        Main training method
        """
        # Apply SMOTE if enabled
        if self.use_smote:
            X_train, y_train = self.apply_smote(X_train, y_train)
        
        # Train selected model
        if self.model_type == 'xgboost':
            self.model = self.train_xgboost(X_train, y_train, X_val, y_val, params)
        elif self.model_type == 'lightgbm':
            self.model = self.train_lightgbm(X_train, y_train, X_val, y_val, params)
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
        
        print("\n✓ Training complete!")
        return self.model
    
    def evaluate(self, X_test, y_test, threshold: float = 0.5) -> Dict[str, Any]:
        """
        Comprehensive model evaluation
        """
        if self.model is None:
            raise ValueError("Model not trained yet!")
        
        # Predictions
        y_pred_proba = self.model.predict_proba(X_test)[:, 1]
        y_pred = (y_pred_proba >= threshold).astype(int)
        
        # Calculate metrics
        results = {
            'roc_auc': roc_auc_score(y_test, y_pred_proba),
            'avg_precision': average_precision_score(y_test, y_pred_proba),
            'confusion_matrix': confusion_matrix(y_test, y_pred),
            'classification_report': classification_report(y_test, y_pred, output_dict=True)
        }
        
        # Print results
        print("\n" + "="*50)
        print("MODEL EVALUATION RESULTS")
        print("="*50)
        print(f"ROC-AUC Score: {results['roc_auc']:.4f}")
        print(f"Average Precision: {results['avg_precision']:.4f}")
        print(f"\nConfusion Matrix:")
        print(results['confusion_matrix'])
        print(f"\nClassification Report:")
        print(classification_report(y_test, y_pred))
        
        return results
    
    def get_feature_importance(self, top_n: int = 20) -> pd.DataFrame:
        """
        Get feature importance from trained model
        """
        if self.model is None:
            raise ValueError("Model not trained yet!")
        
        if self.model_type == 'xgboost':
            importance = self.model.feature_importances_
        elif self.model_type == 'lightgbm':
            importance = self.model.feature_importances_
        
        feature_importance = pd.DataFrame({
            'feature': self.feature_names,
            'importance': importance
        }).sort_values('importance', ascending=False)
        
        print(f"\nTop {top_n} Most Important Features:")
        print(feature_importance.head(top_n))
        
        return feature_importance
    
    def save_model(self, filepath: str):
        """
        Save trained model to disk
        """
        if self.model is None:
            raise ValueError("Model not trained yet!")
        
        model_data = {
            'model': self.model,
            'model_type': self.model_type,
            'feature_names': self.feature_names,
            'smote': self.smote
        }
        
        joblib.dump(model_data, filepath)
        print(f"\n✓ Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """
        Load trained model from disk
        """
        model_data = joblib.load(filepath)
        self.model = model_data['model']
        self.model_type = model_data['model_type']
        self.feature_names = model_data['feature_names']
        self.smote = model_data.get('smote')
        print(f"\n✓ Model loaded from {filepath}")
    
    def predict(self, X) -> np.ndarray:
        """
        Make predictions on new data
        """
        if self.model is None:
            raise ValueError("Model not trained yet!")
        return self.model.predict_proba(X)[:, 1]


# Example usage
if __name__ == "__main__":
    from feature_engineering import TransactionFeatureEngineer
    
    # Generate sample data
    np.random.seed(42)
    n_transactions = 10000
    
    sample_data = pd.DataFrame({
        'transaction_id': range(n_transactions),
        'timestamp': pd.date_range('2024-01-01', periods=n_transactions, freq='5min'),
        'user_id': np.random.randint(1, 1000, n_transactions),
        'merchant_id': np.random.randint(1, 500, n_transactions),
        'amount': np.random.lognormal(4, 1.5, n_transactions),
        'is_fraud': np.random.binomial(1, 0.02, n_transactions),
        'location': np.random.choice(['NYC', 'LA', 'CHI'], n_transactions),
        'device_id': np.random.randint(1, 5000, n_transactions)
    })
    
    # Feature engineering
    engineer = TransactionFeatureEngineer()
    enriched_data = engineer.fit_transform(sample_data)
    
    # Train model
    trainer = FraudDetectionTrainer(model_type='xgboost', use_smote=True)
    X_train, X_test, y_train, y_test = trainer.prepare_data(enriched_data)
    
    # Train
    trainer.train(X_train, y_train)
    
    # Evaluate
    results = trainer.evaluate(X_test, y_test)
    
    # Feature importance
    trainer.get_feature_importance(top_n=10)
    
    # Save model
    trainer.save_model('models/fraud_model.pkl')