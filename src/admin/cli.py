"""
CLI command to start admin server.
"""
from __future__ import annotations
import typer
from pathlib import Path

app = typer.Typer(add_completion=False)


@app.command()
def main(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host to bind to"),
    port: int = typer.Option(5000, "--port", "-p", help="Port to bind to"),
    debug: bool = typer.Option(False, "--debug", "-d", help="Enable debug mode"),
):
    """
    Start the admin dashboard server.
    
    Examples:
        # Start on default port
        python -m src.admin.cli
        
        # Start on custom port
        python -m src.admin.cli --port 8080
        
        # Start with debug mode
        python -m src.admin.cli --debug
    """
    from src.admin.app import app as flask_app
    
    typer.echo(f"Starting admin dashboard on http://{host}:{port}")
    typer.echo("Press CTRL+C to stop")
    
    flask_app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    app()
