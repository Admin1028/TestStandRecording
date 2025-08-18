import serial
import json
from pathlib import Path
import time

#Reads from JSON Config file
with open("Config.json", 'r') as file:
    Config = json.load(file)
path = Config['recording']['csv']
#Sets up Serial connection
ser = serial.Serial((Config['recording']['connection']), (Config['recording']['baud']), dsrdtr=False,  timeout=1)

#Creates recording file if not already made
RecordFile = Path(str(path))
if RecordFile.is_file():
    recordFile = open(RecordFile, 'a')
else:
    with open(str(path), "a") as f:
        f.write("Timestamp, Location, UID, Name, Temperature, Humidity, UID, Name, Check, UID, Name, Check \n")

#Defines send/receive function
def arduino_send_receive(send):
    send = str(send)
    send = send.encode('utf-8')
    ser.write(send)
    received = ser.readline()
    if len(received) > 0:
        received = received.decode('utf-8').strip()
        return received
    return None

#tries for data up to five times, returns error if data doesn't come
tries = 0
TryAgain = True
while TryAgain:

    if tries >= 5:
        raise Exception("Too many tries")
    tries += 1

    #asks arduino to check of sensor is calibrated
    Calibrated = arduino_send_receive("CheckCalibrate")
    print(Calibrated)
    if Calibrated == "1":
        print("Sensor calibrated")
        time.sleep(1)
        TryAgain = False
    else:
        print("Sensor uncalibrated")
        TryAgain = True
        time.sleep(1)
