import time
import ujson
from machine import Pin
import network
import urequests
from config import TARGET_USER_ID, DISCORD_WEBHOOK_URL, WIFI_lockin

# GPIO pin for the button (e.g., D2/GPIO 2)
# Using PULL_UP means the button is wired between the pin and GND.
button0 = Pin(2, Pin.IN, Pin.PULL_UP)
button1 = Pin(13, Pin.IN, Pin.PULL_UP)

# Define the new LED Pin (GPIO 14) and set it as an OUTPUT
LED_PIN = 14 
led = Pin(LED_PIN, Pin.OUT)

# Debounce time in milliseconds
DEBOUNCE_DELAY_MS = 300 
last_press_time = 0

# --- Function to Connect to WiFi ---
def connect_wifi(ssid, password):
    """Connects the ESP32 to the specified WiFi network."""
    print(f"Connecting to {ssid}...") 
    wlan = network.WLAN(network.STA_IF)
    wlan.active(False)
    time.sleep_ms(1000)
    wlan.active(True)
    wlan.connect(ssid, password)
    
    # Wait for connection (approx 5 seconds timeout per network)
    for _ in range(10): # Checked 10 times with shorter sleep for responsiveness
        if wlan.isconnected():
            break
        led.value(1)
        time.sleep_ms(250)
        led.value(0)
        time.sleep_ms(250)

    if wlan.isconnected():
        print('\nWiFi connected! IP address:', wlan.ifconfig()[0])
        # Rapid blink to signal success
        for _ in range(3):
            led.value(1)
            time.sleep_ms(100)
            led.value(0)
            time.sleep_ms(100)
        return True
    
    print("Attempt failed")
    return False

# --- Function to Send Discord Message ---
def send_discord_message(button_index):
    """Constructs and sends the POST request to the Discord Webhook."""
    print("Attempting to send message...")
    led.value(1)
    time.sleep_ms(500)
    led.value(0)
    
    # Message content and payload setup...
    # Ensure TARGET_USER_ID is a list in your config
    message = "Ahoj <@" + TARGET_USER_ID[button_index] + ">! Potrebujou te v kuchyni!"
    payload = ujson.dumps({"content": message})
    headers = {'Content-Type': 'application/json'}
    
    try:
        # Send the HTTP request
        response = urequests.post(DISCORD_WEBHOOK_URL, headers=headers, data=payload)
        
        if response.status_code == 204:
            print("Successfully sent message to Discord.")
            for _ in range(3):
                led.value(1)
                time.sleep_ms(200)
                led.value(0)
                time.sleep_ms(200) 
        else:
            print(f"Error sending message. Status Code: {response.status_code}")
            # response.text might not always exist on microcontroller depending on library version
            # print("Discord Error Response:", response.text) 
            
        response.close()
        
    except Exception as e:
        print("An error occurred during the HTTP request:", e)
        
    finally:
        # Visual feedback cleanup
        time.sleep_ms(500) 
        led.value(0)

# --- Main Loop ---

wifi_connected = False

# Keep looping until we are connected
while not wifi_connected:
    for login_data in WIFI_lockin:
        # Try to connect to the current network in the list
        if connect_wifi(login_data[0], login_data[1]):
            wifi_connected = True
            break # Exit the for-loop immediately if connected
    
    if not wifi_connected:
        print("All networks failed. Retrying list in 3 seconds...")
        time.sleep(3)

# If we are here, we are connected
print("Starting button monitoring loop...")

while True:
    current_time = time.ticks_ms()
    
    # Check Button 0
    if button0.value() == 0:
        if time.ticks_diff(current_time, last_press_time) > DEBOUNCE_DELAY_MS:
            send_discord_message(0)
            last_press_time = current_time 
            
    # Check Button 1
    if button1.value() == 0:
        if time.ticks_diff(current_time, last_press_time) > DEBOUNCE_DELAY_MS:
            send_discord_message(1)
            last_press_time = current_time 
            
    time.sleep_ms(50) # Small delay to reduce CPU load
