import time
import sys

from PyQt5.QtCore import (
    QThread
)

from logic.adaptive_fuzzy_logic import (
    AdaptiveFuzzyIrrigation
)

from logic.actuator_controller import (
    actuators_controller,
    should_block_pump
)
from config.app_config import (
    SOIL_TOO_WET,
    SOIL_CRITICAL_WET
)

from pathlib import Path


class AutoController(QThread):

    def __init__(
        self,
        sensor_model,
        system_model,
        pump_service,
        command_service,
        T_update=3,
    ):

        super().__init__()

        # =====================================
        # MODELS
        # =====================================

        self.sensor_model = (
            sensor_model
        )

        self.system_model = (
            system_model
        )

        self.pump_service = (
            pump_service
        )

        self.command_service = (
            command_service
        )

        # =====================================
        # FUZZY LOGIC
        # =====================================

        self.fuzzy = (
            AdaptiveFuzzyIrrigation()
        )
        self.fuzzy_engine_name = "ANFIS"

        if getattr(sys, "frozen", False):
            base_dir = Path(sys.executable).resolve().parent
        else:
            base_dir = Path(__file__).resolve().parents[1]
        self.parameter_file = str(
            base_dir / "fuzzy_parameters.json"
        )

        if Path(self.parameter_file).exists():

            try:

                self.fuzzy.load_parameters(
                    self.parameter_file
                )

                print(
                    "[ANFIS] Parameters loaded"
                )

            except Exception as e:

                print(
                    "[ANFIS] Load failed:",
                    e
                )

        else:

            print(
                "[ANFIS] Using default parameters"
            )
        # =====================================
        # TIME CONFIG (MINUTES -> SECONDS)
        # =====================================

        self.T_update = T_update * 60
        self.last_adaptive_time = 0

        # =====================================
        # STATE
        # =====================================

        self.running = True
        self.waiting_adaptive_update = False
        self.last_debug = None
        self.last_pump_requested = False
        self._sensor_update_pending = False
        self.sensor_model.updated.connect(self._on_sensor_updated)

    def set_fuzzy_engine(self, fuzzy_engine, engine_name="ANFIS"):
        self.fuzzy = fuzzy_engine
        self.fuzzy_engine_name = engine_name

    # =========================================
    # MAIN LOOP
    # =========================================

    def run(self):
        while self.running:
            # =================================
            # ONLY AUTO MODE
            # =================================
            if (
                self.system_model.mode
                ==
                "AUTO"
            ):
                if not self.sensor_model.has_received_data:
                    time.sleep(1)
                    continue
                current_time = time.time()

                # Run fuzzy only when a new sensor packet arrives.
                if self._sensor_update_pending:
                    self.control_loop()
                    self._sensor_update_pending = False

                if (
                    self.waiting_adaptive_update
                    and
                    current_time - self.last_adaptive_time >= self.T_update
                ):
                    self.update_anfis()
                    self.waiting_adaptive_update = False
                    self.last_pump_requested = False
            time.sleep(1)

    def _on_sensor_updated(self):
        self._sensor_update_pending = True

    # =========================================
    # CONTROL LOOP
    # =========================================

    def control_loop(self):
        if not self.sensor_model.has_received_data:
            print("[AUTO] Waiting first sensor packet, control skipped")
            return

        # =====================================
        # SENSOR VALUES
        # =====================================

        T = self.sensor_model.temperature

        RH = self.sensor_model.humidity

        soil = (
            self.sensor_model.soil_moisture
        )

        # =====================================
        # FUZZY INFERENCE
        # =====================================

        pump_output, debug = (
            self.fuzzy.fuzzy_inference(
                T,
                RH,
                soil
            )
        )

        self.last_debug = debug

        # =====================================
        # PUMP CONTROL
        # =====================================

        required_water_ml = self._calculate_required_water_ml(
            pump_output
        )

        debug[
            "required_water_ml"
        ] = required_water_ml

        pump_blocked = should_block_pump(
            soil,
            soil_too_wet=SOIL_TOO_WET
        )

        if required_water_ml > 0 and not pump_blocked:

            volume_ml = int(
                round(required_water_ml)
            )

            print(
                f"[AUTO] Pump request | "
                f"{volume_ml} ml "
                f"(fuzzy_out={pump_output:.2f})"
            )

            # ================================
            # ASYNC PUMP SERVICE
            # ================================

            self.pump_service.pump(
                volume_ml
            )
            self.waiting_adaptive_update = True
            self.last_adaptive_time = time.time()
            self.last_pump_requested = True
            print(
                f"[ANFIS] Waiting {self.T_update / 60:.1f} min "
                "before adaptive update"
            )

        else:
            if pump_blocked:
                print(
                    f"[AUTO] Pump blocked | soil={soil:.2f}"
                )

            print(
                "[AUTO] Pump skipped"
            )
            self.last_pump_requested = False

        # =====================================
        # LIGHT + FAN LOGIC
        # =====================================

        light, fan = (
            actuators_controller(
                soil_moisture=soil,
                temperature=T,
                humidity=RH,
                soil_too_wet=SOIL_TOO_WET,
                soil_critical_wet=SOIL_CRITICAL_WET
            )
        )

        # =====================================
        # LIGHT CONTROL
        # =====================================

        if (
            self.system_model.light
            !=
            light
        ):

            self.command_service.set_light(
                light
            )

            print(
                f"[AUTO] Light -> {light}"
            )

        # =====================================
        # FAN CONTROL
        # =====================================

        if (
            self.system_model.fan
            !=
            fan
        ):

            self.command_service.set_fan(
                fan
            )

            print(
                f"[AUTO] Fan -> {fan}"
            )

        # =====================================
        # DEBUG
        # =====================================

        print(
            f"[FUZZY:{self.fuzzy_engine_name}]",
            debug
        )
        print(
            f"[AUTO STATE] light={light} fan={fan} "
            f"pump_out={pump_output:.2f} "
            f"required_water={required_water_ml:.2f} ml"
        )

    def _calculate_required_water_ml(self, pump_output):
        if self.fuzzy_engine_name == "ANFIS":
            return max(0.0, pump_output) * 3

        return max(0.0, pump_output)

    # =========================================
    # ADAPTIVE UPDATE
    # =========================================

    def update_anfis(self):

        if not self.last_debug or not self.last_pump_requested:

            return

        if self.fuzzy_engine_name != "ANFIS":

            return

        # =====================================
        # CURRENT SOIL
        # =====================================

        soil = (
            self.sensor_model.soil_moisture
        )

        # =====================================
        # ERROR
        # =====================================

        error = (
            self.fuzzy.setpoint
            -
            soil
        )

        # =====================================
        # ADAPTIVE LEARNING
        # =====================================

        self.fuzzy.adaptive_update(

            error=error,

            offset=self.last_debug[
                "offset"
            ],

            E_norm=self.last_debug[
                "evaporation_norm"
            ],

            Z_low=self.last_debug[
                "Z_low"
            ],

            Z_medium=self.last_debug[
                "Z_medium"
            ],

            Z_high=self.last_debug[
                "Z_high"
            ]
        )

        # =====================================
        # SAVE PARAMETERS
        # =====================================

        self.fuzzy.save_parameters()

        # =====================================
        # DEBUG
        # =====================================

        print(
            "\n[ANFIS] Adaptive update completed"
        )

        self.fuzzy.save_parameters(
            self.parameter_file
        )

    # =========================================
    # STOP THREAD
    # =========================================

    def stop(self):

        self.running = False
