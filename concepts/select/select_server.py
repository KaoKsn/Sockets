# Example usage:
#
# python select_server.py 3490

import sys
import socket
import select


def run_server(port, bind_addr: str = "localhost", backlog: int = 10):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM, 0)

    s.bind((bind_addr, port))

    s.listen(backlog)

    read_set = set()
    # Add the listening socket.
    read_set.add(s)

    while True:
        ready_set, _, _ = select.select(read_set, {}, {})

        for sock in ready_set:
            if sock == s:
                c, addr = sock.accept()
                # Add the connected socket to the monitoring set.
                read_set.add(c)
                print(f"{addr}: connected")
            else:
                chunk = sock.recv(4096)

                if not chunk:
                    print(f"{sock.getpeername()}: disconnected")
                    # Remove the connected socket after disconnection.
                    read_set.remove(sock)
                    continue
                else:
                    print(f"{sock.getpeername()} {len(chunk)}: {chunk}")


def usage():
    print("usage: select_server.py port", file=sys.stderr)


def main(argv):
    try:
        port = int(argv[1])
    except:
        usage()
        return 1

    try:
        run_server(port, argv[2] if len(argv) > 2 else "localhost")
    except KeyboardInterrupt:
        print("Bye..")
        return 130
    except Exception as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
