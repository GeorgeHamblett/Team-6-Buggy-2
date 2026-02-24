#!/usr/bin/env python3
"""Wheel orientation GUI for Team 6 buggy.

This tool provides a simple Tkinter interface to set steering orientation
and send it over a serial link to the PIC16F18326 controller.

Protocol:
    STEER:<angle_deg>\n
Examples:
    STEER:0
    STEER:-35
    STEER:60
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass

try:
    import serial
    from serial.tools import list_ports
except ImportError:  # pragma: no cover
    serial = None
    list_ports = None


SERVO_CENTRE = 469
SERVO_MIN = 350
SERVO_MAX = 590
ANGLE_MIN = -90
ANGLE_MAX = 90


@dataclass
class SerialConfig:
    port: str = ""
    baudrate: int = 115200


class WheelOrientationGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("EEE2008 Buggy Wheel Orientation Controller")
        self.root.geometry("560x320")
        self.root.resizable(False, False)

        self.serial_cfg = SerialConfig()
        self.connection = None

        self.angle_var = tk.IntVar(value=0)
        self.port_var = tk.StringVar(value="")
        self.baud_var = tk.StringVar(value=str(self.serial_cfg.baudrate))
        self.status_var = tk.StringVar(value="Disconnected")
        self.packet_var = tk.StringVar(value="STEER:0")
        self.servo_value_var = tk.StringVar(value=f"Servo duty: {SERVO_CENTRE}")

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="both", expand=True)

        conn = ttk.LabelFrame(frame, text="Serial Connection", padding=12)
        conn.pack(fill="x")

        ttk.Label(conn, text="Port").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.port_combo = ttk.Combobox(conn, textvariable=self.port_var, state="readonly", width=18)
        self.port_combo.grid(row=0, column=1, padx=(0, 8))

        ttk.Button(conn, text="Refresh", command=self._refresh_ports).grid(row=0, column=2, padx=(0, 8))

        ttk.Label(conn, text="Baud").grid(row=0, column=3, sticky="w", padx=(8, 8))
        ttk.Entry(conn, textvariable=self.baud_var, width=10).grid(row=0, column=4, padx=(0, 8))

        self.connect_btn = ttk.Button(conn, text="Connect", command=self._toggle_connection)
        self.connect_btn.grid(row=0, column=5, padx=(8, 0))

        ttk.Label(conn, textvariable=self.status_var).grid(row=1, column=0, columnspan=6, sticky="w", pady=(8, 0))

        steer = ttk.LabelFrame(frame, text="Wheel Orientation", padding=12)
        steer.pack(fill="x", pady=(14, 0))

        self.slider = ttk.Scale(
            steer,
            from_=ANGLE_MIN,
            to=ANGLE_MAX,
            orient="horizontal",
            command=self._on_slider,
        )
        self.slider.set(0)
        self.slider.pack(fill="x")

        row = ttk.Frame(steer)
        row.pack(fill="x", pady=(12, 0))

        ttk.Label(row, text="Angle (deg):").pack(side="left")
        self.angle_spin = ttk.Spinbox(
            row,
            from_=ANGLE_MIN,
            to=ANGLE_MAX,
            textvariable=self.angle_var,
            width=8,
            command=self._on_spinbox,
        )
        self.angle_spin.pack(side="left", padx=(8, 14))

        ttk.Button(row, text="Send", command=self.send_angle).pack(side="left")
        ttk.Button(row, text="Center", command=self.center_wheel).pack(side="left", padx=(10, 0))

        info = ttk.LabelFrame(frame, text="Current Command", padding=12)
        info.pack(fill="x", pady=(14, 0))

        ttk.Label(info, textvariable=self.packet_var).pack(anchor="w")
        ttk.Label(info, textvariable=self.servo_value_var).pack(anchor="w", pady=(6, 0))

    def _refresh_ports(self) -> None:
        if list_ports is None:
            self.port_combo["values"] = []
            self.status_var.set("pyserial not installed. Install with: pip install pyserial")
            return

        ports = [p.device for p in list_ports.comports()]
        self.port_combo["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])

    def _toggle_connection(self) -> None:
        if self.connection and self.connection.is_open:
            self.connection.close()
            self.connection = None
            self.connect_btn.config(text="Connect")
            self.status_var.set("Disconnected")
            return

        if serial is None:
            messagebox.showerror("Missing dependency", "pyserial is required. Run: pip install pyserial")
            return

        port = self.port_var.get().strip()
        if not port:
            messagebox.showwarning("Port required", "Select a serial port first.")
            return

        try:
            baud = int(self.baud_var.get().strip())
            self.connection = serial.Serial(port=port, baudrate=baud, timeout=0.2)
            self.connect_btn.config(text="Disconnect")
            self.status_var.set(f"Connected: {port} @ {baud}")
        except Exception as exc:
            self.connection = None
            messagebox.showerror("Connection failed", str(exc))
            self.status_var.set("Connection failed")

    def _on_slider(self, value: str) -> None:
        angle = int(round(float(value)))
        self.angle_var.set(angle)
        self._update_command_preview()

    def _on_spinbox(self) -> None:
        angle = self._sanitize_angle(self.angle_var.get())
        self.slider.set(angle)
        self._update_command_preview()

    def _sanitize_angle(self, angle: int) -> int:
        return max(ANGLE_MIN, min(ANGLE_MAX, int(angle)))

    def _angle_to_servo_duty(self, angle: int) -> int:
        angle = self._sanitize_angle(angle)
        ratio = (angle - ANGLE_MIN) / (ANGLE_MAX - ANGLE_MIN)
        duty = round(SERVO_MIN + ratio * (SERVO_MAX - SERVO_MIN))
        return max(SERVO_MIN, min(SERVO_MAX, duty))

    def _update_command_preview(self) -> None:
        angle = self._sanitize_angle(self.angle_var.get())
        self.packet_var.set(f"STEER:{angle}")
        self.servo_value_var.set(f"Servo duty: {self._angle_to_servo_duty(angle)}")

    def center_wheel(self) -> None:
        self.angle_var.set(0)
        self.slider.set(0)
        self.send_angle()

    def send_angle(self) -> None:
        angle = self._sanitize_angle(self.angle_var.get())
        self.angle_var.set(angle)
        self.slider.set(angle)
        self._update_command_preview()

        if not self.connection or not self.connection.is_open:
            self.status_var.set("Not connected (preview only)")
            return

        packet = f"STEER:{angle}\n".encode("ascii")
        try:
            self.connection.write(packet)
            self.status_var.set(f"Sent: STEER:{angle}")
        except Exception as exc:
            self.status_var.set(f"Send error: {exc}")


def main() -> None:
    root = tk.Tk()
    app = WheelOrientationGUI(root)
    app._update_command_preview()
    root.mainloop()


if __name__ == "__main__":
    main()
