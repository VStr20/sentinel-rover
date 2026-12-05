import socket

srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 9000))
srv.listen()
print("listening on 9000")
conn, addr = srv.accept()
print("connected:", addr)
while data := conn.recv(1024):
    conn.sendall(data)          # echo back
conn.close()
