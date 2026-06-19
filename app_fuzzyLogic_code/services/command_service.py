class CommandService:

    def __init__(
        self,
        mqtt_service,
        system_model, 
        database_service
    ):

        self.mqtt_service = (
            mqtt_service
        )

        self.system_model = (
            system_model
        )

        self.database_service = (
            database_service
        )
        self.firebase = self.mqtt_service.firebase

    # =====================================
    # PUBLISH FULL STATE
    # =====================================

    def publish_state(self):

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

    # =====================================
    # FAN
    # =====================================

    def set_fan(
        self,
        state
    ):

        self.system_model.set_fan(
            state
        )

        self.publish_state()

    # =====================================
    # LIGHT
    # =====================================

    def set_light(
        self,
        state
    ):

        self.system_model.set_light(
            state
        )

        self.publish_state()

    # =====================================
    # MODE
    # =====================================

    def set_mode(
        self,
        mode
    ):

        self.system_model.set_mode(
            mode
        )

        self.publish_state()

