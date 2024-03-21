import typer

from app.db.seeders.seed_all import seed_all

app = typer.Typer()

@app.command()
def seedall():
    """Run All database seeders."""
    seed_all()

if __name__ == "__main__":
    app()
