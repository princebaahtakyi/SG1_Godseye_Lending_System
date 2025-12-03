#!/bin/bash
echo "Stopping SG1 containers..."
cd "$(dirname "$0")/infra" || exit 1
docker compose down
echo "SG1 stopped."