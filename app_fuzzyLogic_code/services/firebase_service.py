import datetime
try:
    import firebase_admin
    from firebase_admin import credentials, db
except Exception:
    firebase_admin = None
    credentials = None
    db = None

from config.app_config import FIREBASE_KEY_PATH, FIREBASE_DATABASE_URL


class FirebaseManager:
    def __init__(self):
        self.enabled = False
        self.state = {
            "mode": "MANUAL",
            "stage": 0,
            "sensors": {"Temperature": 0, "Humidity_air": 0, "Humidity_soil": 0},
            "controls": {"Pump_volume": 0, "Pump_status": "OFF", "Fan_speed": 0, "Light_control": 0},
        }

        if firebase_admin is None:
            print("[Firebase] firebase_admin is not installed. Firebase disabled.")
            return

        if not firebase_admin._apps:
            try:
                if not FIREBASE_DATABASE_URL:
                    raise ValueError("Missing databaseURL environment variable for Firebase")
                cred = credentials.Certificate(FIREBASE_KEY_PATH)
                firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_DATABASE_URL})
            except Exception as e:
                print(f"[Firebase] Initialization failed: {e}")
                print("[Firebase] Firebase is disabled until valid credentials and databaseURL are provided.")
                return

        try:
            self.root = db.reference("iot_system")
            self.enabled = True
        except Exception as e:
            print(f"[Firebase] Failed to get database reference: {e}")
            self.enabled = False

    def update_sensors(self, temp, humi, soil, light=0):
        if not self.enabled:
            return
        self.state["sensors"] = {
            "Temperature": temp,
            "Humidity_air": humi,
            "Humidity_soil": soil,
        }
        try:
            self.root.child("1_sensor_data").set(self.state["sensors"])
        except Exception as e:
            print(f"[Firebase] update_sensors failed: {e}")
            self.enabled = False

    def update_control(self, fan=None, pump_vol=None, pump_status=None, light_led=None, stage=None):
        if not self.enabled:
            return
        updates = {}
        if fan is not None:
            self.state["controls"]["Fan_speed"] = fan
            updates["Fan_speed"] = fan
        if pump_vol is not None:
            self.state["controls"]["Pump_volume"] = pump_vol
            updates["Pump_volume"] = pump_vol
        if pump_status is not None:
            self.state["controls"]["Pump_status"] = pump_status
            updates["Pump_status"] = pump_status
        if light_led is not None:
            self.state["controls"]["Light_control"] = light_led
            updates["Light_control"] = light_led
        if stage is not None:
            self.state["stage"] = stage
            updates["Stage"] = stage

        if updates:
            try:
                self.root.child("2_control_data").update(updates)
            except Exception as e:
                print(f"[Firebase] update_control failed: {e}")
                self.enabled = False

    def update_mode(self, mode_str):
        if not self.enabled:
            return
        self.state["mode"] = mode_str
        try:
            self.root.child("0_config").update({"mode": mode_str})
        except Exception as e:
            print(f"[Firebase] update_mode failed: {e}")
            self.enabled = False

    def push_sensor_log(self):
        if not self.enabled:
            return
        log_data = {
            "1_time": str(datetime.datetime.now()),
            "2_sensor_data": self.state["sensors"],
            "5_system_info": {
                "Mode": self.state["mode"],
                "Stage_Index": self.state["stage"],
                "Event": "SENSOR_DATA",
            },
        }
        try:
            self.root.child("4_sensor_log").push(log_data)
        except Exception as e:
            print(f"[Firebase] push_sensor_log failed: {e}")
            self.enabled = False

    def push_control_log(self):
        if not self.enabled:
            return

        pump_vol = self.state["controls"]["Pump_volume"]
        log_data = {
            "1_time": str(datetime.datetime.now()),
            "3_control_data": self.state["controls"],
            "4_water_data": {
                "Water_amount_present": pump_vol * 0.5,
                "Water_amount_expected": 100.00,
            },
            "5_system_info": {
                "Mode": self.state["mode"],
                "Stage_Index": self.state["stage"],
                "Event": "CONTROL_ACTION",
            },
        }
        try:
            self.root.child("5_control_log").push(log_data)
        except Exception as e:
            print(f"[Firebase] push_control_log failed: {e}")
            self.enabled = False
