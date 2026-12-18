from sqlalchemy import func

from extensions import db
from models import (
    IoTDevice,
    TrafficLight,
    ParkingSpot,
    EnvironmentData,
    CitizenRequest
)


class SmartCityFacade:

    def get_city_overview(self):

        # IoT Infrastructure
        total_devices = IoTDevice.query.count()

        online_devices = IoTDevice.query.filter_by(
            status="Online"
        ).count()

        offline_devices = IoTDevice.query.filter_by(
            status="Offline"
        ).count()

        device_availability = (
            online_devices / total_devices * 100
            if total_devices > 0 else 0
        )

        # Traffic Analysis
        total_traffic_lights = TrafficLight.query.count()

        active_traffic_lights = TrafficLight.query.filter_by(
            is_active=True
        ).count()

        inactive_traffic_lights = TrafficLight.query.filter_by(
            is_active=False
        ).count()

        red_lights = TrafficLight.query.filter_by(
            current_state="Red"
        ).count()

        yellow_lights = TrafficLight.query.filter_by(
            current_state="Yellow"
        ).count()

        green_lights = TrafficLight.query.filter_by(
            current_state="Green"
        ).count()

        # Parking Analytics
        total_parking = ParkingSpot.query.count()

        available_parking = ParkingSpot.query.filter_by(
            status="Available"
        ).count()

        occupied_parking = ParkingSpot.query.filter_by(
            status="Occupied"
        ).count()

        parking_occupancy = (
            occupied_parking / total_parking * 100
            if total_parking > 0 else 0
        )

        # Environment Analytics
        average_air_quality = round(
            db.session.query(
                func.avg(EnvironmentData.air_quality)
            ).scalar() or 0,
            2
        )

        average_temperature = round(
            db.session.query(
                func.avg(EnvironmentData.temperature)
            ).scalar() or 0,
            2
        )

        environment_records = EnvironmentData.query.count()

        # Citizen Services Analytics
        total_requests = CitizenRequest.query.count()

        pending_requests = CitizenRequest.query.filter_by(
            status="Pending"
        ).count()

        resolved_requests = CitizenRequest.query.filter_by(
            status="Resolved"
        ).count()

        request_categories = db.session.query(
            CitizenRequest.category,
            func.count(CitizenRequest.id)
        ).group_by(
            CitizenRequest.category
        ).all()

        category_statistics = [
            {
                "category": category,
                "count": count
            }
            for category, count in request_categories
        ]

        return {
            "total_devices": total_devices,
            "online_devices": online_devices,
            "offline_devices": offline_devices,
            "device_availability": device_availability,

            "total_traffic_lights": total_traffic_lights,
            "active_traffic_lights": active_traffic_lights,
            "inactive_traffic_lights": inactive_traffic_lights,
            "red_lights": red_lights,
            "yellow_lights": yellow_lights,
            "green_lights": green_lights,

            "total_parking": total_parking,
            "available_parking": available_parking,
            "occupied_parking": occupied_parking,
            "parking_occupancy": parking_occupancy,

            "average_air_quality": average_air_quality,
            "average_temperature": average_temperature,
            "environment_records": environment_records,

            "total_requests": total_requests,
            "pending_requests": pending_requests,
            "resolved_requests": resolved_requests,
            "category_statistics": category_statistics
        }
