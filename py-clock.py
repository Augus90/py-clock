import pygame
import requests
import threading
import time
import locale
from datetime import datetime

# --- CONFIGURACIÓN ---
WIDTH, HEIGHT = 800, 480
ROTATION = 180  # 0, 90, 180, 270
CIUDAD = "Buenos_Aires"  # Cambia por tu ciudad
BG_COLOR = (10, 10, 10)
TEXT_COLOR = (255, 255, 255)
SECONDARY_COLOR = (150, 150, 150)
FONT = "/home/mono-pi/.local/share/fonts/digital-7/digital-7 (mono).ttf"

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
                url = f"https://wttr.in/{self.city}?format=j1&lang=es"
                response = requests.get(url, timeout=10)
                data = response.json()
                
                temp = data['current_condition'][0]['temp_C']
                desc = data['current_condition'][0]['lang_es'][0]['value'] if 'lang_es' in data['current_condition'][0] else data['current_condition'][0]['lang_es'][0]['value']
                # desc = data['current_condition'][0]['lang_es'][0]['value']
                feelsLike = data['current_condition'][0]['FeelsLikeC']
                # Traducimos manualmente algunos estados comunes si wttr no lo hace
                self.weather_info = f"{temp}°C ({feelsLike}°C) | {desc}"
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

        text_surf = self.font.render(self.weather_info, True, SECONDARY_COLOR)
        rect = text_surf.get_rect(center=self.pos)
        surface.blit(text_surf, rect)

class DigitalClock:
    def __init__(self, font_style, font_size, pos):
        self.font = pygame.font.Font(font_style, font_size)
        self.pos = pos

    def draw(self, surface):
        now = datetime.now().strftime("%H:%M:%S")
        text_surf = self.font.render(now, True, TEXT_COLOR)
        rect = text_surf.get_rect(center=self.pos)
        surface.blit(text_surf, rect)

class SimpleCalendar:
    def __init__(self, font_size, pos):
        self.font = pygame.font.Font(None, font_size)
        self.pos = pos

    def draw(self, surface):
        date_str = datetime.now().strftime("%A, %d of %B")
        text_surf = self.font.render(date_str, True, SECONDARY_COLOR)
        rect = text_surf.get_rect(center=self.pos)
        surface.blit(text_surf, rect)

def main():
    pygame.init()
    
    if ROTATION in [90, 270]:
        logic_size = (HEIGHT, WIDTH)
    else:
        logic_size = (WIDTH, HEIGHT)

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    canvas = pygame.Surface(logic_size)
    clock = pygame.time.Clock()

    # --- INSTANCIAR MÓDULOS ---
    widgets = [
        DigitalClock(FONT, 180, (logic_size[0]//2, logic_size[1]//2 - 40)),
        SimpleCalendar(50, (logic_size[0]//2, logic_size[1]//2 + 60)),
        WeatherWidget(40, (logic_size[0]//2, logic_size[1]//2 + 120), CIUDAD)
    ]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        canvas.fill(BG_COLOR)

        for widget in widgets:
            widget.draw(canvas)

        if ROTATION != 0:
            rotated_canvas = pygame.transform.rotate(canvas, ROTATION)
            screen.blit(rotated_canvas, (0, 0))
        else:
            screen.blit(canvas, (0, 0))

        pygame.display.flip()
        clock.tick(5) # 5 FPS es suficiente para un reloj y ahorra CPU

    pygame.quit()

if __name__ == "__main__":
    main()
