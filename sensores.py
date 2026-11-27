import time
import random
import threading
from database import save_reading

# Tentar importar bibliotecas de hardware
try:
    from gpiozero import OutputDevice
    import board
    import busio
    import adafruit_ads1x15.ads1115 as ADS
    from adafruit_ads1x15.analog_in import AnalogIn
    HAS_HARDWARE = True
except (ImportError, Exception):
    HAS_HARDWARE = False
    class OutputDevice:
        def __init__(self, pin, active_high=True, initial_value=False): self.pin = pin
        def on(self): print(f"[MOCK] GPIO {self.pin} LIGADO (ON)")
        def off(self): print(f"[MOCK] GPIO {self.pin} DESLIGADO (OFF)")

class SensorManager:
    def __init__(self):
        self.running = False
        self.current_data = {
            "ph": 7.0,
            "oil": 0.0,      # Percentagem de Óleo
            "level": 0.0,    # Litros atuais
            "level_percent": 0.0,
            "conductivity": 0.0, # uS/cm
            "turbidity": 0.0,    # NTU
            "tank_id": None,
            "tank_name": "Tanque Principal",
            "capacity": 500.0,
            "height": 500.0,   # Altura do tanque em centímetros (cm)
            "valve_open": False,
            "pump_running": False,
            "fill_active": False
        }
        
        # Configurações de Hardware
        self.PIN_VALVE = 24 
        self.PIN_PUMP = 16
        self.PIN_BUZZER = 23
        
        self.RESISTENCIA_SHUNT = 110.0
        self.CORRENTE_MINIMA_MA = 4.0
        self.CORRENTE_MAXIMA_MA = 20.0
        
        # Caudais (Litros)
        self.WATER_FLOW_RATE_L_MIN = 10.0  # 10 Litros por Minuto (ajustável)
        self.OIL_PUMP_RATE_L_SEC = 1.14    # 1.14 Litros por Segundo (Conforme pedido)
        
        # Inicializar Atuadores (Relés de Nível Baixo - Low Level Trigger)
        self.valvula = OutputDevice(self.PIN_VALVE, active_high=False, initial_value=False)
        self.bomba = OutputDevice(self.PIN_PUMP, active_high=False, initial_value=False)
        self.buzzer = OutputDevice(self.PIN_BUZZER, active_high=True, initial_value=False)
        
        # Canais ADS1115
        self.CH_LEVEL = 0
        self.CH_PH = 1
        self.CH_COND = 2
        self.CH_TURB = 3
        
        self.ads = None
        if HAS_HARDWARE:
            try:
                i2c = busio.I2C(board.SCL, board.SDA)
                self.ads = ADS.ADS1115(i2c, address=0x48)
                self.ads.gain = 1
            except Exception as e:
                print(f"[ERRO] Falha ao iniciar ADS1115: {e}")
        
        self.lock = threading.Lock()
        self.cancel_fill_flag = False

    def _read_voltage(self, channel):
        if not HAS_HARDWARE or not self.ads:
            return None
        try:
            return AnalogIn(self.ads, channel).voltage
        except Exception as e:
            print(f"Erro ao ler canal {channel}: {e}")
            return None

    def read_sensors(self):
        """Atualiza os dados dos sensores com base nas fórmulas do relatório."""
        with self.lock:
            # 1. NÍVEL (Canal 0)
            # A altura máxima agora em cm
            tank_height_cm = self.current_data["height"]
            v_level = self._read_voltage(self.CH_LEVEL)
            if v_level is not None:
                corrente_ma = (v_level / self.RESISTENCIA_SHUNT) * 1000.0
                # Se a corrente for inferior a 4.2mA, consideramos o tanque vazio (0)
                if corrente_ma > 4.2:
                    corrente_calc = min(max(corrente_ma, self.CORRENTE_MINIMA_MA), self.CORRENTE_MAXIMA_MA)
                    percent_sensor = (corrente_calc - self.CORRENTE_MINIMA_MA) / (self.CORRENTE_MAXIMA_MA - self.CORRENTE_MINIMA_MA)
                    # altura em cm = percent * altura_max_cm
                    altura_atual_cm = percent_sensor * tank_height_cm
                    self.current_data["level"] = round((altura_atual_cm / tank_height_cm) * self.current_data["capacity"], 1)
                else:
                    self.current_data["level"] = 0.0
            
            # 2. pH (Canal 1)
            # Fórmula: pH = -6.16 * V + 16.07
            v_ph = self._read_voltage(self.CH_PH)
            if v_ph is not None:
                self.current_data["ph"] = round(-6.16 * v_ph + 16.07, 2)
            
            # 3. CONDUTIVIDADE (Canal 2)
            # Fórmula: Cond (uS/cm) = 7205.5 * V - 442.4
            v_cond = self._read_voltage(self.CH_COND)
            if v_cond is not None:
                cond = 7205.5 * v_cond - 442.4
                self.current_data["conductivity"] = max(0, round(cond, 1))
            
            # 4. TURBIDEZ (Canal 3)
            # Fórmula: Turb (NTU) = -114.286 * V + 457.144
            v_turb = self._read_voltage(self.CH_TURB)
            if v_turb is not None:
                turb_val = -114.286 * v_turb + 457.144
                self.current_data["turbidity"] = max(0, min(400, round(turb_val, 1)))

            # 5. CONCENTRAÇÃO DE ÓLEO (Lógica baseada em Condutividade para escalas baixas)
            if v_cond is not None:
                cond = self.current_data["conductivity"]
                if cond < 100:
                    self.current_data["oil"] = 0.0
                else:
                    # Cálculo aproximado: (Cond - 84) / 276
                    oil_calc = (cond - 84.5) / 276.0
                    self.current_data["oil"] = round(max(0, oil_calc), 1)

            # 6. MOCK (Se não houver hardware ou o ADS1115 não foi detetado)
            if not HAS_HARDWARE or self.ads is None:
                if not self.current_data["valve_open"] and not self.current_data["pump_running"]:
                    self.current_data["ph"] = round(self.current_data["ph"] + random.uniform(-0.01, 0.01), 2)
                    self.current_data["oil"] = round(max(0, self.current_data["oil"] + random.uniform(-0.05, 0.05)), 1)
            
            # 7. Saneamento (Limitar pH à escala real)
            self.current_data["ph"] = max(0, min(14, self.current_data["ph"]))

            # 8. Percentagem de Nível
            self.current_data["level_percent"] = round((self.current_data["level"] / self.current_data["capacity"]) * 100, 1)

            # 9. Alerta Sonoro (Nível Crítico)
            if self.current_data["level_percent"] < 20 and self.current_data["level_percent"] > 0:
                if time.time() % 10 < 1: 
                    self.buzzer.on()
                    time.sleep(0.1)
                    self.buzzer.off()
            
        return self.current_data

    def start_monitoring(self, interval=5):
        self.running = True
        def loop():
            print("Iniciando monitorização de hardware...")
            while self.running:
                data = self.read_sensors()
                if data.get("tank_id"):
                    save_reading(
                        data["tank_id"], 
                        data["ph"], 
                        data["oil"], 
                        data["level_percent"],
                        data.get("conductivity", 0),
                        data.get("turbidity", 0)
                    )
                time.sleep(interval)
        
        thread = threading.Thread(target=loop, daemon=True)
        thread.start()

    def cancel_fill(self):
        """Interrompe imediatamente qualquer processo de enchimento em curso."""
        self.cancel_fill_flag = True
        print("[SISTEMA] Ordem de cancelamento recebida.")

    def process_fill(self, target_level_liters, oil_to_add_liters, target_oil_percent=None):
        """Lógica de controlo para reposição de água e óleo."""
        
        def filling_sequence():
            with self.lock:
                self.current_data["fill_active"] = True
                self.cancel_fill_flag = False

            try:
                # 1. FASE DE ÁGUA (Eletroválvula)
                current_lvl = self.current_data["level"]
                if target_level_liters > (current_lvl + 2): # Margem de 2L
                    print(f"[VÁLVULA] Iniciando enchimento de água até {target_level_liters:.1f}L")
                    with self.lock: self.current_data["valve_open"] = True
                    self.valvula.on()
                    
                    # Monitorizar nível enquanto enche
                    while self.current_data["level"] < target_level_liters:
                        if self.cancel_fill_flag:
                            print("[VÁLVULA] Cancelamento detetado.")
                            break
                        
                        # Atualizar sensor de nível mais frequentemente durante o enchimento
                        self.read_sensors()
                        time.sleep(1)
                        
                        # Simulação caso não haja hardware
                        if not HAS_HARDWARE:
                            with self.lock: self.current_data["level"] += 2.0 # Simula 2L/s
                    
                    self.valvula.off()
                    with self.lock: self.current_data["valve_open"] = False
                    print("[VÁLVULA] Água concluída.")
                    
                    if self.cancel_fill_flag: return

                # 2. FASE DE ÓLEO (Bomba)
                if oil_to_add_liters > 0:
                    with self.lock: self.current_data["pump_running"] = True
                    # Cálculo baseado em 1.14L por segundo
                    seconds = oil_to_add_liters / self.OIL_PUMP_RATE_L_SEC
                    print(f"[BOMBA] Adicionando {oil_to_add_liters:.2f}L de óleo. Tempo: {seconds:.2f}s")
                    
                    self.bomba.on()
                    start_time = time.time()
                    while (time.time() - start_time) < seconds:
                        if self.cancel_fill_flag:
                            print("[BOMBA] Cancelamento detetado. Parando...")
                            break
                        
                        if not HAS_HARDWARE:
                            time.sleep(0.1)
                            with self.lock: self.current_data["level"] += self.OIL_PUMP_RATE_L_SEC * 0.1
                        else:
                            time.sleep(0.05)
                    
                    self.bomba.off()
                    with self.lock: self.current_data["pump_running"] = False
                    
                    if self.cancel_fill_flag: return

                # 3. REFINAMENTO (Concentração final)
                if target_oil_percent is not None and target_oil_percent > 0 and not self.cancel_fill_flag:
                    print("[REFINAMENTO] Verificando concentração final...")
                    time.sleep(2) 
                    self.read_sensors()
                    
                    with self.lock:
                        current_oil = self.current_data["oil"]
                        # Se a concentração estiver baixa, adiciona um pouco mais de óleo
                        if current_oil < (target_oil_percent - 0.2): 
                            diff = target_oil_percent - current_oil
                            extra_oil = (diff / 100) * self.current_data["level"]
                            print(f"[REFINAMENTO] Concentração baixa ({current_oil}%). Adicionando +{extra_oil:.2f}L")
                            
                            self.current_data["pump_running"] = True
                            self.bomba.on()
                            
                            r_start = time.time()
                            r_seconds = extra_oil / self.OIL_PUMP_RATE_L_SEC
                            while (time.time() - r_start) < r_seconds:
                                if self.cancel_fill_flag: break
                                time.sleep(0.05)
                            
                            self.bomba.off()
                            self.current_data["pump_running"] = False

                if not self.cancel_fill_flag:
                    self.buzzer.on()
                    time.sleep(1)
                    self.buzzer.off()
                    print("[SISTEMA] Processo de reposição concluído.")
                else:
                    print("[SISTEMA] Processo interrompido.")

            finally:
                with self.lock:
                    self.current_data["fill_active"] = False
                    self.current_data["pump_running"] = False
                    self.current_data["valve_open"] = False
                self.bomba.off()
                self.valvula.off()

        threading.Thread(target=filling_sequence, daemon=True).start()


# Instância global
sensor_manager = SensorManager()
