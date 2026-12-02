/*
This code is provided as a basic starting point
*/

#include <MicroLab.h>

#define LED 6

void setup() {
  pinMode(LED, OUTPUT);
  
  MicroLab.beginDebugSerial(115200); // Required for serial out
  MicroLab.begin(); // Required
}

void loop() {
  MicroLab.doBackgroundTasks(); // Required
  
  digitalWrite(LED, HIGH);
  MicroLab.delay(600); // For any delays greater than 10ms, use MicroLab.delay()
  digitalWrite(LED, LOW);
  MicroLab.delay(200);
}

// Did you update your identity.h?
