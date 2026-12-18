import ssl
import socket
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse, urljoin
import sys
from yaspin import Spinner, yaspin
from yaspin.spinners import Spinners
import time
import secrets
from datetime import datetime
from string import ascii_letters

REDIRECT_CODES = (301, 302, 303, 307, 308)

max_redirects = 10


def handle_response(s: socket.socket, parsedURL) -> tuple:
    """
    Reads the content from a socket and returns body contents as bytes.
    """
    response = bytearray()

    delimiter = b"\r\n\r\n"

    # Read headers.
    while delimiter not in response:
        chunk = s.recv(4096)

        if not chunk:
            raise ConnectionError("Connection closed before HTTP headers completed")

        response.extend(chunk)

    header_end = response.find(delimiter)

    header_data = response[:header_end]
    # Extract body in case socket overread.
    body_data = bytearray(response[header_end + len(delimiter) :])

    headers = header_data.split(b"\r\n")

    status_line = headers[0].decode("iso-8859-1")
    parts = status_line.split(" ", 2)

    if len(parts) < 2:
        raise ValueError("Invalid HTTP status line")

    status_code = int(parts[1])

    content_length = None
    response_headers = {}
    for header in headers[1:]:
        key, separator, value = header.partition(b":")

        if separator:
            response_headers[key.decode("iso-8859-1").strip().lower()] = value.decode(
                "iso-8859-1"
            ).strip()
        if separator and key.strip().lower() == b"content-length":
            if content_length is not None:
                raise ValueError("Duplicate Content-Length header")

            content_length = int(value.strip())

            if content_length < 0:
                raise ValueError("Invalid Content-Length")

    # Responses that can't have a response body.
    if 100 <= status_code < 200 or status_code in (204, 304):
        return (
            status_code,
            response_headers,
            b"",
        )

    if content_length is None:
        print(header_data.decode())
        raise ValueError("Content-Length header is missing")

    if len(body_data) > content_length:
        raise ValueError("Unexpected extra bytes after HTTP response body")

    # Read the leftover body bytes
    while len(body_data) < content_length:
        remaining = content_length - len(body_data)
        chunk = s.recv(min(4096, remaining))
        if not chunk:
            raise ConnectionError("Incomplete HTTP response body")
        body_data.extend(chunk)

    return status_code, response_headers, bytes(body_data)


def clientHandler(resourceURL: str):
    """
    Creates a client handler that downloads a resource using the HTTP GET method

    Writes the body to a file named after the path else a path using that hostname and random 3 alphabets.
    """
    time_now = datetime.now().astimezone().isoformat()
    url = resourceURL
    with yaspin(
        Spinners.arc, text=f"[{time_now}] Downloading {resourceURL}", color="cyan"
    ) as spinner:
        try:
            for redirect_no in range(max_redirects + 1):
                parsedURL = urlparse(url)

                host, port = parsedURL.hostname, parsedURL.port or (
                    443 if parsedURL.scheme == "https" else 80
                )
                server = (host, port)

                if parsedURL.scheme not in ("http", "https") or not parsedURL.hostname:
                    raise ValueError("Provide a valid http:// or https:// URL")

                target = parsedURL.path or "/"
                if parsedURL.query:
                    target += "?" + parsedURL.query

                host_header = parsedURL.hostname
                if parsedURL.port is not None:
                    host_header += f":{parsedURL.port}"
                request = (
                    f"GET {target} HTTP/1.1\r\nHost: {host_header}\r\nConnection: close\r\n\r\n"
                ).encode("iso-8859-1")

                with socket.create_connection(
                    server,
                ) as s:
                    s.settimeout(16)
                    if parsedURL.scheme == "https":
                        context = ssl.create_default_context()

                        with context.wrap_socket(
                            s, server_hostname=parsedURL.hostname
                        ) as ts:
                            ts.sendall(request)
                            status_code, response_header, response = handle_response(
                                ts, parsedURL
                            )
                    else:
                        s.sendall(request)
                        status_code, response_header, response = handle_response(
                            s, parsedURL
                        )

                if status_code not in REDIRECT_CODES:
                    break

                location = response_header.get("location")
                if not location:
                    raise ValueError(f"Redirected without location set: {status_code}")
                url = urljoin(url, response_header.get("location"))

                spinner.text = f"Redirected to {url}"

            else:
                raise ValueError("Too many redirects")
                # Write contents if redirection lead to a resource.

            finalURL = urlparse(url)
            last_path = finalURL.path.rstrip("/").rsplit("/", 1)[-1]

            if not last_path:
                last_path = (
                    f"{finalURL.hostname}_"
                    f"{''.join(secrets.choice(ascii_letters) for _ in range(3))}.html"
                )
            with open(last_path, "wb") as f:
                f.write(response if response else bytearray())
        except ConnectionResetError:
            print("Connection reset by peer", file=sys.stderr)
            spinner.fail()
        except socket.timeout:
            print("Connection Timed Out", file=sys.stderr)
            spinner.fail()
        except Exception as e:
            print(e, file=sys.stderr)
            spinner.fail()
        else:
            spinner.ok(f"Saved {last_path}")


def printUsage() -> None:
    """
    Print tool usage.
    """
    print(f"Usage: {sys.argv[0]} [resourceURL]")


def main():
    try:
        resources = [resource.strip() for resource in sys.argv[1:]]

        if not resources:
            printUsage()
            return 1

        print(f"[{datetime.now().astimezone().isoformat()}]")

        with ThreadPoolExecutor(max_workers=len(resources)) as executor:
            futures = [
                executor.submit(clientHandler, resource) for resource in resources
            ]

            for future in futures:
                future.result()
    except KeyboardInterrupt:
        print("Bye..")
        return 127
    return 0


if __name__ == "__main__":
    sys.exit(main())
