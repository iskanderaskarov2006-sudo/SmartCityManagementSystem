from apscheduler.schedulers.background import BackgroundScheduler
import os
from datetime import datetime, timezone
from sqlalchemy import func
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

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


# =========================
# Flask Application
# =========================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "smart-city-development-secret-key"
)


# =========================
# Design Patterns
# =========================

# Singleton
system_config = SystemConfig()


# Factory Method
device_factories = {
    "Air Quality Sensor": AirQualitySensorFactory(),
    "Camera": CameraFactory(),
    "Motion Sensor": MotionSensorFactory(),
    "Temperature Sensor": TemperatureSensorFactory()
}


# Observer
device_subject = DeviceSubject()
device_subject.attach(NotificationObserver())


# Device Service
device_service = DeviceService(
    device_factories,
    device_subject
)


# Strategy
traffic_service = TrafficService({
    "fixed": FixedTimingStrategy(),
    "density": TrafficDensityStrategy(),
    "emergency": EmergencyPriorityStrategy()
})


# =========================
# Database Configuration
# =========================

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_DIR = os.path.join(BASE_DIR, "database")

os.makedirs(DATABASE_DIR, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(DATABASE_DIR, "smart_city.db")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# Import models
from models import (
    IoTDevice,
    TrafficLight,
    ParkingSpot,
    ParkingReservation,
    EnvironmentData,
    CitizenRequest,
    Notification
)


# =========================
# Dashboard
# =========================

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


# =========================
# Traffic Management
# =========================

@app.route("/traffic")
def traffic():

    all_traffic_lights = TrafficLight.query.order_by(
        TrafficLight.id
    ).all()

    return render_template(
        "traffic.html",
        traffic_lights=all_traffic_lights
    )


@app.route("/traffic/status")
def traffic_status():

    lights = TrafficLight.query.order_by(
        TrafficLight.id
    ).all()

    result = []

    for light in lights:

        next_switch_timestamp = None

        if light.next_switch_at:
            switch_time = light.next_switch_at

            if switch_time.tzinfo is None:
                switch_time = switch_time.replace(
                    tzinfo=timezone.utc
                )

            next_switch_timestamp = int(
                switch_time.timestamp() * 1000
            )

        result.append({
            "id": light.id,
            "current_state": light.current_state,
            "fixed_timing_enabled": light.fixed_timing_enabled,
            "is_active": light.is_active,
            "next_switch_at": next_switch_timestamp
        })

    return jsonify(result)


@app.route("/traffic/add", methods=["POST"])
def add_traffic_light():

    location = request.form.get("location", "").strip()

    if not location:
        flash("Please enter a traffic light location.", "error")
        return redirect(url_for("traffic"))

    new_light = TrafficLight(
        location=location,
        current_state="Red",
        is_active=True
    )

    try:
        db.session.add(new_light)
        db.session.commit()
        flash("Traffic light added successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("traffic"))


@app.route("/traffic/delete/<int:light_id>", methods=["POST"])
def delete_traffic_light(light_id):

    light = db.get_or_404(TrafficLight, light_id)

    try:
        db.session.delete(light)
        db.session.commit()
        flash("Traffic light deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("traffic"))


@app.route("/traffic/delete-all", methods=["POST"])
def delete_all_traffic_lights():

    try:
        TrafficLight.query.delete(synchronize_session=False)
        db.session.commit()
        flash("All traffic lights have been deleted.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("traffic"))


@app.route("/traffic/control/<int:light_id>", methods=["POST"])
def control_traffic(light_id):

    light = db.get_or_404(TrafficLight, light_id)

    strategy_name = request.form.get("strategy")
    traffic_density = request.form.get("traffic_density")

    emergency_vehicle = (
        request.form.get("emergency_vehicle") == "yes"
    )

    allowed_strategies = {
        "fixed",
        "density",
        "emergency"
    }

    if strategy_name not in allowed_strategies:
        flash("Invalid traffic strategy.", "error")
        return redirect(url_for("traffic"))

    traffic_service.control_traffic(
        light,
        strategy_name,
        traffic_density,
        emergency_vehicle
    )

    return redirect(url_for("traffic"))


def update_parking_statuses():

    current_time = datetime.now()

    parking_spots = ParkingSpot.query.all()

    for spot in parking_spots:

        # Find expired reservations
        expired_reservations = ParkingReservation.query.filter(
            ParkingReservation.parking_spot_id == spot.id,
            ParkingReservation.status == "Active",
            ParkingReservation.end_time <= current_time
        ).all()

        for reservation in expired_reservations:
            db.session.delete(reservation)

        # Check whether a reservation is currently active
        active_reservation = ParkingReservation.query.filter(
            ParkingReservation.parking_spot_id == spot.id,
            ParkingReservation.status == "Active",
            ParkingReservation.start_time <= current_time,
            ParkingReservation.end_time > current_time
        ).first()

        if active_reservation:
            spot.status = "Reserved"
        else:
            spot.status = "Available"

    db.session.commit()


# =========================
# Parking Management
# =========================

@app.route("/parking")
def parking():

    update_parking_statuses()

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
    reservations = ParkingReservation.query.order_by(
    ParkingReservation.start_time.desc()
).all()
    return render_template(
        "parking.html",
        parking_spots=parking_spots,
        total_spots=statistics["total"],
        available_spots=statistics["available"],
        occupied_spots=statistics["occupied"],
        reservations=reservations
    )


@app.route("/parking/add", methods=["POST"])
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


@app.route("/parking/update-price/<int:spot_id>", methods=["POST"])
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


@app.route("/parking/delete/<int:spot_id>", methods=["POST"])
def delete_parking_spot(spot_id):

    spot = db.get_or_404(ParkingSpot, spot_id)

    try:
        ParkingReservation.query.filter_by(
            parking_spot_id=spot.id
        ).delete(synchronize_session=False)

        db.session.delete(spot)
        db.session.commit()

        flash(
            "Parking spot and its reservations deleted successfully.",
            "success"
        )

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


@app.route("/parking/delete-all", methods=["POST"])
def delete_all_parking_spots():

    try:
        # Load all parking spots
        parking_spots = ParkingSpot.query.all()

        # Delete reservations associated with each spot
        for spot in parking_spots:
            for reservation in spot.reservations:
                db.session.delete(reservation)

        # Delete all parking spots
        for spot in parking_spots:
            db.session.delete(spot)

        db.session.commit()

        flash(
            "All parking spots and reservations have been deleted.",
            "success"
        )

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


# =========================
# Parking Reservations
# =========================

@app.route("/parking/reserve", methods=["POST"])
def create_parking_reservation():

    spot_id = request.form.get("parking_spot_id", type=int)
    customer_name = request.form.get("customer_name", "").strip()
    start_value = request.form.get("start_time", "").strip()
    end_value = request.form.get("end_time", "").strip()

    if not spot_id or not customer_name or not start_value or not end_value:
        flash("Please fill in all reservation fields.", "error")
        return redirect(url_for("parking"))

    if len(customer_name) > 100:
        flash("Customer name must not exceed 100 characters.", "error")
        return redirect(url_for("parking"))

    spot = db.session.get(ParkingSpot, spot_id)

    if spot is None:
        flash("Parking spot not found.", "error")
        return redirect(url_for("parking"))

    if spot.status == "Occupied":
        flash("This parking spot is currently occupied.", "error")
        return redirect(url_for("parking"))

    try:
        start_time = datetime.strptime(
            start_value, "%Y-%m-%dT%H:%M"
        )

        end_time = datetime.strptime(
            end_value, "%Y-%m-%dT%H:%M"
        )

        if start_time <= datetime.now():
            raise ValueError("Reservation must start in the future.")

        if end_time <= start_time:
            raise ValueError("End time must be later than start time.")

        # Check for overlapping active reservations.
        overlapping_reservation = ParkingReservation.query.filter(
            ParkingReservation.parking_spot_id == spot.id,
            ParkingReservation.status == "Active",
            ParkingReservation.start_time < end_time,
            ParkingReservation.end_time > start_time
        ).first()

        if overlapping_reservation:
            flash(
                "This parking spot is already reserved for the selected time.",
                "error"
            )
            return redirect(url_for("parking"))

        duration_hours = (
            end_time - start_time
        ).total_seconds() / 3600

        total_price = round(
            duration_hours * spot.price_per_hour, 2
        )

        reservation = ParkingReservation(
            parking_spot_id=spot.id,
            customer_name=customer_name,
            start_time=start_time,
            end_time=end_time,
            total_price=total_price,
            status="Active"
        )

        db.session.add(reservation)
        db.session.flush()

        update_parking_statuses()

        flash("Parking spot reserved successfully.", "success")

    except ValueError as error:
        db.session.rollback()
        flash(str(error), "error")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


@app.route(
    "/parking/reservation/cancel/<int:reservation_id>",
    methods=["POST"]
)
def cancel_parking_reservation(reservation_id):

    reservation = db.get_or_404(
        ParkingReservation, reservation_id
    )

    try:
        spot = reservation.parking_spot

        db.session.delete(reservation)
        db.session.flush()

        if spot.status != "Occupied":
            update_parking_statuses()

        else:
            db.session.commit()

        flash("Reservation cancelled successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("parking"))


@app.route("/parking/reservations/clear", methods=["POST"])
def clear_parking_reservations():

    try:
        ParkingReservation.query.delete(
            synchronize_session=False
        )

        db.session.commit()

        return redirect(url_for("parking"))

    except Exception:
        db.session.rollback()
        raise


# =========================
# IoT Devices Management
# =========================

@app.route("/devices")
def devices():

    all_devices = IoTDevice.query.order_by(
        IoTDevice.id
    ).all()

    return render_template(
        "devices.html",
        devices=all_devices
    )


@app.route("/devices/add", methods=["POST"])
def add_device():

    name = request.form.get("name", "").strip()
    device_type = request.form.get("device_type", "").strip()
    location = request.form.get("location", "").strip()

    if not name or not device_type or not location:
        flash("Please fill in all device fields.", "error")
        return redirect(url_for("devices"))

    device_service.add_device(
        name,
        device_type,
        location
    )

    flash("Device added successfully.", "success")

    return redirect(url_for("devices"))


@app.route("/devices/toggle/<int:device_id>", methods=["POST"])
def toggle_device(device_id):

    device = db.get_or_404(IoTDevice, device_id)

    device_service.toggle_device(device)

    return redirect(url_for("devices"))


@app.route("/devices/delete/<int:device_id>", methods=["POST"])
def delete_device(device_id):

    device = db.get_or_404(IoTDevice, device_id)

    device_service.delete_device(device)

    return redirect(url_for("devices"))


@app.route("/devices/delete-all", methods=["POST"])
def delete_all_devices():

    try:
        IoTDevice.query.delete(synchronize_session=False)
        db.session.commit()

        flash("All devices have been deleted.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("devices"))


# =========================
# Notifications
# =========================

@app.route("/notifications")
def notifications():

    all_notifications = Notification.query.order_by(
        Notification.created_at.desc()
    ).all()

    return render_template(
        "notifications.html",
        notifications=all_notifications
    )


@app.route("/notifications/clear", methods=["POST"])
def clear_notifications():

    try:
        Notification.query.delete()
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("notifications"))


@app.route("/notifications/read/<int:notification_id>", methods=["POST"])
def mark_notification_read(notification_id):

    notification = db.get_or_404(Notification, notification_id)

    notification.is_read = True

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("notifications"))


@app.route("/notifications/delete/<int:notification_id>", methods=["POST"])
def delete_notification(notification_id):

    notification = db.get_or_404(Notification, notification_id)

    try:
        db.session.delete(notification)
        db.session.commit()

        flash("Notification deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("notifications"))


# =========================
# System Information
# =========================

@app.route("/system-info")
def system_info():

    config_data = system_config.get_config()

    return render_template(
        "system_info.html",
        config=config_data
    )


# =========================
# Device Integration
# Adapter Pattern
# =========================

@app.route("/device-integration")
def device_integration():

    manufacturer_a = ManufacturerADevice()
    manufacturer_b = ManufacturerBDevice()

    adapter_a = ManufacturerAAdapter(manufacturer_a)
    adapter_b = ManufacturerBAdapter(manufacturer_b)

    devices_list = [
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

    total_devices = len(devices_list)

    online_devices = sum(
        1 for device in devices_list
        if device["status"] == "Online"
    )

    offline_devices = total_devices - online_devices

    return render_template(
        "device_integration.html",
        devices=devices_list,
        total_devices=total_devices,
        online_devices=online_devices,
        offline_devices=offline_devices
    )


# =========================
# City Overview
# Facade Pattern
# =========================

@app.route("/city-overview")
def city_overview():

    facade = SmartCityFacade()

    overview = facade.get_city_overview()

    return render_template(
        "city_overview.html",
        overview=overview
    )


# =========================
# Citizen Requests
# =========================

@app.route("/citizen-requests")
def citizen_requests():

    requests_list = CitizenRequest.query.order_by(
        CitizenRequest.created_at.desc()
    ).all()

    return render_template(
        "citizen_requests.html",
        requests_list=requests_list
    )


@app.route("/citizen-requests/submit", methods=["POST"])
def submit_citizen_request():

    citizen_name = request.form.get(
        "citizen_name", ""
    ).strip()

    category = request.form.get(
        "category", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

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
        flash("Please provide valid request information.", "error")
        return redirect(url_for("citizen_requests"))

    new_request = CitizenRequest(
        user_id=None,
        citizen_name=citizen_name,
        category=category,
        description=description,
        status="Pending",
        assigned_department=department_mapping[category]
    )

    try:
        db.session.add(new_request)
        db.session.commit()

        flash("Citizen request submitted successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("citizen_requests"))


@app.route(
    "/citizen-requests/<int:request_id>/status",
    methods=["POST"]
)
def update_citizen_request_status(request_id):

    citizen_request = db.get_or_404(
        CitizenRequest,
        request_id
    )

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
        flash("Invalid request status.", "error")
        return redirect(url_for("citizen_requests"))

    try:
        citizen_request.status = new_status
        citizen_request.admin_comment = admin_comment or None

        db.session.commit()

        flash("Request status updated successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("citizen_requests"))


@app.route(
    "/citizen-requests/delete/<int:request_id>",
    methods=["POST"]
)
def delete_citizen_request(request_id):

    citizen_request = db.get_or_404(
        CitizenRequest,
        request_id
    )

    try:
        db.session.delete(citizen_request)
        db.session.commit()

        flash("Citizen request deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("citizen_requests"))


@app.route("/citizen-requests/delete-all", methods=["POST"])
def delete_all_citizen_requests():

    try:
        CitizenRequest.query.delete(
            synchronize_session=False
        )

        db.session.commit()

        flash("All citizen requests have been deleted.", "success")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("citizen_requests"))


# =========================
# Database Initialization
# =========================

with app.app_context():
    db.create_all()


# =========================
# Traffic Light Scheduler
# =========================

def run_traffic_cycle():
    with app.app_context():
        traffic_service.update_fixed_timing()


# =========================
# Run Application
# =========================

if __name__ == "__main__":

    scheduler = BackgroundScheduler(timezone="UTC")

    scheduler.add_job(
        func=run_traffic_cycle,
        trigger="interval",
        seconds=1,
        id="traffic_light_cycle",
        replace_existing=True,
        max_instances=1,
        coalesce=True
    )

    scheduler.start()

    try:
        app.run(
            host="127.0.0.1",
            port=5000,
            debug=False
        )

    finally:
        scheduler.shutdown(wait=False)
