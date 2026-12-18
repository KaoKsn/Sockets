# pyget

A simple `wget` clone using python and BSD sockets.

Doesn't support chunked transfer encoding.

```sh
if ! command -v uv >/dev/null 2>&1; then
    echo "uv isn't installed"
    exit 1
fi

uv venv && source .venv/bin/activate

uv pip install -r requirements.txt

python src/wget/client.py https://nginx.org/en/docs https://duckduckgo.com https://search.brave.com https://cdn.cs50.net/2026/x/psets/4/filter-more.zip
```
