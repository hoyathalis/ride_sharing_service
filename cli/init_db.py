#!/usr/bin/env python3
"""
Simple CLI script for database initialization
"""

import sys
import os
import logging

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.initializer import DatabaseInitializer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Database initialization')
    parser.add_argument('--health-check', action='store_true', help='Perform health check only')
    parser.add_argument('--force-reload', action='store_true', help='Force reload all data')
    
    args = parser.parse_args()
    
    initializer = DatabaseInitializer()
    
    if args.health_check:
        print("🏥 Performing database health check...")
        success = initializer.health_check()
        sys.exit(0 if success else 1)
    
    if args.force_reload:
        print("🔄 Force reloading all data...")
        success = initializer.force_reload()
        sys.exit(0 if success else 1)
    
    # Run initialization
    success = initializer.initialize()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
