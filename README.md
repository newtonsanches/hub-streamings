# Hub de Streamings

Site pessoal para filmes e séries: as assinaturas de streaming (plano, valor, situação), uma busca que abre cada serviço já pesquisando o título e as estreias de cada serviço no Brasil.

## Como funciona

- **Site estático** (`index.html`), feito para o GitHub Pages. Pode ser instalado no celular como app.
- **Assinaturas**: preenchidas no próprio site e guardadas só no aparelho (localStorage). Nada de dado pessoal fica no repositório, que é público.
- **Estreias**: `scripts/coletar_novidades.py` consulta a API do TMDB e grava `data/novidades.json`. Roda todo dia pelo GitHub Actions (`.github/workflows/novidades.yml`), com o segredo `TMDB_TOKEN`.
  - "Estreia" = filme ou série lançado nos últimos 120 dias que o TMDB indica como disponível no serviço no Brasil, ordenado por popularidade. O TMDB não informa o dia em que o título entrou no catálogo.
  - Os códigos dos provedores são descobertos a cada execução pelo nome; o log da Action mostra quais foram encontrados.
- **Logins**: as senhas dos streamings ficam no Cofre, nunca neste repositório.

## Publicar (quando sair do rascunhos)

1. Criar o repositório público `newtonsanches/hub-streamings` e copiar o conteúdo desta pasta para a raiz (incluindo `.github/`).
2. Settings > Pages: branch `main`, pasta raiz. Endereço: https://newtonsanches.github.io/hub-streamings/
3. Settings > Secrets and variables > Actions: criar `TMDB_TOKEN` com o Token de leitura da API do TMDB.
4. Actions > "Novidades dos streamings" > Run workflow (primeira coleta).
5. Cadastrar na Vitrine (`newtonsanches.github.io`, `apps.json`).

Este produto usa a API do TMDB, mas não é endossado nem certificado pelo TMDB.
