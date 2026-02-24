# Team-6-Buggy-2
EEE2008 Controller

## Wheel orientation GUI
A desktop Python GUI is provided in `wheel_orientation_gui.py` to control wheel steering orientation and send commands to the PIC over serial.

### Features
- Serial connect/disconnect with selectable COM/TTY port.
- Steering angle control from `-90` to `+90` degrees.
- `Send` and `Center` controls.
- Live preview of the serial command and mapped servo duty value.

### Protocol sent to firmware
The app sends one ASCII line per command:

```text
STEER:<angle>\n
```

Example:

```text
STEER:-25
```

### Run
```bash
python3 wheel_orientation_gui.py
```

If serial support is missing:
```bash
pip install pyserial
```
