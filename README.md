# Vinted MCP Server

A high-performance, block-resistant [MCP (Model Context Protocol)](https://modelcontextprotocol.io) server for **Vinted**, Europe's leading second-hand marketplace (France, Spain, Belgium, Italy, Germany, Netherlands, Portugal, Poland, United Kingdom, etc.).

Enables **Claude Desktop**, **Cursor**, **Cline**, **Claude Code**, and **ChatGPT** agents to run multi-criteria catalog searches, inspect detailed item pages with HD photos, analyze seller profiles, and browse the official category tree.

---

## Table of Contents

- [Key Features](#-key-features)
- [MCP Tools Catalog](#-mcp-tools-catalog)
- [Architecture & Anti-Bot Resilience](#-architecture--anti-bot-resilience)
- [Prerequisites & Installation](#-prerequisites--installation)
- [Execution Modes & Configuration](#-execution-modes--configuration)
  - [1. Local standard mode: stdio (Claude Desktop / Cursor)](#1-local-standard-mode-stdio-claude-desktop--cursor)
  - [2. HTTP server mode: Streamable HTTP / SSE (ChatGPT / Remote access)](#2-http-server-mode-streamable-http--sse-chatgpt--remote-access)
- [Environment Variables](#-environment-variables)
- [Tests & Validation](#-tests--validation)
- [Libraries & References](#-libraries--references)
- [License & Disclaimer](#-license--disclaimer)

---

## 🌟 Key Features

1. **Multi-Criteria & Multi-Country Catalog Search:**
   - Free-text search across regional Vinted domains (`fr` default, `es`, `be`, `it`, `de`, `nl`, `pt`, `pl`, `uk`, `at`, `lu`, `cz`, `se`, `dk`).
   - Price range filtering (`min_price`, `max_price`) returning the item price, buyer protection fee (`service_fee`), and total price (`total_price`).
   - Native sorting: relevance (`relevance`), newest first (`newest`), price ascending (`price_asc`), and price descending (`price_desc`).
   - Combinable condition filters: `new_with_tags`, `new_without_tags`, `very_good`, `good`, and `satisfactory`.
   - Advanced ID filters: categories (`catalog_ids`), brands (`brand_ids`), sizes (`size_ids`), and colors (`color_ids`).
   - Pagination up to 96 items per page with complete pagination metadata (`total_entries`, `total_pages`, `has_next`).

2. **Detailed Item Pages:**
   - Retrieve full details via numeric ID (e.g., `11073186691`) or full URL (e.g., `https://www.vinted.fr/items/...`), with automatic country domain detection from the URL.
   - Title, full seller description, brand (`brand` + `brand_id`), size, condition, color, category, and upload age.
   - Full high-resolution image gallery (`f800` / `full_size_url`).
   - Real-time availability flags (`can_buy`, `instant_buy`, `is_reserved`, `is_business`) and seller summary (username, 5-star rating, review count).

3. **Seller Profiles & Reputation:**
   - Lookup by numeric user ID or profile URL (`/member/...`).
   - 5-star average rating, detailed feedback breakdown (positive, neutral, negative), total sales (`sales_count`) and purchases (`purchases_count`).
   - Wardrobe size (`item_count`), followers/following, city/country, holiday mode (`is_on_holiday`), email verification, and Vinted Pro status (`is_business`).

4. **Official Category Tree:**
   - Live extraction and in-memory caching of Vinted's `catalogTree` (top-level categories and subcategories with their `catalog_ids` ready for `search_vinted_items`).

5. **Anti-Bot Resilience & Browser Fingerprinting:**
   - Parses structured Next.js SSR payloads (`self.__next_f.push`) and Schema.org `Product` (JSON-LD) directly, without relying on deprecated private endpoints.
   - Modern Chrome TLS/JA3/JA4 and HTTP/2 impersonation via `curl_cffi` with isolated HTTP sessions per country domain.
   - Serialized FIFO asynchronous queue with randomized human-paced delays (`0.4s`–`0.9s` jitter).

---

## 🛠 MCP Tools Catalog

| Tool | Description | Main Parameters |
| :--- | :--- | :--- |
| **`search_vinted_items`** | Search Vinted listings with price, condition, sort, category, brand, and country filters. | `query` (str, required), `country` (`fr`, `es`, `be`, `it`, `de`, ...), `min_price` (float), `max_price` (float), `sort` (`relevance`, `newest`, `price_asc`, `price_desc`), `conditions` (list), `catalog_ids` (list[int]), `brand_ids` (list[int]), `size_ids` (list[int]), `color_ids` (list[int]), `page` (int, 1–20), `limit` (int, 1–96). |
| **`get_vinted_item_details`** | Fetch a listing's full details: description, attributes, HD photo gallery, and seller summary. | `item_id_or_url` (str, numeric ID or full URL), `country` (optional, auto-detected from URL). |
| **`get_vinted_seller_profile`** | Fetch a seller's public profile: 5-star rating, review breakdown, sales count, wardrobe, and location. | `user_id_or_url` (str, numeric ID or profile URL), `country` (optional, auto-detected from URL). |
| **`list_vinted_categories`** | List top-level Vinted categories and subcategories with their numeric `catalog_ids`. | `country` (str, default `'fr'`). |

---

## 🏗 Architecture & Anti-Bot Resilience

The project cleanly separates network extraction, typed data modeling, and MCP tool exposure:

```text
MCP-Vinted/
├── src/
│   └── vinted_mcp/
│       ├── __init__.py       # Package metadata
│       ├── models.py         # Typed Pydantic v2 models (VintedItemDetails, VintedSellerProfile, etc.)
│       ├── scraper.py        # Multi-country curl_cffi client + Next.js RSC & JSON-LD parser
│       └── server.py         # MCP server definition and serialized async tools
├── tests/
│   ├── test_models.py        # Pydantic schema unit tests
│   ├── test_scraper.py       # RSC/JSON-LD parser and country-detection unit tests
│   └── test_server.py        # Async MCP tool tests
├── run_http.py               # Streamable HTTP server (port 8006) for reverse proxies and remote agents
├── pyproject.toml            # Project metadata and dependencies
└── README.md                 # Full documentation
```

### Next.js RSC & JSON-LD Extraction
Vinted runs on Next.js App Router and restricts legacy internal endpoints. The scraper fetches SSR pages using an authentic Chrome TLS profile (`curl_cffi`) and decodes:
- `self.__next_f.push` flight chunks containing catalog data (`items`, `pagination`, `catalogTree`), item plugins (`attributes`, `description`, `user_info_header`), and member profiles (`user`).
- `application/ld+json` (`@type: Product`) blocks to enrich category, color, and canonical URL metadata.

---

## 🚀 Prerequisites & Installation

- **Python 3.10** or higher.
- Standard network access to `www.vinted.fr` (or any other regional Vinted domain).

### 1. Clone and set up the environment

```bash
git clone https://github.com/alexis-cnstntnpls/MCP-Vinted.git
cd MCP-Vinted

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

---

## 🔌 Execution Modes & Configuration

The server supports two transport protocols:

### 1. Local standard mode: stdio (Claude Desktop / Cursor)

Runs the server as a local subprocess managed directly by your AI client.

#### Claude Desktop Configuration (`claude_desktop_config.json`)

- **Linux:** `~/.config/Claude/claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "vinted": {
      "command": "/absolute/path/to/MCP-Vinted/.venv/bin/python",
      "args": [
        "-m",
        "vinted_mcp.server",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

#### Cursor Configuration (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "vinted": {
      "command": "/absolute/path/to/MCP-Vinted/.venv/bin/python",
      "args": ["-m", "vinted_mcp.server", "--transport", "stdio"]
    }
  }
}
```

#### Claude Code (CLI) Configuration

```bash
claude mcp add vinted -- /absolute/path/to/MCP-Vinted/.venv/bin/vinted-mcp --transport stdio
```

---

### 2. HTTP server mode: Streamable HTTP / SSE (ChatGPT / Remote access)

To connect external agents (ChatGPT via HTTPS reverse proxy, remote instances, or web integrations), run `run_http.py`:

```bash
/absolute/path/to/MCP-Vinted/.venv/bin/python run_http.py
```

By default, the server listens on port **8006** at:
```text
http://127.0.0.1:8006/mcp/vinted
```

To expose the server behind an HTTPS reverse proxy (Nginx, Caddy, Cloudflare Tunnel), configure the following environment variables:

```bash
export MCP_HOST="127.0.0.1"
export MCP_PORT="8006"
export MCP_PATH="/mcp/vinted"
export MCP_PUBLIC_HOST="my-mcp-server.example.com"

python3 run_http.py
```

#### Example systemd Service (Linux)

```ini
[Unit]
Description=Vinted MCP Server
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/MCP-Vinted
Environment="MCP_HOST=127.0.0.1"
Environment="MCP_PORT=8006"
Environment="MCP_PATH=/mcp/vinted"
Environment="MCP_PUBLIC_HOST=localhost"
ExecStart=/path/to/MCP-Vinted/.venv/bin/python /path/to/MCP-Vinted/run_http.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

---

## ⚙️ Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `MCP_HOST` | `127.0.0.1` | HTTP bind IP address |
| `MCP_PORT` | `8006` | HTTP bind port |
| `MCP_PATH` | `/mcp/vinted` | Streamable HTTP endpoint path |
| `MCP_PUBLIC_HOST` | `localhost` | Allowed public hostname (`Host` header) |
| `LOG_LEVEL` | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

---

## 🧪 Tests & Validation

The automated test suite validates Pydantic models, Next.js RSC / JSON-LD decoding, country auto-detection, and async MCP tool execution:

```bash
.venv/bin/pytest tests -v
```

---

## 📚 Libraries & References

This project relies on the following open-source libraries and standards:
- **[Model Context Protocol (MCP)](https://github.com/modelcontextprotocol/python-sdk)**: Official Python SDK for interfacing AI agents with external tools.
- **[curl_cffi](https://github.com/yifeikong/curl_cffi)**: Python HTTP client built on libcurl with native TLS/JA3/JA4 and HTTP/2 browser impersonation.
- **[Pydantic](https://github.com/pydantic/pydantic)**: Data validation and typed JSON serialization.
- **[Starlette](https://www.starlette.io/) & [Uvicorn](https://www.uvicorn.org/)**: Asynchronous ASGI server for Streamable HTTP transport.

---

## ⚖️ License & Disclaimer

This project is released under the open-source **MIT License**.

It is an independent, unofficial project built for research and AI agent integration. Vinted is a registered trademark of Vinted, UAB. This project is neither affiliated with nor endorsed by Vinted.
