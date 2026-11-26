class PlantStateClassifier:

    # Experimental soil calibration
    SOIL_DRY_THRESHOLD = 600
    SOIL_WET_THRESHOLD = 395

    # Provisional temperature thresholds
    TEMP_LOW_THRESHOLD = 15
    TEMP_HIGH_THRESHOLD = 30

    # Provisional humidity thresholds
    HUMIDITY_LOW_THRESHOLD = 40
    HUMIDITY_HIGH_THRESHOLD = 80

    def classify_soil(self, value):

        if value is None:
            return "UNKNOWN"

        if value >= self.SOIL_DRY_THRESHOLD:
            return "DRY"

        if value < self.SOIL_WET_THRESHOLD:
            return "WET"

        return "NORMAL"

    def classify_temperature(self, value):

        if value is None:
            return "UNKNOWN"

        if value < self.TEMP_LOW_THRESHOLD:
            return "LOW"

        if value > self.TEMP_HIGH_THRESHOLD:
            return "HIGH"

        return "NORMAL"

    def classify_humidity(self, value):

        if value is None:
            return "UNKNOWN"

        if value < self.HUMIDITY_LOW_THRESHOLD:
            return "LOW"

        if value > self.HUMIDITY_HIGH_THRESHOLD:
            return "HIGH"

        return "NORMAL"

    def classify(
        self,
        validation_result,
        soil_inserted=False
    ):

        values = validation_result.get(
            "sensor_values", {}
        )

        status = validation_result.get(
            "sensor_status", {}
        )

        def valid_value(name):

            if status.get(name) != "VALID":
                return None

            return values.get(name)

        soil = (
            valid_value("soil_raw")
            if soil_inserted
            else None
        )

        temperature = valid_value(
            "temperature"
        )

        humidity = valid_value(
            "humidity"
        )

        return {
            "soil_state":
                self.classify_soil(soil),

            "temperature_state":
                self.classify_temperature(
                    temperature
                ),

            "humidity_state":
                self.classify_humidity(
                    humidity
                ),

            "light_state": "UNKNOWN",

            "water_tank_state": "UNKNOWN"
        }
