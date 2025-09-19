from .database import Database
from .utils import (
    haversine_distance, 
    get_location_coordinates, 
    is_within_time_window,
    calculate_match_score,
    format_ride_response
)
from config import Config
import logging

logger = logging.getLogger(__name__)

class RideMatcher:
    """Service for finding the best ride matches"""
    
    def __init__(self, database: Database):
        self.db = database
    
    def find_best_match(self, source: str, destination: str, pickup_time: str, 
                       dropoff_time: str, car_type: str, distance_threshold_km: float = None,
                       time_window_minutes: int = None) -> dict:
        """
        Find the best ride match using a comprehensive 5-tier approach:
        1. Exact match (same source, destination, car type, exact times)
        2. Time nearby (same location/vehicle, flexible times)
        3. Location nearby (close locations, same vehicle, flexible times)  
        4. Fallback time (same location, different vehicle, flexible times)
        5. Fallback location (close locations, different vehicle, flexible times)
        
        Args:
            source: Source location name
            destination: Destination location name
            pickup_time: Requested pickup time (ISO string)
            dropoff_time: Requested dropoff time (ISO string)
            car_type: Requested vehicle type
            
        Returns:
            Dictionary with match result
        """
        # Validate car type
        if car_type not in Config.SUPPORTED_VEHICLE_TYPES:
            return {
                "status": "error",
                "message": f"Unsupported vehicle type. Supported types: {Config.SUPPORTED_VEHICLE_TYPES}"
            }
        
        # Get default values from database config if not provided
        if distance_threshold_km is None or time_window_minutes is None:
            app_config = self.db.get_config('app_config')
            if app_config and 'matching_config' in app_config:
                matching_config = app_config['matching_config']
                if distance_threshold_km is None:
                    distance_threshold_km = matching_config.get('default_distance_threshold_km', Config.NEARBY_DISTANCE_THRESHOLD)
                if time_window_minutes is None:
                    time_window_minutes = matching_config.get('default_time_window_minutes', Config.TIME_WINDOW_MINUTES)
            else:
                # Fallback to Config defaults
                if distance_threshold_km is None:
                    distance_threshold_km = Config.NEARBY_DISTANCE_THRESHOLD
                if time_window_minutes is None:
                    time_window_minutes = Config.TIME_WINDOW_MINUTES
        
        # Step 1: Exact match
        exact_matches = self._find_matches_with_filter(
            "exact", source, destination, car_type, pickup_time, dropoff_time
        )
        if exact_matches:
            return {"status": "success", "result": format_ride_response(exact_matches[0], "exact")}
        
        # Step 2: Time nearby (same location, flexible time)
        time_matches = self._find_matches_with_filter(
            "time_flexible", source, destination, car_type, pickup_time, dropoff_time, 
            time_window_minutes=time_window_minutes
        )
        if time_matches:
            return {"status": "success", "result": format_ride_response(time_matches[0], "time_nearby")}
        
        # Step 3: Location nearby (close location, same vehicle)
        location_matches = self._find_matches_with_filter(
            "location_nearby", source, destination, car_type, pickup_time, dropoff_time,
            distance_threshold_km, time_window_minutes
        )
        if location_matches:
            distance = self._calculate_total_distance(location_matches[0], source, destination)
            return {"status": "success", "result": format_ride_response(location_matches[0], "location_nearby", distance)}
        
        # Step 4: Fallback time (same location, different vehicle, flexible time)
        fallback_time_matches = self._find_matches_with_filter(
            "fallback_time", source, destination, car_type, pickup_time, dropoff_time,
            time_window_minutes=time_window_minutes
        )
        if fallback_time_matches:
            return {"status": "success", "result": format_ride_response(fallback_time_matches[0], "fallback_time")}
        
        # Step 5: Fallback location (close location, different vehicle, flexible time)
        fallback_location_matches = self._find_matches_with_filter(
            "fallback_location", source, destination, car_type, pickup_time, dropoff_time,
            distance_threshold_km, time_window_minutes
        )
        if fallback_location_matches:
            distance = self._calculate_total_distance(fallback_location_matches[0], source, destination)
            return {"status": "success", "result": format_ride_response(fallback_location_matches[0], "fallback_location", distance)}
        
        # No matches found
        return {
            "status": "success",
            "result": {
                "match_type": "no_match",
                "message": "No matching rides found"
            }
        }
    
    def _find_matches_with_filter(self, match_type: str, source: str, destination: str, 
                                 car_type: str, pickup_time: str, dropoff_time: str,
                                 distance_threshold_km: float = None, time_window_minutes: int = None) -> list:
        """Generic method to find matches with time filtering - reduces code duplication"""
        try:
            # Get fallback types if needed
            fallback_types = Config.VEHICLE_FALLBACKS.get(car_type, []) if 'fallback' in match_type else None
            vehicle_types = fallback_types if fallback_types else car_type
            
            # Get coordinates if needed for location-based searches
            source_coords = dest_coords = None
            if 'location' in match_type:
                source_coords = get_location_coordinates(source, self.db)
                dest_coords = get_location_coordinates(destination, self.db)
                if not source_coords or not dest_coords:
                    return []
            
            # Call generic flexible matching
            if match_type == "exact":
                matches = self.db.find_flexible_matches(
                    source=source, destination=destination, car_types=car_type,
                    pickup_time=pickup_time, dropoff_time=dropoff_time
                )
                return matches  # No time filtering for exact matches
            
            elif match_type == "time_flexible":
                matches = self.db.find_flexible_matches(
                    source=source, destination=destination, car_types=car_type
                )
            
            elif match_type == "location_nearby":
                source_lat, source_lng = source_coords
                dest_lat, dest_lng = dest_coords
                matches = self.db.find_flexible_matches(
                    source_lat=source_lat, source_lng=source_lng,
                    dest_lat=dest_lat, dest_lng=dest_lng,
                    car_types=car_type, max_distance_km=distance_threshold_km
                )
            
            elif match_type == "fallback_time":
                matches = self.db.find_flexible_matches(
                    source=source, destination=destination, car_types=vehicle_types
                )
            
            elif match_type == "fallback_location":
                source_lat, source_lng = source_coords
                dest_lat, dest_lng = dest_coords
                matches = self.db.find_flexible_matches(
                    source_lat=source_lat, source_lng=source_lng,
                    dest_lat=dest_lat, dest_lng=dest_lng,
                    car_types=vehicle_types, max_distance_km=distance_threshold_km
                )
            else:
                return []
            
            # Apply time filtering for non-exact matches
            if time_window_minutes is not None:
                filtered_matches = []
                for match in matches:
                    if is_within_time_window(
                        pickup_time, dropoff_time,
                        match.get('pickup_time', ''), match.get('dropoff_time', ''),
                        time_window_minutes
                    ):
                        filtered_matches.append(match)
                
                logger.info(f"Found {len(filtered_matches)} {match_type} matches after time filtering")
                return filtered_matches
            
            return matches
            
        except Exception as e:
            logger.error(f"Error finding {match_type} matches: {e}")
            return []
    
    def _find_nearby_matches(self, source: str, destination: str, car_type: str,
                           pickup_time: str, dropoff_time: str, distance_threshold_km: float, time_window_minutes: int) -> list:
        """Find nearby matches using location coordinates"""
        try:
            # Get coordinates for source and destination
            source_coords = get_location_coordinates(source, self.db)
            dest_coords = get_location_coordinates(destination, self.db)
            
            if not source_coords or not dest_coords:
                logger.warning(f"Could not get coordinates for {source} or {destination}")
                return []
            
            source_lat, source_lng = source_coords
            dest_lat, dest_lng = dest_coords
            
            matches = self.db.find_nearby_matches(
                source_lat, source_lng, dest_lat, dest_lng,
                car_type, pickup_time, dropoff_time,
                distance_threshold_km
            )
            
            # Filter by time window
            filtered_matches = []
            for match in matches:
                if is_within_time_window(
                    pickup_time,
                    dropoff_time,
                    match.get('pickup_time', ''),
                    match.get('dropoff_time', ''),
                    time_window_minutes
                ):
                    filtered_matches.append(match)
            
            logger.info(f"Found {len(filtered_matches)} nearby matches after time filtering")
            return filtered_matches
            
        except Exception as e:
            logger.error(f"Error finding nearby matches: {e}")
            return []
    
    def _find_fallback_time_matches(self, source: str, destination: str, car_type: str,
                                  pickup_time: str, dropoff_time: str, time_window_minutes: int) -> list:
        """Find matches with fallback vehicle types and flexible time (same location)"""
        try:
            fallback_types = Config.VEHICLE_FALLBACKS.get(car_type, [])
            
            if not fallback_types:
                return []
            
            matches = self.db.find_fallback_time_matches(
                source, destination, fallback_types, pickup_time, dropoff_time
            )
            
            # Filter by time window
            filtered_matches = []
            for match in matches:
                if is_within_time_window(
                    pickup_time,
                    dropoff_time,
                    match.get('pickup_time', ''),
                    match.get('dropoff_time', ''),
                    time_window_minutes
                ):
                    filtered_matches.append(match)
            
            logger.info(f"Found {len(filtered_matches)} fallback time matches after filtering")
            return filtered_matches
            
        except Exception as e:
            logger.error(f"Error finding fallback time matches: {e}")
            return []
    
    def _find_fallback_location_matches(self, source: str, destination: str, car_type: str,
                                      pickup_time: str, dropoff_time: str, distance_threshold_km: float, time_window_minutes: int) -> list:
        """Find matches with fallback vehicle types and nearby locations"""
        try:
            fallback_types = Config.VEHICLE_FALLBACKS.get(car_type, [])
            
            if not fallback_types:
                return []
            
            # Get coordinates for source and destination
            source_coords = get_location_coordinates(source, self.db)
            dest_coords = get_location_coordinates(destination, self.db)
            
            if not source_coords or not dest_coords:
                logger.warning(f"Could not get coordinates for {source} or {destination}")
                return []
            
            source_lat, source_lng = source_coords
            dest_lat, dest_lng = dest_coords
            
            matches = self.db.find_fallback_location_matches(
                source_lat, source_lng, dest_lat, dest_lng,
                fallback_types, pickup_time, dropoff_time, distance_threshold_km
            )
            
            # Filter by time window
            filtered_matches = []
            for match in matches:
                if is_within_time_window(
                    pickup_time,
                    dropoff_time,
                    match.get('pickup_time', ''),
                    match.get('dropoff_time', ''),
                    time_window_minutes
                ):
                    filtered_matches.append(match)
            
            logger.info(f"Found {len(filtered_matches)} fallback location matches after filtering")
            return filtered_matches
            
        except Exception as e:
            logger.error(f"Error finding fallback location matches: {e}")
            return []
    
    def _select_best_match(self, matches: list, pickup_time: str) -> dict:
        """Select the best match from a list of matches based on time proximity"""
        if not matches:
            return None
        
        if len(matches) == 1:
            return matches[0]
        
        # Score matches based on time difference
        best_match = None
        best_score = -1
        
        for match in matches:
            match_pickup = match.get('pickup_time', '')
            # Simple scoring based on time proximity
            score = calculate_match_score(0, 0, 0, True, self.db)  # Simplified for exact matches
            
            if score > best_score:
                best_score = score
                best_match = match
        
        return best_match or matches[0]
    
    def _select_best_nearby_match(self, matches: list, source: str, 
                                destination: str, pickup_time: str) -> tuple:
        """Select the best nearby match and return it with distance"""
        if not matches:
            return None, 0
        
        if len(matches) == 1:
            match = matches[0]
            distance = self._calculate_total_distance(match, source, destination)
            return match, distance
        
        # Score matches based on distance and time
        best_match = None
        best_score = -1
        best_distance = 0
        
        for match in matches:
            distance = self._calculate_total_distance(match, source, destination)
            score = calculate_match_score(distance/2, distance/2, 0, True, self.db)
            
            if score > best_score:
                best_score = score
                best_match = match
                best_distance = distance
        
        return best_match or matches[0], best_distance
    
    def _calculate_total_distance(self, match: dict, source: str, destination: str) -> float:
        """Calculate total distance between requested and matched locations"""
        try:
            # Get requested location coordinates
            source_coords = get_location_coordinates(source, self.db)
            dest_coords = get_location_coordinates(destination, self.db)
            
            if not source_coords or not dest_coords:
                return float('inf')
            
            req_source_lat, req_source_lng = source_coords
            req_dest_lat, req_dest_lng = dest_coords
            
            # Get match location coordinates
            match_source_lat = match.get('source_lat', 0)
            match_source_lng = match.get('source_lng', 0)
            match_dest_lat = match.get('dest_lat', 0)
            match_dest_lng = match.get('dest_lng', 0)
            
            # Calculate distances
            source_distance = haversine_distance(
                req_source_lat, req_source_lng,
                match_source_lat, match_source_lng
            )
            
            dest_distance = haversine_distance(
                req_dest_lat, req_dest_lng,
                match_dest_lat, match_dest_lng
            )
            
            return source_distance + dest_distance
            
        except Exception as e:
            logger.error(f"Error calculating distance: {e}")
            return float('inf')
