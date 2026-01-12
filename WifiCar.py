from machine import Pin, PWM
import time
import network
import socket
import rp2
import sys

# -----------------------
# LED
# -----------------------
pico_led = Pin("LED", Pin.OUT)

# -----------------------
# WiFi credentials
# -----------------------
ssid = "WifiName"
password = "Password"

# -----------------------
# Motor pin setup
# -----------------------
# Left motor
L_IN1 = Pin(14, Pin.OUT)
L_IN2 = Pin(13, Pin.OUT)
L_ENA = PWM(Pin(15))

# Right motor (example pins, change if needed)
R_IN1 = Pin(10, Pin.OUT)
R_IN2 = Pin(11, Pin.OUT)
R_ENB = PWM(Pin(12))

# PWM frequency
L_ENA.freq(5000)
R_ENB.freq(5000)

# -----------------------
# Motor control functions
# -----------------------
def drive_motor(in1, in2, pwm, value):
    if value == 0:
        pwm.duty_u16(0)
        in1.value(0)
        in2.value(0)
        return
    
    direction = (value > 0)
    speed = min(abs(value), 255)
    duty = int(speed * 65535 / 255)
    pwm.duty_u16(duty)

    if direction:
        in1.value(1)
        in2.value(0)
    else:
        in1.value(0)
        in2.value(1)

def set_motors(left, right):
    print("Left motor:", left)
    print("Right motor:", right)
    print("--------------------")

    # Uncomment when ready to actually move motors
    drive_motor(L_IN1, L_IN2, L_ENA, left)
    # drive_motor(R_IN1, R_IN2, R_ENB, right)

# -----------------------
# WiFi connect
# -----------------------
def connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(ssid, password)

    while not wlan.isconnected():
        if rp2.bootsel_button():
            sys.exit()
        pico_led.toggle()
        time.sleep(0.5)

    ip = wlan.ifconfig()[0]
    print("Connected on", ip)
    pico_led.on()
    return ip

# -----------------------
# Socket setup
# -----------------------
def open_socket(ip):
    s = socket.socket()
    s.bind((ip, 80))
    s.listen(1)
    return s

# -----------------------
# URL parsing
# -----------------------
def parse_query(path):
    params = {}
    if "?" not in path:
        return params

    for pair in path.split("?")[1].split("&"):
        try:
            k, v = pair.split("=")
            params[k] = int(v)
        except:
            pass
    return params

# -----------------------
# Webpage
# -----------------------
def webpage():
    return """
<!DOCTYPE html>
<html>
<head>
<title>Pico W Robot Control</title>
<style>
body {
    text-align: center;
    font-family: Arial;
}
.container {
    display: flex;
    justify-content: center;
    gap: 60px;
}
.slider-box {
    display: flex;
    flex-direction: column;
    align-items: center;
}
input[type=range] {
    writing-mode: bt-lr;
    -webkit-appearance: slider-vertical;
    width: 30px;
    height: 300px;
}
</style>
</head>

<body>
<h2>Robot Drive</h2>

<div class="container">
    <div class="slider-box">
        <p>Left</p>
        <input type="range" min="-255" max="255" value="0" id="left">
        <p><span id="lval">0</span></p>
    </div>

    <div class="slider-box">
        <p>Right</p>
        <input type="range" min="-255" max="255" value="0" id="right">
        <p><span id="rval">0</span></p>
    </div>
</div>

<script>
const left = document.getElementById("left");
const right = document.getElementById("right");
const lval = document.getElementById("lval");
const rval = document.getElementById("rval");

function send() {
    lval.innerHTML = left.value;
    rval.innerHTML = right.value;
    fetch(`/move?l=${left.value}&r=${right.value}`);
}

left.oninput = send;
right.oninput = send;
</script>

</body>
</html>
"""

# -----------------------
# Web server
# -----------------------
def serve(s):
    while True:
        client, addr = s.accept()
        request = client.recv(1024).decode()

        try:
            path = request.split(" ")[1]
        except:
            path = "/"

        if path.startswith("/move"):
            params = parse_query(path)
            if "l" in params and "r" in params:
                set_motors(params["l"], params["r"])

        client.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n")
        client.send(webpage())
        client.close()

# -----------------------
# Main
# -----------------------
ip = connect()
sock = open_socket(ip)
serve(sock)
