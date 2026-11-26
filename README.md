# SmartEmulsion

Sistema de monitorização e reposição automática de emulsão (óleo + água) para tanques de máquinas-ferramenta. Uma API em **FastAPI** lê os sensores (pH, concentração de óleo e nível), guarda o histórico em **SQLite** e controla a bomba peristáltica de óleo e a eletroválvula de água. Inclui um painel web para acompanhar o estado do tanque e pedir enchimentos.

Relatório completo: [RelatorioSmartEmulsion.pdf](RelatorioSmartEmulsion.pdf).

## Funcionalidades

- Leitura periódica (a cada 5 s) de pH, concentração de óleo e nível do tanque, com registo em base de dados.
- Histórico das últimas leituras e resumo dos últimos 7 dias (pH máximo, nível médio, óleo máximo).
- Enchimento controlado: a bomba de óleo funciona por tempo (taxa de 1,14 L/min) e a válvula de água fecha quando o nível alvo é atingido.
- Configuração do nome e capacidade do tanque a partir do painel.
- Painel web (Jinja2 + Tailwind CSS) servido pela própria API.

> **Nota:** a leitura dos sensores e os atuadores estão atualmente simulados em `sensores.py`. A integração com o hardware real (ADS1115 e GPIO) ainda não está implementada.

## Tecnologias

Python 3.9+, FastAPI, Uvicorn, Jinja2, Pydantic, SQLite.

## Executar

```bash
pip install fastapi uvicorn jinja2
python database.py   # cria as tabelas em emulsao_smart.db
python main.py       # arranca em http://localhost:5000
```

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Painel web |
| GET | `/api/sensors` | Leitura atual dos sensores e estado da bomba/válvula |
| GET | `/api/sensors/history?tank_name=` | Últimas 20 leituras |
| GET | `/api/sensors/weekly?tank_name=` | Resumo diário dos últimos 7 dias |
| POST | `/api/sync_tank` | Define nome e capacidade do tanque |
| POST | `/api/fill` | Inicia um enchimento (nível alvo e óleo/água a adicionar) |

A documentação interativa fica disponível em `http://localhost:5000/docs`.

## Estrutura

```text
main.py        Rotas da API e arranque do servidor
sensores.py    Leitura dos sensores e controlo da bomba/válvula
database.py    Esquema SQLite, gravação e consultas do histórico
templates/     Painel web
```
