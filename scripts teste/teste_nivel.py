import time
import board
import busio
import adafruit_ads1x15.ads1115 as ADS
from adafruit_ads1x15.analog_in import AnalogIn

# Configuração da comunicação I2C usando os pinos nativos (Pino 3 e Pino 5)
i2c = busio.I2C(board.SCL, board.SDA)

# Inicializar o ADS1115. O endereço 0x48 é o padrão (ADDR ligado ao GND)
ads = ADS.ADS1115(i2c, address=0x48)

# Configurar o ganho (PGA). 
# Um ganho de 1 permite ler tensões até +/- 4.096V, ideal para o teu máximo de 2.2V.
ads.gain = 1

# SOLUÇÃO DEFINITIVA: Usar diretamente o número 0 em vez da constante ADS.P0
chan = AnalogIn(ads, 0)

# Constantes físicas da tua montagem
RESISTENCIA_SHUNT = 110.0      # Duas resistências de 220 ohms em paralelo
ALTURA_MAXIMA_METROS = 5.0     # O limite do teu sensor
CORRENTE_MINIMA_MA = 4.0       # Corrente a 0 metros
CORRENTE_MAXIMA_MA = 20.0      # Corrente a 5 metros

print("A iniciar leitura do sensor de nível...")
print("Prime CTRL+C para parar.")
print("-" * 50)

try:
    while True:
        # 1. Ler a tensão diretamente do ADS1115
        tensao_v = chan.voltage
        
        # 2. Converter Tensão para Corrente (Lei de Ohm: I = V / R)
        # O resultado é em Amperes, multiplicamos por 1000 para ter miliamperes (mA)
        corrente_ma = (tensao_v / RESISTENCIA_SHUNT) * 1000.0
        
        # 3. Converter Corrente para Altura (Metros)
        # Se a corrente for inferior a ~3.8mA, o circuito está aberto ou o sensor desligado
        if corrente_ma < 3.8:
            estado = "ERRO (Circuito Aberto)"
            altura = 0.0
        else:
            estado = "OK"
            # Limitar a 4mA para evitar alturas negativas devido a pequenas flutuações de ruído
            corrente_calc = max(corrente_ma, CORRENTE_MINIMA_MA)
            
            # Regra de três simples para a escala 4-20mA (variação de 16mA)
            variacao_corrente = CORRENTE_MAXIMA_MA - CORRENTE_MINIMA_MA
            percentagem = (corrente_calc - CORRENTE_MINIMA_MA) / variacao_corrente
            altura = percentagem * ALTURA_MAXIMA_METROS

        # Mostrar os resultados na consola
        print(f"[{estado}] Tensão: {tensao_v:.3f}V | Corrente: {corrente_ma:.2f}mA | Nível: {altura:.4f} m")
        
        # Aguardar 1 segundo antes da próxima leitura
        time.sleep(1)

except KeyboardInterrupt:
    print("\nLeitura terminada pelo utilizador.")
