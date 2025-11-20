"""
train_model.py
Complete end-to-end training pipeline for fraud detection
"""

import pandas as pd
import numpy as np
import yaml
from pathlib import Path
import argparse
from datetime import datetime

from src.feature_engineering import TransactionFeatureEngineer
from src.model_training import FraudDetectionTrainer
from src.explainability import FraudExplainer


def load_config(config_path: str = 'config/config.yaml') -> dict:
    """Load configuration from YAML file"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def generate_synthetic_data(n_transactions: int = 100000, fraud_rate: float = 0.02) -> pd.DataFrame:
    """
    Generate synthetic transaction data for training
    In production, replace this with actual data loading
    """
    np.random.seed(42)
    
    print(f"Generating {n_transactions} synthetic transactions...")
    
    # Generate base transaction data
    data = {
        'transaction_id': [f'TXN_{i:08d}' for i in range(n_transactions)],
        'timestamp': pd.date_range('2023-01-01', periods=n_transactions, freq='2min'),
        'user_id': np.random.randint(1, 5000, n_transactions),
        'merchant_id': np.random.randint(1, 1000, n_transactions),
        'amount': np.random.lognormal(4, 1.5, n_transactions),
    }
    
    df = pd.DataFrame(data)
    
    # Add categorical features
    df['location'] = np.random.choice(['NYC', 'LA', 'CHI', 'HOU', 'PHX', 'PHI'], n_transactions)
    df['device_id'] = np.random.randint(1, 10000, n_transactions)
    df['merchant_category'] = np.random.choice(['retail', 'food', 'travel', 'online', 'gas'], n_transactions)
    
    # Generate fraud labels with realistic patterns
    # Higher fraud probability for:
    # - Large transactions
    # - Night time transactions
    # - High velocity users
    
    fraud_probabilities = np.zeros(n_transactions)
    
    # Amount-based risk
    fraud_probabilities += (df['amount'] > df['amount'].quantile(0.95)).astype(float) * 0.3
    
    # Time-based risk (night transactions)
    df['hour'] = df['timestamp'].dt.hour
    fraud_probabilities += ((df['hour'] < 6) | (df['hour'] > 22)).astype(float) * 0.2
    
    # Add random component
    fraud_probabilities += np.random.uniform(0, 0.1, n_transactions)
    
    # Generate fraud labels based on probabilities
    df['is_fraud'] = (fraud_probabilities > np.percentile(fraud_probabilities, (1 - fraud_rate) * 100)).astype(int)
    
    print(f"✓ Data generated. Fraud rate: {df['is_fraud'].mean():.4f}")
    
    return df


def main(args):
    """Main training pipeline"""
    
    print("="*60)
    print("FRAUD DETECTION MODEL TRAINING PIPELINE")
    print("="*60)
    
    # Load configuration
    config = load_config(args.config)
    
    # Create output directories
    Path("models/saved_models").mkdir(parents=True, exist_ok=True)
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    
    # Step 1: Load or generate data
    print("\n[1/6] Loading data...")
    if args.data_path:
        df = pd.read_csv(args.data_path)
        print(f"✓ Loaded {len(df)} transactions from {args.data_path}")
    else:
        df = generate_synthetic_data(n_transactions=args.n_samples)
    
    # Step 2: Feature Engineering
    print("\n[2/6] Feature Engineering...")
    engineer = TransactionFeatureEngineer(
        velocity_windows=config['feature_engineering']['velocity_windows'],
        frequency_windows=config['feature_engineering']['frequency_windows'],
        rolling_windows=config['feature_engineering']['rolling_windows']
    )
    
    df_enriched = engineer.fit_transform(df)
    
    # Save processed data
    processed_path = f"data/processed/processed_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df_enriched.to_csv(processed_path, index=False)
    print(f"✓ Processed data saved to {processed_path}")
    
    # Step 3: Train Model
    print("\n[3/6] Training Model...")
    trainer = FraudDetectionTrainer(
        model_type=args.model_type,
        use_smote=args.use_smote
    )
    
    # Prepare data
    X_train, X_test, y_train, y_test = trainer.prepare_data(
        df_enriched,
        test_size=0.2,
        random_state=42
    )
    
    # Get model parameters from config
    model_params = config['model'].get(args.model_type, {})
    
    # Train
    trainer.train(X_train, y_train, X_test, y_test, params=model_params)
    
    # Step 4: Evaluate Model
    print("\n[4/6] Evaluating Model...")
    results = trainer.evaluate(X_test, y_test, threshold=args.threshold)
    
    # Step 5: Feature Importance
    print("\n[5/6] Analyzing Feature Importance...")
    feature_importance = trainer.get_feature_importance(top_n=20)
    
    # Save feature importance
    feature_importance.to_csv('models/feature_importance.csv', index=False)
    
    # Step 6: SHAP Explainability
    if args.compute_shap:
        print("\n[6/6] Computing SHAP Values...")
        explainer = FraudExplainer(
            model=trainer.model,
            feature_names=trainer.feature_names,
            model_type=args.model_type
        )
        
        # Initialize with background samples
        explainer.initialize_explainer(X_train, max_samples=100)
        
        # Generate explanations for test samples
        print("Generating sample explanations...")
        sample_explanations = explainer.batch_explain(X_test.head(100), save_summary=True)
        
        # Get global feature importance
        global_importance = explainer.get_global_feature_importance(X_test.head(1000), top_n=20)
        global_importance.to_csv('models/shap_importance.csv', index=False)
    
    # Save Model
    print("\n[7/7] Saving Model...")
    model_path = f"models/saved_models/{args.model_type}_fraud_model.pkl"
    trainer.save_model(model_path)
    
    # Save training metadata
    metadata = {
        'model_type': args.model_type,
        'train_date': datetime.now().isoformat(),
        'n_train_samples': len(X_train),
        'n_test_samples': len(X_test),
        'fraud_rate_train': float(y_train.mean()),
        'fraud_rate_test': float(y_test.mean()),
        'roc_auc': results['roc_auc'],
        'avg_precision': results['avg_precision'],
        'n_features': len(trainer.feature_names),
        'use_smote': args.use_smote,
        'model_path': model_path
    }
    
    import json
    with open('models/saved_models/metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print("\n" + "="*60)
    print("TRAINING COMPLETE!")
    print("="*60)
    print(f"Model saved to: {model_path}")
    print(f"ROC-AUC: {results['roc_auc']:.4f}")
    print(f"Average Precision: {results['avg_precision']:.4f}")
    print("="*60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Train fraud detection model')
    
    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yaml',
        help='Path to configuration file'
    )
    
    parser.add_argument(
        '--data-path',
        type=str,
        default=None,
        help='Path to training data CSV file'
    )
    
    parser.add_argument(
        '--n-samples',
        type=int,
        default=100000,
        help='Number of synthetic samples to generate (if no data provided)'
    )
    
    parser.add_argument(
        '--model-type',
        type=str,
        choices=['xgboost', 'lightgbm'],
        default='xgboost',
        help='Model type to train'
    )
    
    parser.add_argument(
        '--use-smote',
        action='store_true',
        default=True,
        help='Use SMOTE for class balancing'
    )
    
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.5,
        help='Classification threshold for evaluation'
    )
    
    parser.add_argument(
        '--compute-shap',
        action='store_true',
        default=True,
        help='Compute SHAP explanations'
    )
    
    args = parser.parse_args()
    
    main(args)