"""Lê o feed público do canal no YouTube e grava videos.json para a home do site.

Roda no GitHub Actions (.github/workflows/videos.yml) a cada 30 min. Também dá para rodar à mão:
  python .github/atualizar_videos.py
Só usa o feed RSS público (vídeos públicos). Sem chave, sem token.
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CANAL = "UCvRI6txYWs-RvxypZA0kVZQ"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CANAL}"
SAIDA = Path(__file__).resolve().parent.parent / "videos.json"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}


def resumo(desc):
    """Primeiro parágrafo da descrição (o 'lide' do vídeo), sem hashtags."""
    p = re.split(r"\n\s*\n", (desc or "").strip())[0]
    p = re.sub(r"#\w+", "", p).strip()
    return p[:280]


def main():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (noticiasimplificada.github.io)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raiz = ET.fromstring(r.read())
    videos = []
    for e in raiz.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", "", NS)
        titulo = e.findtext("a:title", "", NS)
        grupo = e.find("media:group", NS)
        desc = grupo.findtext("media:description", "", NS) if grupo is not None else ""
        stats = grupo.find("media:community/media:statistics", NS) if grupo is not None else None
        short = "#shorts" in titulo.lower()
        videos.append({
            "id": vid,
            "titulo": re.sub(r"\s*#shorts\s*", " ", titulo, flags=re.I).strip(),
            "data": e.findtext("a:published", "", NS),
            "resumo": resumo(desc),
            "short": short,
            "views": int(stats.get("views", 0)) if stats is not None else 0,
            "link": f"https://www.youtube.com/shorts/{vid}" if short else f"https://www.youtube.com/watch?v={vid}",
        })
    if not videos:
        sys.exit("feed vazio: mantendo o videos.json anterior")
    novo = json.dumps({"canal": CANAL, "videos": videos}, ensure_ascii=False, indent=1)
    if SAIDA.exists() and SAIDA.read_text(encoding="utf-8") == novo:
        print("sem mudanças")
        return
    SAIDA.write_text(novo, encoding="utf-8")
    print(f"{len(videos)} vídeos → {SAIDA.name}")


if __name__ == "__main__":
    main()
