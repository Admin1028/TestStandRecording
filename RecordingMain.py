import json
import serial
import datetime
import time
import subprocess
import sys
import psycopg2
import threading
from nicegui import ui

####################################################################################################################################################
#############################  MAIN Section  #######################################################################################################
####################################################################################################################################################

#Creates Record Thread
recording_thread = None
stop_event = threading.Event()

#defines Run and Wait function
def run_and_wait(path):

    try:
        result = subprocess.run([sys.executable, path],
                                capture_output=True,
                                text=True,
                                check=True)

        print("Program executed successfully")
        return result.returncode

    except subprocess.CalledProcessError as e:
        raise Exception("Repeatedly given errors from arduino, check board and sensor")

#Defines send/receive function
def arduino_send_receive(ser, send):
    send = str(send)
    send = send.encode('utf-8')
    ser.write(send)
    received = ser.readline()
    if len(received) > 0:
        received = received.decode('utf-8').strip()
        return str(received)
    return None

#Defines start and stop for recording
def start_recording():
    global recording_thread
    stop_event.clear()
    recording_thread = threading.Thread(target=sensor_recording)
    recording_thread.daemon = True
    recording_thread.start()
    status_label.text = 'Status: Recording'
    start_button.disable()
    stop_button.enable()

def stop_recording():
    global recording_thread
    if recording_thread and recording_thread.is_alive():
        stop_event.set()
        recording_thread.join(timeout=2)
        status_label.text = 'Status: Stopped'
    start_button.enable()
    stop_button.disable()

#Function for recording data to CSV and DB
def sensor_recording():
    #Runs Preflight
    run_and_wait("PreFlight.py")

    #Reads from JSON Config file
    with open("Config.json", 'r') as file:
        Config = json.load(file)
    with open("DB.json", 'r') as file:
        DB = json.load(file)

    #Checks JSON for CSV location
    path = Config['recording']['csv']

    #Sets up Serial connection
    ser = serial.Serial((Config['recording']['connection']), (Config['recording']['baud']), dsrdtr=True, timeout=1)

    #creates global variables
    global ReadErrors, AmbientTemperature, Humidity, Leak, Door, Dewpoint
    ReadErrors = 0



    #Update loop
    Recording = True
    while Recording and not stop_event.is_set():

        #Recieves Temperatue and Humidity data
        AmbientTemperature = (arduino_send_receive(ser, "GetAmbTemp"))
        Humidity = (arduino_send_receive(ser,"GetHumid"))
        Leak = (arduino_send_receive(ser, "GetLeak"))
        Door = (arduino_send_receive(ser, "GetDoor"))
        


        #Placeholder for Stuff
        global LeakCheck, DoorCheck
        LeakCheck = False
        DoorCheck = True


        #Check if Leak Circuit is closed on pin 4 by default
        #Leak
        if Leak is not None:
            if Leak == "1":
                Leak = "Leak Detected"
            else:
                Leak = "No Leak Detected"

        #Checks if Door Circuit is open on pin 8 by default
        if Door is not None:
            if Door == "0":
                Door = "Door Opened"
            else:
                Door = "Door Closed"

        else:
            pass


        #Checks for abnormal Temperature, Humidity, Dewpoint
        if AmbientTemperature is not None and Humidity is not None:
            #adds to CSV
            now = datetime.datetime.now()
            CurrentTime = now.strftime("%d:%H:%M:%S")
            open(str(path), "a").write(str(CurrentTime) + "," + (Config['sensor1']['location']) + "," + (Config['sensor1']['uid']) + "," + (Config['sensor1']['name']) + "," + str(AmbientTemperature) + "," + str(Humidity) + "," + (Config['sensor2']['uid']) + "," + (Config['sensor2']['name']) + "," + str(Door) + "," + (Config['sensor3']['uid']) + "," + (Config['sensor3']['name']) + "," + str(Leak) + "\n")
            time.sleep(10)
            ReadErrors = 0
            #checks for abnormalities
            Dewpoint = (float(AmbientTemperature) - ((100-float(Humidity))/5))
            if (abs(Dewpoint-float(AmbientTemperature))) < 2:
                print("Dewpoint too close to current temperature, condensation may occur")
            if float(AmbientTemperature) > float(Config['abnormals']['temphigh']):
                print("Abnormal temperature too high, may cause damage to detector or incorrect readings")
            if float(AmbientTemperature) < float(Config['abnormals']['templow']):
                print("abnormal temperature too low, may cause damage to detector or incorrect readings")
            if float(Humidity) > float(Config['abnormals']['humidhigh']):
                print("Abnormal humidity too high, temperature control may be slower")

        #makes sure recording doesn't continue if not getting data for too long
        if Humidity or AmbientTemperature is None:
            ReadErrors += 1
        # restarts and retests arduino and sensor if None readings persist
            if ReadErrors >= 5:
                ser.close()
                print("Too many readings returned as none")
                run_and_wait("PreFlight.py")
                ReadErrors = 0
                print("recovered from errors ")
                ser = serial.Serial((Config['recording']['connection']), (Config['recording']['baud']), dsrdtr=True, timeout=1)

####################################################################################################################################################
#############################  DB Section  #########################################################################################################
####################################################################################################################################################
#Change to whatever db recording system is being used
'''
        conn = psycopg2.connect(
            dbname=(DB['recording']['dbmane']),
            user=(DB['recording']['user']),
            password=(DB['recording']['password']),
            host=(DB['recording']['host']),
            port=(DB['recording']['port'])
        )
        cursor = conn.cursor()
    
        # Sets up query insert
        INSERT_QUERY = """
                       INSERT INTO sensor (time, uid, name, location, temp, humidity, door, leak)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       """
    
        #inserts gathered data into DB
        cursor.execute(INSERT_QUERY, (now, Config['sensor1']['uid'], Config['sensor1']['name'], Config['sensor1']['location'], AmbientTemperature, Humidity, Door, Leak))
        conn.commit()
'''
####################################################################################################################################################
#############################  GUI Section  ########################################################################################################
####################################################################################################################################################

#Defines functions to update GUI
def update_temperature_display():
    try:
        if 'Temperature' in globals() and AmbientTemperature is not None:
            temp_label.text = f'Temperature: {AmbientTemperature}°C'
        else:
            temp_label.text = 'Temperature: --°C'
    except:
        temp_label.text = 'Temperature: --°C'
def update_humidity_display():
    try:
        if 'Humidity' in globals() and Humidity is not None:
            humid_label.text = f'Humidity: {Humidity}%'
        else:
            humid_label.text = 'Humidity: --%'
    except:
        humid_label.text = 'Humidity: --%'
def update_dewpoint_display():
    try:
        if 'Dewpoint' in globals() and Dewpoint is not None:
            dew_label.text = f'Dewpoint: {"%.2f" % Dewpoint}°C'
        else:
            dew_label.text = 'Dewpoint: --°C'
    except:
        dew_label.text = 'Dewpoint: --°C'
def update_door_display():
    try:
        if 'Door' in globals() and Door is not None:
            door_label.text = f'{Door}'
    except:
        door_label.text = 'Error'
def update_leak_display():
    try:
        if 'Leak' in globals() and Leak is not None:
            leak_label.text = f'{Leak}'
    except:
        leak_label.text = 'Error'

#Makes GUI Page
with ui.row().classes('w-full gap-4 justify-center'):

    #Program Control Card
    with ui.card().classes('w-64 h-64'):  # Added fixed height
        ui.label('Sensor Recording Control').classes('text-h6 text-center mb-4')
        status_label = ui.label('Status: Stopped').classes('text-center mb-4')

        with ui.column().classes(
                'w-full gap-2 flex-1 justify-end'):
            start_button = ui.button('Start Recording', on_click=start_recording).classes('bg-green text-white w-full')
            stop_button = ui.button('Stop Recording', on_click=stop_recording).classes('bg-green text-white w-full')
            stop_button.disable()

    #Data Display Card
    with ui.card().classes('w-64 h-64'):
        ui.label('Sensor Data').classes('text-h6 text-center mb-4')

        with ui.column().classes('w-full flex-1 justify-center gap-2'):
            temp_label = ui.label('Temperature?').classes('text-center')
            humid_label = ui.label('Humidity?').classes('text-center')
            dew_label = ui.label('Dewpoint?').classes('text-center')
            door_label = ui.label('Door?').classes('text-center')
            leak_label = ui.label('Leak?').classes('text-center')

#Updates GUI
ui.timer(2.0, update_temperature_display)
ui.timer(2.0, update_humidity_display)
ui.timer(2.0, update_dewpoint_display)
ui.timer(2.0, update_door_display)
ui.timer(2.0, update_leak_display)

#Opens Main GUI
ui.run()
