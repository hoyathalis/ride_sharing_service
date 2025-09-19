from pymongo import MongoClient, GEOSPHERE
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from config import Config
import logging
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Database:
    """Database service for MongoDB operations"""
    
    def __init__(self):
        self.client = None
        self.db = None
        self.collection = None
        self.cities_collection = None
        self.connect()
    
    def connect(self):
        """Establish connection to MongoDB"""
        try:
            self.client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.server_info()
            
            self.db = self.client[Config.MONGO_DB_NAME]
            self.collection = self.db[Config.MONGO_COLLECTION_NAME]
            self.cities_collection = self.db['cities']
            
            # Create geospatial indexes for location-based queries
            self.create_indexes()
            
            # Load all configuration data if not already present
            self.load_cities_data()
            self.load_config_data()
            
            logger.info("Successfully connected to MongoDB")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def create_indexes(self):
        """Create necessary indexes for efficient querying"""
        try:
            # Create 2dsphere index for source location
            self.collection.create_index([("source_location", GEOSPHERE)])
            # Create 2dsphere index for destination location  
            self.collection.create_index([("dest_location", GEOSPHERE)])
            # Create compound index for exact matches
            self.collection.create_index([
                ("source", 1),
                ("destination", 1), 
                ("car_type", 1),
                ("pickup_time", 1)
            ])
            logger.info("Database indexes created successfully")
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
    
    def load_cities_data(self):
        """Load US cities data from JSON file into database"""
        try:
            # Check if cities already exist in database
            if self.cities_collection.count_documents({}) > 0:
                logger.info("Cities data already exists in database")
                return
            
            # Load cities from JSON file
            cities_file_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'us_cities.json')
            
            if not os.path.exists(cities_file_path):
                logger.warning(f"Cities JSON file not found at {cities_file_path}")
                return
            
            with open(cities_file_path, 'r') as f:
                cities_data = json.load(f)
            
            # Insert cities into database
            cities = cities_data.get('cities', [])
            if cities:
                # Add GeoJSON format for location queries
                for city in cities:
                    city['location'] = {
                        "type": "Point",
                        "coordinates": [city['lng'], city['lat']]
                    }
                    # Create searchable name variations
                    city['search_names'] = [
                        city['name'].lower(),
                        f"{city['name'].lower()}, {city['state'].lower()}",
                        f"{city['name'].lower()} {city['state'].lower()}"
                    ]
                
                self.cities_collection.insert_many(cities)
                
                # Create index for city searches
                self.cities_collection.create_index([("location", GEOSPHERE)])
                self.cities_collection.create_index([("search_names", 1)])
                
                logger.info(f"Loaded {len(cities)} cities into database")
            
        except Exception as e:
            logger.error(f"Failed to load cities data: {e}")
    
    def find_city_coordinates(self, city_name: str):
        """Find coordinates for a city name from database"""
        try:
            city_name_lower = city_name.lower()
            
            # Search for city by name variations
            city = self.cities_collection.find_one({
                "search_names": city_name_lower
            })
            
            if city:
                return (city['lat'], city['lng'])
            
            # Fallback: partial match search
            city = self.cities_collection.find_one({
                "search_names": {"$regex": f"^{city_name_lower}", "$options": "i"}
            })
            
            if city:
                return (city['lat'], city['lng'])
                
            return None
            
        except Exception as e:
            logger.error(f"Error finding city coordinates: {e}")
            return None
    
    def load_config_data(self):
        """Load configuration data from JSON files into database"""
        try:
            config_collection = self.db['app_config']
            
            # Load vehicle configuration
            self._load_json_config('vehicle_config.json', 'vehicle_config', config_collection)
            
            # Load app configuration
            self._load_json_config('app_config.json', 'app_config', config_collection)
            
            # Load sample rides data
            self.load_sample_rides()
            
            logger.info("Configuration data loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load configuration data: {e}")
    
    def _load_json_config(self, filename, config_type, collection):
        """Load a specific JSON configuration file"""
        try:
            # Check if config already exists
            if collection.find_one({"config_type": config_type}):
                logger.info(f"{config_type} already exists in database")
                return
            
            # Load from JSON file
            config_file_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', filename)
            
            if not os.path.exists(config_file_path):
                logger.warning(f"Config file not found: {config_file_path}")
                return
            
            with open(config_file_path, 'r') as f:
                config_data = json.load(f)
            
            # Add metadata and insert
            config_doc = {
                "config_type": config_type,
                "created_at": "2025-09-19T00:00:00Z",
                **config_data
            }
            
            collection.insert_one(config_doc)
            logger.info(f"Loaded {config_type} from {filename}")
            
        except Exception as e:
            logger.error(f"Error loading {filename}: {e}")
    
    def load_sample_rides(self):
        """Load sample rides from JSON file into database"""
        try:
            # Check if sample rides already exist
            sample_rides_count = self.collection.count_documents({"sample_data": True})
            if sample_rides_count > 0:
                logger.info("Sample rides already exist in database")
                return
            
            # Load sample rides from JSON file
            sample_rides_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'sample_rides.json')
            
            if not os.path.exists(sample_rides_file):
                logger.warning(f"Sample rides file not found: {sample_rides_file}")
                return
            
            with open(sample_rides_file, 'r') as f:
                rides_data = json.load(f)
            
            # Insert sample rides
            rides = rides_data.get('rides', [])
            if rides:
                for ride in rides:
                    # Mark as sample data and add metadata
                    ride['sample_data'] = True
                    ride['created_at'] = "2025-09-19T00:00:00Z"
                    
                    # Insert the ride (this will add GeoJSON format automatically)
                    self.insert_ride(ride)
                
                logger.info(f"Loaded {len(rides)} sample rides from JSON file")
            
        except Exception as e:
            logger.error(f"Error loading sample rides: {e}")
    
    def get_config(self, config_type):
        """Get configuration from database"""
        try:
            config_collection = self.db['app_config']
            config = config_collection.find_one({"config_type": config_type})
            return config
        except Exception as e:
            logger.error(f"Error getting config {config_type}: {e}")
            return None
    
    
    def find_flexible_matches(self, source=None, destination=None, car_types=None, 
                            pickup_time=None, dropoff_time=None, 
                            source_lat=None, source_lng=None, dest_lat=None, dest_lng=None,
                            max_distance_km=None):
        """Generic flexible matching - reusable for all match types"""
        try:
            query = {}
            
            # Add location criteria
            if source and destination:
                query["source"] = source
                query["destination"] = destination
            elif source_lat is not None and source_lng is not None and dest_lat is not None and dest_lng is not None:
                # Geospatial query for nearby locations
                max_distance_meters = (max_distance_km or 5) * 1000
                query["source_location"] = {
                    "$near": {
                        "$geometry": {"type": "Point", "coordinates": [source_lng, source_lat]},
                        "$maxDistance": max_distance_meters
                    }
                }
                query["dest_location"] = {
                    "$near": {
                        "$geometry": {"type": "Point", "coordinates": [dest_lng, dest_lat]},
                        "$maxDistance": max_distance_meters
                    }
                }
            
            # Add vehicle criteria
            if car_types:
                if isinstance(car_types, list):
                    query["car_type"] = {"$in": car_types}
                else:
                    query["car_type"] = car_types
            
            # Add time criteria (only for exact time matches)
            if pickup_time and dropoff_time:
                query["pickup_time"] = pickup_time
                query["dropoff_time"] = dropoff_time
            
            results = list(self.collection.find(query).limit(10))
            logger.info(f"Found {len(results)} flexible matches")
            return results
            
        except Exception as e:
            logger.error(f"Error finding flexible matches: {e}")
            return []
    
    def insert_ride(self, ride_data):
        """Insert a new ride into the database"""
        try:
            # Add GeoJSON format for location data
            if 'source_lat' in ride_data and 'source_lng' in ride_data:
                ride_data['source_location'] = {
                    "type": "Point",
                    "coordinates": [ride_data['source_lng'], ride_data['source_lat']]
                }
            
            if 'dest_lat' in ride_data and 'dest_lng' in ride_data:
                ride_data['dest_location'] = {
                    "type": "Point", 
                    "coordinates": [ride_data['dest_lng'], ride_data['dest_lat']]
                }
            
            result = self.collection.insert_one(ride_data)
            logger.info(f"Inserted ride with ID: {result.inserted_id}")
            return result.inserted_id
            
        except Exception as e:
            logger.error(f"Error inserting ride: {e}")
            raise
    
    def close_connection(self):
        """Close database connection"""
        if self.client:
            self.client.close()
            logger.info("Database connection closed")
