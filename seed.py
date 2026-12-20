from app import app
from extensions import db
from models import (
    IoTDevice,
    TrafficLight,
    ParkingSpot,
    EnvironmentData,
    CitizenRequest
)

with app.app_context():

    if IoTDevice.query.count() == 0:
        devices = [
            IoTDevice(
                name="Air Sensor 01",
                device_type="Air Quality Sensor",
                location="Central Avenue",
                status="Online"
            ),
            IoTDevice(
                name="Smart Camera 01",
                device_type="Camera",
                location="City Center",
                status="Online"
            ),
            IoTDevice(
                name="Motion Sensor 01",
                device_type="Motion Sensor",
                location="North District",
                status="Offline"
            )
        ]
        db.session.add_all(devices)

    if TrafficLight.query.count() == 0:
        traffic_lights = [
            TrafficLight(location="Central Avenue", current_state="Red"),
            TrafficLight(location="Main Street", current_state="Green"),
            TrafficLight(location="North Road", current_state="Yellow")
        ]
        db.session.add_all(traffic_lights)

    if ParkingSpot.query.count() == 0:
        parking_spots = [
            ParkingSpot(location="Central Parking", status="Available", price_per_hour=500),
            ParkingSpot(location="Central Parking", status="Occupied", price_per_hour=500),
            ParkingSpot(location="North Parking", status="Available", price_per_hour=300),
            ParkingSpot(location="South Parking", status="Occupied", price_per_hour=400),
            ParkingSpot(location="South Parking", status="Available", price_per_hour=400)
        ]
        db.session.add_all(parking_spots)

    if EnvironmentData.query.count() == 0:
        environment_data = [
            EnvironmentData(location="City Center", air_quality=45, temperature=22),
            EnvironmentData(location="North District", air_quality=60, temperature=20),
            EnvironmentData(location="South District", air_quality=35, temperature=24)
        ]
        db.session.add_all(environment_data)

    if CitizenRequest.query.count() == 0:
        requests = [
            CitizenRequest(
                citizen_name="Alex",
                category="Road Maintenance",
                description="Road damage near Central Avenue",
                assigned_department="Road Maintenance Department"
            ),
            CitizenRequest(
                citizen_name="Daniel",
                category="Street Lighting",
                description="Street light is not working",
                assigned_department="Electrical Services"
            ),
            CitizenRequest(
                citizen_name="Sarah",
                category="Other",
                description="Traffic light malfunction",
                assigned_department="General City Services"
            )
        ]
        db.session.add_all(requests)

    db.session.commit()

    print("Sample data successfully added!")
