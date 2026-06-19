import json
import ssl
import paho.mqtt.client as mqtt

from PyQt5.QtCore import QObject, pyqtSignal

from config.app_config import (
    MQTT_BROKER_URI,
    MQTT_PORT,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    MQTT_TOPIC_PUBLISH,
    MQTT_TOPIC_SUBSCRIBE,
    MQTT_TOPIC_SUBSCRIBE_STATUS,
    MQTT_KEEPALIVE,
    MQTT_QOS,
)
from services.database_service import DatabaseService
from services.firebase_service import FirebaseManager


class MQTTService(QObject):
    sensor_received = pyqtSignal(dict)
    connected = pyqtSignal(bool)
    disconnected = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.connected_state = False
        self.db_service = DatabaseService()
        self.firebase = FirebaseManager()

        self.topic_publish = MQTT_TOPIC_PUBLISH
        self.topic_subscribe = MQTT_TOPIC_SUBSCRIBE
        self.topic_subscribe_status = MQTT_TOPIC_SUBSCRIBE_STATUS

        self.client = mqtt.Client(protocol=mqtt.MQTTv5)
        self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
        self.client.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

    def connect(self):
        try:
            self.client.connect_async(MQTT_BROKER_URI, MQTT_PORT, MQTT_KEEPALIVE)
            self.client.loop_start()
            print("MQTT async connecting...")
        except Exception as e:
            print("MQTT CONNECT ERROR:", e)

    def on_connect(self, client, userdata, flags, reasonCode, properties):
        if reasonCode == 0:
            self.connected_state = True
            print("MQTT Connected")
            client.subscribe(self.topic_subscribe, qos=MQTT_QOS)
            client.subscribe(self.topic_subscribe_status, qos=MQTT_QOS)
            self.connected.emit(True)
        else:
            self.connected_state = False
            print(f"MQTT Connection failed: {reasonCode}")
            self.connected.emit(False)

    def on_disconnect(self, client, userdata, reasonCode, properties):
        self.connected_state = False
        print(f"MQTT Disconnected: {reasonCode}")
        self.disconnected.emit()

    def on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
        except Exception as e:
            print(f"[MQTT] Error parsing message: {e}")
            return

        if msg.topic == self.topic_subscribe:
            temp = data.get("Temperature", 0)
            humi = data.get("Humidity", 0)
            soil = data.get("Soil_Moisture", 0)
            print(f"[MQTT] Received sensor data: Temp={temp}, Humidity={humi}, Soil={soil}")
            self.sensor_received.emit(data)
            self.db_service.insert_sensor_data(temperature=temp, humidity=humi, soil_moisture=soil)
            self.firebase.update_sensors(temp=temp, humi=humi, soil=soil)
            self.firebase.push_sensor_log()
        elif msg.topic == self.topic_subscribe_status:
            print(f"[MQTT] Received actuator status: {data}")
        else:
            print(f"[MQTT] Ignored message on topic {msg.topic}")

    def publish_control(self, payload: dict):
        if not self.connected_state:
            print("[MQTT] Cannot publish: disconnected")
            return
        try:
            payload_json = json.dumps(payload)
            result = self.client.publish(self.topic_publish, payload_json, qos=MQTT_QOS)
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"[MQTT] Sent to {self.topic_publish}: {payload_json}")
            else:
                print(f"[MQTT] Failed to send to {self.topic_publish}")
        except Exception as e:
            print("MQTT PUBLISH ERROR:", e)

    def disconnect(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception as e:
            print("MQTT DISCONNECT ERROR:", e)
