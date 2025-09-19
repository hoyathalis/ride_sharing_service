import os
import json
import logging

logger = logging.getLogger(__name__)

class Config:
    """Configuration class for the ride matching service"""
    
    # MongoDB configuration (only environment-based configs here)
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://mongo:27017/ride_matching')
    MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'ride_matching')
    MONGO_COLLECTION_NAME = os.getenv('MONGO_COLLECTION_NAME', 'rides')
    
    # Default values (will be overridden by database config)
    SUPPORTED_VEHICLE_TYPES = []
    NEARBY_DISTANCE_THRESHOLD = 5.0
    TIME_WINDOW_MINUTES = 30
    VEHICLE_FALLBACKS = {}
    
    @classmethod
    def load_from_database(cls, db):
        """Load configuration from database"""
        try:
            config_collection = db.db['app_config']
            
            # Load app configuration
            app_config = config_collection.find_one({"config_type": "app_config"})
            if app_config:
                matching_config = app_config.get('matching_config', {})
                cls.NEARBY_DISTANCE_THRESHOLD = matching_config.get('nearby_distance_threshold_km', 5.0)
                cls.TIME_WINDOW_MINUTES = matching_config.get('time_window_minutes', 30)
                
                logger.info("Loaded app configuration from database")
            
            # Load vehicle configuration
            vehicle_config = config_collection.find_one({"config_type": "vehicle_config"})
            if vehicle_config:
                cls.SUPPORTED_VEHICLE_TYPES = vehicle_config.get('supported_vehicle_types', cls.SUPPORTED_VEHICLE_TYPES)
                cls.VEHICLE_FALLBACKS = vehicle_config.get('vehicle_fallbacks', {})
                
                logger.info("Loaded vehicle configuration from database")
                
        except Exception as e:
            logger.warning(f"Could not load configuration from database: {e}")
            logger.info("Using default configuration values")
    
    @classmethod
    def get_data_file_path(cls, filename):
        """Get path to data file"""
        return os.path.join(os.path.dirname(__file__), 'data', filename)
