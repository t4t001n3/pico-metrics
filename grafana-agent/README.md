You can send metrics to Grafana Cloud by installing the Grafana Agent on a Raspberry Pi. The agent will scrape your Pico's metrics endpoint and forward the data securely to your Grafana Cloud account.

This setup requires a Raspberry Pi (like a Pi 4, 5, or Zero 2 W) running Raspberry Pi OS to act as the agent's host. The Pico W only serves the metrics; it cannot run the agent itself.

## 1. Get Your Grafana Cloud Credentials
First, you need the specific URL, username, and an API key from your Grafana Cloud account to authorize the agent.

Log in to your Grafana Cloud account.

On the main portal page, find the Prometheus box and click Configure.

You'll see your connection details. You need three pieces of information:

Remote Write Endpoint: This is the URL the agent will send data to.

Username: This is a numerical ID.

API Key: Click the Generate now button to create a new API key. Give it a name (e.g., rpi-agent-key) and assign it the metrics:write role. Copy the key immediately and save it somewhere safe, as it won't be shown again. This key acts as your password.

## 2. Install Grafana Agent on Raspberry Pi 🍓
Next, connect to your Raspberry Pi's terminal (e.g., via SSH) and install the Grafana Agent.

Download the Agent: Find the latest release URL from the Grafana Agent releases page on GitHub. Be sure to copy the link for the Linux ARM64 version (agent-linux-arm64.zip) if you're on a 64-bit Raspberry Pi OS, or ARMv7 for a 32-bit OS.

```bash
# Example for a 64-bit OS. Replace URL with the latest version.
wget https://github.com/grafana/agent/releases/download/v0.41.1/agent-linux-arm64.zip
```

Unzip and Prepare: Unzip the file and make the agent executable.

```bash
unzip agent-linux-arm64.zip
chmod +x agent-linux-arm64
```

## 3. Configure the Grafana Agent
Create a configuration file named agent-config.yml. This file tells the agent what to scrape and where to send the data.

```bash
# Create and open the file for editing
nano agent-config.yml
```

Copy the following configuration into the file. Replace all placeholder values (<...>) with your actual Grafana Cloud credentials and your Pico's IP address.

```yaml
# agent-config.yml

server:
  log_level: info

integrations:
  prometheus_remote_write:
    # This section configures sending metrics to Grafana Cloud
    - url: <Your Grafana Cloud Prometheus URL>
      basic_auth:
        username: <Your User ID>
        password: <Your Grafana Cloud API Key>

prometheus:
  wal_directory: '/tmp/grafana-agent-wal' # Agent's temporary storage
  
  configs:
  - name: integrations
    scrape_configs:
      # This job scrapes the metrics from your Pico W
      - job_name: 'pico-w-sensor'
        scrape_interval: 30s
        static_configs:
          - targets: ['<YOUR_PICO_W_IP_ADDRESS>:80'] # e.g., '192.168.1.123:80'

    remote_write:
      - url: <Your Grafana Cloud Prometheus URL>
        basic_auth:
          username: <Your User ID>
          password: <Your Grafana Cloud API Key>
```         
         
Save and close the file (in nano, press Ctrl+X, then Y, then Enter).

## 4. Run the Agent
You can now run the agent directly from the terminal to test it.

```bash
./agent-linux-arm64 -config.file=agent-config.yml
```

If it's working, you'll see log messages about its status. For a permanent setup, it's best to run the agent as a systemd service so it starts automatically when the Raspberry Pi boots.

## 5. Verify and Visualize in Grafana Cloud ☁️
Check for Data: Go back to your Grafana Cloud UI. Click the Explore icon (looks like a compass) in the left sidebar.

At the top, select your grafana-cloud-<your-stack-name>-prom data source.

In the query field, type pico_onboard_temperature_celsius and run the query.

You should see the temperature data from your Pico appearing in the graph. Now you can add this query to any dashboard panel to create visualizations!


# Multiple device

If I have multiple pi-pico device that monitor temperature (ex: refrigerator and freezer), how do i configure the agent config file


You configure the agent to monitor multiple Pico devices by adding each one as a target within the same scrape_configs job in your agent-config.yml file. The key is to use labels to differentiate the data coming from each device.

## The Configuration
You'll modify the scrape_configs block in your agent-config.yml file. Instead of having a single target, you'll create a list of static_configs, where each entry represents a different Pico.

Here is an example of the scrape_configs section configured to scrape two Picos: one in a refrigerator 🍎 and one in a freezer 🧊.

```yaml

# agent-config.yml (partial view)

# ... (server and integrations blocks are above this)

prometheus:
  wal_directory: '/tmp/grafana-agent-wal'
  
  configs:
  - name: integrations
    scrape_configs:
      # This single job will scrape all your Pico sensors
      - job_name: 'pico-sensors' # A general name for the job
        scrape_interval: 60s
        
        # Use static_configs for a list of known devices
        static_configs:
          - targets: ['192.168.1.123:80'] # IP of the first Pico
            labels:
              location: 'refrigerator' # Unique label for this Pico

          - targets: ['192.168.1.124:80'] # IP of the second Pico
            labels:
              location: 'freezer' # Unique label for this Pico

    remote_write:
      # ... (your remote_write section for Grafana Cloud is here)
```

Key Changes:

job_name: We use a general name like pico-sensors since this job now covers multiple devices.

static_configs: This is now a list. Each item in the list (marked by a -) is a separate target configuration.

targets: Each entry has the IP address of one of your Pico devices. Make sure each Pico has a unique, static IP address on your network.

labels: This is the most important part. We add a location label to each target. This tag will be attached to every metric scraped from that device, allowing you to tell them apart. You can name this label anything you want (e.g., device, unit, instance).

## How to Use Labels in Grafana Cloud 📊
After you restart the agent with this new configuration, the location label becomes available in Grafana. This allows you to write very specific queries.

In Grafana's Explore view or in a dashboard panel, you can now query your data like this:

To see only the refrigerator temperature:

```
pico_onboard_temperature_celsius{location="refrigerator"}
```
To see only the freezer temperature:

```
pico_onboard_temperature_celsius{location="freezer"}
```

To see both on the same graph:
If you just query pico_onboard_temperature_celsius, Grafana is smart enough to show two separate lines on the graph. The legend will automatically use the labels to name them, for example: pico_onboard_temperature_celsius {location="refrigerator"} and pico_onboard_temperature_celsius {location="freezer"}.
