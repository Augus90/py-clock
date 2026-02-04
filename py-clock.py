import pygame
import requests
import threading
import json
import time
import os
from flask import Flask, request, render_template_string
from datetime import datetime

# --- CONFIGURACIÓN INICIAL Y PERSISTENCIA ---
CONFIG_FILE = "config.json"
DEFAULT_CONFIG = {
    "ciudad": "Madrid",
    "bg_color": [10, 10, 10],
    "rotation": 0,
    "font": None,
    "font_size": 180,
    "width": 800,
    "height": 480,
    "text_color": [255, 255, 255],
    "secondary_color": [150, 150, 150]
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return DEFAULT_CONFIG

def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f)

config = load_config()

# --- SERVIDOR WEB (FLASK) ---
app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>Config Pi Clock</title></head>
<body style="font-family: sans-serif; padding: 20px;">
    <h2>Configuración del Reloj</h2>
    <form method="POST">
        Ciudad: <input type="text" name="ciudad" value="{{config.ciudad}}"><br><br>
        Rotación: 
        <select name="rotation">
            <option value="0" {{'selected' if config.rotation == 0}}>0°</option>
            <option value="90" {{'selected' if config.rotation == 90}}>90°</option>
            <option value="180" {{'selected' if config.rotation == 180}}>180°</option>
            <option value="270" {{'selected' if config.rotation == 270}}>270°</option>
        </select><br><br>
        Tamaño Reloj: <input type="number" name="font_size" value="{{config.font_size}}"><br><br>
        <input type="submit" value="Guardar Cambios">
    </form>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def index():
    global config
    if request.method == 'POST':
        config['ciudad'] = request.form.get('ciudad')
        config['rotation'] = int(request.form.get('rotation'))
        config['font_size'] = int(request.form.get('font_size'))
        save_config(config)
        # Forzar actualización de widgets si fuera necesario
    return render_template_string(HTML_TEMPLATE, config=config)

def run_flask():
    app.run(host='0.0.0.0', port=5000)

# --- LÓGICA DE PYGAME ---
# (Clases DigitalClock y WeatherWidget se mantienen similares, 
# pero leyendo de la variable global 'config')

class WeatherWidget:
    def __init__(self, font_size, pos, city):
        self.font = pygame.font.Font(None, font_size)
        self.pos = pos
        self.city = city
        self.weather_info = "Cargando clima..."
        self.last_update = 0
        self.update_interval = 600  # 10 minutos en segundos
        self.update_weather()

    def update_weather(self):
        """Lanza la petición en un hilo separado para no bloquear el reloj"""
        def fetch():
            try:
                # Formato j1 devuelve un JSON detallado
                url = f"https://wttr.in/{config['ciudad']}?format=j1&lang=es"
                response = requests.get(url, timeout=10)
                data = response.json()

                temp = data['current_condition'][0]['temp_C']
                desc = data['current_condition'][0]['lang_es'][0]['value'] if 'lang_es' in data['current_condition'][0] else data['current_condition'][0]['weatherDesc'][0]['value']
                # Traducimos manualmente algunos estados comunes si wttr no lo hace
                self.weather_info = f"{temp}°C | {desc}"
                self.last_update = time.time()
            except Exception as e:
                self.weather_info = "Error de conexión"
                self.last_update = time.time() - 540 # Reintentar en 1 min

        thread = threading.Thread(target=fetch)
        thread.start()

    def draw(self, surface):
        # Verificar si han pasado 10 minutos
        if time.time() - self.last_update > self.update_interval:
            self.update_weather()

        text_surf = self.font.render(self.weather_info, True, config['secondary_color'])
        rect = text_surf.get_rect(center=self.pos)
        surface.blit(text_surf, rect)

class DigitalClock:
    def __init__(self, font_style, font_size, pos):
        self.font = pygame.font.Font(config['font'], config['font_size'])
        self.pos = pos

    def draw(self, surface):
        now = datetime.now().strftime("%H:%M:%S")
        # Usamos el tamaño de fuente de la config
        text_surf = self.font.render(now, True, (255, 255, 255))
        rect = text_surf.get_rect(center=(surface.get_width()//2, surface.get_height()//2 - 40))
        surface.blit(text_surf, rect)

class SimpleCalendar:
    def __init__(self, font_size, pos):
        self.font = pygame.font.Font(None, font_size)
        self.pos = pos

    def draw(self, surface):
        date_str = datetime.now().strftime("%A, %d de %B")
        text_surf = self.font.render(date_str, True, config['secondary_color'])
        rect = text_surf.get_rect(center=self.pos)
        surface.blit(text_surf, rect)

# ... (Aquí iría el resto de clases adaptadas) ...

def main():
    # Lanzar servidor en segundo plano
    threading.Thread(target=run_flask, daemon=True).start()

    pygame.init()
        
    if config['rotation'] in [90, 270]:
        logic_size = (config['height'], config['width'])
    else:
        logic_size = (config['width'],config['height'])

    screen = pygame.display.set_mode((config['width'], config['height']))
    canvas = pygame.Surface(logic_size)
    clock = pygame.time.Clock()

    # --- INSTANCIAR MÓDULOS ---
    widgets = [
        DigitalClock(config['font'],180, (logic_size[0]//2, logic_size[1]//2 - 40)),
        SimpleCalendar(50, (logic_size[0]//2, logic_size[1]//2 + 60)),
        WeatherWidget(40, (logic_size[0]//2, logic_size[1]//2 + 120), config['ciudad'])
    ]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        canvas.fill(config['bg_color'])

        for widget in widgets:
            widget.draw(canvas)

        if config['rotation'] != 0:
            rotated_canvas = pygame.transform.rotate(canvas, config['rotation'])
            screen.blit(rotated_canvas, (0, 0))
        else:
            screen.blit(canvas, (0, 0))

        pygame.display.flip()
        clock.tick(5) # 5 FPS es suficiente para un reloj y ahorra CPU

if __name__ == "__main__":
    main()
