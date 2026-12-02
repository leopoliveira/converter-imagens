# Conversa Imagens

Conversor de imagens local com interface web. Roda em `127.0.0.1` e processa tudo na sua máquina.

Formatos de saída: PNG, JPEG, WebP, BMP, TIFF e GIF. Opções de conversão: qualidade, redimensionamento (percentual ou dimensões, com ou sem proporção), rotação, espelhamento, escala de cinza e remoção de metadados (EXIF/ICC).

## Requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)

## Instalação

```bash
uv sync
```

## Execução

```bash
uv run conversa-imagens
```

Depois, abra http://127.0.0.1:8000 no navegador.

A escolha de pasta de saída usa a File System Access API, que exige Google Chrome ou Microsoft Edge.

## Testes

```bash
uv run pytest
```

Cobertura com relatório no terminal:

```bash
uv run pytest --cov=conversa_imagens --cov-report=term-missing
```

## Qualidade de código

```bash
uv run ruff check .
uv run ruff format .
uv run mypy src tests
```

## API

- `GET /api/health`: status do serviço.
- `GET /api/formats`: formatos de saída disponíveis.
- `POST /api/convert`: multipart com o campo `file` e as opções do formulário. Responde com a imagem convertida e os cabeçalhos `X-Output-Width`, `X-Output-Height` e `X-Output-Filename`.

Limites padrão: 50 MB por arquivo, 20.000 px por dimensão e 200 milhões de pixels de entrada.
