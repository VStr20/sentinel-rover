import socket

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("127.0.0.1", 9001))
print("waiting on 9001")
while True:
    data, addr = s.recvfrom(1024)
    print("from", addr, ":", data.decode())
