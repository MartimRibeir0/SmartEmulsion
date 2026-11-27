import lgpio
import time
import sys

# Configuração do GPIO para o Buzzer (conforme definido no projeto EmulsãoSmart)
BUZZER_GPIO = 23

def beep_buzzer(duration=0.5, beeps=3):
    """
    Faz o buzzer apitar.
    :param duration: Duração de cada beep em segundos.
    :param beeps: Número de beeps.
    """
    try:
        # Abre o chip GPIO (geralmente 0 no Raspberry Pi)
        h = lgpio.gpiochip_open(0)
        
        # Configura o pino como saída
        lgpio.gpio_claim_output(h, BUZZER_GPIO)
        
        print(f"[INFO] Iniciando {beeps} beeps no GPIO {BUZZER_GPIO}...")
        
        for i in range(beeps):
            print(f"[DEBUG] Beep {i+1}/{beeps}")
            # Liga o buzzer (Nível Alto)
            lgpio.gpio_write(h, BUZZER_GPIO, 1)
            time.sleep(duration)
            
            # Desliga o buzzer (Nível Baixo)
            lgpio.gpio_write(h, BUZZER_GPIO, 0)
            
            # Intervalo entre beeps
            if i < beeps - 1:
                time.sleep(0.2)
                
        # Fecha o chip GPIO
        lgpio.gpiochip_close(h)
        print("[INFO] Teste do buzzer concluído com sucesso.")
        
    except Exception as e:
        print(f"[ERROR] Erro ao acessar o GPIO: {e}")
        print("[HINT] Certifique-se de que o script está sendo executado em um Raspberry Pi com a biblioteca lgpio instalada.")

if __name__ == "__main__":
    # Permite passar o número de beeps como argumento
    num_beeps = 3
    if len(sys.argv) > 1:
        try:
            num_beeps = int(sys.argv[1])
        except ValueError:
            pass
            
    beep_buzzer(beeps=num_beeps)
