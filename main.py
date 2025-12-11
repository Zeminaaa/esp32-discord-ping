import time
import ujson
from machine import Pin
import network
import urequests
from config import TARGET_USER_ID, DISCORD_WEBHOOK_URL, WIFI_lockin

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
    print(ssid, password) 
    wlan = network.WLAN(network.STA_IF)
    print(wlan.status())
    wlan.active(False)
    time.sleep_ms(1000)
    wlan.active(True)
    wlan.connect(ssid, password)
    for _ in range(5):
        led.value(1)
        time.sleep_ms(500)
        led.value(0)
        time.sleep_ms(500)

    if wlan.isconnected():
        print('\nWiFi connected! IP address:', wlan.ifconfig()[0])
        for _ in range(3):
            led.value(1)
            time.sleep_ms(250)
            led.value(0)
            time.sleep_ms(250)
        return True
    
    print("Attempt failed")
    return False

# --- Function to Send Discord Message ---
def send_discord_message(button):
    """Constructs and sends the POST request to the Discord Webhook."""
    print("Attempting to send message...")
    led.value(1)
    time.sleep_ms(500)
    led.value(0)
    
    # Message content and payload setup...
    message = "Ahoj <@" + TARGET_USER_ID[button] + ">! Potrebujou te v kuchyni!"
    payload = ujson.dumps({"content": message})
    headers = {'Content-Type': 'application/json'}
    
    try:
        # 1. Turn LED ON
        
        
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
            print("Discord Error Response (if available):", response.text)
            
        response.close()
        
    except Exception as e:
        print("An error occurred during the HTTP request:", e)
        
    finally:
        # 2. Keep LED ON for half a second for visual feedback
        time.sleep_ms(500) 
        
        # 3. Turn LED OFF
        led.value(0)

# --- Main Loop ---
for login_data in WIFI_lockin:
    if connect_wifi(login_data[0], login_data[1]):
        print("Starting button monitoring loop...")
        while True:
            # Check if the button is pressed (LOW when pressed due to PULL_UP)
            if button0.value() == 0:
                current_time = time.ticks_ms()
                button=0
                
                if time.ticks_diff(current_time, last_press_time) > DEBOUNCE_DELAY_MS:
                    send_discord_message(button)
                    last_press_time = current_time # Update the last press time
                    
            if button1.value() == 0:
                current_time = time.ticks_ms()
                button=1
                
                # Check for debounce delay
                if time.ticks_diff(current_time, last_press_time) > DEBOUNCE_DELAY_MS:
                    send_discord_message(button)
                    last_press_time = current_time # Update the last press time
            
            time.sleep_ms(10)
    else:
        print("Failed to connect to WiFi")