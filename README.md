# Smart City Management System

A web-based platform for monitoring and managing smart city infrastructure.

## Project Overview

The Smart City Management System is designed to centralize the management of urban infrastructure, including IoT devices, traffic lights, parking spaces, environmental monitoring, and citizen services.

The application provides a centralized dashboard and analytics interface for monitoring city infrastructure.

## Technologies Used

- Python
- Flask
- Flask-SQLAlchemy
- SQLite
- HTML5
- CSS3

## Design Patterns

The project demonstrates the following seven design patterns:

1. **Factory Method** – creates different types of IoT devices.
2. **Observer** – generates notifications when device statuses change.
3. **Strategy** – implements different traffic light control strategies.
4. **Singleton** – provides a single system configuration instance.
5. **Adapter** – integrates devices from different manufacturers.
6. **Facade** – provides centralized city analytics.
7. **Command** – encapsulates device status operations.

## SOLID Principles

The project also demonstrates the application of SOLID principles:

- Single Responsibility Principle (SRP)
- Open/Closed Principle (OCP)
- Liskov Substitution Principle (LSP)
- Interface Segregation Principle (ISP)
- Dependency Inversion Principle (DIP)

## Project Structure

```text
SmartCityManagementSystem/
├── app.py
├── extensions.py
├── seed.py
├── models/
├── services/
├── patterns/
├── templates/
├── static/
│   ├── css/
│   └── images/
├── database/
├── requirements.txt
└── README.md
```

## Main Features

- IoT Device Management
- Traffic Light Management
- Traffic Control Strategies
- System Notifications
- External Device Integration
- Parking Analytics
- Environmental Monitoring
- Citizen Services Analytics
- Centralized City Overview

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/iskanderaskarov2006-sudo/SmartCityManagementSystem.git
cd SmartCityManagementSystem
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Initialize the database

```bash
python seed.py
```

### 6. Run the application

```bash
python app.py
```

### 7. Open the application

Visit:

http://127.0.0.1:5000

## Project Purpose

This project was developed as part of the Design Patterns course to demonstrate object-oriented programming, software architecture, SOLID principles, and practical implementation of design patterns in a smart city management platform.
