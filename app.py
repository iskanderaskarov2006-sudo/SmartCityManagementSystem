import os
from sqlalchemy import func
from flask import Flask, render_template, request, redirect, url_for
from extensions import db
from patterns.device_factory import (
    AirQualitySensorFactory,
    CameraFactory,
    MotionSensorFactory,
    TemperatureSensorFactory
)
from patterns.device_observer import (
    DeviceSubject,
    NotificationObserver
)
from patterns.traffic_strategy import (
    FixedTimingStrategy,
    TrafficDensityStrategy,
    EmergencyPriorityStrategy
)
from patterns.system_config import SystemConfig
from patterns.device_adapter import (
    ManufacturerADevice,
    ManufacturerBDevice,
    ManufacturerAAdapter,
    ManufacturerBAdapter
)
from patterns.smart_city_facade import SmartCityFacade
from services.device_service import DeviceService
from services.traffic_service import TrafficService

# Create Flask application
app = Flask(__name__)

# Initialize Singleton configuration
system_config = SystemConfig()
device_factories = {
    "Air Quality Sensor": AirQualitySensorFactory(),
    "Camera": CameraFactory(),
    "Motion Sensor": MotionSensorFactory(),
    "Temperature Sensor": TemperatureSensorFactory()
}

device_subject = DeviceSubject()
device_subject.attach(NotificationObserver())

device_service = DeviceService(
    device_factories,
    device_subject
)
traffic_service = TrafficService({
    "fixed": FixedTimingStrategy(),
    "density": TrafficDensityStrategy(),
    "emergency": EmergencyPriorityStrategy()
})

# Database configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_DIR = os.path.join(BASE_DIR, "database")

os.makedirs(DATABASE_DIR, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(DATABASE_DIR, "smart_city.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Initialize database
db.init_app(app)

# Import models
from models import (
    IoTDevice,
    TrafficLight,
    ParkingSpot,
    EnvironmentData,
    CitizenRequest,
    Notification
)



@app.route("/")
def dashboard():
    statistics = {
        "devices": IoTDevice.query.count(),

        "traffic_lights": TrafficLight.query.count(),

        "parking_total": ParkingSpot.query.count(),

        "parking_available": ParkingSpot.query.filter_by(
            status="Available"
        ).count(),

        "parking_occupied": ParkingSpot.query.filter_by(
            status="Occupied"
        ).count(),

        "requests": CitizenRequest.query.count(),

        "pending_requests": CitizenRequest.query.filter_by(
            status="Pending"
        ).count(),

        "average_air_quality": round(
            db.session.query(
                func.avg(EnvironmentData.air_quality)
            ).scalar() or 0,
            2
        )
    }

    return render_template(
        "dashboard.html",
        stats=statistics
    )


# Display traffic lights
@app.route("/traffic")
def traffic():
    all_traffic_lights = TrafficLight.query.order_by(
        TrafficLight.id
    ).all()

    return render_template(
        "traffic.html",
        traffic_lights=all_traffic_lights
    )



# Add a new traffic light
@app.route("/traffic/add", methods=["POST"])
def add_traffic_light():
    location = request.form.get("location", "").strip()

    if not location:
        return redirect(url_for("traffic"))

    new_light = TrafficLight(
        location=location,
        current_state="Red",
        is_active=True
    )

    try:
        db.session.add(new_light)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("traffic"))


# Delete a traffic light
@app.route("/traffic/delete/<int:light_id>", methods=["POST"])
def delete_traffic_light(light_id):
    light = TrafficLight.query.get_or_404(light_id)

    try:
        db.session.delete(light)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("traffic"))


# Delete all traffic lights
@app.route("/traffic/delete-all", methods=["POST"])
def delete_all_traffic_lights():
    try:
        TrafficLight.query.delete(synchronize_session=False)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("traffic"))


# Apply selected traffic strategy
@app.route("/traffic/control/<int:light_id>", methods=["POST"])
def control_traffic(light_id):

    light = db.get_or_404(TrafficLight, light_id)

    strategy_name = request.form.get("strategy")
    traffic_density = request.form.get("traffic_density")

    emergency_vehicle = (
        request.form.get("emergency_vehicle") == "yes"
    )

    traffic_service.control_traffic(
        light,
        strategy_name,
        traffic_density,
        emergency_vehicle
    )

    return redirect(url_for("traffic"))


# Display all IoT devices
@app.route("/devices")
def devices():
    all_devices = IoTDevice.query.order_by(IoTDevice.id).all()

    return render_template(
        "devices.html",
        devices=all_devices
    )


# Add a new IoT device
@app.route("/devices/add", methods=["POST"])
def add_device():
    name = request.form.get("name", "").strip()
    device_type = request.form.get("device_type", "").strip()
    location = request.form.get("location", "").strip()

    device_service.add_device(name, device_type, location)

    return redirect(url_for("devices"))


# Change device status using Command and Observer Patterns
@app.route("/devices/toggle/<int:device_id>", methods=["POST"])
def toggle_device(device_id):
    device = db.get_or_404(IoTDevice, device_id)

    device_service.toggle_device(device)

    return redirect(url_for("devices"))


# Delete a device
@app.route("/devices/delete/<int:device_id>", methods=["POST"])
def delete_device(device_id):
    device = db.get_or_404(IoTDevice, device_id)

    device_service.delete_device(device)

    return redirect(url_for("devices"))

# Delete all devices
@app.route("/devices/delete-all", methods=["POST"])
def delete_all_devices():
    try:
        IoTDevice.query.delete(synchronize_session=False)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("devices"))


# Display system notifications
@app.route("/notifications")
def notifications():
    all_notifications = Notification.query.order_by(
        Notification.created_at.desc()
    ).all()

    return render_template(
        "notifications.html",
        notifications=all_notifications
    )


# Clear all system notifications
@app.route("/notifications/clear", methods=["POST"])
def clear_notifications():
    try:
        Notification.query.delete()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("notifications"))


# Mark a notification as read
@app.route("/notifications/read/<int:notification_id>", methods=["POST"])
def mark_notification_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)

    notification.is_read = True
    db.session.commit()

    return redirect(url_for("notifications"))


# Delete a single notification
@app.route("/notifications/delete/<int:notification_id>", methods=["POST"])
def delete_notification(notification_id):
    notification = Notification.query.get_or_404(notification_id)

    db.session.delete(notification)
    db.session.commit()

    return redirect(url_for("notifications"))


# Display system configuration
@app.route("/system-info")
def system_info():
    config_data = system_config.get_config()

    return render_template(
        "system_info.html",
        config=config_data
    )


# Display external device integration
@app.route("/device-integration")
def device_integration():

    manufacturer_a = ManufacturerADevice()
    manufacturer_b = ManufacturerBDevice()

    adapter_a = ManufacturerAAdapter(manufacturer_a)
    adapter_b = ManufacturerBAdapter(manufacturer_b)

    devices = [
        {
            "manufacturer": "Manufacturer A",
            "original_method": "get_connection_info()",
            "adapter_method": "get_status()",
            "status": adapter_a.get_status()
        },
        {
            "manufacturer": "Manufacturer B",
            "original_method": "check_online()",
            "adapter_method": "get_status()",
            "status": adapter_b.get_status()
        }
    ]

    total_devices = len(devices)
    online_devices = sum(
        1 for device in devices
        if device["status"] == "Online"
    )
    offline_devices = total_devices - online_devices

    return render_template(
        "device_integration.html",
        devices=devices,
        total_devices=total_devices,
        online_devices=online_devices,
        offline_devices=offline_devices
    )



# Display centralized city overview
@app.route("/city-overview")
def city_overview():

    facade = SmartCityFacade()

    overview = facade.get_city_overview()

    return render_template(
        "city_overview.html",
        overview=overview
    )


@app.route("/citizen-requests")
def citizen_requests():
    requests_list = CitizenRequest.query.order_by(
        CitizenRequest.created_at.desc()
    ).all()

    return render_template(
        "citizen_requests.html",
        requests_list=requests_list
    )


@app.route(
    "/citizen-requests/<int:request_id>/status",
    methods=["POST"]
)
def update_citizen_request_status(request_id):

    citizen_request = CitizenRequest.query.get_or_404(request_id)

    new_status = request.form.get("status")
    admin_comment = request.form.get(
        "admin_comment", ""
    ).strip()

    allowed_statuses = {
        "Pending",
        "Approved",
        "In Progress",
        "Resolved",
        "Rejected"
    }

    if new_status not in allowed_statuses:
        return redirect(url_for("citizen_requests"))

    try:
        citizen_request.status = new_status
        citizen_request.admin_comment = admin_comment or None

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("citizen_requests"))


@app.route("/citizen-requests/submit", methods=["POST"])
def submit_citizen_request():

    citizen_name = request.form.get("citizen_name", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()

    department_mapping = {
        "Road Maintenance": "Road Maintenance Department",
        "Street Lighting": "Electrical Services",
        "Waste Management": "Sanitation Department",
        "Water Supply": "Water Services",
        "Public Transportation": "Transport Department",
        "Other": "General City Services"
    }

    if (
        not citizen_name
        or not category
        or not description
        or category not in department_mapping
    ):
        return redirect(url_for("citizen_requests"))

    new_request = CitizenRequest(
        citizen_name=citizen_name,
        category=category,
        description=description,
        status="Pending",
        assigned_department=department_mapping[category]
    )

    try:
        db.session.add(new_request)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("citizen_requests"))


# Create database tables
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
