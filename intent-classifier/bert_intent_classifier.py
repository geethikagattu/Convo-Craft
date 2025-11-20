# BERT-based Intent Classification
# Advanced implementation using Transformers library

import torch
import numpy as np
import pandas as pd
from transformers import BertTokenizer, BertForSequenceClassification, Trainer, TrainingArguments
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, f1_score
from torch.utils.data import Dataset
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CHECK GPU AVAILABILITY
# ============================================================================

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"🖥️  Using device: {device}")

# ============================================================================
# DATASET CLASS
# ============================================================================

class IntentDataset(Dataset):
    """Custom Dataset for intent classification."""
    
    def __init__(self, texts, labels, tokenizer, max_length=128):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length
    
    def __len__(self):
        return len(self.texts)
    
    def __getitem__(self, idx):
        text = str(self.texts[idx])
        label = self.labels[idx]
        
        encoding = self.tokenizer.encode_plus(
            text,
            add_special_tokens=True,
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_attention_mask=True,
            return_tensors='pt'
        )
        
        return {
            'input_ids': encoding['input_ids'].flatten(),
            'attention_mask': encoding['attention_mask'].flatten(),
            'labels': torch.tensor(label, dtype=torch.long)
        }

# ============================================================================
# DATA PREPARATION
# ============================================================================

def create_sample_dataset():
    """Create sample dataset (same as before)."""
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
            
            # More samples
            "Payment method not accepted",
            "Double charged for same order",
            "Cancel subscription and refund",
            "Account security breach",
            "Transaction stuck in pending"
        ],
        'intent': [
            'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue',
            'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue', 'payment_issue',
            'refund_request', 'refund_request', 'refund_request', 'refund_request', 'refund_request',
            'refund_request', 'refund_request', 'refund_request', 'refund_request', 'refund_request',
            'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern',
            'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern', 'fraud_concern',
            'payment_issue', 'payment_issue', 'refund_request', 'fraud_concern', 'payment_issue'
        ]
    }
    return pd.DataFrame(data)

def prepare_data(df):
    """Prepare data for BERT training."""
    # Create label mapping
    label2id = {label: idx for idx, label in enumerate(df['intent'].unique())}
    id2label = {idx: label for label, idx in label2id.items()}
    
    # Convert labels to integers
    df['label'] = df['intent'].map(label2id)
    
    return df, label2id, id2label

# ============================================================================
# BERT MODEL TRAINING
# ============================================================================

def train_bert_model(df, model_name='bert-base-uncased', epochs=3):
    """
    Train a BERT model for intent classification.
    
    Args:
        df: DataFrame with 'query' and 'intent' columns
        model_name: Pretrained BERT model name
        epochs: Number of training epochs
    """
    print("=" * 60)
    print("TRAINING BERT MODEL")
    print("=" * 60)
    
    # Prepare data
    df, label2id, id2label = prepare_data(df)
    num_labels = len(label2id)
    
    print(f"\n📊 Dataset: {len(df)} samples")
    print(f"🏷️  Classes: {list(label2id.keys())}")
    print(f"🔢 Number of labels: {num_labels}")
    
    # Split data
    train_texts, val_texts, train_labels, val_labels = train_test_split(
        df['query'].tolist(),
        df['label'].tolist(),
        test_size=0.2,
        random_state=42,
        stratify=df['label']
    )
    
    # Initialize tokenizer and model
    print(f"\n🔧 Loading tokenizer and model: {model_name}")
    tokenizer = BertTokenizer.from_pretrained(model_name)
    model = BertForSequenceClassification.from_pretrained(
        model_name,
        num_labels=num_labels,
        id2label=id2label,
        label2id=label2id
    )
    
    # Create datasets
    train_dataset = IntentDataset(train_texts, train_labels, tokenizer)
    val_dataset = IntentDataset(val_texts, val_labels, tokenizer)
    
    # Training arguments
    training_args = TrainingArguments(
        output_dir='./results',
        num_train_epochs=epochs,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        warmup_steps=100,
        weight_decay=0.01,
        logging_dir='./logs',
        logging_steps=10,
        evaluation_strategy='epoch',
        save_strategy='epoch',
        load_best_model_at_end=True,
        metric_for_best_model='f1',
    )
    
    # Custom metric computation
    def compute_metrics(eval_pred):
        predictions, labels = eval_pred
        predictions = np.argmax(predictions, axis=1)
        
        f1_macro = f1_score(labels, predictions, average='macro')
        f1_weighted = f1_score(labels, predictions, average='weighted')
        
        return {
            'f1': f1_macro,
            'f1_weighted': f1_weighted
        }
    
    # Initialize Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics
    )
    
    # Train model
    print("\n🚀 Starting training...")
    trainer.train()
    
    # Evaluate
    print("\n📊 Evaluating on validation set...")
    eval_results = trainer.evaluate()
    
    print("\n" + "=" * 60)
    print("VALIDATION RESULTS")
    print("=" * 60)
    print(f"Validation Loss: {eval_results['eval_loss']:.4f}")
    print(f"Macro-F1 Score: {eval_results['eval_f1']:.4f}")
    print(f"Weighted-F1 Score: {eval_results['eval_f1_weighted']:.4f}")
    
    # Detailed classification report
    predictions = trainer.predict(val_dataset)
    pred_labels = np.argmax(predictions.predictions, axis=1)
    
    print("\n" + "=" * 60)
    print("CLASSIFICATION REPORT")
    print("=" * 60)
    print(classification_report(
        val_labels,
        pred_labels,
        target_names=list(label2id.keys())
    ))
    
    return model, tokenizer, label2id, id2label

# ============================================================================
# PREDICTION FUNCTION
# ============================================================================

def predict_intent_bert(model, tokenizer, id2label, query, device='cpu'):
    """
    Predict intent for a query using BERT model.
    
    Args:
        model: Trained BERT model
        tokenizer: BERT tokenizer
        id2label: Dictionary mapping label IDs to label names
        query: Input query string
        device: Device to run inference on
    """
    model.eval()
    model.to(device)
    
    # Tokenize
    encoding = tokenizer.encode_plus(
        query,
        add_special_tokens=True,
        max_length=128,
        padding='max_length',
        truncation=True,
        return_attention_mask=True,
        return_tensors='pt'
    )
    
    input_ids = encoding['input_ids'].to(device)
    attention_mask = encoding['attention_mask'].to(device)
    
    # Predict
    with torch.no_grad():
        outputs = model(input_ids=input_ids, attention_mask=attention_mask)
        logits = outputs.logits
        probabilities = torch.softmax(logits, dim=1)
        predicted_class = torch.argmax(probabilities, dim=1).item()
        confidence = probabilities[0][predicted_class].item()
    
    predicted_intent = id2label[predicted_class]
    
    # Get all class probabilities
    all_probs = {
        id2label[i]: probabilities[0][i].item() 
        for i in range(len(id2label))
    }
    
    return predicted_intent, confidence, all_probs

# ============================================================================
# SAVE AND LOAD FUNCTIONS
# ============================================================================

def save_bert_model(model, tokenizer, label2id, id2label, save_path='./bert_intent_model'):
    """Save BERT model and associated files."""
    import json
    import os
    
    os.makedirs(save_path, exist_ok=True)
    
    model.save_pretrained(save_path)
    tokenizer.save_pretrained(save_path)
    
    # Save label mappings
    with open(f'{save_path}/label2id.json', 'w') as f:
        json.dump(label2id, f)
    
    with open(f'{save_path}/id2label.json', 'w') as f:
        json.dump(id2label, f)
    
    print(f"💾 BERT model saved to {save_path}")

def load_bert_model(save_path='./bert_intent_model'):
    """Load saved BERT model."""
    import json
    
    model = BertForSequenceClassification.from_pretrained(save_path)
    tokenizer = BertTokenizer.from_pretrained(save_path)
    
    with open(f'{save_path}/label2id.json', 'r') as f:
        label2id = json.load(f)
    
    with open(f'{save_path}/id2label.json', 'r') as f:
        id2label = json.load(f)
        id2label = {int(k): v for k, v in id2label.items()}
    
    print(f"✅ BERT model loaded from {save_path}")
    
    return model, tokenizer, label2id, id2label

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("🤖 BERT-based Customer Intent Classification")
    print("=" * 60)
    
    # Create dataset
    df = create_sample_dataset()
    print(f"📊 Dataset size: {len(df)} samples")
    
    # Train BERT model
    model, tokenizer, label2id, id2label = train_bert_model(
        df,
        model_name='bert-base-uncased',
        epochs=3
    )
    
    # Save model
    save_bert_model(model, tokenizer, label2id, id2label)
    
    # Test predictions
    print("\n" + "=" * 60)
    print("TESTING PREDICTIONS")
    print("=" * 60)
    
    test_queries = [
        "My credit card was charged twice",
        "I need to cancel my order and get money back",
        "Someone hacked my account and made purchases"
    ]
    
    for query in test_queries:
        predicted_intent, confidence, all_probs = predict_intent_bert(
            model, tokenizer, id2label, query, device
        )
        print(f"\nQuery: '{query}'")
        print(f"Predicted Intent: {predicted_intent} (confidence: {confidence:.3f})")
        print(f"All probabilities: {all_probs}")
    
    print("\n✅ BERT MODEL TRAINING COMPLETE!")