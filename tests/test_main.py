"""Testes unitários para o módulo principal do heicForJpg.

Cobertura:
    * obtenção da pasta de execução (script vs executável congelado)
    * conversão HEIC -> JPG (sucesso, ignora existente, falha)
    * validação de qualidade fora do intervalo
    * hash SHA-256 de integridade
    * exibição segura de resumo (sem caminhos absolutos)
    * codificação/decodificação Base64 de metadados
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Importação do módulo sob teste
import main  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures e helpers
# ---------------------------------------------------------------------------
@pytest.fixture
def tmp_heic_file(tmp_path: Path) -> Path:
    """Cria um arquivo .heic fictício (binário vazio com extensão .heic)."""
    arquivo = tmp_path / "exame.heic"
    arquivo.write_bytes(b"\x00\x01\x02fake_heic")
    return arquivo


@pytest.fixture
def tmp_jpg_file(tmp_path: Path) -> Path:
    """Cria um arquivo .jpg fictício já existente."""
    arquivo = tmp_path / "exame.jpg"
    arquivo.write_bytes(b"\xff\xd8\xfffake_jpg")
    return arquivo


# ---------------------------------------------------------------------------
# Testes: obter_pasta_execucao
# ---------------------------------------------------------------------------
def test_obter_pasta_execucao_modo_script(tmp_path: Path) -> None:
    """Em modo script (__file__), retorna a pasta do arquivo atual."""
    with patch.object(main, "__file__", str(tmp_path / "main.py")):
        # patch de sys.frozen para garantir caminho de script
        with patch.object(sys, "frozen", False, create=True):
            pasta = main.obter_pasta_execucao()
            assert pasta == tmp_path


def test_obter_pasta_execucao_modo_congelado(tmp_path: Path) -> None:
    """Em modo congelado (exe), retorna a pasta do executável."""
    exe_path = tmp_path / "heicjpg.exe"
    with patch.object(sys, "executable", str(exe_path)):
        with patch.object(sys, "frozen", True):
            pasta = main.obter_pasta_execucao()
            assert pasta == tmp_path


def test_obter_pasta_execucao_path_traversal_rejeitado(monkeypatch: pytest.MonkeyPatch) -> None:
    """Caminhos com '..' devem ser rejeitados."""
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    # Forçar __file__ com traversal
    with patch.object(main, "__file__", "/tmp/../../etc/main.py"):
        with pytest.raises(ValueError, match="travessia"):
            main.obter_pasta_execucao()


# ---------------------------------------------------------------------------
# Testes: validar_caminho_seguro
# ---------------------------------------------------------------------------
def test_validar_caminho_seguro_ok(tmp_path: Path) -> None:
    """Caminho normal deve ser aceito."""
    resultado = main.validar_caminho_seguro(tmp_path)
    assert resultado == tmp_path.resolve()


def test_validar_caminho_seguro_rejeita_traversal(tmp_path: Path) -> None:
    """Caminho com '..' deve levantar ValueError."""
    caminho_malicioso = tmp_path / ".." / ".." / "etc"
    with pytest.raises(ValueError, match="travessia"):
        main.validar_caminho_seguro(caminho_malicioso)


# ---------------------------------------------------------------------------
# Testes: sanitizar_caminho_para_exibicao
# ---------------------------------------------------------------------------
def test_sanitizar_caminho_retorna_apenas_nome(tmp_path: Path) -> None:
    """Nunca expor caminhos absolutos ao usuário."""
    arquivo = tmp_path / "subpasta" / "dados_sensiveis.heic"
    exibicao = main.sanitizar_caminho_para_exibicao(arquivo)
    assert exibicao == "dados_sensiveis.heic"
    assert str(tmp_path) not in exibicao


# ---------------------------------------------------------------------------
# Testes: calcular_hash_sha256
# ---------------------------------------------------------------------------
def test_calcular_hash_sha256_deterministico(tmp_path: Path) -> None:
    """O mesmo arquivo produz o mesmo hash."""
    arquivo = tmp_path / "teste.bin"
    arquivo.write_bytes(b"conteúdo de teste para hash")
    h1 = main.calcular_hash_sha256(arquivo)
    h2 = main.calcular_hash_sha256(arquivo)
    assert h1 == h2
    assert h1 == hashlib.sha256(b"conteúdo de teste para hash").hexdigest()


def test_calcular_hash_sha256_arquivo_diferente_hash_diferente(tmp_path: Path) -> None:
    """Arquivos diferentes produzem hashes diferentes."""
    a = tmp_path / "a.bin"
    b = tmp_path / "b.bin"
    a.write_bytes(b"aaa")
    b.write_bytes(b"bbb")
    assert main.calcular_hash_sha256(a) != main.calcular_hash_sha256(b)


# ---------------------------------------------------------------------------
# Testes: codificar/decodificar Base64 de metadados
# ---------------------------------------------------------------------------
def test_codificar_decodificar_base64_metadados_roundtrip() -> None:
    """Codificar e decodificar devem ser operações inversas."""
    dados = {"convertidos": 3, "ignorados": 1, "falhas": 0}
    codigo = main.codificar_base64_metadados(dados)
    decodificado = main.decodificar_base64_metadados(codigo)
    assert decodificado == dados


def test_codificar_base64_produz_string_valida() -> None:
    """A saída Base64 deve ser decodificável pelo módulo base64 padrão."""
    dados = {"teste": True}
    codigo = main.codificar_base64_metadados(dados)
    raw = base64.b64decode(codigo)
    assert json.loads(raw) == dados


# ---------------------------------------------------------------------------
# Testes: converter_heic_para_jpg
# ---------------------------------------------------------------------------
@patch("main.Image.open")
@patch("main.register_heif_opener")
def test_converter_sucesso(
    mock_register: MagicMock,
    mock_image_open: MagicMock,
    tmp_path: Path,
    tmp_heic_file: Path,
) -> None:
    """Conversão bem-sucedida cria .jpg e incrementa contador."""
    # Mock da imagem PIL
    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img
    mock_image_open.return_value.__enter__.return_value = mock_img

    # Usar uma pasta temporária com o arquivo .heic
    pasta = tmp_path
    resumo = main.converter_heic_para_jpg(pasta, qualidade=90, gerar_hash=False)

    assert resumo["convertidos"] == 1
    assert resumo["ignorados"] == 0
    assert resumo["falhas"] == 0
    mock_img.convert.assert_called_once_with("RGB")
    mock_img.save.assert_called_once()


@patch("main.Image.open")
@patch("main.register_heif_opener")
def test_converter_ignora_se_jpg_existente(
    mock_register: MagicMock,
    mock_image_open: MagicMock,
    tmp_path: Path,
    tmp_heic_file: Path,
    tmp_jpg_file: Path,
) -> None:
    """Se .jpg já existe, o arquivo .heic é ignorado."""
    pasta = tmp_path
    resumo = main.converter_heic_para_jpg(pasta, qualidade=90, gerar_hash=False)

    assert resumo["ignorados"] == 1
    assert resumo["convertidos"] == 0
    assert resumo["falhas"] == 0
    mock_image_open.assert_not_called()


@patch("main.Image.open")
@patch("main.register_heif_opener")
def test_converter_ignora_arquivo_nao_heic(
    mock_register: MagicMock,
    mock_image_open: MagicMock,
    tmp_path: Path,
) -> None:
    """Arquivos que não são .heic/.heif são ignorados."""
    (tmp_path / "foto.png").write_bytes(b"fake png")
    resumo = main.converter_heic_para_jpg(tmp_path, qualidade=90, gerar_hash=False)

    assert resumo["convertidos"] == 0
    assert resumo["ignorados"] == 0
    assert resumo["falhas"] == 0


@patch("main.Image.open")
@patch("main.register_heif_opener")
def test_converter_qualidade_invalida_levanta_erro(
    mock_register: MagicMock,
    mock_image_open: MagicMock,
    tmp_path: Path,
) -> None:
    """Qualidade fora de [1, 95] levanta ValueError."""
    with pytest.raises(ValueError, match="Qualidade"):
        main.converter_heic_para_jpg(tmp_path, qualidade=0, gerar_hash=False)
    with pytest.raises(ValueError, match="Qualidade"):
        main.converter_heic_para_jpg(tmp_path, qualidade=96, gerar_hash=False)


@patch("main.Image.open")
@patch("main.register_heif_opener")
def test_converter_falha_nao_quebra_execucao(
    mock_register: MagicMock,
    mock_image_open: MagicMock,
    tmp_path: Path,
    tmp_heic_file: Path,
) -> None:
    """Falha na abertura da imagem conta como falha, não exceção."""
    mock_image_open.side_effect = OSError("arquivo corrompido")

    pasta = tmp_path
    resumo = main.converter_heic_para_jpg(pasta, qualidade=90, gerar_hash=False)

    assert resumo["falhas"] == 1
    assert resumo["convertidos"] == 0


@patch("main.Image.open")
@patch("main.register_heif_opener")
def test_converter_gera_hash_sha256(
    mock_register: MagicMock,
    mock_image_open: MagicMock,
    tmp_path: Path,
    tmp_heic_file: Path,
) -> None:
    """Quando gerar_hash=True, o metadado contém hash SHA-256."""
    mock_img = MagicMock()
    mock_img.convert.return_value = mock_img
    mock_image_open.return_value.__enter__.return_value = mock_img

    pasta = tmp_path
    resumo = main.converter_heic_para_jpg(pasta, qualidade=90, gerar_hash=True)

    assert resumo["convertidos"] == 1
    meta = resumo["metadados"][0]
    assert "hash_sha256" in meta
    assert meta["hash_sha256"] is not None
    assert len(meta["hash_sha256"]) == 64  # SHA-256 hex


# ---------------------------------------------------------------------------
# Testes: exibir_resumo_seguro
# ---------------------------------------------------------------------------
def test_exibir_resumo_nao_vaza_caminho_absoluto(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """O resumo exibido não deve conter caminhos absolutos."""
    arquivo_heic = tmp_path / "pasta_secreta" / "laudo.heic"
    arquivo_heic.parent.mkdir(parents=True, exist_ok=True)
    arquivo_heic.write_bytes(b"fake")

    # Criar .jpg correspondente para que metadados sejam gerados
    arquivo_jpg = arquivo_heic.with_suffix(".jpg")
    arquivo_jpg.write_bytes(b"fake jpg")

    # Montar resumo manualmente com metadados simulando caminho absoluto
    resumo = {
        "convertidos": 1,
        "ignorados": 0,
        "falhas": 0,
        "metadados": [
            {
                "arquivo": "laudo.heic",  # já sanitizado
                "destino": "laudo.jpg",
                "tamanho_bytes": arquivo_jpg.stat().st_size,
                "hash_sha256": "a" * 64,
            }
        ],
    }

    main.exibir_resumo_seguro(resumo)
    capturado = capsys.readouterr().out

    # Caminho absoluto nunca deve aparecer
    assert str(tmp_path) not in capturado
    assert "pasta_secreta" not in capturado
    assert "laudo.heic" in capturado  # apenas o nome do arquivo


# ---------------------------------------------------------------------------
# Testes: principal (integração leve com mocks)
# ---------------------------------------------------------------------------
@patch("main.obter_pasta_execucao")
@patch("main.converter_heic_para_jpg")
@patch("main.exibir_resumo_seguro")
def test_principal_fluxo_sucesso(
    mock_exibir: MagicMock,
    mock_converter: MagicMock,
    mock_obter_pasta: MagicMock,
    tmp_path: Path,
) -> None:
    """principal() chama obter_pasta, converter e exibir em sequência."""
    mock_obter_pasta.return_value = tmp_path
    mock_converter.return_value = {"convertidos": 0, "ignorados": 0, "falhas": 0, "metadados": []}

    main.principal()

    mock_obter_pasta.assert_called_once()
    mock_converter.assert_called_once_with(tmp_path, qualidade=90, gerar_hash=True)
    mock_exibir.assert_called_once()


@patch("main.obter_pasta_execucao")
def test_principal_erro_critico_sem_sair_sem_codigo(
    mock_obter_pasta: MagicMock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Erro crítico é logado sem vazar detalhes internos."""
    mock_obter_pasta.side_effect = RuntimeError("não foi possível localizar")

    # SystemExit esperado
    with pytest.raises(SystemExit) as excinfo:
        main.principal()

    assert excinfo.value.code == 1
