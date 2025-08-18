#include <Print.h>
#include <DHT20.h>
#include <time.h>
#include <Wire.h>
DHT20 dht;

void setup() {

  Serial.begin(115200);
  Wire.begin();
  dht.begin();
  Serial.setTimeout(10);
  pinMode(4, INPUT);
}

void loop() {

  float temperature = dht.getTemperature();
  float humidity = dht.getHumidity();
  bool check = dht.isConnected();
  dht.read();

  

  if (Serial.available() > 0) {
    String input = Serial.readString();
    input.trim();

    if (input == "GetTemp") {
      Serial.println(temperature);
    }
    if (input == "GetHumid") {
      Serial.println(humidity);
    }
    if (input == "GetLeak") {
      Serial.println(digitalRead(4));
    }
    if (input == "GetDoor") {
      Serial.println(digitalRead(8));
    }
    
    if (input == "CheckCalibrate") {
      if (check == false) {
        dht.begin();
        Serial.println("0");
      }

      if (check == true) {
        Serial.println("1");
      }

    }

  }
      
}
