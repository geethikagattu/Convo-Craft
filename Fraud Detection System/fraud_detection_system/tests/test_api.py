"""
test_api.py
Comprehensive API testing script for fraud detection system
"""

import requests
import json
from datetime import datetime
from typing import Dict, Any
import time


class FraudDetectionAPITester:
    """Test suite for Fraud Detection API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.test_results = []
    
    def test_health_check(self) -> bool:
        """Test health check endpoint"""
        print("\n🔍 Testing Health Check...")
        try:
            response = requests.get(f"{self.base_url}/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "model_loaded" in data
            print(f"✓ Health check passed: {data}")
            return True
        except Exception as e:
            print(f"✗ Health check failed: {e}")
            return False
    
    def test_single_prediction(self) -> bool:
        """Test single transaction prediction"""
        print("\n🔍 Testing Single Prediction...")
        
        transaction = {
            "transaction_id": "TEST_001",
            "user_id": "USER_123",
            "merchant_id": "MERCHANT_456",
            "amount": 250.50,
            "timestamp": datetime.now().isoformat(),
            "merchant_category": "retail",
            "location": "New York",
            "device_type": "mobile"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/predict",
                json=transaction
            )
            assert response.status_code == 200
            data = response.json()
            
            # Verify response structure
            assert "transaction_id" in data
            assert "fraud_probability" in data
            assert "risk_level" in data
            assert 0 <= data["fraud_probability"] <= 1
            assert data["risk_level"] in ["LOW", "MEDIUM", "HIGH"]
            
            print(f"✓ Single prediction passed")
            print(f"  Transaction ID: {data['transaction_id']}")
            print(f"  Fraud Probability: {data['fraud_probability']:.2%}")
            print(f"  Risk Level: {data['risk_level']}")
            return True
            
        except Exception as e:
            print(f"✗ Single prediction failed: {e}")
            return False
    
    def test_batch_prediction(self) -> bool:
        """Test batch prediction"""
        print("\n🔍 Testing Batch Prediction...")
        
        transactions = [
            {
                "transaction_id": f"BATCH_00{i}",
                "user_id": f"USER_{i}",
                "merchant_id": f"MERCHANT_{i}",
                "amount": 100.0 * (i + 1),
                "timestamp": datetime.now().isoformat()
            }
            for i in range(5)
        ]
        
        batch_request = {"transactions": transactions}
        
        try:
            response = requests.post(
                f"{self.base_url}/predict/batch",
                json=batch_request
            )
            assert response.status_code == 200
            data = response.json()
            
            assert "predictions" in data
            assert "total_processed" in data
            assert data["total_processed"] == len(transactions)
            assert len(data["predictions"]) == len(transactions)
            
            print(f"✓ Batch prediction passed")
            print(f"  Processed: {data['total_processed']} transactions")
            
            # Show sample results
            for pred in data["predictions"][:3]:
                print(f"  - {pred['transaction_id']}: {pred['fraud_probability']:.2%} ({pred['risk_level']})")
            
            return True
            
        except Exception as e:
            print(f"✗ Batch prediction failed: {e}")
            return False
    
    def test_prediction_with_explanation(self) -> bool:
        """Test prediction with SHAP explanation"""
        print("\n🔍 Testing Prediction with Explanation...")
        
        transaction = {
            "transaction_id": "EXPLAIN_001",
            "user_id": "USER_999",
            "merchant_id": "MERCHANT_999",
            "amount": 1500.00,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/predict/explain",
                json=transaction
            )
            assert response.status_code == 200
            data = response.json()
            
            assert "fraud_probability" in data
            assert "explanation" in data
            assert "top_risk_factors" in data["explanation"]
            
            print(f"✓ Explanation test passed")
            print(f"  Fraud Probability: {data['fraud_probability']:.2%}")
            print(f"  Top Risk Factors:")
            for factor in data["explanation"]["top_risk_factors"][:3]:
                print(f"    - {factor['feature']}: {factor['value']:.2f} (importance: {factor['importance']:.4f})")
            
            return True
            
        except Exception as e:
            print(f"✗ Explanation test failed: {e}")
            return False
    
    def test_transaction_history(self) -> bool:
        """Test transaction history retrieval"""
        print("\n🔍 Testing Transaction History...")
        
        try:
            response = requests.get(
                f"{self.base_url}/transactions/history?limit=10"
            )
            assert response.status_code == 200
            data = response.json()
            
            assert isinstance(data, list)
            print(f"✓ Transaction history passed")
            print(f"  Retrieved {len(data)} transactions")
            
            return True
            
        except Exception as e:
            print(f"✗ Transaction history failed: {e}")
            return False
    
    def test_statistics(self) -> bool:
        """Test statistics endpoint"""
        print("\n🔍 Testing Statistics...")
        
        try:
            response = requests.get(f"{self.base_url}/statistics")
            assert response.status_code == 200
            data = response.json()
            
            assert "total_predictions" in data
            assert "fraud_rate" in data
            assert "risk_distribution" in data
            
            print(f"✓ Statistics test passed")
            print(f"  Total Predictions: {data['total_predictions']}")
            print(f"  Fraud Rate: {data['fraud_rate']:.2%}")
            print(f"  Risk Distribution: {data['risk_distribution']}")
            
            return True
            
        except Exception as e:
            print(f"✗ Statistics test failed: {e}")
            return False
    
    def test_performance(self, n_requests: int = 100) -> bool:
        """Test API performance"""
        print(f"\n🔍 Testing Performance ({n_requests} requests)...")
        
        transaction = {
            "transaction_id": "PERF_TEST",
            "user_id": "USER_PERF",
            "merchant_id": "MERCHANT_PERF",
            "amount": 150.00,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            start_time = time.time()
            
            for i in range(n_requests):
                transaction["transaction_id"] = f"PERF_{i:04d}"
                response = requests.post(
                    f"{self.base_url}/predict",
                    json=transaction
                )
                assert response.status_code == 200
            
            end_time = time.time()
            duration = end_time - start_time
            avg_latency = (duration / n_requests) * 1000  # ms
            throughput = n_requests / duration
            
            print(f"✓ Performance test passed")
            print(f"  Total time: {duration:.2f}s")
            print(f"  Average latency: {avg_latency:.2f}ms")
            print(f"  Throughput: {throughput:.2f} req/s")
            
            return True
            
        except Exception as e:
            print(f"✗ Performance test failed: {e}")
            return False
    
    def test_error_handling(self) -> bool:
        """Test error handling"""
        print("\n🔍 Testing Error Handling...")
        
        # Test invalid transaction (missing required fields)
        invalid_transaction = {
            "transaction_id": "INVALID_001",
            "amount": -100.00  # Invalid negative amount
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/predict",
                json=invalid_transaction
            )
            # Should return 422 (validation error) or 500
            assert response.status_code in [422, 500]
            print(f"✓ Error handling test passed (status: {response.status_code})")
            return True
            
        except Exception as e:
            print(f"✗ Error handling test failed: {e}")
            return False
    
    def run_all_tests(self) -> Dict[str, bool]:
        """Run all tests"""
        print("="*60)
        print("FRAUD DETECTION API TEST SUITE")
        print("="*60)
        
        tests = {
            "Health Check": self.test_health_check,
            "Single Prediction": self.test_single_prediction,
            "Batch Prediction": self.test_batch_prediction,
            "Prediction with Explanation": self.test_prediction_with_explanation,
            "Transaction History": self.test_transaction_history,
            "Statistics": self.test_statistics,
            "Performance": lambda: self.test_performance(50),
            "Error Handling": self.test_error_handling
        }
        
        results = {}
        passed = 0
        failed = 0
        
        for test_name, test_func in tests.items():
            try:
                result = test_func()
                results[test_name] = result
                if result:
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"✗ {test_name} crashed: {e}")
                results[test_name] = False
                failed += 1
        
        # Print summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {len(tests)}")
        print(f"Passed: {passed} ✓")
        print(f"Failed: {failed} ✗")
        print(f"Success Rate: {(passed/len(tests)*100):.1f}%")
        print("="*60)
        
        return results


def main():
    """Main test execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test Fraud Detection API')
    parser.add_argument(
        '--url',
        type=str,
        default='http://localhost:8000',
        help='API base URL'
    )
    parser.add_argument(
        '--test',
        type=str,
        choices=['health', 'predict', 'batch', 'explain', 'history', 'stats', 'perf', 'error', 'all'],
        default='all',
        help='Specific test to run'
    )
    
    args = parser.parse_args()
    
    tester = FraudDetectionAPITester(base_url=args.url)
    
    if args.test == 'all':
        results = tester.run_all_tests()
    else:
        test_map = {
            'health': tester.test_health_check,
            'predict': tester.test_single_prediction,
            'batch': tester.test_batch_prediction,
            'explain': tester.test_prediction_with_explanation,
            'history': tester.test_transaction_history,
            'stats': tester.test_statistics,
            'perf': tester.test_performance,
            'error': tester.test_error_handling
        }
        test_map[args.test]()


if __name__ == "__main__":
    main()