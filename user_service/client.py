import typer
import requests
from typing import Dict, Any
from rich import print
from rich.table import Table


app = typer.Typer()

API_BASE_URL = "http://localhost:8001"
session = requests.Session()


def create_table(data: Dict[str, Any], title: str) -> Table:
    """Create a formatted table from dictionary data."""
    table = Table(title=title)
    for key, value in data.items():
        table.add_row(str(key), str(value))
    return table


@app.command()
def register(username: str, email: str, password: str) -> None:
    """Register a new user with username, email, and password."""
    url = f"{API_BASE_URL}/api/register"
    data = {
        "username": username,
        "email": email,
        "password": password
    }
    response = session.post(url, json=data)

    if response.status_code == 200:
        print("[green]Registration successful[/green]")
        user = response.json()
        table = create_table(user, "Registered User")
        print(table)
    else:
        print(
            "[red]Registration failed "
            f"({response.status_code})[/red]: {response.text}"
        )


@app.command()
def login(email: str, password: str) -> None:
    """Login a user and store the access token for future requests."""
    url = f"{API_BASE_URL}/api/login"
    data = {
        "email": email,
        "password": password
    }
    response = session.post(url, json=data)

    if response.status_code == 200:
        print("[green]Login successful[/green]")
        token_data = response.json()
        print(f"[blue]Access Token:[/blue] {token_data['access_token']}")
        session.headers.update({
            "Authorization": f"Bearer {token_data['access_token']}"
        })
    else:
        print(
            "[red]Login failed "
            f"({response.status_code})[/red]: {response.text}"
        )


@app.command()
def profile() -> None:
    """Fetch and display the profile of the logged-in user."""
    url = f"{API_BASE_URL}/api/profile"
    response = session.get(url)

    if response.status_code == 200:
        print("[green]Profile fetched successfully[/green]")
        user = response.json()
        table = create_table(user, "User Profile")
        print(table)
    else:
        print(
            "[red]Failed to fetch profile "
            f"({response.status_code})[/red]: {response.text}"
        )


if __name__ == "__main__":
    app()
