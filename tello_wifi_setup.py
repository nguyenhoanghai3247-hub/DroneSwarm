import socket
import sys
import os

# ---------------------------------------------------------
# BASIC CONFIGURATION
# ---------------------------------------------------------
# Default Tello IP when connected directly to its Wi-Fi
TELLO_LOCAL_IP = "192.168.10.1"
TELLO_PORT = 8889

# Your Wi-Fi router credentials
ROUTER_SSID = "iPhone"  # Your Wi-Fi name
ROUTER_PASS = "12345678"  # Your Wi-Fi password

# ---------------------------------------------------------
# HELPER FUNCTION
# ---------------------------------------------------------
def send_udp(ip, port, msg, wait_resp=False):
    """
    Sends a UDP message to the Tello drone.
    Optionally waits for and returns a response.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(3) # Set a generous timeout for response
    response = None
    try:
        s.sendto(msg.encode(), (ip, port))
        print(f"SENT: {msg} to {ip}:{port}")
        if wait_resp:
            data, addr = s.recvfrom(1024)
            response = data.decode().strip()
            print(f"RECV: {response} from {addr}")
    except socket.timeout:
        print(f"ERROR: No response received within timeout.")
    except Exception as e:
        print(f"ERROR: An error occurred during send/receive: {e}")
    finally:
        s.close()
    return response


# ---------------------------------------------------------
# MAIN PROGRAM
# ---------------------------------------------------------
def main():
    # Set Windows console to UTF-8 for better character support (if running on Windows)
    if os.name == 'nt':
        os.system("chcp 65001 > nul")

    print("=== TELLO ROUTER CONNECTION UTILITY ===")
    print(f"Target Router: {ROUTER_SSID}")
    print("---------------------------------------")

    # Step 1: Send 'command' to enter SDK mode
    print("Step 1: Sending 'command' to enter SDK mode (required for API control)...")
    r = send_udp(TELLO_LOCAL_IP, TELLO_PORT, "command", wait_resp=True)

    if r != "ok":
        print("\nFATAL ERROR: No 'ok' response from Tello.")
        print("Please ensure your computer is currently connected to the Tello's Wi-Fi network.")
        sys.exit(1)

    print("Tello is in SDK mode.")

    # Step 2: Send 'ap' command to connect the drone to the router
    ap_command = f"ap {ROUTER_SSID} {ROUTER_PASS}"
    print(f"\nStep 2: Sending '{ap_command}' to connect drone to router...")
    
    # Send the command and wait for a response (optional, but good practice)
    r = send_udp(TELLO_LOCAL_IP, TELLO_PORT, ap_command, wait_resp=True)
    
    # Tello usually returns 'ok' but then reboots immediately
    if r == "ok":
        print("Command acknowledged. The drone will now disconnect from your laptop, reboot, and attempt to connect to the router.")
    else:
        print("Tello did not return 'ok', but the command was sent. Proceeding...")

    print("---")
    print("WAITING: Wait approximately 20-30 seconds for the drone to reboot and connect.")
    print("SUCCESS: You should now connect your laptop to the router ('iPhone') to control the drone.")
    print("NOTE: The drone's IP address will change and will need to be discovered on your router's network.")


if __name__ == "__main__":
    main()