import math
from datetime import datetime, timedelta
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth
    using the Haversine formula.
    
    Args:
        lat1, lon1: Latitude and longitude of first point (in decimal degrees)
        lat2, lon2: Latitude and longitude of second point (in decimal degrees)
    
    Returns:
        Distance in kilometers
    """
    # Convert decimal degrees to radians
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    # Earth's radius in kilometers
    earth_radius_km = 6371.0
    
    return c * earth_radius_km

def parse_iso_datetime(iso_string: str) -> Optional[datetime]:
    """
    Parse ISO 8601 datetime string to datetime object
    
    Args:
        iso_string: ISO format datetime string
        
    Returns:
        datetime object or None if parsing fails
    """
    try:
        # Handle different ISO formats
        if iso_string.endswith('Z'):
            iso_string = iso_string[:-1] + '+00:00'
        
        return datetime.fromisoformat(iso_string)
    except ValueError as e:
        logger.error(f"Failed to parse datetime: {iso_string}, error: {e}")
        return None

def is_within_time_window(req_pickup_time: str, req_dropoff_time: str,
                         ride_pickup_time: str, ride_dropoff_time: str, window_minutes: int = 30) -> bool:
    """
    Check if ride times are within threshold of requested times (like nearby matching for time)
    
    Args:
        req_pickup_time: Requested pickup time (ISO string)
        req_dropoff_time: Requested dropoff time (ISO string)
        ride_pickup_time: Ride pickup time (ISO string) 
        ride_dropoff_time: Ride dropoff time (ISO string)
        window_minutes: Time threshold in minutes (flexibility around start AND end times)
        
    Returns:
        True if both pickup and dropoff times are within threshold, False otherwise
    """
    try:
        req_pickup_dt = parse_iso_datetime(req_pickup_time)
        req_dropoff_dt = parse_iso_datetime(req_dropoff_time)
        ride_pickup_dt = parse_iso_datetime(ride_pickup_time)
        ride_dropoff_dt = parse_iso_datetime(ride_dropoff_time)
        
        if not all([req_pickup_dt, req_dropoff_dt, ride_pickup_dt, ride_dropoff_dt]):
            return False
        
        window_delta = timedelta(minutes=window_minutes)
        
        # Check if pickup times are close (within threshold)
        pickup_diff = abs((req_pickup_dt - ride_pickup_dt).total_seconds() / 60)  # minutes
        pickup_within_threshold = pickup_diff <= window_minutes
        
        # Check if dropoff times are close (within threshold)  
        dropoff_diff = abs((req_dropoff_dt - ride_dropoff_dt).total_seconds() / 60)  # minutes
        dropoff_within_threshold = dropoff_diff <= window_minutes
        
        # Both pickup AND dropoff must be within threshold (like nearby matching)
        return pickup_within_threshold and dropoff_within_threshold
        
    except Exception as e:
        logger.error(f"Error checking time window: {e}")
        return False

def get_location_coordinates(location_name: str, db=None) -> Optional[Tuple[float, float]]:
    """
    Get latitude and longitude for a location name from database.
    Falls back to hardcoded coordinates if database is not available.
    
    Args:
        location_name: Name of the US city
        db: Database instance (optional)
        
    Returns:
        Tuple of (latitude, longitude) or None if not found
    """
    # Try to get coordinates from database first
    if db:
        try:
            coords = db.find_city_coordinates(location_name)
            if coords:
                return coords
        except Exception as e:
            logger.error(f"Error fetching coordinates from database: {e}")
    
    # No fallback - all location data should be in database
    logger.warning(f"Could not find coordinates for location: {location_name}")
    return None

def calculate_match_score(source_distance: float, dest_distance: float, 
                         time_diff_minutes: float, is_exact_vehicle: bool, db=None) -> float:
    """
    Calculate a match score based on distance and time differences
    
    Args:
        source_distance: Distance from requested source (km)
        dest_distance: Distance from requested destination (km)
        time_diff_minutes: Time difference in minutes
        is_exact_vehicle: Whether vehicle type matches exactly
        db: Database instance to get scoring weights
        
    Returns:
        Match score (higher is better)
    """
    # Default weights (fallback)
    base_score = 100.0
    distance_penalty_per_km = 2.0
    time_penalty_per_minute = 0.5
    exact_vehicle_bonus = 10.0
    
    # Get weights from database if available
    if db:
        try:
            app_config = db.get_config('app_config')
            if app_config and 'scoring_weights' in app_config:
                weights = app_config['scoring_weights']
                base_score = weights.get('base_score', base_score)
                distance_penalty_per_km = weights.get('distance_penalty_per_km', distance_penalty_per_km)
                time_penalty_per_minute = weights.get('time_penalty_per_minute', time_penalty_per_minute)
                exact_vehicle_bonus = weights.get('exact_vehicle_bonus', exact_vehicle_bonus)
        except Exception as e:
            logger.error(f"Error loading scoring weights: {e}")
    
    # Calculate score
    score = base_score
    
    # Penalize distance
    distance_penalty = (source_distance + dest_distance) * distance_penalty_per_km
    score -= distance_penalty
    
    # Penalize time difference
    time_penalty = abs(time_diff_minutes) * time_penalty_per_minute
    score -= time_penalty
    
    # Bonus for exact vehicle match
    if is_exact_vehicle:
        score += exact_vehicle_bonus
    
    # Ensure score doesn't go negative
    return max(0, score)

def format_ride_response(ride_data: dict, match_type: str, 
                        distance_km: float = None) -> dict:
    """
    Format ride data for API response
    
    Args:
        ride_data: Raw ride data from database
        match_type: Type of match (exact, nearby, fallback)
        distance_km: Distance from requested location
        
    Returns:
        Formatted response dictionary
    """
    response = {
        "match_type": match_type,
        "ride": {
            "source": ride_data.get("source"),
            "destination": ride_data.get("destination"),
            "pickup_time": ride_data.get("pickup_time"),
            "dropoff_time": ride_data.get("dropoff_time"),
            "car_type": ride_data.get("car_type")
        }
    }
    
    if distance_km is not None:
        response["distance_km"] = round(distance_km, 2)
    
    return response
