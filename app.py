import os
from sqlalchemy import func
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)
from auth.decorators import (
    login_required,
    admin_required,
    demo_or_admin_required
)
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

# Setting secret key
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "smart-city-development-secret-key"
)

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
    Notification,
    User
)


@app.route("/")
@demo_or_admin_required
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


# Citizen registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("An account with this email already exists.", "error")
            return redirect(url_for("register"))

        new_user = User(
            name=name,
            email=email
        )

        new_user.set_password(password)

        try:
            db.session.add(new_user)
            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

        flash("Registration successful. You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# Citizen login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):

            session.clear()
            session["user_id"] = user.id

            flash("Welcome back!", "success")

            if user.role == "Admin":
                return redirect(url_for("dashboard"))

            return redirect(url_for("citizen_portal"))

        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


# Citizen logout
@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    flash("You have successfully logged out.", "success")

    return redirect(url_for("login"))


# Display traffic lights
@app.route("/traffic")
@demo_or_admin_required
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
@admin_required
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
@admin_required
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
@admin_required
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
@admin_required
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


# =========================
# Parking Management
# =========================

# Display all parking spots
@app.route("/parking")
@demo_or_admin_required
def parking():
    parking_spots = ParkingSpot.query.order_by(
        ParkingSpot.id
    ).all()

    statistics = {
        "total": ParkingSpot.query.count(),
        "available": ParkingSpot.query.filter_by(
            status="Available"
        ).count(),
        "occupied": ParkingSpot.query.filter_by(
            status="Occupied"
        ).count()
    }

    return render_template(
        "parking.html",
        parking_spots=parking_spots,
        stats=statistics
    )


# Add a new parking spot
@app.route("/parking/add", methods=["POST"])
@admin_required
def add_parking_spot():
    location = request.form.get("location", "").strip()
    price = request.form.get("price_per_hour", "").strip()

    if not location or not price:
        flash("Please fill in all fields.", "error")
        return redirect(url_for("parking"))

    try:
        price = float(price)

        if price < 0:
            raise ValueError

        new_spot = ParkingSpot(
            location=location,
            status="Available",
            price_per_hour=price
        )

        db.session.add(new_spot)
        db.session.commit()

        flash("Parking spot added successfully.", "success")

    except ValueError:
        db.session.rollback()
        flash("Please enter a valid non-negative price.", "error")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


# Toggle parking spot status
@app.route("/parking/toggle/<int:spot_id>", methods=["POST"])
@admin_required
def toggle_parking_spot(spot_id):
    spot = db.get_or_404(ParkingSpot, spot_id)

    if spot.status == "Available":
        spot.status = "Occupied"
    else:
        spot.status = "Available"

    try:
        db.session.commit()
        flash("Parking status updated successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


# Update parking price
@app.route("/parking/update-price/<int:spot_id>", methods=["POST"])
@admin_required
def update_parking_price(spot_id):
    spot = db.get_or_404(ParkingSpot, spot_id)

    price = request.form.get("price_per_hour", "").strip()

    try:
        new_price = float(price)

        if new_price < 0:
            raise ValueError

        spot.price_per_hour = new_price
        db.session.commit()

        flash("Parking price updated successfully.", "success")

    except ValueError:
        db.session.rollback()
        flash("Please enter a valid non-negative price.", "error")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


# Delete a parking spot
@app.route("/parking/delete/<int:spot_id>", methods=["POST"])
@admin_required
def delete_parking_spot(spot_id):
    spot = db.get_or_404(ParkingSpot, spot_id)

    try:
        db.session.delete(spot)
        db.session.commit()

        flash("Parking spot deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


# Delete all parking spots
@app.route("/parking/delete-all", methods=["POST"])
@admin_required
def delete_all_parking_spots():
    try:
        ParkingSpot.query.delete(synchronize_session=False)
        db.session.commit()

        flash("All parking spots have been deleted.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


# Display all IoT devices
@app.route("/devices")
@demo_or_admin_required
def devices():
    all_devices = IoTDevice.query.order_by(IoTDevice.id).all()

    return render_template(
        "devices.html",
        devices=all_devices
    )


# Add a new IoT device
@app.route("/devices/add", methods=["POST"])
@admin_required
def add_device():
    name = request.form.get("name", "").strip()
    device_type = request.form.get("device_type", "").strip()
    location = request.form.get("location", "").strip()

    device_service.add_device(name, device_type, location)

    return redirect(url_for("devices"))


# Change device status using Command and Observer Patterns
@app.route("/devices/toggle/<int:device_id>", methods=["POST"])
@admin_required
def toggle_device(device_id):
    device = db.get_or_404(IoTDevice, device_id)

    device_service.toggle_device(device)

    return redirect(url_for("devices"))


# Delete a device
@app.route("/devices/delete/<int:device_id>", methods=["POST"])
@admin_required
def delete_device(device_id):
    device = db.get_or_404(IoTDevice, device_id)

    device_service.delete_device(device)

    return redirect(url_for("devices"))

# Delete all devices
@app.route("/devices/delete-all", methods=["POST"])
@admin_required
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
@demo_or_admin_required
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
@admin_required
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
@admin_required
def mark_notification_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)

    notification.is_read = True
    db.session.commit()

    return redirect(url_for("notifications"))


# Delete a single notification
@app.route("/notifications/delete/<int:notification_id>", methods=["POST"])
@admin_required
def delete_notification(notification_id):
    notification = Notification.query.get_or_404(notification_id)

    db.session.delete(notification)
    db.session.commit()

    return redirect(url_for("notifications"))


# Display system configuration
@app.route("/system-info")
@demo_or_admin_required
def system_info():
    config_data = system_config.get_config()

    return render_template(
        "system_info.html",
        config=config_data
    )


# Display external device integration
@app.route("/device-integration")
@demo_or_admin_required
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
@demo_or_admin_required
def city_overview():

    facade = SmartCityFacade()

    overview = facade.get_city_overview()

    return render_template(
        "city_overview.html",
        overview=overview
    )


# Citizen Portal
@app.route("/citizen-portal")
@login_required
def citizen_portal():

    user_id = session.get("user_id")

    if not user_id:
        flash("Please log in to access the Citizen Portal.", "error")
        return redirect(url_for("login"))

    user = db.get_or_404(User, user_id)

    user_requests = CitizenRequest.query.filter_by(
        user_id=user.id
    ).order_by(
        CitizenRequest.created_at.desc()
    ).all()

    return render_template(
        "citizen_portal.html",
        user=user,
        requests_list=user_requests
    )


@app.route("/citizen-requests")
@demo_or_admin_required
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
@admin_required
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
@login_required
def submit_citizen_request():

    user_id = session.get("user_id")

    if not user_id:
        flash("Please log in to submit a request.", "error")
        return redirect(url_for("login"))

    user = db.get_or_404(User, user_id)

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
        not category
        or not description
        or category not in department_mapping
    ):
        flash("Please provide valid request information.", "error")
        return redirect(url_for("citizen_portal"))

    new_request = CitizenRequest(
        user_id=user.id,
        citizen_name=user.name,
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

    flash("Your request has been submitted successfully.", "success")

    return redirect(url_for("citizen_portal"))


@app.route(
    "/citizen-requests/delete/<int:request_id>",
    methods=["POST"]
)
@admin_required
def delete_citizen_request(request_id):

    citizen_request = CitizenRequest.query.get_or_404(request_id)

    try:
        db.session.delete(citizen_request)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    flash("Citizen request deleted successfully.", "success")

    return redirect(url_for("citizen_requests"))


@app.route("/citizen-requests/delete-all", methods=["POST"])
@admin_required
def delete_all_citizen_requests():

    try:
        CitizenRequest.query.delete(synchronize_session=False)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    flash("All citizen requests have been deleted.", "success")

    return redirect(url_for("citizen_requests"))


# Create database tables
with app.app_context():
    db.create_all()


@app.route("/parking")
@demo_or_admin_required
def parking():
    parking_spots = ParkingSpot.query.order_by(ParkingSpot.id).all()

    total_spots = len(parking_spots)
    available_spots = sum(
        1 for spot in parking_spots
        if spot.status == "Available"
    )
    occupied_spots = sum(
        1 for spot in parking_spots
        if spot.status == "Occupied"
    )

    return render_template(
        "parking.html",
        parking_spots=parking_spots,
        total_spots=total_spots,
        available_spots=available_spots,
        occupied_spots=occupied_spots
    )


@app.route("/parking/add", methods=["POST"])
@admin_required
def add_parking_spot():
    location = request.form.get("location", "").strip()
    status = request.form.get("status", "Available")
    price = request.form.get("price_per_hour", "").strip()

    if not location or status not in ["Available", "Occupied"]:
        flash("Please provide valid parking information.", "error")
        return redirect(url_for("parking"))

    try:
        price_per_hour = float(price)

        if price_per_hour < 0:
            raise ValueError

    except ValueError:
        flash("Please enter a valid parking price.", "error")
        return redirect(url_for("parking"))

    spot = ParkingSpot(
        location=location,
        status=status,
        price_per_hour=price_per_hour
    )

    db.session.add(spot)
    db.session.commit()

    flash("Parking spot added successfully.", "success")
    return redirect(url_for("parking"))


@app.route("/parking/toggle/<int:spot_id>", methods=["POST"])
@admin_required
def toggle_parking_status(spot_id):
    spot = ParkingSpot.query.get_or_404(spot_id)

    if spot.status == "Available":
        spot.status = "Occupied"
    else:
        spot.status = "Available"

    db.session.commit()

    flash("Parking status updated successfully.", "success")
    return redirect(url_for("parking"))


@app.route("/parking/update-price/<int:spot_id>", methods=["POST"])
@admin_required
def update_parking_price(spot_id):
    spot = ParkingSpot.query.get_or_404(spot_id)
    price = request.form.get("price_per_hour", "").strip()

    try:
        price_per_hour = float(price)

        if price_per_hour < 0:
            raise ValueError

    except ValueError:
        flash("Please enter a valid parking price.", "error")
        return redirect(url_for("parking"))

    spot.price_per_hour = price_per_hour
    db.session.commit()

    flash("Parking price updated successfully.", "success")
    return redirect(url_for("parking"))


@app.route("/parking/delete/<int:spot_id>", methods=["POST"])
@admin_required
def delete_parking_spot(spot_id):
    spot = ParkingSpot.query.get_or_404(spot_id)

    db.session.delete(spot)
    db.session.commit()

    flash("Parking spot deleted successfully.", "success")
    return redirect(url_for("parking"))


@app.route("/parking/delete-all", methods=["POST"])
@admin_required
def delete_all_parking_spots():
    ParkingSpot.query.delete()
    db.session.commit()

    flash("All parking spots have been deleted.", "success")
    return redirect(url_for("parking"))


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
