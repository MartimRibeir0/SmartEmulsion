import webview
import threading
import os
import sys
from sensores import sensor_manager
from database import init_db, get_history, get_weekly_summary, save_reading, get_tanks, save_tank, delete_tank

class Bridge:
    def get_tanks(self):
        try:
            return get_tanks()
        except Exception as e:
            print(f"[ERRO] Falha ao carregar tanques: {e}")
            return []

    def save_tank(self, tank):
        try:
            save_tank(
                tank.get("name"), 
                float(tank.get("capacity")), 
                float(tank.get("height")), 
                tank.get("id")
            )
            return {"status": "success"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def delete_tank(self, tank_id):
        try:
            delete_tank(tank_id)
            return {"status": "success"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def sync_tank(self, tank):
        try:
            sensor_manager.current_data["tank_id"] = tank.get("id")
            sensor_manager.current_data["tank_name"] = tank.get("name", "Tanque")
            sensor_manager.current_data["capacity"] = float(tank.get("capacity", 500))
            sensor_manager.current_data["height"] = float(tank.get("height", 5.0))
            print(f"[BRIDGE] Tanque sincronizado: ID {sensor_manager.current_data['tank_id']} - {sensor_manager.current_data['tank_name']}")
            return {"status": "success"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def get_history(self, tank_id):
        try:
            return get_history(tank_id)
        except Exception as e:
            print(f"[ERRO] Falha ao obter histórico: {e}")
            return []

    def get_weekly(self, tank_id):
        try:
            return get_weekly_summary(tank_id)
        except Exception as e:
            print(f"[ERRO] Falha ao obter resumo semanal: {e}")
            return []

    def get_sensors(self):
        return sensor_manager.read_sensors()

    def trigger_fill(self, req):
        try:
            capacity = sensor_manager.current_data["capacity"]
            target_lvl_pct = float(req.get("target_level_percent", 0))
            target_oil_pct = float(req.get("target_oil_percent", 0))
            oil_to_add = float(req.get("oil_to_add", 0))
            
            target_liters = (target_lvl_pct / 100) * capacity
            
            print(f"[BRIDGE] Iniciando enchimento: Alvo {target_liters}L ({target_lvl_pct}%), Óleo {oil_to_add}L")
            
            # Iniciar processo de enchimento em background com refinamento
            sensor_manager.process_fill(target_liters, oil_to_add, target_oil_pct)
            
            return {"status": "success", "message": "Processo de enchimento iniciado"}
        except Exception as e:
            print(f"[ERRO] Falha ao iniciar enchimento: {e}")
            return {"status": "error", "message": str(e)}

    def cancel_fill(self):
        try:
            sensor_manager.cancel_fill()
            return {"status": "success"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

def start_app():
    # Desativar aceleração de hardware para evitar problemas de renderização no Raspberry Pi (linhas no ecrã)
    os.environ["WEBKIT_DISABLE_COMPOSITING_MODE"] = "1"
    os.environ["WEBKIT_DISABLE_ACCELERATED_2D_CANVAS"] = "1"
    
    # Inicializar Base de Dados
    init_db()
    
    # Iniciar monitorização em background
    sensor_manager.start_monitoring(interval=5)
    
    # Caminho para o ficheiro HTML
    html_path = os.path.join(os.path.dirname(__file__), "templates", "index.html")
    
    # Criar a Janela (Fullscreen para Kiosk)
    api = Bridge()
    window = webview.create_window(
        "Emulsão Smart", 
        html_path, 
        js_api=api,
        width=1280, 
        height=720,
        fullscreen=True # Ativar fullscreen para modo quiosque
    )
    
    # Iniciar com backend GTK explicitamente se estiver em Linux
    gui_backend = "gtk" if sys.platform.startswith("linux") else None
    webview.start(gui=gui_backend)

if __name__ == "__main__":
    start_app()
