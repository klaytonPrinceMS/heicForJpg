# Segurança (LGPD)

O **heicForJpg** foi projetado com foco em privacidade e conformidade com a
**Lei Geral de Proteção de Dados (LGPD)**. Arquivos de origem biomédica
(laudos e resultados de exames) são convertidos **localmente**, sem envio a
serviços de terceiros.

## Controles de segurança implementados

| Controle | Descrição |
|----------|-----------|
| Conversão local | Todo o processamento ocorre na máquina do usuário. Nenhum dado deixa o ambiente. |
| Proteção contra path traversal | Validação de caminhos impede acessos a diretórios pai ou fora da pasta alvo. |
| Sanitização de logs | Caminhos absolutos nunca são expostos; apenas o nome do arquivo é exibido. |
| Permissões restritas | Arquivos de saída recebem `0o600` (somente o owner pode ler/escrever). |
| Hash de integridade | Cada arquivo convertido recebe um hash SHA-256 para verificação de integridade. |
| Metadados codificados | Resumo da conversão pode ser exibido em Base64 para transporte/armazenamento seguro. |

## Não-vazamento de dados pessoais

O módulo `sanitizar_caminho_para_exibicao()` retorna apenas o `basename` do
arquivo, impedindo que nomes de usuário, caminhos de diretório ou outras
informações pessoais apareçam nos logs ou na saída do programa.

```python
# Exemplo de uso seguro
from main import sanitizar_caminho_para_exibicao
from pathlib import Path

caminho = Path(r"C:\Usuários\Joao Silva\Documentos\laudo.heic")
print(sanitizar_caminho_para_exibicao(caminho))  # Saída: laudo.heic
```

## Recomendações de uso

* Execute o programa em um ambiente controlado.
* Não armazene arquivos JPG convertidos em pastas compartilhadas sem criptografia.
* Verifique o hash SHA-256 para confirmar a integridade dos arquivos convertidos.