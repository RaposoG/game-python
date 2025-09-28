import pgzrun
import math
import random

WIDTH = 800
HEIGHT = 600
TITLE = "Roguelike Adventure"

GRID_SIZE = 32
GRID_WIDTH = WIDTH // GRID_SIZE
GRID_HEIGHT = HEIGHT // GRID_SIZE

MENU = 0
PLAYING = 1

music_enabled = True
sound_enabled = True

game_state = MENU
game = None
music_timer = 0

def play_sound(sound_name):
    if sound_enabled:
        try:
            if sound_name == "move":
                sounds.move.play()
            elif sound_name == "coin":
                sounds.coin.play()
            elif sound_name == "health":
                sounds.health.play()
            elif sound_name == "attack":
                sounds.attack.play()
            elif sound_name == "enemy_death":
                sounds.enemy_death.play()
            elif sound_name == "hero_hit":
                sounds.hero_hit.play()
            elif sound_name == "button":
                sounds.button.play()
        except:
            pass

def play_music():
    if music_enabled:
        try:
            sounds.background.play()
        except:
            pass

def stop_music():
    try:
        sounds.background.stop()
    except:
        pass

class Button:
    def __init__(self, x, y, width, height, text):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.text = text
        self.color_dark = (100, 100, 100)
    
    def draw(self):
        screen.draw.line((self.x, self.y), (self.x + self.width, self.y), self.color_dark)
        screen.draw.line((self.x + self.width, self.y), (self.x + self.width, self.y + self.height), self.color_dark)
        screen.draw.line((self.x + self.width, self.y + self.height), (self.x, self.y + self.height), self.color_dark)
        screen.draw.line((self.x, self.y + self.height), (self.x, self.y), self.color_dark)
        
        screen.draw.text(self.text, 
                        center=(self.x + self.width//2, self.y + self.height//2),
                        color=(255, 255, 255),
                        fontsize=24)
    
    def is_clicked(self, mouse_pos):
        mx, my = mouse_pos
        return (self.x <= mx <= self.x + self.width and 
                self.y <= my <= self.y + self.height)


class Character:
    def __init__(self, x, y, color, size=24):
        self.grid_x = x
        self.grid_y = y
        self.screen_x = x * GRID_SIZE
        self.screen_y = y * GRID_SIZE
        self.target_x = self.screen_x
        self.target_y = self.screen_y
        self.color = color
        self.size = size
        self.is_moving = False
        self.move_speed = 100
        self.animation_timer = 0
        self.animation_frame = 0
    
    def update(self, dt):
        self.animation_timer += dt
        
        if self.animation_timer >= 0.3:
            self.animation_timer = 0
            self.animation_frame = (self.animation_frame + 1) % 2
        
        if self.is_moving:
            dx = self.target_x - self.screen_x
            dy = self.target_y - self.screen_y
            distance = math.sqrt(dx*dx + dy*dy)
            
            if distance < 2:
                self.screen_x = self.target_x
                self.screen_y = self.target_y
                self.is_moving = False
            else:
                move_distance = self.move_speed * dt
                self.screen_x += (dx / distance) * move_distance
                self.screen_y += (dy / distance) * move_distance
    
    def move_to(self, grid_x, grid_y):
        if not self.is_moving:
            self.grid_x = grid_x
            self.grid_y = grid_y
            self.target_x = grid_x * GRID_SIZE
            self.target_y = grid_y * GRID_SIZE
            self.is_moving = True
    
    def draw(self):
        offset = self.animation_frame * 2 if self.is_moving else 0
        screen.draw.filled_circle((self.screen_x + GRID_SIZE//2, 
                                 self.screen_y + GRID_SIZE//2 + offset), 
                                self.size, self.color)

class Hero(Character):
    def __init__(self, x, y):
        super().__init__(x, y, (0, 100, 200), 12)
        self.health = 100
        self.max_health = 100
        self.attack_damage = 15

class Enemy(Character):
    def __init__(self, x, y):
        color = (200, 0, 0)
        
        super().__init__(x, y, color, 10)
        self.health = 50
        self.max_health = 50
        self.attack_damage = 10
        self.move_timer = 0
        self.move_interval = 2.0
        self.territory_radius = 3
        self.start_x = x
        self.start_y = y
    
    def update(self, dt, hero, walls):
        super().update(dt)
        
        self.move_timer += dt
        if self.move_timer >= self.move_interval and not self.is_moving:
            self.move_timer = 0
            self.patrol_move(walls)
    
    def patrol_move(self, walls):
        possible_moves = []
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                new_x = self.grid_x + dx
                new_y = self.grid_y + dy
                distance = math.sqrt((new_x - self.start_x)**2 + (new_y - self.start_y)**2)
                if (distance <= self.territory_radius and 
                    (new_x, new_y) not in walls):
                    possible_moves.append((new_x, new_y))
        
        if possible_moves:
            new_x, new_y = random.choice(possible_moves)
            self.move_to(new_x, new_y)

class Item:
    def __init__(self, x, y, item_type="health"):
        self.grid_x = x
        self.grid_y = y
        self.item_type = item_type
        self.collected = False
        self.animation_timer = 0
    
    def update(self, dt):
        self.animation_timer += dt
    
    def draw(self):
        if not self.collected:
            x = self.grid_x * GRID_SIZE + GRID_SIZE//2
            y = self.grid_y * GRID_SIZE + GRID_SIZE//2
            
            pulse = math.sin(self.animation_timer * 5) * 0.3 + 0.7
            
            if self.item_type == "health":
                size = int(8 * pulse)
                screen.draw.filled_circle((x, y), size, (0, 200, 0))
            elif self.item_type == "score":
                size = int(8 * pulse)
                screen.draw.filled_circle((x, y), size, (255, 215, 0))

class Game:
    def __init__(self):
        self.hero = Hero(5, 5)
        self.enemies = []
        self.walls = set()
        self.items = []
        self.score = 0
        self.level = 1
        self.combat_timer = 0
        self.combat_cooldown = 1.0
        
        self.create_enemies()
        self.create_walls()
        self.create_items()
    
    def create_enemies(self):
        for _ in range(5):
            x = random.randint(2, GRID_WIDTH - 3)
            y = random.randint(2, GRID_HEIGHT - 3)
            if x != 5 or y != 5:
                enemy = Enemy(x, y)
                self.enemies.append(enemy)
    
    def create_walls(self):
        for x in range(GRID_WIDTH):
            self.walls.add((x, 0))
            self.walls.add((x, GRID_HEIGHT - 1))
        for y in range(GRID_HEIGHT):
            self.walls.add((0, y))
            self.walls.add((GRID_WIDTH - 1, y))
        
        for _ in range(10):
            x = random.randint(2, GRID_WIDTH - 3)
            y = random.randint(2, GRID_HEIGHT - 3)
            self.walls.add((x, y))
    
    def create_items(self):
        for _ in range(8):
            x = random.randint(1, GRID_WIDTH - 2)
            y = random.randint(1, GRID_HEIGHT - 2)
            
            if ((x, y) not in self.walls and 
                (x, y) != (self.hero.grid_x, self.hero.grid_y) and
                not any(e.grid_x == x and e.grid_y == y for e in self.enemies)):
                
                item_type = random.choice(["health", "score"])
                item = Item(x, y, item_type)
                self.items.append(item)
    
    def update(self, dt):
        self.hero.update(dt)
        for enemy in self.enemies:
            enemy.update(dt, self.hero, self.walls)
        
        for item in self.items:
            item.update(dt)
        
        self.check_item_collection()
        
        self.combat_timer += dt
        self.check_combat()
        
        if self.hero.health <= 0:
            self.game_over()
        
        remaining_coins = [item for item in self.items if not item.collected and item.item_type == "score"]
        if not remaining_coins:
            self.reset_level()
    
    def check_item_collection(self):
        for item in self.items:
            if (not item.collected and 
                item.grid_x == self.hero.grid_x and 
                item.grid_y == self.hero.grid_y):
                
                item.collected = True
                
                if item.item_type == "health":
                    self.hero.health = min(self.hero.max_health, self.hero.health + 25)
                    play_sound("health")
                elif item.item_type == "score":
                    self.score += 10
                    play_sound("coin")
    
    def check_combat(self):
        if self.combat_timer < self.combat_cooldown:
            return
        
        for enemy in self.enemies:
            if (self.hero.grid_x == enemy.grid_x and 
                self.hero.grid_y == enemy.grid_y and
                not self.hero.is_moving):
                
                enemy.health -= self.hero.attack_damage
                play_sound("attack")
                
                if enemy.health <= 0:
                    self.enemies.remove(enemy)
                    self.score += 20
                    play_sound("enemy_death")
                
                self.combat_timer = 0
                break
            
            distance = abs(self.hero.grid_x - enemy.grid_x) + abs(self.hero.grid_y - enemy.grid_y)
            if distance == 1:
                self.hero.health -= enemy.attack_damage
                play_sound("hero_hit")
                self.combat_timer = 0
                break
    
    def game_over(self):
        global game_state
        game_state = MENU
    
    def reset_level(self):
        current_score = self.score
        current_health = self.hero.health
        current_max_health = self.hero.max_health
        
        self.level += 1
        
        self.hero.grid_x = 5
        self.hero.grid_y = 5
        self.hero.screen_x = 5 * GRID_SIZE
        self.hero.screen_y = 5 * GRID_SIZE
        self.hero.target_x = self.hero.screen_x
        self.hero.target_y = self.hero.screen_y
        self.hero.is_moving = False
        
        self.score = current_score
        self.hero.health = current_health
        self.hero.max_health = current_max_health
        
        self.enemies.clear()
        self.items.clear()
        
        self.create_enemies()
        self.create_items()
    
    def draw(self):
        screen.fill((50, 50, 50))
        
        for x in range(0, WIDTH, GRID_SIZE):
            screen.draw.line((x, 0), (x, HEIGHT), (30, 30, 30))
        for y in range(0, HEIGHT, GRID_SIZE):
            screen.draw.line((0, y), (WIDTH, y), (30, 30, 30))
        
        for wall_x, wall_y in self.walls:
            center_x = wall_x * GRID_SIZE + GRID_SIZE//2
            center_y = wall_y * GRID_SIZE + GRID_SIZE//2
            screen.draw.filled_circle((center_x, center_y), GRID_SIZE//2, (80, 80, 80))
        
        for item in self.items:
            item.draw()
        
        self.hero.draw()
        for enemy in self.enemies:
            enemy.draw()
        
        self.draw_ui()
    
    def draw_ui(self):
        health_width = 200
        health_height = 20
        health_x = 10
        health_y = 10
        
        screen.draw.line((health_x, health_y), (health_x + health_width, health_y), (100, 0, 0))
        screen.draw.line((health_x, health_y + health_height), (health_x + health_width, health_y + health_height), (100, 0, 0))
        screen.draw.line((health_x, health_y), (health_x, health_y + health_height), (100, 0, 0))
        screen.draw.line((health_x + health_width, health_y), (health_x + health_width, health_y + health_height), (100, 0, 0))
        
        current_health_width = (self.hero.health / self.hero.max_health) * health_width
        if current_health_width > 0:
            screen.draw.line((health_x, health_y), (health_x + current_health_width, health_y), (0, 200, 0))
            screen.draw.line((health_x, health_y + health_height), (health_x + current_health_width, health_y + health_height), (0, 200, 0))
        
        screen.draw.text(f"Vida: {self.hero.health}/{self.hero.max_health}", 
                        (health_x, health_y + 25), color=(255, 255, 255))
        screen.draw.text(f"Pontos: {self.score}", (health_x, health_y + 50), color=(255, 255, 255))
        screen.draw.text(f"Nível: {self.level}", (health_x, health_y + 75), color=(255, 255, 255))
        screen.draw.text(f"Inimigos: {len(self.enemies)}", (health_x, health_y + 100), color=(255, 255, 255))
        screen.draw.text(f"Itens: {len([i for i in self.items if not i.collected])}", (health_x, health_y + 125), color=(255, 255, 255))
        
        screen.draw.text("WASD ou Setas: Mover", (WIDTH - 200, 10), color=(200, 200, 200))
        screen.draw.text("ESC: Menu", (WIDTH - 200, 35), color=(200, 200, 200))
        
        legend_x = WIDTH - 180
        legend_y = HEIGHT - 120
        
        screen.draw.text("Legenda:", (legend_x, legend_y), color=(255, 255, 255), fontsize=16)
        
        screen.draw.filled_circle((legend_x + 10, legend_y + 25), 6, (0, 100, 200))
        screen.draw.text("Herói", (legend_x + 25, legend_y + 20), color=(255, 255, 255), fontsize=14)
        
        screen.draw.filled_circle((legend_x + 10, legend_y + 45), 5, (200, 0, 0))
        screen.draw.text("Inimigo", (legend_x + 25, legend_y + 40), color=(255, 255, 255), fontsize=14)
        
        screen.draw.filled_circle((legend_x + 10, legend_y + 65), 5, (0, 200, 0))
        screen.draw.text("Poção", (legend_x + 25, legend_y + 60), color=(255, 255, 255), fontsize=14)
        
        screen.draw.filled_circle((legend_x + 10, legend_y + 80), 6, (255, 215, 0))
        screen.draw.text("Moeda", (legend_x + 25, legend_y + 75), color=(255, 255, 255), fontsize=14)

menu_buttons = [
    Button(WIDTH//2 - 100, HEIGHT//2 - 80, 200, 50, "Começar Jogo"),
    Button(WIDTH//2 - 100, HEIGHT//2 - 20, 200, 50, "Música: Ligada"),
    Button(WIDTH//2 - 100, HEIGHT//2 + 40, 200, 50, "Sons: Ligados"),
    Button(WIDTH//2 - 100, HEIGHT//2 + 100, 200, 50, "Sair")
]

def draw():
    global game_state, game
    
    if game_state == MENU:
        draw_menu()
    elif game_state == PLAYING:
        if game:
            game.draw()
        else:
            game = Game()
            game.draw()

def draw_menu():
    screen.fill((20, 20, 40))
    
    screen.draw.text("ROGUELIKE ADVENTURE", 
                    center=(WIDTH//2, HEIGHT//4), 
                    color=(255, 255, 255), 
                    fontsize=48)
    
    for button in menu_buttons:
        button.draw()
    
    screen.draw.text("Clique nos botões ou use: ESPACO: Começar | M: Música | S: Sons | ESC: Sair", 
                    center=(WIDTH//2, HEIGHT - 50), 
                    color=(200, 200, 200), 
                    fontsize=14)

def update(dt):
    global game_state, game, music_timer
    
    if game_state == PLAYING:
        if game:
            game.update(dt)
    
    music_timer += dt
    if music_timer >= 4.0:
        play_music()
        music_timer = 0


def start_game():
    global game_state, game
    game_state = PLAYING
    game = Game()

def toggle_music():
    global music_enabled
    music_enabled = not music_enabled
    menu_buttons[1].text = f"Música: {'Ligada' if music_enabled else 'Desligada'}"
    if not music_enabled:
        stop_music()

def toggle_sounds():
    global sound_enabled
    sound_enabled = not sound_enabled
    menu_buttons[2].text = f"Sons: {'Ligados' if sound_enabled else 'Desligados'}"

def on_mouse_down(pos, button):
    global game_state, game
    
    if game_state == MENU and button == 1:
        for i, menu_button in enumerate(menu_buttons):
            if menu_button.is_clicked(pos):
                if i == 0:
                    start_game()
                    play_sound("button")
                elif i == 1:
                    toggle_music()
                elif i == 2:
                    toggle_sounds()
                elif i == 3:
                    exit()

def on_key_down(key):
    global game_state, game
    
    if game_state == MENU:
        if key == keys.SPACE or key == keys.RETURN:
            start_game()
            play_sound("button")
        elif key == keys.M:
            toggle_music()
        elif key == keys.S:
            toggle_sounds()
        elif key == keys.ESCAPE:
            exit()
    elif game_state == PLAYING and game:
        new_x, new_y = game.hero.grid_x, game.hero.grid_y
        
        if key == keys.UP or key == keys.W:
            new_y -= 1
        elif key == keys.DOWN or key == keys.S:
            new_y += 1
        elif key == keys.LEFT or key == keys.A:
            new_x -= 1
        elif key == keys.RIGHT or key == keys.D:
            new_x += 1
        elif key == keys.ESCAPE:
            game_state = MENU
            return
        
        if (0 <= new_x < GRID_WIDTH and 
            0 <= new_y < GRID_HEIGHT and 
            (new_x, new_y) not in game.walls and
            not game.hero.is_moving):
            game.hero.move_to(new_x, new_y)
            play_sound("move")

pgzrun.go()