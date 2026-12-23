# Consulta de Preços (Atacado e Varejo)

Script em Python para coletar preços de um produto em marketplaces, atacadistas e agregadores, normalizando automaticamente a quantidade (**litro**, **quilo** ou **unidade/peça**) — inclusive em kits, galões ou condições mínimas de atacado — e exibindo o **Top 5 melhores preços por unidade**.

## Fontes suportadas

| Fonte | Slug | Status / Observação |
| --- | --- | --- |
| Tenda Atacado | `tenda` | API pública de catálogo com preços de **varejo e atacado** (`minQuantity`) |
| Buscapé | `buscape` | Agregador público (exibe ofertas via Amazon, Magalu, Americanas, etc.) |
| Zoom | `zoom` | Agregador público (exibe ofertas via Amazon, Magalu, etc.) |
| Mercado Livre | `mercadolivre` | API oficial — configure `MELI_ACCESS_TOKEN` no `.env` (sem token retorna HTTP 403) |
| Amazon BR | `amazon` | Coleta direta quando disponível; reporta bloqueios anti-bot de forma transparente |
| Shopee | `shopee` | Coleta direta quando disponível; reporta bloqueio/exigência de sessão autenticada |
| Google Shopping (SerpAPI) | `serpapi` | Agregador opcional via `SERPAPI_KEY` no `.env` (inclui Amazon, ML, Shopee, etc.) |

> O projeto **não tenta contornar CAPTCHAs ou bloqueios anti-bot**. Quando um marketplace bloqueia acesso automatizado, o status é exibido claramente no resumo da execução.

## Instalação

```bash
pip install -r requirements.txt
```

*(Opcional)* Copie `.env.example` para `.env` e preencha `MELI_ACCESS_TOKEN` e/ou `SERPAPI_KEY` se desejar habilitar a API oficial do Mercado Livre e o agregador Google Shopping.

## Uso

```bash
# Busca padrão (Top 5 com detecção automática da unidade)
python -m consulta_precos detergente

# Escolhendo unidade específica, quantidade do ranking e exclusões
python -m consulta_precos sabao liquido --unit L --top 10 --exclude refil

# Consultar apenas fontes específicas
python -m consulta_precos arroz --sources tenda,buscape

# Saída em JSON (ideal para automações)
python -m consulta_precos detergente --json
```

## Exemplos de normalização de unidade

- `Detergente Ypê Neutro 500ml` → `0,5 L`
- `Detergente Ypê Maçã 500ml` com atacado `mín. 6 un.` → `3 L`
- `Kit Detergente 12x500ml` → `6 L`
- `Sabão em Pó 1,6kg` → `1,6 kg`
- `Papel Higiênico 16 rolos` → `16 un`

## Testes

```bash
python -m unittest discover -s tests
```
