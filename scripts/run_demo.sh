#!/bin/bash

set -e

echo "🚀 Starting SentinelAML Demo Environment"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Build and start services
echo "📦 Building and starting services..."
docker compose up -d --build

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
sleep 10

# Seed database
echo "🌱 Seeding database..."
docker compose exec -T backend python scripts/seed_database.py

# Generate synthetic data
echo "📊 Generating synthetic training data..."
docker compose exec -T backend python data/generate_synthetic.py

# Train models (this may take a few minutes)
echo "🤖 Training ML models..."
docker compose exec -T backend python ml/train_anomaly.py
docker compose exec -T backend python ml/train_classifier.py

echo ""
echo "✅ Demo environment ready!"
echo ""
echo "🌐 Frontend: http://localhost:5173"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "🔑 Demo Credentials:"
echo "   Compliance Officer: compliance_officer@demo.bank / Demo@2026!"
echo "   Fraud Analyst: fraud_analyst@demo.bank / Demo@2026!"
echo "   ML Engineer: ml_engineer@demo.bank / Demo@2026!"
echo "   CBN Auditor: cbn_auditor@cbn.gov.ng / Demo@2026!"
echo ""
echo "To stop: docker compose down"