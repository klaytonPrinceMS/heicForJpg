# Uso

## Modo padrão (sem argumentos)

O programa converte todos os arquivos `.heic` e `.heif` encontrados na pasta
de execução para `.jpg`, ignorando aqueles que já possuem um `.jpg` com o mesmo nome.

```bash
poetry run python main.py
```

Saída de exemplo:

```
Pasta de execução: C:\converter
Convertido: laudo1.heic -> laudo1.jpg
Convertido: exame2.heic -> exame2.jpg
Ignorado (já existe JPG): resultado3.heic

=== Resumo da Conversão (heicForJpg) ===
Convertidos : 2
Ignorados   : 1
Falhas      : 0
```

## Execução via executável (Windows)

1. Baixe o executável `heicjpg.exe` da [página de releases](https://github.com/klaytonPrinceMS/heicForJpg/releases)
2. Crie uma pasta, ex.: `C:\converter`
3. Coloque o executável e os arquivos `.heic` nessa pasta
4. Execute com duplo clique em `heicjpg.exe`

## Recursos de segurança (LGPD)

* A conversão é feita **localmente** — nenhum dado é enviado a serviços de terceiros.
* Os logs exibem apenas o **nome do arquivo**, nunca caminhos absolutos.
* Arquivos de saída recebem permissões restritas (`0o600` no POSIX).
* Cada conversão pode gerar um **hash SHA-256** de integridade.
* Metadados podem ser exibidos codificados em **Base64** para transporte seguro.