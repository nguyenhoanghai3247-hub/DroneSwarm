# drone_threads.py

import time
from PyQt6.QtCore import QThread, pyqtSignal
from config import TELLO_IPS, IP_TO_NAME, build_go_cmds_for_formation
from drone_comm import send, send_parallel

# Execute flight command to custom coordinates from interface
class CustomGoThread(QThread):
    log_signal = pyqtSignal(str)
    
    def __init__(self, cmds_map, parent=None):
        super().__init__(parent)
        self.cmds_map = cmds_map

    def run(self):
        self.log_signal.emit(f"Sending {len(self.cmds_map)} custom movement commands...")
        self.log_signal.emit("Activating SDK for all drones...")
        send_parallel({ip: "command" for ip in self.cmds_map.keys()}, timeout=3)
        
        results = send_parallel(self.cmds_map, timeout=8)
        
        self.log_signal.emit("--- Custom GO command results ---")
        for ip, res in results.items():
            name = IP_TO_NAME.get(ip, ip)
            self.log_signal.emit(f"{name} ({ip}) -> {res}")
        self.log_signal.emit("Finished sending custom GO commands.")

# Execute simultaneous takeoff process: 1. Send command. 2. Send takeoff.
class TakeoffThread(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()
    
    def run(self):
        try:
            if not TELLO_IPS:
                self.log_signal.emit("Drone IP not entered! Cancel takeoff.")
                return
            self.log_signal.emit("Prepare to take off...")
            
            self.log_signal.emit("Enable SDK for all drones...")
            sdk_results = send_parallel({ip: "command" for ip in TELLO_IPS.values()}, timeout=3)
            
            if not all("ok" in res.lower() for res in sdk_results.values()):
                self.log_signal.emit("One or more drones are not responding to the SDK. Cancel takeoff.")
                return

            self.log_signal.emit("Take off in unison...")
            takeoff_results = send_parallel({ip: "takeoff" for ip in TELLO_IPS.values()}, timeout=5)
            time.sleep(3)
            
            self.log_signal.emit("--- Takeoff Results ---")
            for ip, res in takeoff_results.items():
                name = IP_TO_NAME.get(ip, ip)
                self.log_signal.emit(f"{name} ({ip}) -> {res}")
            self.log_signal.emit("Takeoff completed.")
        except Exception as e:
            self.log_signal.emit(f"ERROR: {e}")
        finally:
            self.finished_signal.emit()

# Update battery levels periodically
class BatteryThread(QThread):
    battery_signal = pyqtSignal(str, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = True

    def run(self):
        while self.running:
            if not TELLO_IPS:
                time.sleep(1)
                continue
            for drone, ip in TELLO_IPS.items():
                try:
                    resp = send(ip, "battery?", timeout=1)
                    level = int(resp.strip()) if resp and resp.strip().isdigit() else -1
                except:
                    level = -1
                self.battery_signal.emit(drone, level)
            time.sleep(5)

    def stop(self):
        self.running = False
        self.quit()
        self.wait()
#Execute flight in defined formation
class FormationThread(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, formation_name, parent=None):
        super().__init__(parent)
        self.formation_name = formation_name

    def run(self):
        try:
            self.log_signal.emit(f"Prepare to fly in formation: {self.formation_name}")
            
            send_parallel({ip: "command" for ip in TELLO_IPS.values()}, timeout=2)
            self.log_signal.emit("Take off...")
            send_parallel({ip: "takeoff" for ip in TELLO_IPS.values()}, timeout=3)
            time.sleep(3)

            cmds = build_go_cmds_for_formation(self.formation_name)
            if cmds:
                self.log_signal.emit(f"Send formation command: {self.formation_name}")
                results = send_parallel(cmds, timeout=8)
                self.log_signal.emit("--- GO formation command result ---")
                for ip, res in results.items():
                    name = IP_TO_NAME.get(ip, ip)
                    self.log_signal.emit(f"{name} ({ip}) -> {res}")
        except Exception as e:
            self.log_signal.emit(f"ERROR in FormationThread: {e}")
        finally:
            self.log_signal.emit(f"Completed formation: '{self.formation_name}'.")
            self.finished_signal.emit()

#Execute the landing command simultaneously.
class StopThread(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def run(self):
        self.log_signal.emit("Land all drones...")
        send_parallel({ip: "land" for ip in TELLO_IPS.values()}, timeout=3)
        self.log_signal.emit("Landed.")
        self.finished_signal.emit()

# Exectute simple commands like "forward", "back", "left", "right", "up", "down",....
class SimpleCommandThread(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()
    
    def __init__(self, cmds_map, command, parent=None):
        super().__init__(parent)
        self.cmds_map = cmds_map
        self.command = command

    def run(self):
        try:
            results = send_parallel(self.cmds_map, timeout=4)
            self.log_signal.emit(f"---  {self.command.upper()} command results---")
            for ip, res in results.items():
                name = IP_TO_NAME.get(ip, ip)
                self.log_signal.emit(f"{name} ({ip}) -> {res}")
            self.log_signal.emit(f" Command sent completed: {self.command.upper()}.")
        except Exception as e:
            self.log_signal.emit(f"ERROR in SimpleCommandThread: {e}")
        finally:
            self.finished_signal.emit()