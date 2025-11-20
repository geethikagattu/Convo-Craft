"""
src/explainability.py
SHAP-based model explainability for fraud detection
"""

import numpy as np
import pandas as pd
import shap
from typing import Dict, List, Any, Optional
import matplotlib.pyplot as plt


class FraudExplainer:
    """
    Provide SHAP-based explanations for fraud predictions
    """
    
    def __init__(self, model, feature_names: List[str], model_type: str = 'xgboost'):
        """
        Args:
            model: Trained XGBoost or LightGBM model
            feature_names: List of feature names
            model_type: Type of model ('xgboost' or 'lightgbm')
        """
        self.model = model
        self.feature_names = feature_names
        self.model_type = model_type
        self.explainer = None
        self.shap_values = None
        
    def initialize_explainer(self, X_background: pd.DataFrame, max_samples: int = 100):
        """
        Initialize SHAP explainer with background dataset
        Uses TreeExplainer for tree-based models
        """
        print(f"Initializing SHAP TreeExplainer with {max_samples} background samples...")
        
        # Sample background data for faster computation
        if len(X_background) > max_samples:
            background = X_background.sample(n=max_samples, random_state=42)
        else:
            background = X_background
        
        # Create TreeExplainer for XGBoost/LightGBM
        self.explainer = shap.TreeExplainer(self.model, background)
        
        print("✓ SHAP explainer initialized")
    
    def explain_prediction(self, X: pd.DataFrame, return_dict: bool = True) -> Dict[str, Any]:
        """
        Generate SHAP explanation for a single prediction or batch
        """
        if self.explainer is None:
            raise ValueError("Explainer not initialized. Call initialize_explainer() first.")
        
        # Calculate SHAP values
        shap_values = self.explainer.shap_values(X)
        
        # Get prediction
        prediction_proba = self.model.predict_proba(X)[:, 1]
        
        if return_dict:
            # Return structured explanation
            explanations = []
            for idx in range(len(X)):
                explanation = {
                    'prediction_probability': float(prediction_proba[idx]),
                    'base_value': float(self.explainer.expected_value),
                    'feature_contributions': {}
                }
                
                # Sort features by absolute SHAP value
                feature_shap = [(name, float(shap_values[idx, i])) 
                               for i, name in enumerate(self.feature_names)]
                feature_shap.sort(key=lambda x: abs(x[1]), reverse=True)
                
                explanation['feature_contributions'] = dict(feature_shap)
                explanation['top_features'] = feature_shap[:10]
                
                explanations.append(explanation)
            
            return explanations[0] if len(explanations) == 1 else explanations
        
        return shap_values
    
    def get_top_contributing_features(self, X: pd.DataFrame, top_n: int = 5) -> List[Dict]:
        """
        Get top contributing features for fraud prediction
        """
        shap_values = self.explainer.shap_values(X)
        
        results = []
        for idx in range(len(X)):
            # Get feature contributions
            contributions = [(self.feature_names[i], shap_values[idx, i], X.iloc[idx, i]) 
                           for i in range(len(self.feature_names))]
            
            # Sort by absolute SHAP value
            contributions.sort(key=lambda x: abs(x[1]), reverse=True)
            
            top_features = [
                {
                    'feature': feat,
                    'shap_value': float(shap_val),
                    'feature_value': float(feat_val),
                    'impact': 'increases fraud risk' if shap_val > 0 else 'decreases fraud risk'
                }
                for feat, shap_val, feat_val in contributions[:top_n]
            ]
            
            results.append(top_features)
        
        return results[0] if len(results) == 1 else results
    
    def generate_explanation_text(self, X: pd.DataFrame) -> str:
        """
        Generate human-readable explanation for a prediction
        """
        explanation = self.explain_prediction(X, return_dict=True)
        top_features = self.get_top_contributing_features(X, top_n=5)
        
        pred_proba = explanation['prediction_probability']
        risk_level = 'HIGH' if pred_proba > 0.7 else 'MEDIUM' if pred_proba > 0.3 else 'LOW'
        
        text = f"Fraud Risk Score: {pred_proba:.2%} ({risk_level} RISK)\n\n"
        text += "Key Risk Factors:\n"
        
        for i, feat_info in enumerate(top_features, 1):
            feat_name = feat_info['feature']
            feat_value = feat_info['feature_value']
            shap_value = feat_info['shap_value']
            impact = feat_info['impact']
            
            # Format feature name for readability
            feat_display = feat_name.replace('_', ' ').title()
            
            text += f"{i}. {feat_display}: {feat_value:.2f}\n"
            text += f"   Impact: {impact} (contribution: {shap_value:+.4f})\n\n"
        
        return text
    
    def batch_explain(self, X: pd.DataFrame, save_summary: bool = False) -> pd.DataFrame:
        """
        Generate explanations for batch of transactions
        """
        print(f"Generating explanations for {len(X)} transactions...")
        
        # Get SHAP values
        shap_values = self.explainer.shap_values(X)
        predictions = self.model.predict_proba(X)[:, 1]
        
        # Create summary dataframe
        summary = pd.DataFrame({
            'prediction_proba': predictions,
            'risk_level': pd.cut(predictions, 
                                bins=[0, 0.3, 0.7, 1.0], 
                                labels=['LOW', 'MEDIUM', 'HIGH'])
        })
        
        # Add top contributing feature for each transaction
        top_features = []
        for idx in range(len(X)):
            abs_shap = np.abs(shap_values[idx])
            top_idx = np.argmax(abs_shap)
            top_features.append(self.feature_names[top_idx])
        
        summary['top_risk_factor'] = top_features
        
        # Add mean absolute SHAP value (overall explanation complexity)
        summary['explanation_complexity'] = np.abs(shap_values).mean(axis=1)
        
        if save_summary:
            summary.to_csv('explanation_summary.csv', index=False)
            print("✓ Summary saved to explanation_summary.csv")
        
        return summary
    
    def plot_waterfall(self, X: pd.DataFrame, idx: int = 0, max_display: int = 10):
        """
        Create waterfall plot for a single prediction
        """
        if self.explainer is None:
            raise ValueError("Explainer not initialized")
        
        shap_values = self.explainer(X)
        
        # Create waterfall plot
        shap.plots.waterfall(shap_values[idx], max_display=max_display)
    
    def plot_force(self, X: pd.DataFrame, idx: int = 0):
        """
        Create force plot for a single prediction
        """
        if self.explainer is None:
            raise ValueError("Explainer not initialized")
        
        shap_values = self.explainer.shap_values(X)
        
        # Create force plot
        shap.force_plot(
            self.explainer.expected_value,
            shap_values[idx],
            X.iloc[idx],
            matplotlib=True
        )
    
    def plot_summary(self, X: pd.DataFrame, plot_type: str = 'bar', max_display: int = 20):
        """
        Create summary plot showing feature importance across all predictions
        """
        if self.explainer is None:
            raise ValueError("Explainer not initialized")
        
        shap_values = self.explainer.shap_values(X)
        
        # Create summary plot
        shap.summary_plot(
            shap_values, 
            X, 
            plot_type=plot_type,
            max_display=max_display,
            show=False
        )
        plt.tight_layout()
    
    def get_global_feature_importance(self, X: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
        """
        Calculate global feature importance based on mean absolute SHAP values
        """
        shap_values = self.explainer.shap_values(X)
        
        # Calculate mean absolute SHAP value for each feature
        mean_abs_shap = np.abs(shap_values).mean(axis=0)
        
        importance_df = pd.DataFrame({
            'feature': self.feature_names,
            'mean_abs_shap': mean_abs_shap
        }).sort_values('mean_abs_shap', ascending=False)
        
        print(f"\nTop {top_n} Features by Mean Absolute SHAP Value:")
        print(importance_df.head(top_n))
        
        return importance_df


# Example usage
if __name__ == "__main__":
    from model_training import FraudDetectionTrainer
    from feature_engineering import TransactionFeatureEngineer
    
    # Generate sample data
    np.random.seed(42)
    n_transactions = 5000
    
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
    trainer.train(X_train, y_train)
    
    # Initialize explainer
    explainer = FraudExplainer(
        model=trainer.model,
        feature_names=trainer.feature_names,
        model_type='xgboost'
    )
    explainer.initialize_explainer(X_train, max_samples=100)
    
    # Explain single prediction
    sample_transaction = X_test.iloc[[0]]
    explanation = explainer.explain_prediction(sample_transaction)
    print("\nExplanation:", explanation)
    
    # Generate human-readable text
    explanation_text = explainer.generate_explanation_text(sample_transaction)
    print("\n" + explanation_text)
    
    # Batch explanations
    batch_summary = explainer.batch_explain(X_test.head(100))
    print("\nBatch Summary:")
    print(batch_summary.head())