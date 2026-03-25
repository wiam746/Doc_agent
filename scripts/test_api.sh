#!/usr/bin/env bash
# Test rapide de l'API en local
BASE="http://localhost:8000/api/v1"

echo "── Health ──"
curl -s "$BASE/health" | python3 -m json.tool

echo -e "\n── Liste documents ──"
curl -s "$BASE/documents/" | python3 -m json.tool

echo -e "\n── Query test ──"
curl -s -X POST "$BASE/query/" \
  -H "Content-Type: application/json" \
  -d '{"question": "Quels documents sont disponibles ?"}' | python3 -m json.tool
