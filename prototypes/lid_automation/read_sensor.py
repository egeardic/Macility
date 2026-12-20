import time
from pybooklid import LidSensor

print("MacBook Lid Angle Monitor")
print("Stop: CTRL+C\n")

try:
    with LidSensor() as sensor:
        while True:
            angle = sensor.read_angle()

            if angle is not None:
                print(f"Current angle: {angle:.1f}°")
            else:
                print("Sensor reading unavailable")

            time.sleep(1)

except KeyboardInterrupt:
    print("\nSensor monitor stopped.")
except Exception as error:
    print(f"\nSensor error: {error}")
