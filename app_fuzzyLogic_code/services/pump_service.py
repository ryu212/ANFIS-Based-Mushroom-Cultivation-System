import threading
import time


class PumpService:

    def __init__(
        self,
        mqtt_service,
        system_model, 
        db_service
    ):

        self.mqtt_service = (
            mqtt_service
        )

        self.system_model = (
            system_model
        )
        self.database_service = (
            db_service
        )
        self.firebase = self.mqtt_service.firebase

        # =====================================
        # FLOW RATE
        # 500 ml / 73 s
        # =====================================

        self.flow_ml = 500

        self.flow_time = 73

        self.flow_rate = (
            self.flow_ml
            /
            self.flow_time
        )

        # =====================================
        # STATE
        # =====================================

        self.is_busy = False

    # =========================================
    # CALCULATE PUMP TIME
    # =========================================

    def calculate_pump_time(
        self,
        volume_ml
    ):

        return max(
            0.0,
            volume_ml / self.flow_rate
        )

    # =========================================
    # START PUMP TASK
    # =========================================

    def pump(
        self,
        volume_ml
    ):

        # =====================================
        # PREVENT MULTI THREAD PUMP
        # =====================================

        if self.is_busy:

            print(
                "[PUMP] Already running"
            )

            return

        thread = threading.Thread(

            target=self._pump_task,

            args=(volume_ml,),

            daemon=True
        )

        thread.start()

    # =========================================
    # INTERNAL TASK
    # =========================================

    def _pump_task(
        self,
        volume_ml
    ):

        self.is_busy = True

        try:

            # =================================
            # CALCULATE TIME
            # =================================

            pump_time = (
                self.calculate_pump_time(
                    volume_ml
                )
            )

            print(
                f"[PUMP] Volume : "
                f"{volume_ml:.2f} ml"
            )

            print(
                f"[PUMP] Time   : "
                f"{pump_time:.2f} s"
            )

            # =================================
            # UPDATE INTERNAL MODEL
            # =================================

            self.system_model.set_pump_volume(
                volume_ml
            )

            self.system_model.set_pump_running(
                True
            )

            # =================================
            # MQTT ON
            # =================================

            self.publish_system_state()

            # =================================
            # WAIT
            # =================================

            time.sleep(pump_time)

            # =================================
            # STOP PUMP
            # =================================

            self.system_model.set_pump_running(
                False
            )

            # =================================
            # MQTT OFF
            # =================================

            self.publish_system_state()

            print(
                "[PUMP] Completed"
            )

        except Exception as e:

            print(
                "[PUMP ERROR]",
                e
            )

        finally:

            self.is_busy = False

    # =========================================
    # PUBLISH FULL SYSTEM STATE
    # =========================================

    def publish_system_state(self):

        payload = (
            self.system_model
            .to_mqtt_payload()
        )

        self.mqtt_service.publish_control(
            payload
        )
        self.database_service.insert_actuator_command(
            pump=payload.get("Pump"),
            light=payload.get("Light"),
            fan=payload.get("Fan"),
            mode=payload.get("Mode"),
            stage=payload.get("Stage", 0)
        )
        self.firebase.update_mode(
            "AUTO" if payload.get("Mode", 0) == 0 else "MANUAL"
        )
        self.firebase.update_control(
            fan=payload.get("Fan"),
            pump_vol=self.system_model.pump_volume_ml,
            pump_status="ON" if payload.get("Pump", 0) else "OFF",
            light_led=payload.get("Light"),
            stage=payload.get("Stage", 0),
        )
        self.firebase.push_control_log()
