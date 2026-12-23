# Pista

Plataforma Django para investigação de falhas em equipamentos industriais, com evidências
rastreáveis, histórico e hipóteses. **O técnico confirma a causa**: o sistema nunca transforma
histórico, manual ou hipótese em diagnóstico.

Este repositório contém, por enquanto, apenas a base do projeto (Django 5.2 LTS, Python 3.13,
PostgreSQL 17, Docker e CI).

## Como rodar com Docker

```bash
docker compose up --build
```

A aplicação fica em <http://localhost:8000>. Os valores padrão do `docker-compose.yml` servem
apenas para desenvolvimento local. Para personalizá-los, copie `.env.example` para `.env` e edite
(o `.env` nunca é versionado).

## Health check

```bash
curl http://localhost:8000/health/
```

- Banco acessível: HTTP 200 e `{"status": "ok", "database": "ok"}`
- Banco indisponível: HTTP 503 e `{"status": "error", "database": "unavailable"}`

O endpoint não exige login e não expõe versão nem detalhes internos.

## Desenvolvimento local e testes

Requer [uv](https://docs.astral.sh/uv/) e um PostgreSQL acessível (por exemplo, `docker compose up -d db`
com `POSTGRES_HOST=localhost` e as variáveis definidas no `.env` ou no ambiente).

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run python manage.py test
```

Usamos o **runner de testes do Django** (`manage.py test`) como padrão único: é o que o CI executa,
evita dependências extras e basta para o escopo atual.

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `DJANGO_SECRET_KEY` | — | Chave secreta. Obrigatória quando `DJANGO_DEBUG` é falso. |
| `DJANGO_DEBUG` | `False` | Ativa o modo de depuração. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hosts permitidos, separados por vírgula. |
| `POSTGRES_DB` | `pista` | Nome do banco. |
| `POSTGRES_USER` | `pista` | Usuário do banco. |
| `POSTGRES_PASSWORD` | vazio | Senha do banco. |
| `POSTGRES_HOST` | `db` | Host do banco. |
| `POSTGRES_PORT` | `5432` | Porta do banco. |

## Licença

Veja o arquivo [LICENSE](LICENSE).
