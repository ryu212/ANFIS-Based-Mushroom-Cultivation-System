from PyQt5.QtCore import (
    QObject,
    pyqtSignal
)


class SystemStateModel(QObject):

    updated = pyqtSignal()

    def __init__(
        self,
        initial_state=None
    ):

        super().__init__()

        # =====================================
        # DEFAULT STATE
        # =====================================

        default_state = {

            "Pump_Volume": 0,

            "Pump_Running": False,

            "Light": "OFF",

            "Fan": "OFF",

            "Mode": "AUTO",

            "Stage": 0
        }

        # =====================================
        # LOAD INITIAL STATE
        # =====================================

        if initial_state:

            default_state.update(
                initial_state
            )

        # =====================================
        # INTERNAL STATES
        # =====================================

        self.pump_volume_ml = default_state[
            "Pump_Volume"
        ]

        self.pump_running = default_state[
            "Pump_Running"
        ]

        # =====================================
        # SYSTEM STATES
        # =====================================

        self.light = default_state[
            "Light"
        ]

        self.fan = default_state[
            "Fan"
        ]

        self.mode = default_state[
            "Mode"
        ]

        self.stage = default_state[
            "Stage"
        ]

    # =========================================
    # UPDATE FROM MQTT STATUS PACKET
    # =========================================

    def update(
        self,
        payload: dict
    ):
        # Accept both numeric and string states from MQTT.
        fan_map = {0: "OFF", 1: "ON"}
        light_map = {0: "OFF", 1: "LOW", 2: "HIGH"}
        mode_map = {0: "AUTO", 1: "MANUAL"}

        # =====================================
        # PUMP
        # =====================================

        pump_value = payload.get(
            "Pump"
        )

        if pump_value is not None:

            self.pump_running = bool(
                pump_value
            )

        # =====================================
        # LIGHT
        # =====================================

        self.light = payload.get(
            "Light",
            self.light
        )
        if isinstance(self.light, int):
            self.light = light_map.get(self.light, self.light)

        # =====================================
        # FAN
        # =====================================

        self.fan = payload.get(
            "Fan",
            self.fan
        )
        if isinstance(self.fan, int):
            self.fan = fan_map.get(self.fan, self.fan)

        # =====================================
        # MODE
        # =====================================

        self.mode = payload.get(
            "Mode",
            self.mode
        )
        if isinstance(self.mode, int):
            self.mode = mode_map.get(self.mode, self.mode)

        # =====================================
        # STAGE
        # =====================================

        self.stage = payload.get(
            "Stage",
            self.stage
        )

        self.updated.emit()

    # =========================================
    # LOAD FROM DATABASE
    # =========================================

    def load(
        self,
        state: dict
    ):

        self.pump_volume_ml = state.get(
            "Pump_Volume",
            self.pump_volume_ml
        )

        self.pump_running = state.get(
            "Pump_Running",
            self.pump_running
        )

        self.light = state.get(
            "Light",
            self.light
        )

        self.fan = state.get(
            "Fan",
            self.fan
        )

        self.mode = state.get(
            "Mode",
            self.mode
        )

        self.stage = state.get(
            "Stage",
            self.stage
        )

        self.updated.emit()

    # =========================================
    # PUMP VOLUME
    # =========================================

    def set_pump_volume(
        self,
        value
    ):

        self.pump_volume_ml = value

        self.updated.emit()

    # =========================================
    # PUMP RUNNING
    # =========================================

    def set_pump_running(
        self,
        state
    ):

        self.pump_running = state

        self.updated.emit()

    # =========================================
    # FAN
    # =========================================

    def set_fan(
        self,
        value
    ):

        self.fan = value

        self.updated.emit()

    # =========================================
    # LIGHT
    # =========================================

    def set_light(
        self,
        value
    ):

        self.light = value

        self.updated.emit()

    # =========================================
    # MODE
    # =========================================

    def set_mode(
        self,
        value
    ):

        self.mode = value

        self.updated.emit()

    # =========================================
    # RESET
    # =========================================

    def reset(self):

        self.pump_volume_ml = 0

        self.pump_running = False

        self.light = "OFF"

        self.fan = "OFF"

        self.mode = "AUTO"

        self.stage = 0

        self.updated.emit()

    # =========================================
    # INTERNAL FULL STATE
    # =========================================

    def to_dict(self):

        return {

            "Pump_Volume":
                self.pump_volume_ml,

            "Pump_Running":
                self.pump_running,

            "Pump":
                int(self.pump_running),

            "Light":
                self.light,

            "Fan":
                self.fan,

            "Mode":
                self.mode,

            "Stage":
                self.stage
        }

    # =========================================
    # MQTT PAYLOAD
    # =========================================

    def to_mqtt_payload(self):

        # =====================================
        # FAN
        # =====================================

        fan_map = {

            "OFF": 0,
            "ON": 1
        }

        # =====================================
        # LIGHT
        # =====================================

        light_map = {

            "OFF": 0,
            "LOW": 1,
            "HIGH": 2
        }

        # =====================================
        # MODE
        # =====================================

        mode_map = {

            "AUTO": 0,
            "MANUAL": 1
        }

        # =====================================
        # MQTT PAYLOAD
        # =====================================

        return {

            "Pump":
                int(self.pump_running),

            "Fan":
                fan_map.get(
                    self.fan,
                    0
                ),

            "Light":
                light_map.get(
                    self.light,
                    0
                ),

            "Mode":
                mode_map.get(
                    self.mode,
                    0
                ),

            "Stage":
                self.stage
        }
