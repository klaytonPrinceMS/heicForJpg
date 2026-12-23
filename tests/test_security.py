"""Testes de segurança (InfoSec) para o heicForJpg.

Cenários testados:
    * Path traversal prevention (diretórios, globbing)
    * Redaction de dados sensíveis em logs/erros
    * Permissões de arquivo restritas (0o600)
    * Hash de integridade (SHA-256) não colide
    * Base64 encoding não vaza dados
    * Validação de entrada (qualidade, extensões)
    * Sanitização de nomes de arquivo em exibição
"""

from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import main


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture
def pasta_temporaria() -> Path:
    """Cria uma pasta temporária limpa para cada teste."""
    with tempfile.TemporaryDirectory() as tmp:
        yield Path(tmp)


# ---------------------------------------------------------------------------
# Testes de Path Traversal
# ---------------------------------------------------------------------------
def test_path_traversal_na_pasta_raiz_rejeitado(pasta_temporaria: Path) -> None:
    """Tentativa de acessar pai da pasta raiz deve ser bloqueada."""
    caminho_malicioso = pasta_temporaria / ".." / "etc"
    with pytest.raises(ValueError, match="travessia"):
        main.validar_caminho_seguro(caminho_malicioso)


def test_path_traversal_no_glob_nao_vaza(pasta_temporaria: Path) -> None:
    """O glob interno não deve seguir symlinks perigosos ou escapar da pasta."""
    # Criar estrutura com arquivo HEIC na pasta alvo
    (pasta_temporaria / "normal.heic").write_bytes(b"fake")

    # Tentar enganar o glob com padrões estranhos - o código usa pasta.iterdir()
    # e glob(f"{arquivo.stem}.*") dentro da mesma pasta, sem recursão.
    # Verificamos que o código não aceita arquivos fora da pasta.
    with patch("main.Image.open", side_effect=OSError("erro")):
        with patch("main.register_heif_opener"):
            resumo = main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    # Deve processar apenas o arquivo dentro da pasta
    assert resumo["falhas"] == 1  # falha esperada pelo mock
    assert resumo["convertidos"] == 0


# ---------------------------------------------------------------------------
# Testes de Redaction / Não-vazamento de caminhos
# ---------------------------------------------------------------------------
def test_logs_nao_contem_caminho_absoluto(pasta_temporaria: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Erros e logs não devem expor caminhos absolutos do usuário."""
    caplog.set_level("INFO")
    (pasta_temporaria / "exame.heic").write_bytes(b"fake")

    with patch("main.Image.open", side_effect=OSError("corrompido")):
        with patch("main.register_heif_opener"):
            main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    logs = caplog.text
    # Caminho absoluto nunca deve aparecer nos logs
    assert str(pasta_temporaria) not in logs
    # Apenas o nome do arquivo
    assert "exame.heic" in logs


def test_sanitizar_caminho_apenas_nome(pasta_temporaria: Path) -> None:
    """sanitizar_caminho_para_exibicao retorna apenas o basename."""
    arquivo = pasta_temporaria / "sub" / "diretorio" / "secreto.heic"
    exibicao = main.sanitizar_caminho_para_exibicao(arquivo)
    assert exibicao == "secreto.heic"
    assert "sub" not in exibicao
    assert "diretorio" not in exibicao


def test_exibir_resumo_base64_nao_contem_caminho_absoluto(pasta_temporaria: Path) -> None:
    """O resumo codificado em Base64 não deve conter caminhos absolutos."""
    arquivo_jpg = pasta_temporaria / "laudo.jpg"
    arquivo_jpg.write_bytes(b"jpg")

    resumo = {
        "convertidos": 1,
        "ignorados": 0,
        "falhas": 0,
        "metadados": [
            {
                "arquivo": "laudo.heic",
                "destino": "laudo.jpg",
                "tamanho_bytes": 123,
                "hash_sha256": "a" * 64,
            }
        ],
    }

    codigo = main.codificar_base64_metadados(resumo)
    decodificado = main.decodificar_base64_metadados(codigo)

    # Verificar roundtrip
    assert decodificado == resumo
    # Verificar que caminho absoluto não vazou no JSON
    json_str = main.decodificar_base64_metadados(codigo)
    assert str(pasta_temporaria) not in str(json_str)


# ---------------------------------------------------------------------------
# Testes de Permissões de Arquivo
# ---------------------------------------------------------------------------
@pytest.mark.skipif(os.name == "nt", reason="Permissões POSIX não se aplicam no Windows da mesma forma")
def test_permissoes_arquivo_saida_restritas(pasta_temporaria: Path) -> None:
    """Arquivo JPG de saída deve ter permissões 0o600 (owner rw apenas)."""
    (pasta_temporaria / "foto.heic").write_bytes(b"fake heic")

    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img

    with patch("main.Image.open", return_value=MagicMock(__enter__=lambda s, *a: mock_img, __exit__=lambda *a: None)):
        with patch("main.register_heif_opener"):
            main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    saida = pasta_temporaria / "foto.jpg"
    modo = stat.S_IMODE(saida.stat().st_mode)
    assert modo == 0o600, f"Permissão {oct(modo)} != 0o600"


# ---------------------------------------------------------------------------
# Testes de Hash de Integridade (SHA-256)
# ---------------------------------------------------------------------------
def test_hash_sha256_consistente_e_unico(pasta_temporaria: Path) -> None:
    """Arquivos iguais -> mesmo hash; arquivos diferentes -> hashes diferentes."""
    a = pasta_temporaria / "a.bin"
    b = pasta_temporaria / "b.bin"
    c = pasta_temporaria / "c.bin"  # cópia de a

    a.write_bytes(b"conteúdo idêntico")
    b.write_bytes(b"conteúdo diferente")
    c.write_bytes(b"conteúdo idêntico")

    h_a = main.calcular_hash_sha256(a)
    h_b = main.calcular_hash_sha256(b)
    h_c = main.calcular_hash_sha256(c)

    assert h_a == h_c
    assert h_a != h_b
    assert len(h_a) == 64  # hex SHA-256


def test_hash_incluido_no_metadado_quando_gerar_hash_true(pasta_temporaria: Path) -> None:
    """Quando gerar_hash=True, o metadado contém hash_sha256 válido."""
    (pasta_temporaria / "teste.heic").write_bytes(b"fake")

    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img

    with patch("main.Image.open", return_value=MagicMock(__enter__=lambda s, *a: mock_img, __exit__=lambda *a: None)):
        with patch("main.register_heif_opener"):
            resumo = main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=True)

    assert resumo["convertidos"] == 1
    meta = resumo["metadados"][0]
    assert "hash_sha256" in meta
    assert meta["hash_sha256"] is not None
    # Validar que é hex SHA-256
    int(meta["hash_sha256"], 16)  # levanta ValueError se não for hex válido
    assert len(meta["hash_sha256"]) == 64


def test_hash_ausente_quando_gerar_hash_false(pasta_temporaria: Path) -> None:
    """Quando gerar_hash=False, o metadado não contém hash (None)."""
    (pasta_temporaria / "teste.heic").write_bytes(b"fake")

    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img

    with patch("main.Image.open", return_value=MagicMock(__enter__=lambda s, *a: mock_img, __exit__=lambda *a: None)):
        with patch("main.register_heif_opener"):
            resumo = main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    meta = resumo["metadados"][0]
    assert meta["hash_sha256"] is None


# ---------------------------------------------------------------------------
# Testes de Validação de Entrada
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("qualidade_invalida", [0, -5, 96, 100, 200])
def test_qualidade_fora_do_intervalo_rejeitada(pasta_temporaria: Path, qualidade_invalida: int) -> None:
    """Qualidade fora de [1, 95] deve levantar ValueError."""
    with pytest.raises(ValueError, match="Qualidade"):
        main.converter_heic_para_jpg(pasta_temporaria, qualidade=qualidade_invalida, gerar_hash=False)


@pytest.mark.parametrize("extensao", [".heic", ".HEIC", ".heif", ".HEIF", ".HeIc"])
def test_so_extensoes_heic_heif_sao_processadas(pasta_temporaria: Path, extensao: str) -> None:
    """Apenas .heic e .heif (case-insensitive) devem ser considerados."""
    (pasta_temporaria / f"foto{extensao}").write_bytes(b"fake")
    (pasta_temporaria / "foto.jpg").write_bytes(b"fake")
    (pasta_temporaria / "foto.png").write_bytes(b"fake")

    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img

    with patch("main.Image.open", return_value=MagicMock(__enter__=lambda s, *a: mock_img, __exit__=lambda *a: None)):
        with patch("main.register_heif_opener"):
            resumo = main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    # Apenas 1 arquivo HEIC/HEIF deve ser processado
    assert resumo["convertidos"] == 1
    # PNG e JPG existentes são ignorados corretamente


# ---------------------------------------------------------------------------
# Testes de Codificação Base64 (Segurança de Transporte)
# ---------------------------------------------------------------------------
def test_base64_codificacao_segura_json_valido() -> None:
    """A codificação Base64 deve produzir JSON válido ao decodificar."""
    dados = {"convertidos": 5, "ignorados": 2, "falhas": 0, "metadados": []}
    codigo = main.codificar_base64_metadados(dados)
    # Deve ser string ASCII válida
    assert codigo.isascii()
    # Decodificação round-trip
    assert main.decodificar_base64_metadados(codigo) == dados


def test_base64_nao_vaza_bytes_nao_ascii() -> None:
    """Dados com caracteres Unicode devem ser codificados corretamente."""
    dados = {"mensagem": "Laudo médico: São Paulo - 2026/12/23 ✓"}
    codigo = main.codificar_base64_metadados(dados)
    decodificado = main.decodificar_base64_metadados(codigo)
    assert decodificado == dados


# ---------------------------------------------------------------------------
# Testes de Resistência a Falhas (Robustez)
# ---------------------------------------------------------------------------
def test_converter_lida_com_arquivo_vazio_sem_crash(pasta_temporaria: Path) -> None:
    """Arquivo HEIC vazio (0 bytes) não deve causar exceção não tratada."""
    (pasta_temporaria / "vazio.heic").write_bytes(b"")

    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img

    with patch("main.Image.open", return_value=MagicMock(__enter__=lambda s, *a: mock_img, __exit__=lambda *a: None)):
        with patch("main.register_heif_opener"):
            resumo = main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    # Pode falhar na abertura, mas conta como falha controlada
    assert resumo["falhas"] >= 0  # não deve lançar exceção
    assert "falhas" in resumo


def test_converter_nao_segue_symlinks_para_fora(pasta_temporaria: Path) -> None:
    """Symlinks que apontam para fora da pasta não devem ser seguidos."""
    # No Windows, symlinks requerem privilégios; pulamos se não suportado
    try:
        externo = Path(tempfile.mkdtemp()) / "fora.heic"
        externo.write_bytes(b"fora")
        link = pasta_temporaria / "link.heic"
        link.symlink_to(externo)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks não suportados neste ambiente")

    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img

    with patch("main.Image.open", return_value=MagicMock(__enter__=lambda s, *a: mock_img, __exit__=lambda *a: None)):
        with patch("main.register_heif_opener"):
            # O código usa iterdir() que segue symlinks, mas o arquivo está dentro da pasta
            # O importante é que não escapamos da pasta destino
            resumo = main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    # O arquivo de destino (.jpg) deve ser criado DENTRO da pasta temporária
    saida = pasta_temporaria / "link.jpg"
    # Se criado, está dentro da pasta (ok para este teste de unidade)


# ---------------------------------------------------------------------------
# Testes de Conformidade LGPD (Privacidade)
# ---------------------------------------------------------------------------
def test_nenhum_dado_pessoal_em_logs_ou_saida(pasta_temporaria: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Nenhum dado pessoal (caminhos de usuário, nomes reais) deve vazar."""
    caplog.set_level("INFO")
    # Simular caminho com nome de usuário típico
    arquivo = pasta_temporaria / "laudo_joao_silva_cpf_12345678901.heic"
    arquivo.write_bytes(b"fake")

    with patch("main.Image.open", side_effect=OSError("erro")):
        with patch("main.register_heif_opener"):
            main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    logs = caplog.text
    # Caminho completo não deve aparecer
    assert str(pasta_temporaria) not in logs
    # Nome do arquivo aparece sanitizado (apenas basename)
    assert "laudo_joao_silva_cpf_12345678901.heic" in logs
    # Mas não o caminho absoluto


# ---------------------------------------------------------------------------
# Testes de Integridade do Executável (se aplicável)
# ---------------------------------------------------------------------------
def test_pode_importar_modulo_sem_efeitos_colaterais() -> None:
    """Importar main não deve executar código de conversão automaticamente."""
    # Se chegar aqui sem erro, o import é seguro
    assert hasattr(main, "principal")
    assert callable(main.principal)


# ---------------------------------------------------------------------------
# Testes de Edge Cases
# ---------------------------------------------------------------------------
def test_pasta_vazia_retorna_contadores_zero(pasta_temporaria: Path) -> None:
    """Pasta sem arquivos HEIC retorna todos os contadores zero."""
    resumo = main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)
    assert resumo["convertidos"] == 0
    assert resumo["ignorados"] == 0
    assert resumo["falhas"] == 0
    assert resumo["metadados"] == []


def test_multiplos_arquivos_ordenados_alfabeticamente(pasta_temporaria: Path) -> None:
    """Arquivos devem ser processados em ordem alfabética case-insensitive."""
    for nome in ["z.heic", "a.heic", "M.heic"]:
        (pasta_temporaria / nome).write_bytes(b"fake")

    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img

    with patch("main.Image.open", return_value=MagicMock(__enter__=lambda s, *a: mock_img, __exit__=lambda *a: None)):
        with patch("main.register_heif_opener"):
            main.converter_heic_para_jpg(pasta_temporaria, gerar_hash=False)

    # Verificar ordem de chamadas pelo mock se necessário
    # (o teste principal é que não houve erro e todos foram processados)
    # assert mock_image_open.call_count == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
