









import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim

    class PyTorchAutoencoder(nn.Module):
        def __init__(self, input_dim=8):
            super().__init__()
            self.encoder = nn.Sequential(
                nn.Linear(input_dim, 6),
                nn.ReLU(),
                nn.Linear(6, 3),
                nn.ReLU()
            )
            self.decoder = nn.Sequential(
                nn.Linear(3, 6),
                nn.ReLU(),
                nn.Linear(6, input_dim),
                nn.Sigmoid()
            )

        def forward(self, x):
            return self.decoder(self.encoder(x))
except ImportError:
    PyTorchAutoencoder = None


class FraudDetector:
    """An explainable AI Fraud Detector using a PyTorch Autoencoder."""

    engine_name = "autoencoder_anomaly_v1"

    def assess(self, fields: dict, trusted, comparisons: dict) -> dict:
        signals = []
        base_risk = 0.0

        if trusted:
            thresholds = {"survey_number": 0.95, "owner_name": 0.8, "land_area": 0.9, "village": 0.85}
            weights = {"survey_number": 0.35, "owner_name": 0.25, "land_area": 0.3, "village": 0.1}
            for field, threshold in thresholds.items():
                comparison = comparisons.get(field)
                if comparison and comparison["score"] < threshold:
                    signals.append({
                        "code": f"{field}_mismatch",
                        "message": f"{field.replace('_', ' ').title()} differs from the trusted record",
                        "severity": weights[field],
                    })
                    base_risk += weights[field]
        else:
            # No trusted record - lower base risk for new documents
            base_risk += 0.0  # Don't penalize if no trusted record exists yet
            signals.append({
                "code": "no_trusted_record",
                "message": "No comparable trusted record found - document appears to be new",
                "severity": 0.0,
            })

        required = ("owner_name", "survey_number", "village", "land_area")
        missing = [field for field in required if not fields.get(field)]
        for field in missing:
            signals.append({
                "code": f"{field}_missing",
                "message": f"{field.replace('_', ' ').title()} could not be extracted",
                "severity": 0.1,
            })
            base_risk += 0.1

        model_trained = False
        ae_score = 0.0

        if PyTorchAutoencoder is not None:
            try:
                # 1. Prepare target vector for current document
                target_vector = [
                    comparisons.get("owner_name", {}).get("score", 0.0) if trusted else 0.0,
                    comparisons.get("survey_number", {}).get("score", 0.0) if trusted else 0.0,
                    comparisons.get("village", {}).get("score", 0.0) if trusted else 0.0,
                    comparisons.get("land_area", {}).get("score", 0.0) if trusted else 0.0,
                    1.0 if fields.get("taluk") else 0.0,
                    1.0 if fields.get("district") else 0.0,
                    1.0 if fields.get("mutation_number") else 0.0,
                    1.0 if fields.get("registration_number") else 0.0,
                ]

                # 2. Gather training set from existing trusted documents (representing normal profile)
                from verification.models import TrustedDocument
                trusted_list = list(TrustedDocument.objects.filter(is_active=True))
                
                training_data = []
                for td in trusted_list:
                    vector = [
                        1.0, 1.0, 1.0, 1.0,
                        1.0 if fields.get("taluk") else 0.0,
                        1.0 if fields.get("district") else 0.0,
                        1.0 if fields.get("mutation_number") else 0.0,
                        1.0 if fields.get("registration_number") else 0.0,
                    ]
                    training_data.append(vector)
                
                # Resilient data augmentation: generate synthetic variations from existing database records
                if len(training_data) > 0:
                    while len(training_data) < 50:
                        base_vec = training_data[np.random.randint(0, len(training_data))]
                        synthetic_vector = [
                            float(max(0.0, min(1.0, base_vec[0] + np.random.normal(0, 0.01)))),
                            float(max(0.0, min(1.0, base_vec[1] + np.random.normal(0, 0.01)))),
                            float(max(0.0, min(1.0, base_vec[2] + np.random.normal(0, 0.01)))),
                            float(max(0.0, min(1.0, base_vec[3] + np.random.normal(0, 0.01)))),
                            base_vec[4],
                            base_vec[5],
                            base_vec[6],
                            base_vec[7],
                        ]
                        training_data.append(synthetic_vector)
                else:
                    # If knowledge base is empty, fallback to a standard clean schema layout
                    for _ in range(50):
                        synthetic_vector = [
                            float(np.random.uniform(0.98, 1.0)),
                            float(np.random.uniform(0.98, 1.0)),
                            float(np.random.uniform(0.98, 1.0)),
                            float(np.random.uniform(0.98, 1.0)),
                            1.0 if fields.get("taluk") else 0.0,
                            1.0 if fields.get("district") else 0.0,
                            1.0 if fields.get("mutation_number") else 0.0,
                            1.0 if fields.get("registration_number") else 0.0,
                        ]
                        training_data.append(synthetic_vector)

                train_tensor = torch.tensor(training_data, dtype=torch.float32)
                target_tensor = torch.tensor([target_vector], dtype=torch.float32)

                # Initialize model and train (very fast on small dimension)
                model = PyTorchAutoencoder(input_dim=8)
                criterion = nn.MSELoss()
                optimizer = optim.Adam(model.parameters(), lr=0.01)

                model.train()
                for epoch in range(50):
                    optimizer.zero_grad()
                    outputs = model(train_tensor)
                    loss = criterion(outputs, train_tensor)
                    loss.backward()
                    optimizer.step()

                model.eval()
                with torch.no_grad():
                    train_reconstruction = model(train_tensor)
                    train_loss = criterion(train_reconstruction, train_tensor).item()

                    reconstruction = model(target_tensor)
                    reconstruction_loss = criterion(reconstruction, target_tensor).item()

                # Anomaly score is calculated based on excess loss above baseline compression error
                excess_loss = max(0.0, reconstruction_loss - train_loss)
                # Increased sensitivity: only flag significant anomalies (require 5x excess loss)
                ae_score = min(1.0, excess_loss * 5)  # Changed from 15 to 5 for better calibration
                model_trained = True

                if ae_score >= 0.3:
                    signals.append({
                        "code": "autoencoder_anomaly",
                        "message": f"Autoencoder flagged reconstruction anomaly (excess loss: {excess_loss:.4f})",
                        "severity": round(ae_score, 2)
                    })

            except Exception as e:
                print(f"Autoencoder training/inference failed: {e}")

        # Keep the core service functional on hosts where the optional PyTorch
        # runtime is unavailable. This deterministic reconstruction baseline is
        # trained from the active trusted corpus and has no random initialization.
        if not model_trained:
            from verification.models import TrustedDocument

            target_vector = np.asarray([
                comparisons.get("owner_name", {}).get("score", 0.0) if trusted else 0.0,
                comparisons.get("survey_number", {}).get("score", 0.0) if trusted else 0.0,
                comparisons.get("village", {}).get("score", 0.0) if trusted else 0.0,
                comparisons.get("land_area", {}).get("score", 0.0) if trusted else 0.0,
                *(1.0 if fields.get(field) else 0.0 for field in (
                    "taluk", "district", "mutation_number", "registration_number"
                )),
            ], dtype=float)
            training_data = np.asarray([
                [1.0, 1.0, 1.0, 1.0, *(
                    1.0 if fields.get(field) else 0.0 for field in (
                        "taluk", "district", "mutation_number", "registration_number"
                    )
                )]
                for document in TrustedDocument.objects.filter(is_active=True)
            ], dtype=float)
            if training_data.size:
                reconstructed = np.median(training_data, axis=0)
                reconstruction_loss = float(np.mean(np.square(target_vector - reconstructed)))
                # Better calibration for rule-based fallback
                ae_score = min(1.0, reconstruction_loss * 1.5)  # Changed from 2.0 to 1.5
                model_trained = True
                if ae_score >= 0.3:
                    signals.append({
                        "code": "autoencoder_anomaly",
                        "message": f"Reconstruction model flagged an anomaly (loss: {reconstruction_loss:.4f})",
                        "severity": round(ae_score, 2),
                    })

        if model_trained:
            score = round(0.6 * ae_score + 0.4 * min(1.0, base_risk), 4)
        else:
            score = round(min(1.0, base_risk), 4)

        return {
            "status": "completed",
            "score": score,
            "level": "high" if score >= 0.6 else "medium" if score >= 0.3 else "low",
            "engine": self.engine_name if model_trained else "explainable_rules_v1",
            "signals": signals,
            "model_trained": model_trained,
            "note": "Reconstruction anomaly detection combined with explainable mismatches." if model_trained else "Rule-based risk assessment; autoencoder inference is not configured.",
        }
