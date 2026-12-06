import socket, ssl, threading

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("certs/server.crt", "certs/server.key")

def handle(conn, addr):
    with conn:
        while data := conn.recv(1024):
            conn.sendall(data)

srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 9443)); srv.listen()
print("TLS listening on 9443")
while True:
    raw, addr = srv.accept()
    try:
        conn = ctx.wrap_socket(raw, server_side=True)
    except ssl.SSLError as e:
        print("handshake failed:", e); continue
    threading.Thread(target=handle, args=(conn, addr), daemon=True).start()
