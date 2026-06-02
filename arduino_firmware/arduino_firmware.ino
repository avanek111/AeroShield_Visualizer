#include <Arduino.h>
#include <math.h>

void setup() {
  // Initialize serial communication at 115200 bits per second
  Serial.begin(115200);
}

void loop() {
  // Generate a mock sine wave value between 0 and 100 for hardware testing
  float timeSec = millis() / 1000.0;
  float mockValue = 50.0 + (sin(timeSec) * 50.0);
  
  // Print the value followed by a newline (\r\n)
  Serial.println(mockValue);
  
  // Wait 5 milliseconds before next reading (simulates our 5ms sample rate)
  delay(5);
}