"""
Database seeder service
Generates and inserts sample ride data for testing and development
"""

import json
import os
from datetime import datetime, timedelta
import random
import logging
from .database import Database
from config import Config

logger = logging.getLogger(__name__)

class DatabaseSeeder:
    """Service for seeding database with sample data"""
    
    def __init__(self):
        self.db = None
    
    def seed_rides(self, num_rides=100, clear_existing=True):
        """Seed the database with sample ride data"""
        try:
            logger.info("Connecting to database...")
            self.db = Database()
            
            if clear_existing:
                logger.info("Clearing existing rides...")
                self.db.collection.delete_many({})
            
            # Generate and insert sample rides
            logger.info(f"Generating {num_rides} sample rides...")
            sample_rides = self._generate_sample_rides(num_rides)
            
            logger.info(f"Inserting {len(sample_rides)} rides into database...")
            for ride in sample_rides:
                self.db.insert_ride(ride)
            
            logger.info(f"Successfully seeded database with {len(sample_rides)} rides!")
            
            # Print statistics
            self._print_statistics()
            
            return True
            
        except Exception as e:
            logger.error(f"Error seeding database: {e}")
            return False
        finally:
            if self.db:
                self.db.close_connection()
    
    def _generate_sample_rides(self, num_rides):
        """Generate sample ride data"""
        # Load cities from JSON to get realistic locations
        cities_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'us_cities.json')
        
        with open(cities_file, 'r') as f:
            cities_data = json.load(f)
        
        cities = cities_data['cities']
        rides = []
        base_time = datetime.now()
        
        for i in range(num_rides):
            # Random source and destination
            source_city = random.choice(cities)
            dest_city = random.choice([c for c in cities if c['name'] != source_city['name']])
            
            # Random pickup time (next 7 days)
            pickup_offset = random.randint(0, 7 * 24 * 60)  # minutes
            pickup_time = base_time + timedelta(minutes=pickup_offset)
            
            # Random trip duration (30 minutes to 4 hours)
            trip_duration = random.randint(30, 240)  # minutes
            dropoff_time = pickup_time + timedelta(minutes=trip_duration)
            
            # Random vehicle type - get from database or use fallback
            vehicle_config = self.db.get_config('vehicle_config')
            if vehicle_config and 'supported_vehicle_types' in vehicle_config:
                supported_types = vehicle_config['supported_vehicle_types']
            else:
                supported_types = ['car', 'truck', 'bike', 'van']  # fallback
            car_type = random.choice(supported_types)
            
            ride = {
                "source": source_city['name'],
                "destination": dest_city['name'],
                "source_lat": source_city['lat'],
                "source_lng": source_city['lng'],
                "dest_lat": dest_city['lat'],
                "dest_lng": dest_city['lng'],
                "pickup_time": pickup_time.isoformat() + 'Z',
                "dropoff_time": dropoff_time.isoformat() + 'Z',
                "car_type": car_type,
                "created_at": datetime.now().isoformat() + 'Z'
            }
            
            rides.append(ride)
        
        return rides
    
    def _print_statistics(self):
        """Print database statistics"""
        try:
            total_rides = self.db.collection.count_documents({})
            logger.info(f"\nDatabase Statistics:")
            logger.info(f"Total rides: {total_rides}")
            
            # Count by vehicle type
            vehicle_config = self.db.get_config('vehicle_config')
            if vehicle_config and 'supported_vehicle_types' in vehicle_config:
                supported_types = vehicle_config['supported_vehicle_types']
            else:
                supported_types = ['car', 'truck', 'bike', 'van']  # fallback
                
            for vehicle_type in supported_types:
                count = self.db.collection.count_documents({"car_type": vehicle_type})
                logger.info(f"{vehicle_type.capitalize()}: {count} rides")
            
            # Show sample rides
            logger.info(f"\nSample rides:")
            sample_docs = list(self.db.collection.find().limit(3))
            for i, ride in enumerate(sample_docs, 1):
                logger.info(f"{i}. {ride['source']} → {ride['destination']} ({ride['car_type']}) at {ride['pickup_time']}")
                
        except Exception as e:
            logger.error(f"Error printing statistics: {e}")
    
    def get_statistics(self):
        """Get database statistics as a dictionary"""
        try:
            if not self.db:
                self.db = Database()
            
            stats = {
                "total_rides": self.db.collection.count_documents({}),
                "by_vehicle_type": {},
                "sample_rides": []
            }
            
            # Count by vehicle type
            vehicle_config = self.db.get_config('vehicle_config')
            if vehicle_config and 'supported_vehicle_types' in vehicle_config:
                supported_types = vehicle_config['supported_vehicle_types']
            else:
                supported_types = ['car', 'truck', 'bike', 'van']  # fallback
                
            for vehicle_type in supported_types:
                count = self.db.collection.count_documents({"car_type": vehicle_type})
                stats["by_vehicle_type"][vehicle_type] = count
            
            # Get sample rides
            sample_docs = list(self.db.collection.find().limit(5))
            for ride in sample_docs:
                stats["sample_rides"].append({
                    "source": ride['source'],
                    "destination": ride['destination'],
                    "car_type": ride['car_type'],
                    "pickup_time": ride['pickup_time']
                })
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return None
        finally:
            if self.db:
                self.db.close_connection()
