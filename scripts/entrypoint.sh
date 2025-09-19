#!/bin/bash

# Entrypoint script for the ride matching service
# This script initializes the database before starting the application

set -e

echo "🚀 Starting Ride Matching Service..."

# Wait for MongoDB and initialize database
echo "📋 Initializing database..."
python cli/init_db.py

# Check if initialization was successful
if [ $? -eq 0 ]; then
    echo "✅ Database initialization successful"
else
    echo "❌ Database initialization failed"
    exit 1
fi

# Perform health check
echo "🏥 Performing health check..."
python cli/init_db.py --health-check

if [ $? -eq 0 ]; then
    echo "✅ Health check passed"
else
    echo "❌ Health check failed"
    exit 1
fi

echo "🎯 Starting application..."

# Execute the main command
exec "$@"
