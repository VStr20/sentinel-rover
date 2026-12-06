import socket, ssl

ctx = ssl.create_default_context(cafile="ca.rst")
with socket.create_connection(("localhost", 9443)) as raw:
    with ctx.wrap_socket(raw, server_hostname="localhost") as c:
        print("cipher:", c.cipher())
        c.sendall(b"hello sentinel")
        print("got:", c.recv(1024))
