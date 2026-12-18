import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Serveur de développement : local uniquement, sans débogueur
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=8000, debug=False)
