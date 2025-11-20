"""
src/feature_engineering.py
Advanced Feature Engineering for Fraud Detection
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple


class TransactionFeatureEngineer:
    """
    Comprehensive feature engineering for transaction fraud detection
    Includes velocity checks, frequency analysis, and behavioral patterns
    """
    
    def __init__(self, 
                 velocity_windows: List[int] = [1, 5, 15, 30, 60],
                 frequency_windows: List[int] = [24, 72, 168],
                 rolling_windows: List[int] = [7, 14, 30]):
        """
        Args:
            velocity_windows: Time windows in minutes for velocity checks
            frequency_windows: Time windows in hours for frequency analysis
            rolling_windows: Time windows in days for rolling statistics
        """
        self.velocity_windows = velocity_windows
        self.frequency_windows = frequency_windows
        self.rolling_windows = rolling_windows
    
    def create_velocity_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create velocity-based features: count and sum of transactions 
        in various time windows per user/merchant
        """
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values(['user_id', 'timestamp'])
        
        for window in self.velocity_windows:
            window_name = f'{window}min'
            
            # Transaction count in window
            df[f'tx_count_{window_name}'] = df.groupby('user_id')['timestamp'].transform(
                lambda x: x.rolling(f'{window}T', on=x).count()
            )
            
            # Transaction amount sum in window
            df[f'tx_sum_{window_name}'] = df.groupby('user_id')['amount'].transform(
                lambda x: x.rolling(window, min_periods=1).sum()
            )
            
            # Average transaction amount in window
            df[f'tx_avg_{window_name}'] = df.groupby('user_id')['amount'].transform(
                lambda x: x.rolling(window, min_periods=1).mean()
            )
        
        return df
    
    def create_frequency_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create frequency-based features: unique merchants, locations, 
        devices in time windows
        """
        df = df.copy()
        
        for hours in self.frequency_windows:
            window_name = f'{hours}h'
            
            # Unique merchants in window
            df[f'unique_merchants_{window_name}'] = df.groupby('user_id')['merchant_id'].transform(
                lambda x: x.rolling(hours, min_periods=1).apply(lambda y: len(y.unique()))
            )
            
            # Unique locations in window
            if 'location' in df.columns:
                df[f'unique_locations_{window_name}'] = df.groupby('user_id')['location'].transform(
                    lambda x: x.rolling(hours, min_periods=1).apply(lambda y: len(y.unique()))
                )
            
            # Unique devices in window
            if 'device_id' in df.columns:
                df[f'unique_devices_{window_name}'] = df.groupby('user_id')['device_id'].transform(
                    lambda x: x.rolling(hours, min_periods=1).apply(lambda y: len(y.unique()))
                )
        
        return df
    
    def create_rolling_statistics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create rolling statistical features over longer time periods
        """
        df = df.copy()
        
        for days in self.rolling_windows:
            window_name = f'{days}d'
            
            # Rolling mean amount
            df[f'rolling_mean_{window_name}'] = df.groupby('user_id')['amount'].transform(
                lambda x: x.rolling(days, min_periods=1).mean()
            )
            
            # Rolling std amount
            df[f'rolling_std_{window_name}'] = df.groupby('user_id')['amount'].transform(
                lambda x: x.rolling(days, min_periods=1).std()
            )
            
            # Rolling max amount
            df[f'rolling_max_{window_name}'] = df.groupby('user_id')['amount'].transform(
                lambda x: x.rolling(days, min_periods=1).max()
            )
            
            # Z-score of current transaction
            df[f'amount_zscore_{window_name}'] = (
                df['amount'] - df[f'rolling_mean_{window_name}']
            ) / (df[f'rolling_std_{window_name}'] + 1e-6)
        
        return df
    
    def create_behavioral_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create behavioral pattern features
        """
        df = df.copy()
        
        # Time-based features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['is_night'] = df['hour'].between(22, 6).astype(int)
        
        # User historical features
        df['user_avg_amount'] = df.groupby('user_id')['amount'].transform('mean')
        df['user_std_amount'] = df.groupby('user_id')['amount'].transform('std')
        df['user_total_transactions'] = df.groupby('user_id')['amount'].transform('count')
        
        # Merchant historical features
        df['merchant_avg_amount'] = df.groupby('merchant_id')['amount'].transform('mean')
        df['merchant_fraud_rate'] = df.groupby('merchant_id')['is_fraud'].transform('mean')
        
        # Deviation from user normal behavior
        df['amount_deviation'] = (df['amount'] - df['user_avg_amount']) / (df['user_std_amount'] + 1e-6)
        
        # Time since last transaction
        df['time_since_last_tx'] = df.groupby('user_id')['timestamp'].diff().dt.total_seconds() / 60
        df['time_since_last_tx'] = df['time_since_last_tx'].fillna(0)
        
        return df
    
    def create_anomaly_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create binary anomaly indicators based on thresholds
        """
        df = df.copy()
        
        # High transaction amount for user
        df['is_amount_anomaly'] = (df['amount'] > df['user_avg_amount'] + 3 * df['user_std_amount']).astype(int)
        
        # High velocity anomaly
        if 'tx_count_30min' in df.columns:
            df['is_velocity_anomaly'] = (df['tx_count_30min'] > 5).astype(int)
        
        # Unusual time
        df['is_unusual_time'] = ((df['hour'] < 6) | (df['hour'] > 23)).astype(int)
        
        # Foreign transaction (if country available)
        if 'country' in df.columns and 'user_home_country' in df.columns:
            df['is_foreign_transaction'] = (df['country'] != df['user_home_country']).astype(int)
        
        return df
    
    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply all feature engineering steps
        """
        print("Starting feature engineering...")
        
        # Ensure required columns exist
        required_cols = ['timestamp', 'user_id', 'amount']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")
        
        # Apply all transformations
        df = self.create_velocity_features(df)
        print("✓ Velocity features created")
        
        df = self.create_frequency_features(df)
        print("✓ Frequency features created")
        
        df = self.create_rolling_statistics(df)
        print("✓ Rolling statistics created")
        
        df = self.create_behavioral_features(df)
        print("✓ Behavioral features created")
        
        df = self.create_anomaly_indicators(df)
        print("✓ Anomaly indicators created")
        
        # Fill NaN values
        df = df.fillna(0)
        
        print(f"Feature engineering complete. Total features: {len(df.columns)}")
        return df


# Example usage and testing
if __name__ == "__main__":
    # Generate sample transaction data
    np.random.seed(42)
    n_transactions = 10000
    
    sample_data = pd.DataFrame({
        'transaction_id': range(n_transactions),
        'timestamp': pd.date_range('2024-01-01', periods=n_transactions, freq='5min'),
        'user_id': np.random.randint(1, 1000, n_transactions),
        'merchant_id': np.random.randint(1, 500, n_transactions),
        'amount': np.random.lognormal(4, 1.5, n_transactions),
        'is_fraud': np.random.binomial(1, 0.02, n_transactions),
        'location': np.random.choice(['NYC', 'LA', 'CHI', 'HOU'], n_transactions),
        'device_id': np.random.randint(1, 5000, n_transactions)
    })
    
    # Apply feature engineering
    engineer = TransactionFeatureEngineer()
    enriched_data = engineer.fit_transform(sample_data)
    
    print("\nSample of engineered features:")
    print(enriched_data.head())
    print(f"\nShape: {enriched_data.shape}")