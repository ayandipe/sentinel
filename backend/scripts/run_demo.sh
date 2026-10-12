#!/bin/bash
# ============================================================
# SentinelAML Demo Environment Startup
# Usage: ./scripts/run_demo.sh
# ============================================================

set -euo pipefail

# ---- Colors ----
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

log()  { echo -e "${BLUE}[$(date +%H:%M:%S)]${NC} $1"; }
ok()   { echo -e "${GREEN}✅ $1${NC}"; }
warn() { echo -e "${YELLOW}⚠️  $1${NC}"; }
fail() { echo -e "${RED}❌ $1${NC}"; exit 1; }

# ---- Navigate to project root ----
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

log "🚀 Starting SentinelAML Demo Environment"
log "   Project root: $PROJECT_ROOT"

# ---- 1. Check Docker ----
if ! docker info > /dev/null 2>&1; then
    fail "Docker is not running. Start Docker Desktop and try again."
fi
ok "Docker is running"

# ---- 2. Check docker compose ----
if ! docker compose version > /dev/null 2>&1; then
    fail "docker compose (v2) is not installed. Install Docker Desktop or the compose plugin."
fi
ok "docker compose is available"

# ---- 3. Check .env ----
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        warn ".env not found — copying from .env.example"
        cp .env.example .env
        ok "Created .env — review it before production use"
    else
        fail ".env file missing and no .env.example found."
    fi
fi

# ---- 4. Stop any previous run ----
log "🧹 Cleaning up any previous containers..."
docker compose down --remove-orphans > /dev/null 2>&1 || true

# ---- 5. Build and start services ----
log "📦 Building and starting services (this may take 2–3 min on first run)..."
docker compose up -d --build

# ---- 6. Wait for backend health ----
log "⏳ Waiting for backend to become healthy..."
MAX_WAIT=120
WAITED=0
until curl -sf http://localhost:8000/health > /dev/null 2>&1; do
    if [ $WAITED -ge $MAX_WAIT ]; then
        echo ""
        warn "Backend did not become healthy in ${MAX_WAIT}s. Last 50 log lines:"
        docker compose logs --tail=50 backend
        fail "Aborting — inspect logs above."
    fi
    printf "."
    sleep 2
    WAITED=$((WAITED + 2))
done
echo ""
ok "Backend is healthy (${WAITED}s)"

# ---- 7. Wait for frontend ----
log "⏳ Waiting for frontend..."
WAITED=0
until curl -sf http://localhost:5173 > /dev/null 2>&1; do
    if [ $WAITED -ge 60 ]; then
        warn "Frontend not responding after 60s — continuing anyway."
        break
    fi
    printf "."
    sleep 2
    WAITED=$((WAITED + 2))
done
echo ""
ok "Frontend is up"

# ---- 8. Wait for Postgres ----
log "⏳ Waiting for PostgreSQL..."
WAITED=0
until docker compose exec -T postgres pg_isready -U sentinel > /dev/null 2>&1; do
    if [ $WAITED -ge 60 ]; then
        fail "PostgreSQL not ready after 60s"
    fi
    printf "."
    sleep 2
    WAITED=$((WAITED + 2))
done
echo ""
ok "PostgreSQL is ready"

# ---- 9. Generate synthetic data (if not already present) ----
if [ ! -f "backend/data/synthetic_transactions.csv" ]; then
    log "📊 Generating synthetic Nigerian transaction data..."
    docker compose exec -T backend python data/generate_synthetic.py
    ok "Synthetic data generated"
else
    ok "Synthetic data already exists — skipping"
fi

# ---- 10. Seed database ----
log "🌱 Seeding database with demo users and alerts..."
docker compose exec -T backend python scripts/seed_database.py
ok "Database seeded"

# ---- 11. Train models (if not already present) ----
if [ ! -f "backend/models/iforest_v1.3.0.pkl" ]; then
    log "🤖 Training ML models (this may take 3–5 minutes)..."
    docker compose exec -T backend python ml/train_anomaly.py
    if [ -f "backend/ml/train_classifier.py" ]; then
        docker compose exec -T backend python ml/train_classifier.py
    fi
    ok "Models trained"
else
    ok "Models already trained — skipping"
fi

# ---- 12. Final health check ----
log "🔍 Running final health checks..."
HEALTH=$(curl -sf http://localhost:8000/health || echo "FAIL")
if [[ "$HEALTH" == *"healthy"* ]]; then
    ok "API health check passed"
else
    warn "API health check returned: $HEALTH"
fi

# ---- 13. Done ----
echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✅ SentinelAML Demo Environment Ready${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "  🌐 Frontend:     ${BLUE}http://localhost:5173${NC}"
echo -e "  🔧 Backend API:  ${BLUE}http://localhost:8000${NC}"
echo -e "  📚 API Docs:     ${BLUE}http://localhost:8000/docs${NC}"
echo -e "  🩺 Health:       ${BLUE}http://localhost:8000/health${NC}"
echo ""
echo -e "  🔑 Demo Credentials (all use password: ${YELLOW}Demo@2026!${NC})"
echo "     👤 Compliance Officer: compliance_officer@demo.bank"
echo "     👤 Fraud Analyst:      fraud_analyst@demo.bank"
echo "     👤 ML Engineer:        ml_engineer@demo.bank"
echo "     👤 CBN Auditor:        cbn_auditor@cbn.gov.ng"
echo ""
echo -e "  📋 Useful commands:"
echo "     docker compose logs -f backend      # tail backend logs"
echo "     docker compose exec backend bash    # shell into backend"
echo "     docker compose down                 # stop everything"
echo "     docker compose down -v              # stop + wipe database"
echo ""