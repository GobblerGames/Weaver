# Docker deployment

```yaml
services:
  gamebot:
    build: .
    env_file: [.env]
    ports: ["8080:8080"]
    volumes:
      - bot-data:/data
      - ./config.yaml:/config/config.yaml:ro
    environment:
      CONFIG_PATH: /config/config.yaml

volumes:
  bot-data:
```

Copy `.env.example`, set the credentials, and run:

```sh
docker compose up --build -d
```

Expose `/github/webhook` or a project-specific webhook path through HTTPS.
