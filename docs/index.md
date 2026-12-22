# heicForJpg
conversor de arquivos heic para jpg


Software nasceu da necessidade de converter arquivos extenção HEIC, oriundos de laboratorios biomedicos, com laudos e resultados de exames de municipes, a fim de evitar compartilhamento destes dados com sites de terceiros sem o devido controle previsto pela LGPD, nasceu a necessidade de conversão local.

![Versão](https://img.shields.io/badge/version-1.0.261208-blue?style=for-the-badge)
![Licença](https://img.shields.io/badge/license-MIT-green?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.13-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)
![Poetry](https://img.shields.io/badge/deps-Poetry-60A5FA?style=for-the-badge)

---

## Instalação e uso

### Windows via executável
```bash
Baixar o executável heicjpg.exe 
```
https://github.com/klaytonPrinceMS/heicForJpg/blob/main/output/heicjpg.exe
```
criar uma pasta, Exemplo C:\converter
colocar dentro desta pasta o executavle heicjpg.exe e os arquivos.heic que precisam ser convertidos para jpg 
executar um duplo clique no arquivo heicjpg.exe e aguardar a conversão
```



### Modos de instalação e uso via codigo fonte em qualquer outro sistema operacional

### 2. Instalar Poetry e pipx

```bash
py -m pip install --user pipx
py -m pipx ensurepath
```
Feche o terminal e abra novamente na pasta do projeto
```bash
pipx install poetry
```

Clonar o repositorio.

```bash
git clone https://github.com/klaytonPrinceMS/heicForJpg.git
cd heicForJpg
```
****

### 2. Instalar Python na versão do projeto e ativar ambiente virtual e instalar dependencias

Confirmar versão do python no projeto, na data da elaboração deste manual era a versão minima 3.13
```bash
poetry python install 3.13
poetry env use 3.13
poetry install
```

## Executando

### Modo padrão (sem argumentos)

```bash
poetry run python main.py
```

## Estrutura

```
.
├── docs/               # Documentação MkDocs
├── output/             # Pasta com os executaveis gerados apartir do codigo python
├── site/               # Arquivos usados na documentação do MkDocs
├── .gitattributes      # Arquivo padrão de atributos do git
├── exemple.heic        # Arquivo de exemplo usado em testes de execução
├── LICENSE             # Arquivo de licença de uso do software
├── main.py             # Entry point (raiz)
├── mkdocs.yml          # Arquivo padrão do MkDocs
├── pyproject.toml      # Arquivo padrão toml
└── README.md           # Documentação básica
```
---

## Autor

**PRINCE, K.B.**
📧 klayton.prince.ms@gmail.com
🐙 [@klaytonPrinceMS](https://github.com/klaytonPrinceMS)


---

## Agradecimentos
Agradecimentos especiais a todos que contribuíram para o desenvolvimento deste sistema.

---

<div style="text-align: center;">@2026</div>
