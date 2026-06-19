class ManualController:

    def __init__(
        self,
        system_model,
        command_service,
        pump_service
    ):

        self.system_model = system_model
        self.command_service = command_service
        self.pump_service = pump_service

    def set_fan(self, value):
        if self.system_model.mode != "MANUAL":
            return
        self.system_model.set_fan(value)
        self.command_service.publish_state()

    def set_light(self, value):
        if self.system_model.mode != "MANUAL":
            return
        self.system_model.set_light(value)
        self.command_service.publish_state()

    def pump(self, volume_ml):
        if self.system_model.mode != "MANUAL":
            print("[PUMP] AUTO mode cannot control pump")
            return
        if self.pump_service.is_busy:
            print("[PUMP] Already running")
            return
        self.pump_service.pump(volume_ml)
