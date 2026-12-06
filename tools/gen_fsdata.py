#!/usr/bin/env python3
"""Generate LwIP httpd fsdata_custom.c for the Nucleo LED control page."""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(
    ROOT, "Middlewares", "Third_Party", "LwIP", "src", "apps", "http", "fsdata_custom.c"
)

HTML = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nucleo LED Control</title>
<style>
body{font-family:Segoe UI,Arial,sans-serif;margin:2rem;background:#111;color:#eee}
h1{font-size:1.4rem}
.card{margin:1rem 0;padding:1rem;border:1px solid #333;border-radius:8px;max-width:28rem}
a.btn{display:inline-block;margin:0.35rem 0.35rem 0.35rem 0;padding:0.55rem 0.9rem;border-radius:6px;text-decoration:none;color:#111;font-weight:600}
.blue{background:#4ea1ff}
.red{background:#ff5c5c}
.off{background:#bbb}
.note{color:#aaa;font-size:0.9rem}
#btnBadge{display:inline-block;min-width:7rem;text-align:center;padding:0.45rem 0.8rem;border-radius:6px;font-weight:700;letter-spacing:0.04em}
#btnBadge.released{background:#333;color:#bbb}
#btnBadge.pressed{background:#f0c14b;color:#111}
</style>
</head>
<body>
<h1>STM32F767 Nucleo LED Control</h1>
<p class="note">Green LED shows DHCP status and is not controllable here.</p>
<div class="card">
<h2>USER Button</h2>
<p>State: <span id="btnBadge" class="released">RELEASED</span></p>
<p class="note">Updates automatically when the blue USER button changes.</p>
</div>
<div class="card">
<h2>Blue LED</h2>
<a class="btn blue" href="/led.cgi?blue=1">ON</a>
<a class="btn off" href="/led.cgi?blue=0">OFF</a>
</div>
<div class="card">
<h2>Red LED</h2>
<a class="btn red" href="/led.cgi?red=1">ON</a>
<a class="btn off" href="/led.cgi?red=0">OFF</a>
</div>
<script>
(function () {
  var badge = document.getElementById('btnBadge');
  var last = null;
  function apply(pressed) {
    if (pressed === last) return;
    last = pressed;
    badge.textContent = pressed ? 'PRESSED' : 'RELEASED';
    badge.className = pressed ? 'pressed' : 'released';
  }
  function poll() {
    fetch('/btn.json', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (j) { apply(!!j.pressed); })
      .catch(function () { /* ignore transient errors while polling */ })
      .then(function () { setTimeout(poll, 750); });
  }
  poll();
})();
</script>
</body>
</html>
"""

HTML_404 = """<!DOCTYPE html>
<html><head><title>404</title></head>
<body><h1>404 Not Found</h1><p><a href="/">Home</a></p></body></html>
"""

# SSI tag replaced by firmware with {"pressed":true} or {"pressed":false}
BTN_JSON = "<!--#btnstate-->"


def pad4(b: bytes) -> bytes:
    while len(b) % 4:
        b += b"\x00"
    return b


def http_payload(
    path: str,
    body: str,
    content_type: str = "text/html",
    include_content_length: bool = True,
):
    name = path.encode("ascii") + b"\x00"
    name = pad4(name)
    body_bytes = body.encode("utf-8")
    length_line = (
        f"Content-Length: {len(body_bytes)}\r\n" if include_content_length else ""
    )
    header = (
        "HTTP/1.1 200 OK\r\n"
        "Server: lwIP/2.1.2\r\n"
        "Connection: keep-alive\r\n"
        "Cache-Control: no-cache\r\n"
        f"{length_line}"
        f"Content-Type: {content_type}\r\n"
        "\r\n"
    ).encode("ascii")
    return name, name + header + body_bytes


def emit_array(symbol: str, data: bytes) -> str:
    lines = [f"static const unsigned char {symbol}[] = {{"]
    for i in range(0, len(data), 16):
        chunk = data[i : i + 16]
        lines.append("  " + ",".join(f"0x{b:02x}" for b in chunk) + ",")
    lines.append("};")
    return "\n".join(lines)


def file_entry(symbol: str, next_ptr: str, name_len: int, flags: str) -> str:
    return "\n".join(
        [
            f"const struct fsdata_file {symbol}[] = {{ {{",
            f"  {next_ptr},",
            f"  data_{symbol[len('file'):]},",
            f"  data_{symbol[len('file'):]} + {name_len},",
            f"  sizeof(data_{symbol[len('file'):]}) - {name_len},",
            f"  {flags}",
            "} };",
        ]
    )


def main() -> None:
    name_idx, data_idx = http_payload("/index.html", HTML)
    name_404, data_404 = http_payload("/404.html", HTML_404)
    # No Content-Length: SSI expands this tag at runtime
    name_btn, data_btn = http_payload(
        "/btn.json", BTN_JSON, "application/json", include_content_length=False
    )

    # Symbol naming: data__index_html matches path-derived names used previously
    parts = [
        '#include "lwip/apps/fs.h"',
        '#include "lwip/def.h"',
        "",
        "#define file_NULL (struct fsdata_file *) NULL",
        "",
        "#ifndef FS_FILE_FLAGS_HEADER_INCLUDED",
        "#define FS_FILE_FLAGS_HEADER_INCLUDED 1",
        "#endif",
        "#ifndef FS_FILE_FLAGS_HEADER_PERSISTENT",
        "#define FS_FILE_FLAGS_HEADER_PERSISTENT 0",
        "#endif",
        "",
        emit_array("data__404_html", data_404),
        "",
        emit_array("data__btn_json", data_btn),
        "",
        emit_array("data__index_html", data_idx),
        "",
        "const struct fsdata_file file__404_html[] = { {",
        "  file_NULL,",
        "  data__404_html,",
        f"  data__404_html + {len(name_404)},",
        f"  sizeof(data__404_html) - {len(name_404)},",
        "  FS_FILE_FLAGS_HEADER_INCLUDED | FS_FILE_FLAGS_HEADER_PERSISTENT",
        "} };",
        "",
        "const struct fsdata_file file__btn_json[] = { {",
        "  file__404_html,",
        "  data__btn_json,",
        f"  data__btn_json + {len(name_btn)},",
        f"  sizeof(data__btn_json) - {len(name_btn)},",
        "  FS_FILE_FLAGS_HEADER_INCLUDED | FS_FILE_FLAGS_HEADER_PERSISTENT | FS_FILE_FLAGS_SSI",
        "} };",
        "",
        "const struct fsdata_file file__index_html[] = { {",
        "  file__btn_json,",
        "  data__index_html,",
        f"  data__index_html + {len(name_idx)},",
        f"  sizeof(data__index_html) - {len(name_idx)},",
        "  FS_FILE_FLAGS_HEADER_INCLUDED | FS_FILE_FLAGS_HEADER_PERSISTENT",
        "} };",
        "",
        "#define FS_ROOT file__index_html",
        "#define FS_NUMFILES 3",
        "",
    ]

    with open(OUT, "w", newline="\n", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(f"Wrote {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    main()
