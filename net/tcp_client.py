import socket

c = socket.create_connection(("127.0.0.1", 9000))
for line in ["hello", "sentinel", "rover"]:
    c.sendall(line.encode())
    print("got:", c.recv(1024).decode())
c.close()
