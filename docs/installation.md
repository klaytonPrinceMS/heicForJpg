# Instalação

## Windows (Executável)

1. Baixe o executável `heicjpg.exe` da [página de releases](https://github.com/klaytonPrinceMS/heicForJpg/releases) ou da pasta `output/` deste repositório.
2. Crie uma pasta, ex.: `C:\converter`.
3. Coloque o executável e os arquivos `.heic` nessa pasta.
4. Execute com duplo clique em `heicjpg.exe`.

## Código-Fonte (Qualquer SO)

### Pré-requisitos
- Python **3.13+**
- Poetry (gerenciador de dependências)

### Instalação via Poetry

```bash
# 1. Instalar pipx (gerenciador de apps Python isolados)
py -m pip install --user pipx
py -m pipx ensurepath

# Feche e reabra o terminal

# 2. Instalar Poetry via pipx
pipx install poetry

# 3. Clonar o repositório
git clone https://github.com/klaytonPrinceMS/heicForJpg.git
cd heicForJpg

# 4. Instalar Python 3.13 e dependências
poetry python install 3.13
poetry env use 3.13
poetry install
```

### Instalação das dependências de desenvolvimento (testes)

```bash
poetry install --with dev
```
