"""
Database initialization service
Handles loading JSON configuration data and setting up the database
"""

import time
import logging
from .database import Database
from config import Config

logger = logging.getLogger(__name__)

class DatabaseInitializer:
    """Service for initializing database with configuration data"""
    
    def __init__(self, max_retries=30, retry_delay=2):
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.db = None
    
    def wait_for_mongodb(self):
        """Wait for MongoDB to be available"""
        logger.info("Waiting for MongoDB to be available...")
        
        for attempt in range(self.max_retries):
            try:
                # Try to connect to database
                self.db = Database()
                self.db.client.server_info()  # Test connection
                logger.info("MongoDB is available!")
                return True
            except Exception as e:
                logger.warning(f"MongoDB not ready (attempt {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    logger.error("MongoDB is not available after maximum retries")
                    return False
    
    def initialize(self):
        """Initialize database with all required data"""
        try:
            logger.info("🚀 Starting database initialization...")
            
            # Wait for MongoDB to be available
            if not self.wait_for_mongodb():
                return False
            
            # Load configuration from database (this will load JSON files if not already loaded)
            logger.info("📋 Loading configuration data...")
            Config.load_from_database(self.db)
            
            # Verify all data was loaded correctly
            logger.info("✅ Verifying data integrity...")
            return self._verify_data_integrity()
            
        except Exception as e:
            logger.error(f"❌ Database initialization failed: {e}")
            return False
        finally:
            if self.db:
                self.db.close_connection()
    
    def _verify_data_integrity(self):
        """Verify that all required data is present"""
        try:
            # Check cities
            cities_count = self.db.cities_collection.count_documents({})
            logger.info(f"Cities in database: {cities_count}")
            
            # Check configuration
            config_collection = self.db.db['app_config']
            app_config_count = config_collection.count_documents({"config_type": "app_config"})
            vehicle_config_count = config_collection.count_documents({"config_type": "vehicle_config"})
            
            logger.info(f"App configurations: {app_config_count}")
            logger.info(f"Vehicle configurations: {vehicle_config_count}")
            
            # Log some sample data
            if cities_count > 0:
                sample_cities = list(self.db.cities_collection.find().limit(3))
                logger.info("Sample cities:")
                for city in sample_cities:
                    logger.info(f"  - {city['name']}, {city['state']}: ({city['lat']}, {city['lng']})")
            
            if app_config_count > 0:
                app_config = self.db.get_config('app_config')
                if app_config:
                    matching_config = app_config.get('matching_config', {})
                    logger.info(f"Distance threshold: {matching_config.get('nearby_distance_threshold_km')} km")
                    logger.info(f"Time window: {matching_config.get('time_window_minutes')} minutes")
            
            if vehicle_config_count > 0:
                vehicle_config = self.db.get_config('vehicle_config')
                if vehicle_config:
                    supported_types = vehicle_config.get('supported_vehicle_types', [])
                    logger.info(f"Supported vehicle types: {', '.join(supported_types)}")
            
            logger.info("✅ Database initialization completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Data verification failed: {e}")
            return False
    
    def health_check(self):
        """Perform a health check on the database"""
        try:
            if not self.db:
                self.db = Database()
            
            # Check basic connectivity
            self.db.client.server_info()
            
            # Check required collections exist
            collections = self.db.db.list_collection_names()
            required_collections = ['cities', 'app_config', 'rides']
            
            missing_collections = [col for col in required_collections if col not in collections]
            if missing_collections:
                logger.warning(f"Missing collections: {missing_collections}")
                return False
            
            # Check data integrity
            cities_count = self.db.cities_collection.count_documents({})
            config_count = self.db.db['app_config'].count_documents({})
            
            if cities_count == 0:
                logger.warning("No cities data found")
                return False
                
            if config_count == 0:
                logger.warning("No configuration data found")
                return False
            
            logger.info("✅ Database health check passed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Database health check failed: {e}")
            return False
        finally:
            if self.db:
                self.db.close_connection()
    
    def force_reload(self):
        """Force reload all configuration data"""
        try:
            logger.info("🔄 Force reloading all data...")
            
            if not self.db:
                self.db = Database()
            
            # Clear existing config data
            self.db.db['app_config'].delete_many({})
            self.db.cities_collection.delete_many({})
            
            logger.info("✅ Cleared existing data")
            
            # Reload data
            return self.initialize()
            
        except Exception as e:
            logger.error(f"❌ Error during force reload: {e}")
            return False
