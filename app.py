from flask import Flask, request, jsonify
from services.database import Database
from services.matcher import RideMatcher
from services.seeder import DatabaseSeeder
from config import Config

app = Flask(__name__)

# Initialize database and load configuration
db = Database()
Config.load_from_database(db)
matcher = RideMatcher(db)

@app.route('/find_match', methods=['POST'])
def find_match():
    """Find matching rides based on source, destination, time and car type"""
    try:
        # Validate request data
        data = request.get_json()
        if not data:
            return jsonify({
                "status": "error",
                "message": "No JSON data provided"
            }), 400
        
        required_fields = ['source', 'destination', 'pickup_time', 'dropoff_time', 'car_type']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return jsonify({
                "status": "error",
                "message": f"Missing required fields: {', '.join(missing_fields)}"
            }), 400
        
        # Get optional distance parameter
        distance_threshold_km = data.get('distance_threshold_km')
        if distance_threshold_km is not None:
            try:
                distance_threshold_km = float(distance_threshold_km)
                if distance_threshold_km <= 0:
                    return jsonify({
                        "status": "error",
                        "message": "distance_threshold_km must be a positive number"
                    }), 400
            except (ValueError, TypeError):
                return jsonify({
                    "status": "error",
                    "message": "distance_threshold_km must be a valid number"
                }), 400
        
        # Get optional time window parameter
        time_window_minutes = data.get('time_window_minutes')
        if time_window_minutes is not None:
            try:
                time_window_minutes = int(time_window_minutes)
                if time_window_minutes <= 0:
                    return jsonify({
                        "status": "error",
                        "message": "time_window_minutes must be a positive integer"
                    }), 400
            except (ValueError, TypeError):
                return jsonify({
                    "status": "error",
                    "message": "time_window_minutes must be a valid integer"
                }), 400
        
        # Find best match using matcher service
        result = matcher.find_best_match(
            source=data['source'],
            destination=data['destination'],
            pickup_time=data['pickup_time'],
            dropoff_time=data['dropoff_time'],
            car_type=data['car_type'],
            distance_threshold_km=distance_threshold_km,
            time_window_minutes=time_window_minutes
        )
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Internal server error: {str(e)}"
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "ride-matching-service"
    })

@app.route('/stats', methods=['GET'])
def get_statistics():
    """Get database statistics"""
    try:
        seeder = DatabaseSeeder()
        stats = seeder.get_statistics()
        
        if stats:
            return jsonify({
                "status": "success",
                "data": stats
            })
        else:
            return jsonify({
                "status": "error",
                "message": "Could not retrieve statistics"
            }), 500
            
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Error retrieving statistics: {str(e)}"
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
