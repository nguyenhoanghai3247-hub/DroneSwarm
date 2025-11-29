# drone_comm.py

import socket
import threading
import time
from config import TELLO_PORT, LOCAL_PORT, IP_TO_NAME

# -----------------------
# Global socket + recv loop
# -----------------------
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("", LOCAL_PORT))
sock.settimeout(0.25)

recv_lock = threading.Lock()
pending_responses = {}  # ip -> last response
stop_recv = False       # Flag to stop "recv_loop" loop when application closes


#Continuously listens for UDP responses from the drone and saves them to pending_responses.
def recv_loop():
    """Loop listening for feedback from the drone"""
    global stop_recv
    while not stop_recv:
        try:
            data, addr = sock.recvfrom(1024)
            resp = data.decode("utf-8", errors="ignore").strip()
            ip = addr[0]
            with recv_lock:
                pending_responses[ip] = resp
        except socket.timeout:
            continue
        except Exception as e:
            print("Recv error:", e)
            break

# Start the recv thread when the module is imported
def start_recv_thread():
    """Start the listening thread"""
    recv_thread = threading.Thread(target=recv_loop, daemon=True)
    recv_thread.start()

# -----------------------
# Utility: send + wait response
# -----------------------
# Send a command to a drone and wait for a response
def send(ip, cmd, timeout=1):
    """Send a command to a drone and wait for a response."""
    drone_name = IP_TO_NAME.get(ip, ip)
    try:
        with recv_lock:
            pending_responses.pop(ip, None)  # Delete old feedback
        sock.sendto(cmd.encode("utf-8"), (ip, TELLO_PORT))

        t0 = time.time()
        while time.time() - t0 < timeout:
            time.sleep(0.05)
            with recv_lock:
                if ip in pending_responses:
                    return pending_responses.pop(ip)
        return f"Tello [{drone_name}] -> no response (timeout)"
    except Exception as e:
        return f"Tello [{drone_name}] -> error: {e}"
    
# send_parallel: send multiple commands in parallel
def send_parallel(cmds, timeout=3):
    """Send multiple commands in parallel to drones."""
    results = {}
    threads = []

    def worker(ip, cmd):
        results[ip] = send(ip, cmd, timeout)

    for ip, cmd in cmds.items():
        t = threading.Thread(target=worker, args=(ip, cmd))
        t.daemon = True
        t.start()
        threads.append(t)

    for t in threads:
        t.join()
    return results