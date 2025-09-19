# 🚗 Ride Matching Service

A modular, containerized ride-matching service built with Flask and MongoDB that finds the best ride matches using a three-tier matching algorithm.

## 🏗️ Architecture

The service uses a clean, modular architecture with configuration and data stored in JSON files that are loaded into MongoDB at startup:

```
ride_matching_service/
├── app.py                     # Flask application entry point
├── config.py                  # Configuration loader
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Container configuration
├── docker-compose.yml         # Multi-container setup
│
├── data/                      # JSON configuration files
│   ├── us_cities.json         # US cities with coordinates
│   ├── vehicle_config.json    # Vehicle types and fallbacks
│   └── app_config.json        # Application settings
│
├── services/                  # Business logic layer
│   ├── database.py            # MongoDB operations
│   ├── matcher.py             # Ride matching algorithm
│   ├── utils.py               # Utility functions
│   ├── initializer.py         # Database initialization service
│   └── seeder.py              # Data seeding service
│
├── cli/                       # Command-line interface tools
│   ├── init_db.py             # Database initialization CLI
│   └── seed_db.py             # Data seeding CLI
│
└── scripts/                   # Shell scripts only
    ├── init-mongo.js           # MongoDB setup script
    └── entrypoint.sh           # Container startup script
```

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Git

### 1. Clone and Start Services

```bash
# Clone the repository
git clone <repository-url>
cd ride_matching_service

# Start all services
docker-compose up --build
```

The system will automatically:
1. 🗄️ Start MongoDB with proper indexes
2. 📋 Load all JSON configuration data into the database
3. 🏥 Perform health checks
4. 🎯 Start the Flask application

### 2. Verify Installation

```bash
# Check service health
curl http://localhost:5000/health

# Expected response:
{
  "status": "healthy",
  "service": "ride-matching-service"
}
```

### 3. Test Ride Matching

```bash
curl -X POST http://localhost:5000/find_match \
  -H "Content-Type: application/json" \
  -d '{
    "source": "New York",
    "destination": "Boston",
    "pickup_time": "2025-09-20T12:00:00Z",
    "dropoff_time": "2025-09-20T13:00:00Z",
    "car_type": "car"
  }'
```

## 🔧 Configuration

All configuration is stored in JSON files and loaded into MongoDB:

### Vehicle Configuration (`data/vehicle_config.json`)
- Supported vehicle types: `car`, `truck`, `bike`, `van`
- Fallback vehicle mappings
- Vehicle capacity and descriptions

### Application Configuration (`data/app_config.json`)
- Distance thresholds for nearby matches
- Time windows for matching
- Scoring weights for match ranking

### Cities Data (`data/us_cities.json`)
- 50+ major US cities with exact coordinates
- Searchable by name or "City, State" format

## 🎯 API Endpoints

### POST `/find_match`
Find the best ride match using a three-tier algorithm:

1. **Exact Match**: Same source, destination, and vehicle type
2. **Nearby Match**: Close locations (within 5km), same vehicle type
3. **Fallback Match**: Exact locations, different vehicle type

**Request:**
```json
{
  "source": "Chicago",
  "destination": "Detroit",
  "pickup_time": "2025-09-20T14:00:00Z",
  "dropoff_time": "2025-09-20T16:00:00Z",
  "car_type": "car"
}
```

**Response:**
```json
{
  "status": "success",
  "result": {
    "match_type": "exact",
    "ride": {
      "source": "Chicago",
      "destination": "Detroit",
      "pickup_time": "2025-09-20T14:15:00Z",
      "dropoff_time": "2025-09-20T16:30:00Z",
      "car_type": "car"
    }
  }
}
```

### GET `/health`
Service health check endpoint.

## 🛠️ Development

### Database Management

```bash
# Initialize/reload database
docker-compose exec app python cli/init_db.py

# Force reload all data
docker-compose exec app python cli/init_db.py --force-reload

# Health check
docker-compose exec app python cli/init_db.py --health-check

# Add sample ride data
docker-compose exec app python cli/seed_db.py

# Show database statistics
docker-compose exec app python cli/seed_db.py --stats
```

### Configuration Updates

1. Update JSON files in the `data/` directory
2. Restart the application or force reload:
   ```bash
   docker-compose restart app
   ```

### Adding New Cities

Edit `data/us_cities.json` and add new city entries:
```json
{
  "name": "City Name",
  "state": "ST", 
  "lat": 40.7128,
  "lng": -74.0060
}
```

### Modifying Vehicle Types

Edit `data/vehicle_config.json`:
```json
{
  "supported_vehicle_types": ["car", "truck", "bike", "van", "suv"],
  "vehicle_fallbacks": {
    "suv": ["car", "van"]
  }
}
```

## 🔍 Monitoring

### Logs
```bash
# View application logs
docker-compose logs -f app

# View MongoDB logs
docker-compose logs -f mongo
```

### Database Inspection
```bash
# Connect to MongoDB
docker-compose exec mongo mongosh ride_matching

# Check collections
db.rides.countDocuments()
db.cities.countDocuments()
db.app_config.find()
```

## 🧪 Testing

The service includes comprehensive error handling and validation:

- ✅ Input validation for all required fields
- ✅ Geographic coordinate validation
- ✅ Time window validation
- ✅ Vehicle type validation
- ✅ Database connection resilience
- ✅ Graceful fallbacks for missing data

## 📊 Performance Features

- **Geospatial Indexing**: MongoDB 2dsphere indexes for fast location queries
- **Compound Indexes**: Optimized for exact match queries
- **Connection Pooling**: Efficient database connections
- **Health Checks**: Automatic service monitoring
- **Caching**: Configuration loaded once at startup

## 🔒 Production Considerations

- Environment variables for sensitive configuration
- Database user authentication (commented in init-mongo.js)
- Rate limiting configuration in app_config.json
- Proper logging and monitoring
- Backup strategies for persistent volumes

## 🛡️ Error Handling

The service provides structured error responses:

```json
{
  "status": "error",
  "message": "Unsupported vehicle type. Supported types: car, truck, bike, van"
}
```

Common error scenarios:
- Missing required fields
- Invalid vehicle types
- Database connection issues
- Invalid coordinate data
- Malformed datetime strings

## 📈 Scaling

The modular architecture supports easy scaling:

- **Horizontal**: Multiple app containers behind a load balancer
- **Database**: MongoDB replica sets or sharding
- **Caching**: Redis for frequently accessed data
- **Microservices**: Split matcher and database services

---

Built with ❤️ using Flask, MongoDB, and Docker
