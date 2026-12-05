import socket, time

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
for i in range(5):
    s.sendto(f"reading {i}".encode(), ("127.0.0.1", 9001))
    print("sent", i)
    time.sleep(1)
