import sys
from time import sleep
from gpiozero import OutputDevice

# CONFIGURAÇÃO DO PINO
# Usamos o GPIO 17 (Pino Físico 11). Podes alterar o número se ligaste a outro GPIO.
# active_high=False: Necessário porque o teu relé ativa com nível BAIXO (Low level trigger)
# initial_value=False: Garante que a válvula inicia FECHADA
PINO_RELE = 24
valvula = OutputDevice(PINO_RELE, active_high=False, initial_value=False)

def abrir_valvula():
    print("-> A abrir a eletroválvula (Relé LIGADO)...")
    valvula.on()

def fechar_valvula():
    print("-> A fechar a eletroválvula (Relé DESLIGADO)...")
    valvula.off()

# TESTE AUTOMÁTICO (Piscar/Ciclo de 5 segundos)
try:
    print("=== Controlo da Eletroválvula Iniciado ===")
    print("Pressione Ctrl+C para parar o programa de teste.\n")
    
    while True:
        abrir_valvula()
        sleep(5)  # Fica aberta durante 5 segundos
        
        fechar_valvula()
        sleep(5)  # Fica fechada durante 5 segundos

except KeyboardInterrupt:
    print("\n[AVISO] Teste interrompido pelo utilizador.")
finally:
    # O bloco 'finally' garante que a válvula fecha SEMPRE,
    # mesmo que o código tenha algum erro ou seja interrompido.
    fechar_valvula()
    print("=== Sistema desligado em segurança ===")
