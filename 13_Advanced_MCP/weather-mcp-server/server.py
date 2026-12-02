"""
weather-mcp-server/server.py  --  an MCP server with one tool: get_weather(city).

Unlike the time server, this one runs over HTTP on http://127.0.0.1:8000/mcp, so it
is a separate long-running process. START IT FIRST in its own terminal:
    python3 weather-mcp-server/server.py
runner.py then connects to the URL. The data is a small fixed dictionary (demo only).
"""
from fastmcp import FastMCP


# The name shown to clients when they connect.
mcp = FastMCP("Weather Server")


@mcp.tool()
def get_weather(city: str):
    """
    Return weather information for a city.
    """

    # Demo data. A real server would call a weather API here.
    weather_data = {
        "Delhi": "Sunny, 32°C",
        "Paris": "Cloudy, 9°C",
        "Sydney": "Rainy, 29°C",
        "London": "Partly cloudy, 15°C"}

    # .get() returns the fallback text for cities we do not know.
    return weather_data.get(
        city,
        "Weather data not available."
    )


if __name__ == "__main__":
    print(
        "Starting Weather MCP Server..."
    )

    # HTTP transport: keeps running and listens on the given host and port.
    mcp.run(
        transport = "http",
        host = "127.0.0.1",
        port = 8000
    )
