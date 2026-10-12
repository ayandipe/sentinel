import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
import os

from data.generate_synthetic import generate_customer_base, generate_transactions
from ml.feature_engineering import compute_features
from core.config import settings


class Autoencoder(nn.Module):
    def __init__(self, input_dim: int, encoding_dims: list = [64, 32, 16, 8]):
        super().__init__()
        layers = []
        prev_dim = input_dim
        for dim in encoding_dims:
            layers.extend([nn.Linear(prev_dim, dim), nn.ReLU(), nn.Dropout(0.15)])
            prev_dim = dim
        layers.append(nn.Linear(prev_dim, input_dim))
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x)


def train_isolation_forest(X_train: np.ndarray) -> IsolationForest:
    model = IsolationForest(
        n_estimators=300,
        max_samples="auto",
        contamination=0.05,
        max_features=0.8,
        bootstrap=False,
        n_jobs=-1,
        random_state=42,
    )
    model.fit(X_train)
    return model


def train_autoencoder(X_train: np.ndarray, epochs: int = 100) -> Autoencoder:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = Autoencoder(input_dim=X_train.shape[1]).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    criterion = nn.MSELoss()
    
    X_tensor = torch.FloatTensor(X_train).to(device)
    
    best_loss = float("inf")
    patience = 10
    patience_counter = 0
    
    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        output = model(X_tensor)
        loss = criterion(output, X_tensor)
        loss.backward()
        optimizer.step()
        
        if loss.item() < best_loss:
            best_loss = loss.item()
            patience_counter = 0
            torch.save(model.state_dict(), settings.MODEL_DIR / "autoencoder_best.pt")
        else:
            patience_counter += 1
            if patience_counter >= patience:
                break
    
    model.load_state_dict(torch.load(settings.MODEL_DIR / "autoencoder_best.pt"))
    return model


def export_onnx(model: Autoencoder, input_dim: int, path: str):
    model.eval()
    dummy_input = torch.randn(1, input_dim)
    torch.onnx.export(
        model,
        dummy_input,
        path,
        export_params=True,
        opset_version=14,
        do_constant_folding=True,
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={"input": {0: "batch_size"}, "output": {0: "batch_size"}},
    )


def load_reference_data() -> dict:
    return {
        "amount_zscore_90d": np.random.normal(0, 1, 10000),
        "txn_velocity_1h": np.random.poisson(2, 10000),
        "txn_velocity_24h": np.random.poisson(10, 10000),
        "unique_counterparties_24h": np.random.poisson(3, 10000),
        "counterparty_risk_score": np.random.beta(2, 5, 10000),
        "channel_switching_score": np.random.beta(2, 3, 10000),
        "round_amount_flag": np.random.binomial(1, 0.1, 10000),
        "device_fingerprint_change": np.random.binomial(1, 0.05, 10000),
        "pep_sanctions_match": np.random.binomial(1, 0.001, 10000),
        "location_anomaly_km": np.random.exponential(50, 10000),
        "anomaly_score": np.random.beta(2, 8, 10000),
    }


def main():
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    
    print("Generating synthetic data...")
    customers = generate_customer_base(5000)
    transactions = generate_transactions(customers, 100000, 0.05)
    
    print("Computing features...")
    X, y = compute_features(transactions, customers)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print("Training Isolation Forest...")
    iforest = train_isolation_forest(X_train)
    joblib.dump(iforest, settings.MODEL_DIR / "iforest_v1.3.0.pkl")
    
    print("Training Autoencoder...")
    autoencoder = train_autoencoder(X_train)
    export_onnx(autoencoder, X_train.shape[1], settings.MODEL_DIR / "autoencoder_v1.3.0.onnx")
    
    print("Evaluating...")
    if_scores = -iforest.score_samples(X_test)
    ae_recon = np.mean((X_test - autoencoder(torch.FloatTensor(X_test)).detach().numpy()) ** 2, axis=1)
    
    print(f"IF AUC: {roc_auc_score(y_test, if_scores):.4f}")
    print(f"AE AUC: {roc_auc_score(y_test, ae_recon):.4f}")
    print(f"Models saved to {settings.MODEL_DIR}")


if __name__ == "__main__":
    main()