class ModeController:

    def __init__(
        self,
        system_model,
        command_service,
        auto_controller,
        auto_mode_callback=None
    ):

        self.system_model = system_model
        self.command_service = command_service
        self.auto_controller = auto_controller
        self.auto_mode_callback = auto_mode_callback

    def set_auto(self):
        if self.system_model.mode == "AUTO":
            return

        if self.auto_mode_callback:
            self.auto_mode_callback()

        # Keep current actuator state when switching mode.
        self.system_model.set_mode("AUTO")
        self.command_service.publish_state()

        if not self.auto_controller.isRunning():
            print("[AUTO] Start controller")
            self.auto_controller.running = True
            self.auto_controller.start()

        print("[AUTO] Waiting new sensor packet before auto control")

    def set_manual(self):
        if self.system_model.mode == "MANUAL":
            return

        # Keep last AUTO actuator values, only change mode.
        self.system_model.set_mode("MANUAL")

        if self.auto_controller.isRunning():
            print("[AUTO] Stop controller")
            self.auto_controller.stop()
            self.auto_controller.wait()

        self.command_service.publish_state()
