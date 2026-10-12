import json
import joblib
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.utils.class_weight import compute_class_weight

from data.generate_synthetic import generate_customer_base, generate_transactions
from ml.feature_engineering import compute_features
from core.config import settings


FRAUD_TYPES = ["benign", "structuring", "sim_swap", "account_takeover", 
               "social_engineering", "mule_account", "insider_fraud"]
TYPE_TO_IDX = {t: i for i, t in enumerate(FRAUD_TYPES)}


def prepare_classifier_data(transactions: pd.DataFrame, customers: pd.DataFrame):
    X, _ = compute_features(transactions, customers)
    y = transactions["fraud_type"].map(TYPE_TO_IDX).values
    return X, y


def train_xgboost(X_train: np.ndarray, y_train: np.ndarray, 
                  X_val: np.ndarray, y_val: np.ndarray) -> xgb.XGBClassifier:
    
    class_weights = compute_class_weight("balanced", classes=np.unique(y_train), y=y_train)
    scale_pos_weight = {i: w for i, w in enumerate(class_weights)}
    
    model = xgb.XGBClassifier(
        objective="multi:softprob",
        num_class=len(FRAUD_TYPES),
        max_depth=6,
        learning_rate=0.05,
        n_estimators=400,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=scale_pos_weight,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1,
        early_stopping_rounds=20,
    )
    
    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        verbose=False,
    )
    return model


def main():
    print("Generating data...")
    customers = generate_customer_base(5000)
    transactions = generate_transactions(customers, 100000, 0.05)
    
    print("Preparing classifier data...")
    X, y = prepare_classifier_data(transactions, customers)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train, y_train, test_size=0.1, random_state=42, stratify=y_train
    )
    
    print("Training XGBoost...")
    model = train_xgboost(X_train, y_train, X_val, y_val)
    
    print("Evaluating...")
    y_pred = model.predict(X_test)
    print(classification_report(y_test, y_pred, target_names=FRAUD_TYPES))
    
    model.save_model(str(settings.MODEL_DIR / "xgb_v1.3.0.json"))
    
    with open(settings.MODEL_DIR / "fraud_type_labels.json", "w") as f:
        json.dump(FRAUD_TYPES, f)
    
    print(f"Classifier saved to {settings.MODEL_DIR}")


if __name__ == "__main__":
    main()