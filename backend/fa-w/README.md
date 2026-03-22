# Fastapi workspace



**boostrap project**
```bash
# from backend repository
uv init fa-w
uv init --lib fa-w/packages/service-common
uv init --app fa-w/services/client-service

uv add --dev pytest httpx
``` 