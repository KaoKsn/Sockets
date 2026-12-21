# Spawning a new thread per connection.
import threading
import sys
import socket


def handler(c: socket.socket, addr):
    content = "Hello, from the server"
    response = f"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: {len(content.encode())}\r\n\r\n{content}".encode()

    try:
        c.sendall(response)
    except Exception as e:
        print(e, file=sys.stderr)
    finally:
        c.close()


s = socket.socket(socket.AF_INET, socket.SOCK_STREAM, 0)

server = ("localhost", 8080)

s.bind(server)

backlog = 10
s.listen(backlog)

while True:
    c, addr = s.accept()

    print(addr)
    threading.Thread(target=handler, args=(c, addr), daemon=True).start()
