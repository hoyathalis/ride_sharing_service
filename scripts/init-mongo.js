// MongoDB initialization script
// This runs when MongoDB container starts for the first time

print('🚀 Starting MongoDB initialization...');

// Switch to the ride_matching database
db = db.getSiblingDB('ride_matching');

// Create collections with proper indexes
print('📋 Creating collections and indexes...');

// Create rides collection with geospatial indexes
db.createCollection('rides');
db.rides.createIndex({ "source_location": "2dsphere" });
db.rides.createIndex({ "dest_location": "2dsphere" });
db.rides.createIndex({ 
    "source": 1, 
    "destination": 1, 
    "car_type": 1, 
    "pickup_time": 1 
});
db.rides.createIndex({ "pickup_time": 1 });
db.rides.createIndex({ "car_type": 1 });

print('✅ Rides collection created with indexes');

// Create cities collection with geospatial index
db.createCollection('cities');
db.cities.createIndex({ "location": "2dsphere" });
db.cities.createIndex({ "search_names": 1 });
db.cities.createIndex({ "name": 1, "state": 1 });

print('✅ Cities collection created with indexes');

// Create app_config collection
db.createCollection('app_config');
db.app_config.createIndex({ "config_type": 1 }, { unique: true });

print('✅ App config collection created with indexes');

// Create a user for the application (optional, for production)
// db.createUser({
//     user: "ride_app",
//     pwd: "secure_password",
//     roles: [
//         { role: "readWrite", db: "ride_matching" }
//     ]
// });

print('✅ MongoDB initialization completed successfully!');
print('📊 Database: ride_matching');
print('📦 Collections: rides, cities, app_config');
print('🔍 All indexes created for optimal performance');
