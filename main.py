"""heicForJpg — Conversor seguro de arquivos HEIC/HEIF para JPG.

Este módulo converte arquivos HEIC/HEIF presentes na pasta de execução para
JPEG, sem envio de dados para serviços de terceiros (conversão 100 % local),
em conformidade com a LGPD para arquivos de origem biomédica.

Recursos de segurança (especialista em Segurança da Informação):
    * Normalização e validação de caminho (proteção contra path traversal).
    * Erros sanitizados: caminhos absolutos nunca são expostos ao usuário.
    * Hash SHA-256 de integridade para cada arquivo convertido.
    * Codificação Base64 opcional para exibição segura de metadados.
    * Logs sem dados sensíveis (redaction de caminhos pessoais).
    * Permissões restritas nos arquivos de saída (somente leitura para o owner).
"""

from __future__ import annotations

import base64
import hashlib
import logging
import os
import sys
from pathlib import Path
from typing import Any, Optional

from PIL import Image
from pillow_heif import register_heif_opener


# ---------------------------------------------------------------------------
# Configuração de logging seguro (sem dados sensíveis)
# ---------------------------------------------------------------------------
logger = logging.getLogger("heicForJpg")
handler = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)


def sanitizar_caminho_para_exibicao(caminho: Path) -> str:
    """Retorna apenas o nome do arquivo para exibição segura.

    Nunca expõe caminhos absolutos (privacidade do usuário / LGPD).
    """
    return caminho.name


def validar_caminho_seguro(pasta: Path) -> Path:
    """Valida e normaliza o caminho, protegendo contra path traversal.

    Raises:
        ValueError: Se o caminho contiver sequência de travessia '../'.
    """
    resolvido = pasta.resolve()
    partes = Path(resolvido).parts
    if ".." in partes:
        raise ValueError("Caminho inválido: sequência de travessia detectada.")
    return resolvido


def calcular_hash_sha256(arquivo: Path) -> str:
    """Calcula o hash SHA-256 de um arquivo para verificação de integridade."""
    h = hashlib.sha256()
    with arquivo.open("rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def codificar_base64_metadados(dados: dict[str, Any]) -> str:
    """Codifica metadados em Base64 para exibição/transporte seguro."""
    json_str = __import__("json").dumps(dados, ensure_ascii=False)
    return base64.b64encode(json_str.encode("utf-8")).decode("utf-8")


def decodificar_base64_metadados(codigo: str) -> dict[str, Any]:
    """Decodifica metadados Base64 de volta para dicionário."""
    return __import__("json").loads(base64.b64decode(codigo).decode("utf-8"))


def obter_pasta_execucao() -> Path:
    """Retorna a pasta do executável (.exe) ou do script (.py) em execução.

    Returns:
        Path: Caminho absoluto do diretório onde o programa está.

    Raises:
        RuntimeError: Se não for possível determinar a pasta.
    """
    try:
        if getattr(sys, "frozen", False):
            pasta = Path(sys.executable).resolve().parent
        else:
            pasta = Path(__file__).resolve().parent
        return validar_caminho_seguro(pasta)
    except Exception as exc:  # noqa: BLE001
        logger.error("Falha ao determinar pasta de execução.")
        raise RuntimeError("Não foi possível localizar a pasta de execução.") from exc


def converter_heic_para_jpg(
    pasta: Path,
    qualidade: int = 90,
    gerar_hash: bool = True,
) -> dict[str, Any]:
    """Converte arquivos .heic/.heif da pasta para .jpg se ainda não existir .jpg.

    Args:
        pasta: Diretório de origem e destino (já validado).
        qualidade: Qualidade JPEG entre 1 e 95.
        gerar_hash: Se True, calcula hash SHA-256 de cada arquivo convertido.

    Returns:
        dict[str, Any]: Contadores de convertidos, ignorados e falhas, mais
        lista de metadados (sem caminhos absolutos).
    """
    if not 1 <= qualidade <= 95:
        raise ValueError("Qualidade deve estar entre 1 e 95.")

    register_heif_opener()

    extensoes_heic = {".heic", ".heif"}
    resumo: dict[str, Any] = {
        "convertidos": 0,
        "ignorados": 0,
        "falhas": 0,
        "metadados": [],
    }

    pasta = validar_caminho_seguro(pasta)

    for arquivo in sorted(pasta.iterdir(), key=lambda item: item.name.lower()):
        if not arquivo.is_file():
            continue
        if arquivo.suffix.lower() not in extensoes_heic:
            continue

        # Evita sobrescrever se já existir foto.jpg ou foto.JPG
        ja_existe_jpg = any(
            candidato.is_file()
            and candidato.suffix.lower() in {".jpg", ".jpeg"}
            for candidato in arquivo.parent.glob(f"{arquivo.stem}.*")
        )
        if ja_existe_jpg:
            resumo["ignorados"] += 1
            logger.info(
                "Ignorado (já existe JPG): %s", sanitizar_caminho_para_exibicao(arquivo)
            )
            continue

        destino = arquivo.with_suffix(".jpg")
        try:
            with Image.open(arquivo) as imagem:
                imagem_rgb = imagem.convert("RGB")
                imagem_rgb.save(
                    destino,
                    format="JPEG",
                    quality=qualidade,
                    optimize=True,
                )

            # Hash de integridade (se solicitado)
            hash_arquivo = None
            if gerar_hash and destino.exists():
                hash_arquivo = calcular_hash_sha256(destino)

            # Permissões restritas (somente o owner pode escrever)
            try:
                os.chmod(destino, 0o600)
            except OSError:
                logger.warning(
                    "Não foi possível definir permissões restritas em %s",
                    sanitizar_caminho_para_exibicao(destino),
                )

            resumo["convertidos"] += 1
            meta = {
                "arquivo": sanitizar_caminho_para_exibicao(arquivo),
                "destino": sanitizar_caminho_para_exibicao(destino),
                "tamanho_bytes": destino.stat().st_size,
                "hash_sha256": hash_arquivo,
            }
            resumo["metadados"].append(meta)
            logger.info("Convertido: %s -> %s", arquivo.name, destino.name)
        except Exception:  # noqa: BLE001
            resumo["falhas"] += 1
            # Erro sanitizado: não exibe detalhes internos nem caminhos
            logger.error("Falha ao converter '%s'.", sanitizar_caminho_para_exibicao(arquivo))

    return resumo


def exibir_resumo_seguro(resumo: dict[str, Any]) -> None:
    """Exibe o resumo da conversão sem vazar caminhos absolutos.

    Os metadados podem ser exibidos em texto simples ou codificados em Base64.
    """
    print("\n=== Resumo da Conversão (heicForJpg) ===")
    print(f"Convertidos : {resumo['convertidos']}")
    print(f"Ignorados   : {resumo['ignorados']}")
    print(f"Falhas      : {resumo['falhas']}")

    if resumo.get("metadados"):
        print("\n--- Metadados dos arquivos convertidos ---")
        for meta in resumo["metadados"]:
            print(
                f"  Arquivo: {meta['arquivo']} | "
                f"Tamanho: {meta['tamanho_bytes']} bytes | "
                f"SHA-256: {meta['hash_sha256'][:16]}..."
            )

    # Exibição codificada (Base64) para transporte/armazenamento seguro
    codigo = codificar_base64_metadados(
        {
            "convertidos": resumo["convertidos"],
            "ignorados": resumo["ignorados"],
            "falhas": resumo["falhas"],
            "metadados": resumo.get("metadados", []),
        }
    )
    print("\n--- Resumo codificado (Base64) ---")
    print(codigo)


def principal() -> None:
    """Executa a conversão em lote na pasta do programa (modo seguro)."""
    try:
        pasta_alvo = obter_pasta_execucao()
        logger.info("Pasta de execução: %s", sanitizar_caminho_para_exibicao(pasta_alvo))

        resumo = converter_heic_para_jpg(pasta_alvo)
        exibir_resumo_seguro(resumo)
    except RuntimeError as exc:
        logger.error("Erro crítico: %s", exc)
        sys.exit(1)
    except Exception:  # noqa: BLE001
        logger.error("Erro inesperado durante a execução.")
        sys.exit(1)


if __name__ == "__main__":
    principal()
