class SystemConfig:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)

        return cls._instance

    def __init__(self):
        if not hasattr(self, "initialized"):
            self.city_name = "Almaty"
            self.system_name = "Smart City Management System"
            self.version = "1.0.0"
            self.environment = "Development"

            self.initialized = True

    def get_config(self):
        return {
            "city_name": self.city_name,
            "system_name": self.system_name,
            "version": self.version,
            "environment": self.environment
        }
