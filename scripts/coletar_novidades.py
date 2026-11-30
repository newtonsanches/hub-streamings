"""Coleta as estreias de cada streaming no Brasil pelo TMDB e grava data/novidades.json.

Roda no GitHub Actions (ver .github/workflows/novidades.yml) com o segredo TMDB_TOKEN.
Aceita o "Token de leitura da API" (começa com eyJ) ou a "Chave da API" (32 caracteres).

"Novidade" aqui = filme ou série lançado nos últimos DIAS dias que o TMDB diz estar
disponível naquele serviço no Brasil (dados de "onde assistir" fornecidos ao TMDB pelo JustWatch),
ordenado por popularidade. O TMDB não informa a data em que o título entrou no catálogo.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request

API = "https://api.themoviedb.org/3"
REGIAO = "BR"
DIAS = 120
POR_SERVICO = 15

# Serviço do site -> padrões do nome do provedor no TMDB (comparados em minúsculas).
# Os ids são descobertos a cada execução, para não depender de números fixos.
SERVICOS = {
    "netflix": [r"^netflix"],
    "primevideo": [r"^amazon prime video$", r"^amazon prime video with ads$"],
    "disneyplus": [r"^disney plus$", r"^disney\+$"],
    "hbomax": [r"^max$", r"^hbo max$"],
    "paramountplus": [r"^paramount plus$", r"^paramount\+$"],
    "globoplay": [r"^globoplay$"],
    "appletv": [r"^apple tv(\+| plus)?$"],
    "clarotvmais": [r"^claro tv\+?$", r"^claro video$"],
    "crunchyroll": [r"^crunchyroll$"],
    "youtube": [r"^youtube$", r"^youtube premium$", r"^google play movies$", r"^google tv$"],
}
# YouTube e Google Play vendem/alugam; os outros são por assinatura.
MONETIZACAO = {"youtube": "rent|buy"}

TOKEN = os.environ.get("TMDB_TOKEN", "").strip()


def get(caminho, **params):
    params.setdefault("language", "pt-BR")
    cabecalhos = {"accept": "application/json"}
    if TOKEN.startswith("eyJ"):
        cabecalhos["Authorization"] = "Bearer " + TOKEN
    else:
        params["api_key"] = TOKEN
    url = f"{API}{caminho}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=cabecalhos), timeout=30) as r:
        return json.load(r)


def provedores():
    """Todos os provedores de filmes e séries no Brasil: {nome_minúsculo: (id, nome)}."""
    todos = {}
    for tipo in ("movie", "tv"):
        for p in get(f"/watch/providers/{tipo}", watch_region=REGIAO).get("results", []):
            todos[p["provider_name"].strip().lower()] = (p["provider_id"], p["provider_name"])
    return todos


def ids_do_servico(padroes, todos):
    achados = [(pid, nome) for chave, (pid, nome) in todos.items() if any(re.search(p, chave) for p in padroes)]
    return sorted(set(achados))


def descobrir(tipo, ids, monetizacao, hoje):
    campo_data = "primary_release_date" if tipo == "movie" else "first_air_date"
    inicio = (hoje - dt.timedelta(days=DIAS)).isoformat()
    dados = get(
        f"/discover/{tipo}",
        watch_region=REGIAO,
        with_watch_providers="|".join(str(i) for i in ids),
        with_watch_monetization_types=monetizacao,
        sort_by="popularity.desc",
        include_adult="false",
        **{f"{campo_data}.gte": inicio, f"{campo_data}.lte": hoje.isoformat()},
    )
    itens = []
    for r in dados.get("results", []):
        data = r.get("release_date") if tipo == "movie" else r.get("first_air_date")
        titulo = r.get("title") if tipo == "movie" else r.get("name")
        if not titulo or not data:
            continue
        itens.append({
            "titulo": titulo,
            "tipo": "Filme" if tipo == "movie" else "Série",
            "data": data,
            "ano": data[:4],
            "popularidade": r.get("popularity", 0),
            "link": f"https://www.themoviedb.org/{tipo}/{r['id']}",
        })
    return itens


def main():
    if not TOKEN:
        sys.exit("Falta o segredo TMDB_TOKEN.")
    hoje = dt.date.today()
    todos = provedores()
    parecidos = sorted(nome for _, nome in todos.values() if re.search(r"apple|youtube|google", nome, re.I))
    print("Provedores Apple/YouTube/Google no TMDB:", ", ".join(parecidos) or "nenhum")
    saida = {"atualizado": hoje.isoformat(), "fonte": "TMDB (onde assistir: JustWatch)", "dias": DIAS, "servicos": {}}
    for servico, padroes in SERVICOS.items():
        ids = ids_do_servico(padroes, todos)
        if not ids:
            print(f"[aviso] {servico}: nenhum provedor do TMDB bateu com {padroes}")
            continue
        print(f"{servico}: " + ", ".join(f"{nome} (id {pid})" for pid, nome in ids))
        monet = MONETIZACAO.get(servico, "flatrate")
        itens = descobrir("movie", [i for i, _ in ids], monet, hoje) + descobrir("tv", [i for i, _ in ids], monet, hoje)
        itens.sort(key=lambda x: x["popularidade"], reverse=True)
        saida["servicos"][servico] = {
            "provedores": [nome for _, nome in ids],
            "itens": itens[:POR_SERVICO],
        }
        print(f"  {len(itens[:POR_SERVICO])} títulos")
    destino = os.path.join(os.path.dirname(__file__), "..", "data", "novidades.json")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=1)
    print("Gravado", os.path.normpath(destino))


if __name__ == "__main__":
    main()
