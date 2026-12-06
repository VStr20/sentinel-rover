import socket, ssl, sys

ctx = ssl.create_default_context(cafile="certs/ca.crt")
if len(sys.argv) == 3:                       # cert and key given
    ctx.load_cert_chain(sys.argv[1], sys.argv[2])

with socket.create_connection(("localhost", 9444)) as raw:
    with ctx.wrap_socket(raw, server_hostname="localhost") as c:
        c.sendall(b"move forward")
        print("got:", c.recv(1024))
