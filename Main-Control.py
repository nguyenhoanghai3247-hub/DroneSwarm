# main_control.py

import sys
import ipaddress
from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QMainWindow

# Import các thành phần đã được tách ra
import config
from drone_comm import send, start_recv_thread
from drone_threads import (
    BatteryThread, CustomGoThread, FormationThread, 
    SimpleCommandThread, StopThread, TakeoffThread
)

class DroneGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("GUI-Control.ui", self)
        
        #Initialize variables and threads
        self.formation_thread = None
        self.stop_thread = None
        self.simple_cmd_thread = None
        self.battery_thread = None
        self.takeoff_thread = None
        self.custom_go_thread = None
        
        # Connecting events on UI
        self.setup_connections()

        self.Log.append("Ready control drone!")
        
        # Start socket listening thread and battery monitoring thread.
        start_recv_thread()
        self.start_battery_thread()


    def setup_connections(self):
       
        self.update_ip.clicked.connect(self.update_ips)
        self.thuchien.clicked.connect(self.custom_go_command)
        self.takeoff.clicked.connect(self.start_takeoff)
        self.stop.clicked.connect(self.stop_formation) # Nút Land
        
        # Simple Move 
        self.forward.clicked.connect(lambda: self.send_movement_command("forward 50"))
        self.backward.clicked.connect(lambda: self.send_movement_command("back 50"))
        self.left.clicked.connect(lambda: self.send_movement_command("left 50"))
        self.right.clicked.connect(lambda: self.send_movement_command("right 50"))
        self.up.clicked.connect(lambda: self.send_movement_command("up 50"))
        self.down.clicked.connect(lambda: self.send_movement_command("down 50"))
        
        # Formation
        self.Square_xy.clicked.connect(lambda: self.start_formation("Square_xy"))
        self.Line.clicked.connect(lambda: self.start_formation("line"))
        self.up_100.clicked.connect(lambda: self.start_formation("up_100"))

        # Flip
        self.flip_f.clicked.connect(lambda: self.send_flip_command("f"))
        self.flip_b.clicked.connect(lambda: self.send_flip_command("b"))
        self.flip_l.clicked.connect(lambda: self.send_flip_command("l"))
        self.flip_r.clicked.connect(lambda: self.send_flip_command("r"))

    # Start or restart the battery monitoring thread.
    def start_battery_thread(self):       
        if self.battery_thread:
            self.battery_thread.stop()
        self.battery_thread = BatteryThread()
        self.battery_thread.battery_signal.connect(self.update_battery_ui)
        self.battery_thread.start()

    # Check if there is any command thread running.    
    def is_thread_running(self):
        return (self.formation_thread and self.formation_thread.isRunning()) or \
               (self.stop_thread and self.stop_thread.isRunning()) or \
               (self.takeoff_thread and self.takeoff_thread.isRunning()) or \
               (self.custom_go_thread and self.custom_go_thread.isRunning()) or \
               (self.simple_cmd_thread and self.simple_cmd_thread.isRunning())

    def update_ips(self):
        config.TELLO_IPS.clear()
        IP_PREFIX = "172.20.10." # IP prefix for Tello drones
        
        mapping_suffix = {
            "tello02": self.ip_tello02.text(),
            "tello04": self.ip_tello04.text(),
            "tello06": self.ip_tello06.text(),
            "tello07": self.ip_tello07.text()
        }
        
        seen_ips = set()
        for name, suffix in mapping_suffix.items():
            if not suffix.strip():
                continue
            full_ip = IP_PREFIX + suffix.strip()
            try:
                ipaddress.ip_address(full_ip)
                if full_ip in seen_ips:
                    self.Log.append(f"IP {full_ip} is duplicated! SKIP {name}.")
                    continue
                seen_ips.add(full_ip)
                config.TELLO_IPS[name] = full_ip
            except ValueError:
                self.Log.append(f"Invalid IP '{suffix}' !. SKIP {name}.")
        
        if not config.TELLO_IPS:
            self.Log.append("No valid IP entered!")
        else: 
            config.IP_TO_NAME = {v: k for k, v in config.TELLO_IPS.items()}
            self.Log.append(f"Update list of drone: {config.TELLO_IPS}")

        for ip in config.TELLO_IPS.values():
            res = send(ip, "command", timeout=3)
            self.Log.append(f"{ip} -> {res}")
            
        self.start_battery_thread()     #Restart battery thread with new IP

    def update_battery_ui(self, drone, level):
        bar = getattr(self, f"pin_{drone}", None)
        if bar:
            bar.setValue(level if level >= 0 else 0)

    
    
    def start_takeoff(self):
        if self.is_thread_running():
            self.Log.append("Another command is running. Please wait.")
            return
        self.takeoff_thread = TakeoffThread()
        self.takeoff_thread.log_signal.connect(self.Log.append)
        self.takeoff_thread.finished_signal.connect(lambda: setattr(self, 'takeoff_thread', None))
        self.takeoff_thread.start()

    def start_formation(self, name):
        if self.is_thread_running():
            self.Log.append("Another command is running. Please wait.")
            return
        self.formation_thread = FormationThread(name)
        self.formation_thread.log_signal.connect(self.Log.append)
        self.formation_thread.finished_signal.connect(lambda: setattr(self, 'formation_thread', None))
        self.formation_thread.start()

    def send_movement_command(self, command):
        if self.is_thread_running():
            self.Log.append("Another command is running. Please wait.")
            return
        cmds_map = {ip: command for ip in config.TELLO_IPS.values()}
        self.simple_cmd_thread = SimpleCommandThread(cmds_map, command)
        self.simple_cmd_thread.log_signal.connect(self.Log.append)
        self.simple_cmd_thread.finished_signal.connect(lambda: setattr(self, 'simple_cmd_thread', None))
        self.simple_cmd_thread.start()

    def send_flip_command(self, direction):
        if self.is_thread_running():
            self.Log.append("Another command is running. Please wait.")
            return
        command = f"flip {direction}"
        cmds_map = {ip: command for ip in config.TELLO_IPS.values()}
        self.simple_cmd_thread = SimpleCommandThread(cmds_map, command)
        self.simple_cmd_thread.log_signal.connect(self.Log.append)
        self.simple_cmd_thread.finished_signal.connect(lambda: setattr(self, 'simple_cmd_thread', None))
        self.simple_cmd_thread.start()

    def stop_formation(self):
        if self.is_thread_running():
            self.Log.append("...Stopping orders and landing...")
        self.stop_thread = StopThread()
        self.stop_thread.log_signal.connect(self.Log.append)
        self.stop_thread.finished_signal.connect(lambda: setattr(self, 'stop_thread', None))
        self.stop_thread.start()

    def custom_go_command(self):
        if self.is_thread_running():
            self.Log.append("Another command is running. Please wait.")
            return
            
        custom_commands = {}
        for name in sorted(config.TELLO_IPS.keys()):
            suffix = name[-2:]
            try:
                x = getattr(self, f"tello{suffix}_x").value()
                y = getattr(self, f"tello{suffix}_y").value()
                z = getattr(self, f"tello{suffix}_z").value()
                if x != 0 or y != 0 or z != 0:
                    custom_commands[config.TELLO_IPS[name]] = f"go {x} {y} {z} 50"
            except AttributeError:
                continue
        
        if not custom_commands:
            self.Log.append("No custom move coordinates entered.")
            return
            
        self.custom_go_thread = CustomGoThread(custom_commands)
        self.custom_go_thread.log_signal.connect(self.Log.append)
        self.custom_go_thread.finished.connect(lambda: setattr(self, 'custom_go_thread', None))
        self.custom_go_thread.start()

    def closeEvent(self, event):
        if self.battery_thread:
            self.battery_thread.stop()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DroneGUI()
    window.show()
    sys.exit(app.exec())