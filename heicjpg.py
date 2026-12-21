from __future__ import annotations

from pathlib import Path
import sys
from PIL import Image
from pillow_heif import register_heif_opener


def obter_pasta_execucao() -> Path:
    """Retorna a pasta do executável (.exe) ou do script (.py) em execução.

    Returns:
        Path: Caminho absoluto do diretório onde o programa está.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def converter_heic_para_jpg(pasta: Path, qualidade: int = 90) -> dict[str, int]:
    """Converte arquivos .heic/.heif da pasta para .jpg se ainda não existir .jpg.

    Args:
        pasta: Diretório de origem e destino.
        qualidade: Qualidade JPEG entre 1 e 95.

    Returns:
        dict[str, int]: Contadores de convertidos, ignorados e falhas.
    """
    register_heif_opener()

    extensoes_heic = {".heic", ".heif"}
    resumo = {"convertidos": 0, "ignorados": 0, "falhas": 0}

    for arquivo in sorted(pasta.iterdir(), key=lambda item: item.name.lower()):
        if not arquivo.is_file():
            continue
        if arquivo.suffix.lower() not in extensoes_heic:
            continue

        # Evita sobrescrever se já existir foto.jpg ou foto.JPG
        ja_existe_jpg = any(
            candidato.is_file() and candidato.suffix.lower() in {".jpg", ".jpeg"}
            for candidato in arquivo.parent.glob(f"{arquivo.stem}.*")
        )
        if ja_existe_jpg:
            resumo["ignorados"] += 1
            print(f"Ignorado (já existe JPG): {arquivo.name}")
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
            resumo["convertidos"] += 1
            print(f"Convertido: {arquivo.name} -> {destino.name}")
        except Exception as erro:
            resumo["falhas"] += 1
            print(f"Falha ao converter '{arquivo.name}': {erro}")

    return resumo


def principal() -> None:
    """Executa a conversão em lote na pasta do programa."""
    pasta_alvo = obter_pasta_execucao()
    print(f"Pasta de execução: {pasta_alvo}")

    resumo = converter_heic_para_jpg(pasta_alvo)
    print(
        "Resumo -> "
        f"Convertidos: {resumo['convertidos']} | "
        f"Ignorados: {resumo['ignorados']} | "
        f"Falhas: {resumo['falhas']}"
    )


if __name__ == "__main__":
    principal()
