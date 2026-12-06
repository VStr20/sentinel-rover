import socket, ssl, threading

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("certs/server.crt", "certs/server.key")
ctx.load_verify_locations("certs/ca.crt")
ctx.verify_mode = ssl.CERT_REQUIRED            # demand a client cert

def handle(conn, addr):
    peer = conn.getpeercert()
    cn = dict(x[0] for x in peer["subject"])["commonName"]
    print(f"authenticated client: {cn}")
    with conn:
        while data := conn.recv(1024):
            conn.sendall(data)

srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 9444)); srv.listen()
print("mTLS listening on 9444")
while True:
    raw, addr = srv.accept()
    try:
        conn = ctx.wrap_socket(raw, server_side=True)
    except ssl.SSLError as e:
        print("rejected:", e); continue
    threading.Thread(target=handle, args=(conn, addr), daemon=True).start()
