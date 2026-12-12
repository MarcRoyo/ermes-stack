# Docker Compose wrapper

Docker Compose should normally be executed through:

```text
tools/compose.py
```

For example:

```bash
poetry run python -m tools.compose up -d
```

Task provides the normal user-facing interface, so in most cases use:

```bash
task up
```

instead.

The wrapper is responsible for:

- loading `config.yaml`
- building the Docker Compose environment
- creating persistent data directories
- executing Docker Compose
- providing additional commands such as the simplified service status
