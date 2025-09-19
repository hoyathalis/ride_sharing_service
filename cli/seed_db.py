#!/usr/bin/env python3
"""
Simple CLI script for database seeding
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.seeder import DatabaseSeeder

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Database seeding')
    parser.add_argument('--rides', type=int, default=100, help='Number of rides to generate')
    parser.add_argument('--no-clear', action='store_true', help='Do not clear existing rides')
    parser.add_argument('--stats', action='store_true', help='Show statistics only')
    
    args = parser.parse_args()
    
    seeder = DatabaseSeeder()
    
    if args.stats:
        print("📊 Database Statistics:")
        stats = seeder.get_statistics()
        if stats:
            print(f"Total rides: {stats['total_rides']}")
            for vehicle_type, count in stats['by_vehicle_type'].items():
                print(f"{vehicle_type.capitalize()}: {count}")
        sys.exit(0)
    
    print("🚗 Ride Matching Service - Database Seeder")
    print("=" * 50)
    
    # Check if user wants to proceed
    if not args.no_clear:
        response = input("This will clear existing ride data and add sample rides. Continue? (y/N): ")
        if response.lower() not in ['y', 'yes']:
            print("Seeding cancelled.")
            sys.exit(0)
    
    success = seeder.seed_rides(args.rides, not args.no_clear)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
