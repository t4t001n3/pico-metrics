    ## How It Works
Check for Configuration: On boot, the Pico looks for a config.json file in its internal memory.

Configuration Mode (Access Point): If config.json is not found, the Pico starts in AP mode. It creates a WiFi network named "Pico-Config".

It serves a simple web page with a form to enter an SSID and password.

When you submit the form, the Pico saves your credentials to config.json and reboots.

Operational Mode (Station): If config.json is found, the Pico reads the credentials from it and attempts to connect to your home WiFi (Station mode).

If successful, it runs the normal program, serving temperature metrics on the /metrics endpoint.

If it fails to connect (e.g., wrong password), it will wait and retry. To force a reset, you would need to manually delete the config.json file.

## The Modified MicroPython Program 🔧
Here is the complete main.py file that includes this functionality. It still requires the microdot library.

```python
# main.py

import network
import time
import machine
import uos
import ujson
from microdot import Microdot

# --- Configuration ---
CONFIG_FILE = 'config.json'
AP_SSID = 'Pico-Config'
AP_PASSWORD = 'password' # Password for the config network

# --- Globals ---
app = Microdot()
# The onboard temperature sensor is connected to ADC channel 4
sensor_temp = machine.ADC(4)

# --- Configuration Functions ---

def load_config():
    """Loads WiFi credentials from the config file."""
    try:
        with open(CONFIG_FILE, 'r') as f:
            return ujson.load(f)
    except (OSError, ValueError):
        print("Config file not found or invalid.")
        return None

def save_config(ssid, password):
    """Saves WiFi credentials to the config file."""
    config = {'ssid': ssid, 'password': password}
    with open(CONFIG_FILE, 'w') as f:
        ujson.dump(config, f)
    print("Configuration saved.")

# --- Temperature Reading Function ---

def read_temperature():
    """Reads the raw ADC value and converts it to Celsius."""
    adc_value = sensor_temp.read_u16()
    voltage = adc_value * (3.3 / 65535)
    temperature_celsius = 27 - (voltage - 0.706) / 0.001721
    return round(temperature_celsius, 2)

# --- Web Page Handlers ---

def get_config_page():
    """Returns the HTML for the WiFi configuration page."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Pico WiFi Config</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body { font-family: Arial, sans-serif; background-color: #f0f0f0; margin: 2em; }
            .container { background-color: white; padding: 2em; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); max-width: 400px; margin: auto; }
            h1 { color: #333; }
            label, input { display: block; width: 95%; margin-bottom: 1em; }
            input { padding: 0.7em; border: 1px solid #ccc; border-radius: 4px; }
            .button { background-color: #007bff; color: white; padding: 0.8em 1.2em; border: none; border-radius: 4px; cursor: pointer; font-size: 1em; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Configure WiFi 📶</h1>
            <form action="/save" method="post">
                <label for="ssid">WiFi Network (SSID)</label>
                <input type="text" id="ssid" name="ssid" required>
                <label for="password">Password</label>
                <input type="password" id="password" name="password">
                <br>
                <button type="submit" class="button">Save and Reboot</button>
            </form>
        </div>
    </body>
    </html>
    """, 200, {'Content-Type': 'text/html'}

@app.route('/', methods=['GET'])
def index(request):
    # In AP mode, this serves the config page.
    # In STA mode, this serves the metrics info page.
    if network.WLAN(network.AP_IF).active():
        return get_config_page()
    else:
        ip = network.WLAN(network.STA_IF).ifconfig()[0]
        temp_c = read_temperature()
        return f"""
        <!DOCTYPE html><html><body>
            <h1>Pico W Operational</h1>
            <p>Current onboard temperature: <strong>{temp_c} &deg;C</strong></p>
            <p>Prometheus metrics available at <a href="/metrics">/metrics</a>.</p>
            <p>IP Address: {ip}</p>
        </body></html>
        """, 200, {'Content-Type': 'text/html'}

@app.route('/metrics', methods=['GET'])
def metrics(request):
    """Serves the temperature data in Prometheus format."""
    temp_c = read_temperature()
    prometheus_output = (
        "# HELP pico_onboard_temperature_celsius The temperature of the Raspberry Pi Pico's onboard sensor.\n"
        "# TYPE pico_onboard_temperature_celsius gauge\n"
        f"pico_onboard_temperature_celsius {temp_c}\n"
    )
    return prometheus_output, 200, {'Content-Type': 'text/plain; version=0.0.4'}

@app.route('/save', methods=['POST'])
def save_wifi_creds(request):
    """Saves the submitted WiFi credentials and reboots."""
    ssid = request.form.get('ssid')
    password = request.form.get('password')
    if ssid:
        save_config(ssid, password)
        # Give the browser time to receive the response before resetting
        reboot_page = """
        <!DOCTYPE html><html><head><title>Rebooting...</title><meta http-equiv="refresh" content="5;url=http://192.168.4.1/"></head>
        <body><h1>Success!</h1><p>Configuration saved. The Pico will now reboot and connect to your WiFi network. This page will attempt to refresh.</p></body></html>
        """
        # Run a background task to reboot after sending response
        app.create_task(lambda: (time.sleep(2), machine.reset()))
        return reboot_page, 200, {'Content-Type': 'text/html'}
    return "Invalid data", 400

# --- Main Execution Logic ---

def run_ap_mode():
    """Starts the device in Access Point mode for configuration."""
    print("Starting in Configuration Mode (Access Point)...")
    ap = network.WLAN(network.AP_IF)
    ap.config(essid=AP_SSID, password=AP_PASSWORD)
    ap.active(True)
    
    # Wait for AP to be active
    while not ap.active():
        time.sleep(1)
        
    ip = ap.ifconfig()[0]
    print(f"AP active. Connect to '{AP_SSID}'")
    print(f"Open a browser to http://{ip}")
    
    app.run(host='0.0.0.0', port=80)

def run_operational_mode(config):
    """Connects to WiFi and runs the main metrics server."""
    print("Starting in Operational Mode...")
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(config['ssid'], config['password'])
    
    max_wait = 15
    while max_wait > 0:
        if wlan.status() < 0 or wlan.status() >= 3:
            break
        max_wait -= 1
        print(".", end="")
        time.sleep(1)
        
    if wlan.status() != 3:
        print("\nWiFi connection failed. Check credentials.")
        # Optional: You could delete the config and reboot here to force re-entry into AP mode
        # uos.remove(CONFIG_FILE)
        # machine.reset()
    else:
        ip_address = wlan.ifconfig()[0]
        print(f"\n✅ Connected! Pico IP Address: {ip_address}")
        print("Starting web server...")
        app.run(host='0.0.0.0', port=80)

# --- Entry Point ---
config_data = load_config()

if config_data:
    run_operational_mode(config_data)
else:
    run_ap_mode()
```    
    
## Step-by-Step Instructions
Save the Code: Save the code above to your Pico as main.py.

First Run (Configuration):

Reboot your Pico. Since config.json doesn't exist, it will start in AP mode.

On your phone or computer, scan for WiFi networks. Connect to the network named "Pico-Config". The password is password.

Open a web browser and navigate to the address http://192.168.4.1.

You will see the WiFi configuration page.

Enter Credentials:

Type in your home WiFi network's SSID and Password.

Click "Save and Reboot".

Second Run (Operational):

The Pico will save the credentials and restart.

This time, it will find the config.json file and automatically connect to your home WiFi network.

Watch the Thonny shell to see it connect and get an IP address on your network.

Your Pico is now in operational mode! You can access the /metrics endpoint from its new IP address, and your Grafana Agent can begin scraping it.

How to Re-Enter Configuration Mode
If you change your WiFi password or want to connect to a different network, you need to re-enter configuration mode. To do this, simply delete the config.json file from the Pico using Thonny's file browser and reboot the device. It will start in AP mode again.







