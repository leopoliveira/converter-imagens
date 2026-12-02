# Conversa Imagens

Conversor de imagens local com interface web. Roda em `127.0.0.1` e processa tudo na sua máquina.

Formatos de saída: PNG, JPEG, WebP, BMP, TIFF e GIF. Opções de conversão: qualidade, redimensionamento (percentual ou dimensões, com ou sem proporção), rotação, espelhamento, escala de cinza, remoção de metadados (EXIF/ICC) e ajustes de imagem (nitidez, brilho, contraste e saturação). Os ajustes melhoram a aparência, mas não recuperam detalhes perdidos.

## Uso rápido (Windows)

Não é preciso saber programar nem ter Python instalado. Basta ter internet na primeira execução.

1. **`Instalar.bat`** (opcional): instala o `uv` e prepara o ambiente, incluindo o Python. Só precisa rodar uma vez.
2. **`Iniciar.bat`**: abre o programa. Se o ambiente ainda não estiver pronto, ele chama o `Instalar.bat` sozinho. O navegador abre em http://127.0.0.1:8000. Para encerrar, feche a janela preta.

Use o Google Chrome ou o Microsoft Edge, que permitem escolher a pasta de destino.

## Desenvolvimento

### Requisitos

- [uv](https://docs.astral.sh/uv/) (instala o Python 3.12 automaticamente)

### Instalação

```bash
uv sync
```

### Execução

```bash
uv run conversa-imagens
```

O navegador padrão abre automaticamente em http://127.0.0.1:8000 assim que o servidor estiver pronto.

A escolha de pasta de saída usa a File System Access API, que exige Google Chrome ou Microsoft Edge.

### Testes

```bash
uv run pytest
```

Cobertura com relatório no terminal:

```bash
uv run pytest --cov=conversa_imagens --cov-report=term-missing
```

### Qualidade de código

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
