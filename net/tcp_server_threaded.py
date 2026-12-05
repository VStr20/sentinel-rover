import socket, threading

def handle(conn, addr):
    print("connected:", addr)
    with conn:
        while data := conn.recv(1024):
            conn.sendall(data)
    print("disconnected:", addr)

srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 9000))
srv.listen()
print("listening on 9000")
while True:
    conn, addr = srv.accept()
    threading.Thread(target=handle, args=(conn, addr), daemon=True).start()
