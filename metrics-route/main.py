# main.py
#
# MicroPython script for Raspberry Pi Pico W
#
# Creates a web server that exposes the onboard temperature sensor
# data on the /metrics endpoint in a Prometheus-compatible format.
#
# REQUIRED LIBRARY: microdot
# Install via Thonny IDE -> Tools -> Manage Packages -> search for "microdot" and install.

import network
import time
import machine
from microdot import Microdot

# --- Configuration ---
# ⚠️ Update with your WiFi network credentials
WIFI_SSID = ""
WIFI_PASSWORD = ""

# --- Globals ---
app = Microdot()
# The onboard temperature sensor is connected to ADC channel 4
sensor_temp = machine.ADC(4)


# --- Functions ---

def connect_to_wifi():
    """Connects the Pico W to the configured WiFi network."""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)

    print(f"Connecting to WiFi network: {WIFI_SSID}...")

    # Wait for connection or fail
    max_wait = 15
    while max_wait > 0:
        if wlan.status() < 0 or wlan.status() >= 3:
            break
        max_wait -= 1
        print(".", end="")
        time.sleep(1)

    if wlan.status() != 3:
        raise RuntimeError('Network connection failed')
    else:
        status = wlan.ifconfig()
        ip_address = status[0]
        print(f"\n✅ Connected! Pico IP Address: {ip_address}")
    return ip_address


def read_temperature():
    """
    Reads the raw ADC value from the internal sensor and converts it to Celsius.
    The formula for conversion is taken from the Raspberry Pi Pico datasheet.
    """
    # The ADC provides a 16-bit number (0-65535) corresponding to a voltage (0-3.3V)
    adc_value = sensor_temp.read_u16()

    # Convert the ADC value to a voltage
    voltage = adc_value * (3.3 / 65535)

    # Convert the voltage to a temperature in Celsius
    # Formula: Temp (°C) = 27 - (Voltage - 0.706) / 0.001721
    temperature_celsius = 27 - (voltage - 0.706) / 0.001721

    return round(temperature_celsius, 2)


# --- Web Server Routes ---

@app.route('/')
def index(request):
    """Serves a simple homepage."""
    # Getting the temperature to display it on the index page
    temp_c = read_temperature()
    # Getting the device's IP address
    ip = network.WLAN(network.STA_IF).ifconfig()[0]

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Pico W Metrics</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
    </head>
    <body>
        <h1>Raspberry Pi Pico W Sensor</h1>
        <p>Current onboard temperature: <strong>{temp_c} &deg;C</strong></p>
        <p>Prometheus metrics are available at <a href="/metrics">/metrics</a>.</p>
        <p>IP Address: {ip}</p>
    </body>
    </html>
    """
    return html_content, 200, {'Content-Type': 'text/html'}


@app.route('/metrics')
def metrics(request):
    """
    Serves the temperature data in Prometheus format.
    - # HELP: A comment describing the metric.
    - # TYPE: The metric type (gauge, counter, etc.).
    - metric_name value: The actual data.
    """
    temp_c = read_temperature()

    prometheus_output = (
        "# HELP pico_onboard_temperature_celsius The temperature of the Raspberry Pi Pico's onboard sensor.\n"
        "# TYPE pico_onboard_temperature_celsius gauge\n"
        f"pico_onboard_temperature_celsius {temp_c}\n"
    )

    # Return the plain text response required by Prometheus
    return prometheus_output, 200, {'Content-Type': 'text/plain; version=0.0.4'}


# --- Main Execution ---

try:
    connect_to_wifi()
    print("Starting web server on port 80...")
    # Host '0.0.0.0' makes the server accessible from any IP on the network
    app.run(host='0.0.0.0', port=80)
except Exception as e:
    print(f"❌ An error occurred: {e}")
    # Optional: blink the onboard LED to indicate an error state
    led = machine.Pin("LED", machine.Pin.OUT)
    while True:
        led.toggle()
        time.sleep(0.5)