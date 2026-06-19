import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
from config.app_config import (
    GOOGLE_SERVICE_ACCOUNT_PATH,
    SPREADSHEET_ID,
    SENSOR_SHEET,
    ACTUATOR_SHEET,
)


class DatabaseService:

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets"
    ]

    def __init__(self):
        self.enabled = True
        if not SPREADSHEET_ID:
            print("[DB] Missing SPREADSHEET_ID in .env, database disabled")
            self.enabled = False
            return

        try:
            creds = Credentials.from_service_account_file(
                GOOGLE_SERVICE_ACCOUNT_PATH,
                scopes=self.SCOPES
            )

            client = gspread.authorize(creds)

            spreadsheet = client.open_by_key(
                SPREADSHEET_ID
            )

            self.sensor_sheet = spreadsheet.worksheet(
                SENSOR_SHEET
            )

            self.actuator_sheet = spreadsheet.worksheet(
                ACTUATOR_SHEET
            )
        except Exception as e:
            print(f"[DB] Initialization failed: {e}")
            self.enabled = False

    def insert_sensor_data(
        self,
        temperature: float,
        humidity: float,
        soil_moisture: float
    ):

        if not self.enabled:
            return

        self.sensor_sheet.append_row([
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            temperature,
            humidity,
            soil_moisture
        ])

    def insert_actuator_command(
        self,
        pump: int,
        light: int,
        fan: int,
        mode: int,
        stage: int = 0
    ):

        if not self.enabled:
            return

        self.actuator_sheet.append_row([
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            pump,
            light,
            fan,
            mode,
            stage
        ])


