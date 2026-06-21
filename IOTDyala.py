from gpiozero import PWMLED, DigitalOutputDevice, DigitalInputDevice, AngularServo
from time import sleep, time
from datetime import datetime
import board
import adafruit_dht
import urllib.request
import paho.mqtt.client as mqtt
 
 
 
# --------------------------------
# PIN CONFIGURATION - BCM NUMBERING
# --------------------------------
 
 
LED_PIN = 25
SERVO_PIN = 13
DHT_PIN = board.D4
 
 
ROW_PINS = [5, 6, 16, 20]
COL_PINS = [21, 26, 19, 12]
 
 
 
# --------------------------------
# THINGSPEAK HTTP CONFIGURATION
# DHT11 upload using API key and URL
# --------------------------------
 
 
THINGSPEAK_API_KEY = "LECMT0K839F3BIOM"
THINGSPEAK_URL = "https://api.thingspeak.com/update"
 
 
 
# --------------------------------
# MQTT CONFIGURATION 1 - SAFE MODE
# Network-wide safe mode command
# --------------------------------
 
 
SAFE_MQTT_BROKER = "broker.hivemq.com"
SAFE_MQTT_PORT = 1883
 
 
MQTT_SAFE_MODE_TOPIC = "htu/rama_smart_room/all/safe_mode"
SAFE_MODE_CODE = "*1999#"
 
 
entered_code = ""
safe_mqtt_started = False
 
 
 
# --------------------------------
# MQTT CONFIGURATION 2 - THINGSPEAK ENVIRONMENTAL DATA
# Subscribe to humidity from ThingSpeak field2
# --------------------------------
 
 
THINGSPEAK_MQTT_BROKER = "mqtt3.thingspeak.com"
THINGSPEAK_MQTT_PORT = 1883
 
 
CHANNEL_ID = "3385726"
 
 
THINGSPEAK_MQTT_CLIENT_ID = "ODAlIQIAPDkxIQ0pKAEiBjk"
THINGSPEAK_MQTT_USERNAME = "ODAlIQIAPDkxIQ0pKAEiBjk"
THINGSPEAK_MQTT_PASSWORD = "+MV7fXf7+F0xhL/KMroLrDJL"
 
 
MQTT_HUMIDITY_TOPIC = f"channels/{CHANNEL_ID}/subscribe/fields/field2"
 
 
HUMIDITY_THRESHOLD = 20
 
 
thingspeak_mqtt_started = False
thingspeak_mqtt_connected = False
humidity_subscribed = False
 
 
 
# --------------------------------
# LED SETUP
# --------------------------------
 
 
led = PWMLED(LED_PIN, frequency=1000)
 
 
 
# --------------------------------
# SERVO SETUP
# --------------------------------
 
 
servo = AngularServo(
    SERVO_PIN,
    min_angle=0,
    max_angle=180,
    min_pulse_width=0.0005,
    max_pulse_width=0.0025
)
 
 
vent_position = 0
 
 
 
# --------------------------------
# DHT11 SENSOR SETUP
# --------------------------------
 
 
dht_sensor = adafruit_dht.DHT11(DHT_PIN)
 
 
 
# --------------------------------
# KEYPAD SETUP
# --------------------------------
 
 
KEYS = [
    ["1", "2", "3", "A"],
    ["4", "5", "6", "B"],
    ["7", "8", "9", "C"],
    ["*", "0", "#", "D"]
]
 
 
rows = [DigitalOutputDevice(pin, initial_value=False) for pin in ROW_PINS]
cols = [DigitalInputDevice(pin, pull_up=False) for pin in COL_PINS]
 
 
 
# --------------------------------
# FUNCTION: CONTROL SERVO / VENT
# --------------------------------
 
 
def set_vent_angle(angle):
    global vent_position
 
 
    if angle < 0:
        angle = 0
 
 
    if angle > 90:
        angle = 90
 
 
    servo.angle = angle
    vent_position = angle
 
 
    if angle == 0:
        print("Vent CLOSED at 0 degrees")
    elif angle == 90:
        print("Vent OPEN at 90 degrees")
    else:
        print(f"Vent moved to {angle} degrees")
 
 
    sleep(0.4)
 
 
 
# --------------------------------
# FUNCTION: SAFE MODE
# --------------------------------
 
 
def safe_mode(source="local keypad"):
    """
    Safe Mode:
    - Turn OFF LED
    - Close vent to 0 degrees
    """
 
 
    print("--------------------------------")
    print(f"SAFE MODE ACTIVATED from {source}")
    print("Turning LED OFF")
    print("Closing vent to 0 degrees")
    print("--------------------------------")
 
 
    led.off()
    set_vent_angle(0)
 
 
    print("Safe mode completed: LED OFF and vent CLOSED")
 
 
 
# --------------------------------
# MQTT SAFE MODE CALLBACKS
# --------------------------------
 
 
def on_safe_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Safe Mode MQTT connected successfully")
 
 
        client.subscribe(MQTT_SAFE_MODE_TOPIC, qos=1)
 
 
        print(f"Subscribed to safe mode topic: {MQTT_SAFE_MODE_TOPIC}")
    else:
        print(f"Safe Mode MQTT connection failed. Return code: {rc}")
 
 
 
def on_safe_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8").strip()
 
 
    print("--------------------------------")
    print("Safe Mode MQTT message received")
    print(f"Topic: {msg.topic}")
    print(f"Payload: {payload}")
    print("--------------------------------")
 
 
    if msg.topic == MQTT_SAFE_MODE_TOPIC and payload == SAFE_MODE_CODE:
        safe_mode(source="MQTT received safe mode code")
    else:
        print("MQTT safe mode message ignored")
 
 
 
def on_safe_publish(client, userdata, mid):
    print(f"Safe Mode MQTT message published successfully. Message ID: {mid}")
 
 
 
safe_mqtt_client = mqtt.Client()
safe_mqtt_client.on_connect = on_safe_connect
safe_mqtt_client.on_message = on_safe_message
safe_mqtt_client.on_publish = on_safe_publish
 
 
 
def start_safe_mqtt():
    """
    Starts MQTT for network-wide safe mode.
    This allows the room to receive *1999# over MQTT.
    """
 
 
    global safe_mqtt_started
 
 
    if safe_mqtt_started:
        return True
 
 
    try:
        print("Connecting to Safe Mode MQTT broker...")
 
 
        safe_mqtt_client.connect(SAFE_MQTT_BROKER, SAFE_MQTT_PORT, 60)
        safe_mqtt_client.loop_start()
 
 
        safe_mqtt_started = True
 
 
        sleep(1)
 
 
        print("Safe Mode MQTT started in background")
        return True
 
 
    except Exception as error:
        print("Could not start Safe Mode MQTT")
        print(f"Error details: {error}")
        return False
 
 
 
def publish_safe_mode():
    """
    Publishes *1999# to the safe mode MQTT topic.
    Other rooms subscribed to this topic can receive the code.
    """
 
 
    if not safe_mqtt_started:
        if not start_safe_mqtt():
            print("Safe mode MQTT publish cancelled")
            return
 
 
    try:
        print("Publishing universal safe mode code over MQTT...")
 
 
        result = safe_mqtt_client.publish(
            MQTT_SAFE_MODE_TOPIC,
            SAFE_MODE_CODE,
            qos=1
        )
 
 
        timestamp = datetime.now().isoformat(timespec="seconds")
 
 
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"{timestamp} | Safe mode code published")
            print(f"Topic: {MQTT_SAFE_MODE_TOPIC}")
            print(f"Payload: {SAFE_MODE_CODE}")
        else:
            print(f"{timestamp} | Safe mode publish failed")
 
 
    except Exception as error:
        print("Safe mode MQTT publish error")
        print(f"Error details: {error}")
 
 
 
# --------------------------------
# THINGSPEAK MQTT CALLBACKS
# --------------------------------
 
 
def on_thingspeak_connect(client, userdata, flags, rc):
    global thingspeak_mqtt_connected
 
 
    if rc == 0:
        thingspeak_mqtt_connected = True
        print("Connected to ThingSpeak MQTT broker successfully")
    else:
        thingspeak_mqtt_connected = False
        print(f"ThingSpeak MQTT connection failed. Return code: {rc}")
 
 
 
def on_thingspeak_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8").strip()
 
 
    print("--------------------------------")
    print("ThingSpeak MQTT humidity message received")
    print(f"Topic: {msg.topic}")
    print(f"Payload: {payload}")
    print("--------------------------------")
 
 
    try:
        received_humidity = float(payload)
 
 
        print(f"Received humidity from ThingSpeak: {received_humidity}%")
 
 
        if received_humidity > HUMIDITY_THRESHOLD:
            led.value = 1.0
            print("Humidity is above threshold → LED ON")
 
 
        else:
            led.value = 0.0
            print("Humidity is below threshold → LED OFF")
 
 
    except ValueError:
        print("MQTT message ignored because humidity value is invalid")
 
 
 
thingspeak_mqtt_client = mqtt.Client(client_id=THINGSPEAK_MQTT_CLIENT_ID)
 
 
thingspeak_mqtt_client.username_pw_set(
    THINGSPEAK_MQTT_USERNAME,
    THINGSPEAK_MQTT_PASSWORD
)
 
 
thingspeak_mqtt_client.on_connect = on_thingspeak_connect
thingspeak_mqtt_client.on_message = on_thingspeak_message
 
 
 
def start_thingspeak_mqtt():
    """
    Connects to ThingSpeak MQTT broker.
    Returns True only if the connection is accepted successfully.
    """
 
 
    global thingspeak_mqtt_started
    global thingspeak_mqtt_connected
 
 
    if thingspeak_mqtt_started and thingspeak_mqtt_connected:
        return True
 
 
    try:
        print("Connecting to ThingSpeak MQTT broker...")
 
 
        thingspeak_mqtt_client.connect(
            THINGSPEAK_MQTT_BROKER,
            THINGSPEAK_MQTT_PORT,
            60
        )
 
 
        thingspeak_mqtt_client.loop_start()
 
 
        sleep(2)
 
 
        if thingspeak_mqtt_connected:
            thingspeak_mqtt_started = True
            print("ThingSpeak MQTT started in background")
            return True
 
 
        else:
            print("ThingSpeak MQTT did not connect successfully")
            return False
 
 
    except Exception as error:
        print("Could not start ThingSpeak MQTT")
        print(f"Error details: {error}")
        return False
 
 
 
def subscribe_to_humidity():
    """
    Pressing 5 subscribes to ThingSpeak field2 humidity updates.
    If subscription succeeds, the system enters safe mode first.
    """
 
 
    global humidity_subscribed
 
 
    if not start_thingspeak_mqtt():
        print("ThingSpeak MQTT subscribe cancelled because connection failed")
        return
 
 
    if not humidity_subscribed:
        result, mid = thingspeak_mqtt_client.subscribe(MQTT_HUMIDITY_TOPIC, qos=0)
 
 
        if result == mqtt.MQTT_ERR_SUCCESS:
            humidity_subscribed = True
 
 
            print(f"Subscribed to ThingSpeak humidity topic: {MQTT_HUMIDITY_TOPIC}")
            print("System is now listening for humidity values from ThingSpeak")
 
 
            safe_mode(source="key 5 MQTT environmental subscribe")
 
 
        else:
            print(f"Subscribe request failed. MQTT result code: {result}")
 
 
    else:
        print("Already subscribed to ThingSpeak humidity topic")
        safe_mode(source="key 5 MQTT environmental subscribe")
 
 
 
# --------------------------------
# FUNCTION: SCAN KEYPAD USING POLLING
# --------------------------------
 
 
def scan_keypad():
    for row_index, row in enumerate(rows):
        row.on()
        sleep(0.01)
 
 
        for col_index, col in enumerate(cols):
            if col.value == 1:
                key = KEYS[row_index][col_index]
 
 
                while col.value == 1:
                    sleep(0.02)
 
 
                row.off()
                sleep(0.05)
                return key
 
 
        row.off()
 
 
    return None
 
 
 
# --------------------------------
# FUNCTION: CHECK SAFE MODE CODE
# --------------------------------
 
 
def check_safe_mode_code(key):
    """
    User enters *1999# locally through the keypad.
 
 
    When full code is entered:
    1. Local safe mode is activated.
    2. The same code is published over MQTT for other rooms.
    """
 
 
    global entered_code
 
 
    if key == "*":
        entered_code = "*"
        print("Safe mode code entry started")
        return True
 
 
    if entered_code != "":
        entered_code = entered_code + key
        print(f"Entered code so far: {entered_code}")
 
 
        if entered_code == SAFE_MODE_CODE:
            safe_mode(source="local keypad universal code")
            publish_safe_mode()
            entered_code = ""
            return True
 
 
        if not SAFE_MODE_CODE.startswith(entered_code):
            print("Wrong safe mode code. Code entry reset.")
            entered_code = ""
            return True
 
 
        return True
 
 
    return False
 
 
 
# --------------------------------
# FUNCTION: LED FADE IN
# --------------------------------
 
 
def fade_led_in():
    print("LED fade in started: 0% to 100%")
 
 
    for duty in range(0, 101, 1):
        led.value = duty / 100.0
        print(f"LED duty cycle: {duty}%")
        sleep(0.03)
 
 
    print("LED fade in completed")
 
 
 
# --------------------------------
# FUNCTION: LED FADE OUT
# --------------------------------
 
 
def fade_led_out():
    print("LED fade out started: 100% to 0%")
 
 
    for duty in range(100, -1, -20):
        led.value = duty / 100.0
        print(f"LED duty cycle: {duty}%")
        sleep(0.4)
 
 
    print("LED fade out completed")
 
 
 
# --------------------------------
# FUNCTION: READ DHT11
# --------------------------------
 
 
def read_dht11():
    try:
        temperature = dht_sensor.temperature
        humidity = dht_sensor.humidity
 
 
        timestamp = datetime.now().isoformat(timespec="seconds")
 
 
        if temperature is not None and humidity is not None:
            print(
                f"{timestamp} | Temperature: {temperature:.1f}°C | Humidity: {humidity:.1f}%"
            )
            return temperature, humidity
 
 
        else:
            print(f"{timestamp} | Failed to read from DHT11")
            return None, None
 
 
    except RuntimeError as error:
        timestamp = datetime.now().isoformat(timespec="seconds")
        print(f"{timestamp} | DHT11 reading error: {error.args[0]}")
        return None, None
 
 
 
# --------------------------------
# FUNCTION: UPLOAD TO THINGSPEAK USING HTTP
# --------------------------------
 
 
def upload_to_thingspeak(temperature, humidity):
    """
    DHT11 upload using HTTP:
    field1 = temperature
    field2 = humidity
    """
 
 
    if temperature is None or humidity is None:
        print("Couldn't send data to ThingSpeak: invalid DHT11 reading")
        return
 
 
    try:
        url = (
            f"{THINGSPEAK_URL}"
            f"?api_key={THINGSPEAK_API_KEY}"
            f"&field1={temperature}"
            f"&field2={humidity}"
        )
 
 
        response = urllib.request.urlopen(url, timeout=10)
        response_text = response.read().decode("utf-8")
 
 
        timestamp = datetime.now().isoformat(timespec="seconds")
 
 
        if response_text != "0":
            print(f"{timestamp} | Data was sent successfully to ThingSpeak using HTTP")
        else:
            print(f"{timestamp} | Couldn't send data to ThingSpeak using HTTP")
 
 
    except Exception as error:
        timestamp = datetime.now().isoformat(timespec="seconds")
        print(f"{timestamp} | Couldn't send data to ThingSpeak using HTTP")
        print(f"Error details: {error}")
 
 
 
# --------------------------------
# FUNCTION: AUTOMATIC TEMPERATURE CONTROL
# --------------------------------
 
 
def automatic_temperature_control(temperature):
    if temperature is None:
        return
 
 
    if temperature > 28:
        if vent_position != 90:
            print("Temperature is above 28°C → automatic vent opening")
            set_vent_angle(90)
 
 
    elif temperature < 22:
        if vent_position != 0:
            print("Temperature is below 22°C → automatic vent closing")
            set_vent_angle(0)
 
 
 
# --------------------------------
# FUNCTION: HANDLE KEYPAD COMMANDS
# --------------------------------
 
 
def handle_key(key):
    print("Key pressed:", key)
 
 
    if check_safe_mode_code(key):
        return
 
 
    if key == "A":
        led.value = 1.0
        print("LED ON")
 
 
    elif key == "B":
        led.value = 0.0
        print("LED OFF")
 
 
    elif key == "0":
        print("Manual command: open vent")
        set_vent_angle(90)
 
 
    elif key == "1":
        print("Manual command: close vent")
        set_vent_angle(0)
 
 
    elif key == "5":
        print("Key 5 pressed: subscribe to ThingSpeak humidity field and enter safe mode")
        subscribe_to_humidity()
 
 
    elif key == "7":
        fade_led_in()
 
 
    elif key == "8":
        fade_led_out()
 
 
    else:
        print("No action assigned to this key")
 
 
 
# --------------------------------
# MAIN PROGRAM
# --------------------------------
 
 
print("Smart Study Room Unit Code Started")
 
 
print("A = LED ON")
print("B = LED OFF")
print("0 = Open vent to 90 degrees")
print("1 = Close vent to 0 degrees")
print("5 = Subscribe to ThingSpeak MQTT humidity field and enter safe mode")
print("7 = LED fade in from 0% to 100%")
print("8 = LED fade out from 100% to 0%")
print("*1999# = Safe Mode locally and publish over MQTT")
print("Received MQTT *1999# = Safe Mode from MQTT")
print("Temperature > 28°C = automatic vent open")
print("Temperature < 22°C = automatic vent close")
print("DHT11 upload to ThingSpeak is done using HTTP every 20 seconds")
print("MQTT humidity response starts after pressing 5")
print("Humidity > threshold = LED ON")
print("Humidity <= threshold = LED OFF")
print("Press Ctrl + C to stop")
 
 
 
# Safe initial state
 
 
led.off()
set_vent_angle(0)
 
 
 
# Start safe mode MQTT so this unit can receive *1999# over MQTT
 
 
start_safe_mqtt()
 
 
 
last_dht_read_time = 0
DHT_READ_INTERVAL = 2
 
 
last_upload_time = time()
UPLOAD_INTERVAL = 20
 
 
latest_temperature = None
latest_humidity = None
 
 
 
try:
    while True:
 
 
        key = scan_keypad()
 
 
        if key is not None:
            handle_key(key)
 
 
        current_time = time()
 
 
        if current_time - last_dht_read_time >= DHT_READ_INTERVAL:
            latest_temperature, latest_humidity = read_dht11()
            automatic_temperature_control(latest_temperature)
            last_dht_read_time = current_time
 
 
        if current_time - last_upload_time >= UPLOAD_INTERVAL:
            upload_to_thingspeak(latest_temperature, latest_humidity)
            last_upload_time = current_time
 
 
        sleep(0.05)
 
 
 
except KeyboardInterrupt:
    print("Program stopped by user")
 
 
 
finally:
    led.off()
    set_vent_angle(0)
 
 
    for row in rows:
        row.off()
 
 
    dht_sensor.exit()
 
 
    if safe_mqtt_started:
        safe_mqtt_client.loop_stop()
        safe_mqtt_client.disconnect()
 
 
    if thingspeak_mqtt_started:
        thingspeak_mqtt_client.loop_stop()
        thingspeak_mqtt_client.disconnect()
 
 
    print("System stopped safely: LED OFF, vent CLOSED, GPIO reset")