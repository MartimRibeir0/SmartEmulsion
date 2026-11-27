# EmulPro — Monitorização e Reposição Automática de Emulsão de Óleo de Corte

Sistema embebido em **Raspberry Pi** que monitoriza e corrige automaticamente a emulsão de óleo de corte usada nas máquinas CNC da empresa **Aníbal H. Abrantes (AHA)**.

O EmulPro é a evolução do projeto [EmulsãoSmart](https://github.com/rafitamoreira/EmulsaoSmart) (2024/25). O sistema anterior só lia e registava pH, concentração e nível. O EmulPro acrescenta **automação ativa**: calcula e repõe a água e o óleo em falta para manter o tanque no nível e na concentração pretendidos.

<p align="center">
  <img src="docs/img/dashboard.png" alt="Dashboard principal do EmulPro" width="700">
</p>

> Projeto Informático — Licenciatura em Engenharia Informática, ESTG / Politécnico de Leiria, 2025/26.
> Autores: Martim Ribeiro (2231018) e Fábio Nunes (2231014).
> Orientação: Prof. Filipe Neves, Prof. Paulo Costa e Prof. João Galvão.

---

## Funcionalidades

- **Monitorização contínua** de pH, condutividade, turbidez, concentração de óleo e nível do tanque (leitura a cada 5 s).
- **Gestão de vários tanques**: cada tanque tem nome (ex.: a máquina CNC), capacidade (L) e altura (cm). Os cálculos adaptam-se a cada máquina.
- **Reposição automática** em três fases:
  1. Abre a eletroválvula de água até atingir a litragem alvo (nível verificado a cada segundo).
  2. Liga a bomba peristáltica o tempo necessário para a dose de óleo calculada.
  3. Espera a mistura estabilizar e faz uma micro-injeção de óleo se a concentração ficar mais de 0,2 % abaixo do alvo.
- **Calculadora de reposição**: o operador escolhe nível e concentração alvo, e a app mostra os litros de água e óleo a adicionar.
- **Fail-safe**:
  - Software: o botão de cancelar desliga bomba e válvula de imediato.
  - Hardware: eletroválvula normalmente fechada (NC) e relés *low-level trigger*. Sem energia, nada abre.
- **Alertas visuais e sonoros** (barra vermelha + buzzer) quando a concentração sai de 5–7 % ou o nível desce abaixo de 30 %.
- **Histórico**: gráficos SVG das últimas 20 leituras (pH, óleo, nível) e resumo dos últimos 7 dias.
- **Base de dados local SQLite**, sem servidor externo.
- **Modo de simulação**: sem hardware (ex.: num PC), a app arranca com valores simulados.

### Interface

| Seleção de tanques | Reposição |
|---|---|
| ![Seleção de tanques](docs/img/tanques.png) | ![Calculadora de reposição](docs/img/reposicao.png) |
| **Alertas** | **Configurações** |
| ![Alertas de concentração e nível](docs/img/alertas.png) | ![Configurações de e-mail e tanque](docs/img/configuracoes.png) |

## Hardware

| Componente | Modelo | Função |
|---|---|---|
| Microcomputador | Raspberry Pi 5 + Touch Display 2 (7") | Processamento e interface (1280×720) |
| ADC | ADS1115 (16 bits, I²C `0x48`) | Leitura dos sensores analógicos |
| Sensor de nível | Walfront, pressão hidrostática, 4–20 mA, 0–5 m | Nível contínuo do tanque |
| Sensor de pH | DFRobot SEN0169-V2 | pH |
| Sensor de condutividade | DFRobot Gravity V2 | Estimativa da concentração |
| Sensor de turbidez | DFRobot SEN0189 | Estimativa da concentração |
| Eletroválvula | BACOENG 3/4" NC, 24 V DC, 18 W | Entrada de água da rede |
| Bomba peristáltica | Kamoer KKDD-24S18A, 24 V DC, 15 W | Injeção de óleo (Alusol ABF 10) |
| Relés | 2× módulo relé 5 V, low-level trigger | Interface de potência para bomba e válvula |
| Fonte | Mean Well RS150-24 (24 V, 6,5 A, 156 W) | Alimentação de válvula, bomba e sensor de nível |

| Eletroválvula BACOENG 3/4" NC | Bomba peristáltica Kamoer |
|---|---|
| <img src="docs/img/eletrovalvula.png" alt="Eletroválvula BACOENG" width="250"> | <img src="docs/img/bomba-peristaltica.png" alt="Bomba peristáltica Kamoer" width="300"> |

### Ligações (conforme `sensores.py`)

| Sinal | Ligação |
|---|---|
| Eletroválvula (relé) | GPIO 24 |
| Bomba peristáltica (relé) | GPIO 16 |
| Buzzer | GPIO 23 |
| ADS1115 A0 | Sensor de nível (shunt de 110 Ω = 2× 220 Ω em paralelo) |
| ADS1115 A1 | pH |
| ADS1115 A2 | Condutividade |
| ADS1115 A3 | Turbidez |

O sinal de 4–20 mA do sensor de nível passa pelo shunt e é convertido em tensão que o ADS1115 lê. Uma leitura abaixo de 4,2 mA é tratada como tanque vazio.

| Ligações do sensor de nível | Sensor de nível num tanque CNC da AHA |
|---|---|
| ![Esquema de ligações Raspberry Pi, ADS1115, fonte 24 V e sensor de nível](docs/img/ligacoes-sensor-nivel.png) | <img src="docs/img/sensor-nivel-aha.jpg" alt="Sensor de nível mergulhado na emulsão" width="300"> |

A eletroválvula e a bomba ligam-se da mesma forma, cada uma com o seu relé: GPIO no `IN`, +24 V no `COM` e o atuador no `NO`.

| Ligações da eletroválvula | Ligações da bomba peristáltica |
|---|---|
| ![Esquema de ligações da eletroválvula com relé](docs/img/ligacoes-eletrovalvula.png) | ![Esquema de ligações da bomba peristáltica com relé](docs/img/ligacoes-bomba.png) |

## Modelos de cálculo

| Grandeza | Fórmula |
|---|---|
| pH | `pH = -6,16 × V + 16,07` |
| Condutividade (µS/cm) | `CE = 7205,5 × V - 442,4` (mínimo 0) |
| Turbidez (NTU) | `T = -114,286 × V + 457,144` (limitado a 0–400) |
| Nível (%) | `(I_mA - 4) / 16` |
| Volume (L) | `Nível % × Capacidade do tanque` |
| Óleo a adicionar (L) | `max(0, Volume final × Conc. alvo - Volume atual × Conc. atual)` |

O relatório descreve também um modelo de **regressão linear múltipla** para a concentração, obtido por calibração com amostras de 0–12 %:

```
C = -0,086612135 + 0,005758619 × CE - 0,011296349 × T
```

Na validação, o erro máximo foi de 1,2 pontos percentuais (amostra de 10 % lida como 8,8 %).

## Arquitetura de software

```
app.py         Ponto de entrada. Cria a janela pywebview em fullscreen (quiosque)
               e expõe a classe Bridge ao JavaScript.
sensores.py    SensorManager: leitura do ADS1115, conversões, controlo de
               válvula/bomba/buzzer e sequência de reposição (thread própria).
database.py    Acesso SQLite (emulsao_smart.db): tabelas tanks, sensor_readings
               (ON DELETE CASCADE) e settings.
templates/
  index.html   Interface SPA em HTML + Tailwind CSS.
scripts teste/ Scripts para testar cada atuador e o sensor de nível isoladamente.
```

A interface chama o Python através da API JavaScript do pywebview (`window.pywebview.api.<método>`):

| Método | Parâmetros | Descrição |
|---|---|---|
| `get_sensors()` | — | Leituras atuais e estado dos atuadores |
| `get_tanks()` | — | Lista de tanques |
| `save_tank(tank)` | `{id, name, capacity, height}` | Cria ou atualiza um tanque |
| `delete_tank(tank_id)` | `int` | Remove o tanque e o seu histórico |
| `sync_tank(tank)` | `{id, name, capacity, height}` | Define o tanque ativo |
| `get_history(tank_id)` | `int` | Últimas 20 leituras |
| `get_weekly(tank_id)` | `int` | Resumo dos últimos 7 dias |
| `trigger_fill(req)` | `{target_level_percent, target_oil_percent, oil_to_add}` | Inicia a reposição em segundo plano |
| `cancel_fill()` | — | Aborta a reposição em curso |

Todas devolvem JSON com `status` (`"success"` ou `"error"`) e, em caso de erro, `message`.

## Instalação

### No Raspberry Pi

1. Ativa o I²C:

   ```bash
   sudo raspi-config   # Interface Options → I2C → Enable
   ```

2. Instala as dependências do sistema para o backend GTK do pywebview:

   ```bash
   sudo apt install python3-gi gir1.2-webkit2-4.1
   ```

3. Cria o ambiente virtual e instala os pacotes:

   ```bash
   git clone https://github.com/MartimRibeir0/SmartEmulsion.git
   cd SmartEmulsion
   python3 -m venv --system-site-packages venv
   source venv/bin/activate
   pip install pywebview gpiozero adafruit-circuitpython-ads1x15
   ```

4. Arranca a aplicação:

   ```bash
   python app.py
   ```

### Num PC (modo simulação)

```bash
pip install pywebview
python app.py
```

Sem as bibliotecas de hardware, `sensores.py` usa valores simulados e escreve os comandos dos atuadores na consola (`[MOCK] GPIO ...`).

> `requirements.txt` foi gerado num ambiente Windows e inclui pacotes só para Windows (`pythonnet`, `clr-loader`). No Raspberry Pi, instala os pacotes do passo 3.

## Resultados dos testes

| Teste | Resultado |
|---|---|
| Sensor de nível (tanque de teste, 82,5 % teórico) | Leituras entre 80 % e 84 % |
| Volume num tanque CNC na AHA | ~200 L pela geometria vs ~205 L pela app |
| Bomba peristáltica (pedido de 300 ml de óleo) | 290–330 ml, conforme a posição da mangueira |
| Caudal real com Alusol ABF 10 | ~12 ml/s (nominal com água: 19 ml/s) |

## Limitações e trabalho futuro

- A estimativa da concentração depende de sensores que não são de grau industrial. O sensor de turbidez não pode ficar submerso de forma permanente.
- Medir a água reposta só pela variação de nível é sensível a oscilações de pressão. Recomenda-se um caudalímetro na linha de água.
- Alternativa para a concentração: um refratómetro em vez de condutividade + turbidez.
- Integração com a AHA: os dados podem ser recolhidos por Node-RED e guardados em InfluxDB/Grafana. Falta um flow Node-RED pré-configurado.
- O ecrã de Configurações tem os campos de e-mail SMTP e o botão "Enviar Agora". O envio de relatórios por e-mail não está neste repositório.

## Agradecimentos

À empresa **Aníbal H. Abrantes**, em especial ao Eng. João Godinho e ao Eng. João Almeida, e ao Departamento de Engenharia Eletrotécnica da ESTG.
