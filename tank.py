import pyxel
from dataclasses import dataclass
import random
import csv
            
@dataclass
class Tank:
    dir: str
    x: float
    y: float
    health: int
    speed: float
    power: int
    type: str
    time_since_last_shot: int
    to_delete: bool = False

@dataclass
class Powerup:
    x: float
    y: float
    to_delete: bool = False

@dataclass
class Bullet:
    dir: str
    x: float
    y: float
    speed: float
    power: int
    to_delete: bool = False

    def bounce(self, mirror_type: str):
        dirs = ['north', 'east', 'south', 'west']
        dir_mappings = {
            'north': {'ne': 1, 'se': -1},
            'south': {'ne': 1, 'se': -1},
            'east':  {'ne': -1, 'se': 1},
            'west':  {'ne': -1, 'se': 1}
        }
        # find the rotation of the bullet after it bounces, depending on the mirror type
        new_ind = (dirs.index(self.dir) + dir_mappings[self.dir][mirror_type]) % 4
        self.dir = dirs[new_ind]

@dataclass
class Cell:
    x: float
    y: float
    type: str

@dataclass
class Explosion:
    x: float
    y: float
    type: str
    current_frame: int = 0
    duration: int = 3
    frame_hold: int = 2

class TankGame:
    def __init__(self):
        self.screen_width = 244
        self.screen_height = 224
        self.info_width = 36
        self.stage_count = 2

        self.level = 1
        self.player_lives = 2
        self.reset_lives = self.player_lives
        self.checkpoint_lives = self.player_lives
        self.checkpoint_level = 1
        self.checkpoint_distance = 1

        self.bullet_cooldown = 15
        self.tank_speed = 1
        self.bullet_speed = 3.5
        assert self.bullet_speed > self.tank_speed, "Bullets must be faster than tanks!"

        self.load_state()

        self.tank_velocities = {'north': (0, -1),
                            'south': (0, 1),
                            'west': (-1, 0),
                            'east': (1, 0)}
        
        # a 3-tuple determining the health, speed, and power of the tank
        self.enemy_types = {'normal': (1, 1, 1),
                            'speedy': (1, 3, 1),
                            'chonky': (2, 1, 1)}
        
        # given a key direction, the value is a 2-tuple representing the
        # x and y components of the bullet's velocity when fired
        self.bullet_velocities = {'north': (0, -self.bullet_speed),
                              'south': (0, self.bullet_speed),
                              'west': (-self.bullet_speed, 0),
                              'east': (self.bullet_speed, 0)}
        
        # dictionary where the keys are directions,
        # and the values give number of pixels (x, y) added to a bullet shot in that direction
        # pixel offsets required to position the bullet relative to the
        # upper left corner of the tank when shooting bullets
        self.bullet_offsets = {'north': (8, 0),
                               'south': (8, 16),
                               'west': (0, 8),
                               'east': (16, 8)}
        
        # other global constants
        self.key_mappings = {
            pyxel.KEY_W: "W",
            pyxel.KEY_UP: "W",
            pyxel.KEY_A: "A",
            pyxel.KEY_LEFT: "A",
            pyxel.KEY_S: "S",
            pyxel.KEY_DOWN: "S",
            pyxel.KEY_D: "D",
            pyxel.KEY_RIGHT: "D",
        }
        self.tile_pyx_mappings = {
            'brick': (16, 32),
            'cracked_brick': (32, 32),
            'stone': (48, 32),
            'mirror_ne': (0, 48),
            'mirror_se': (16, 48),
            'water': (32, 48),
            'home' : (0, 112),
            'forest': (48,48),
            'enemy_spawn': (16,112)
        }
        self.enemy_pyx_mappings = {
            'normal': 64,
            'speedy': 80,
            'chonky' : 96
        }
        self.tank_dir_pyx_mappings = {
            'north': 0,
            'south': 16,
            'east': 32,
            'west': 48
        }

        pyxel.init(self.screen_width, self.screen_height, fps=35)
        pyxel.mouse(True)
        pyxel.load("my_resource.pyxres")
        pyxel.playm(0)
        pyxel.run(self.update, self.draw)
        
    # a function used to load the initial state of a level
    # convenient for restarting a level
    def load_state(self):
        self.win_timer = 0
        self.win_delay = 60
        self.is_game_over = False
        self.game_over_music_played = False
        self.win_music_played = False
        
        self.spawned_enemies = 0 
        self.defeated_enemies = 0
        self.can_respawn = False
        self.powerup_received = False

        self.enemies = []
        
        self.enemy_bullets = []
        self.player_bullets = []
        self.powerups = []
        self.cheat_sequence = []
        self.explosions = []

        self.cells = []
        
        self.stage_path = f'stage_{self.level}.csv'

        with open(self.stage_path) as stage_file:
            # creates a reader object
            stage_data = csv.reader(stage_file)

            # using next, the first row in the stage file represents the spawn point
            self.player_spawn = tuple(map(float, next(stage_data)))
            # the second row is the number of enemies to be spawn in a stage
            self.max_enemies = int(next(stage_data)[0])
            # the remaining rows in the iterator are all cells
            for row in stage_data:
                self.cells.append(Cell(float(row[0]), float(row[1]), str(row[2])))

        # marks the locations of spawn-point cells for enemies to spawn at
        self.enemy_spawn_points = [spawn for spawn in self.cells if spawn.type == 'enemy_spawn']  # List to store potential spawn points for enemies
        # number of frames before an enemy spawn attempt is made
        self.spawn_delay = 90  # adjust as needed (lower value means more frequent spawns)
        self.spawn_timer = 0

        # gets a list of tuples (x, y) of grid spaces that have no cells or are empty cells
        self.update_empty_positions()
        
        # create the player's Tank
        self.player = Tank('north', 
                           int(self.player_spawn[0]), int(self.player_spawn[1]), 
                           1, self.tank_speed, 1,
                           'player',
                           self.bullet_cooldown)   
          
    def update_empty_positions(self):
        self.empty_positions = []
        for x in range(0, self.screen_width-self.info_width, 16):
            for y in range(0, self.screen_height, 16):
                if not any(cell.x == x and cell.y == y for cell in self.cells if cell.type != 'empty'):
                    self.empty_positions.append((x, y))

    # checks if the player is holding two unique movement directions at the same time
    def is_double_input(self) -> bool:
        # to consider cases where a player holds similar keys at the same time, we check the length of the set
        # instead of the original generator to get rid of duplicate characters
        return len({self.key_mappings[key] for key in self.key_mappings if pyxel.btn(key)}) > 1
    
    def bullet_tank_collision(self, t: Tank, b: Bullet):
        return not (b.x + 3 < t.x or b.x - 3 > t.x + 15 or b.y + 3 < t.y or b.y - 3 > t.y + 15)
    
    def cell_tank_collision(self, t: Tank, c: Cell):
        return not (t.x + 15 < c.x + 1 or t.x + 1 > c.x + 15 or t.y + 15 < c.y + 1 or t.y + 1 > c.y + 15)
    
    def tank_tank_collision(self, t1: Tank, t2: Tank):
        return not (t1.x + 15 < t2.x or t1.x > t2.x + 15 or t1.y + 15 < t2.y or t1.y > t2.y + 15)
    
    def tank_powerup_collision(self, t: Tank, p: Powerup):
        return not (t.x + 15 < p.x or t.x > p.x + 15 or t.y + 15 < p.y or t.y > p.y + 15)
    
    def bullet_bullet_collision(self, b1: Bullet, b2: Bullet):
        return not (b1.x + 3 < b2.x or b1.x > b2.x + 3 or b1.y + 3 < b2.y or b1.y > b2.y + 3)

    def tank_can_move(self, t: Tank):
        return not any(self.cell_tank_collision(t, cell) for cell in self.cells if cell.type not in ('empty', 'forest', 'enemy_spawn')) and not any(self.tank_tank_collision(t, tank) for tank in self.enemies + [self.player] if tank is not t)

    def bullet_cell_collision(self, b: Bullet, c: Cell):
        if c.type in ('empty', 'water', 'forest', 'enemy_spawn'):
            return False
        return not (b.x + 3 < c.x or b.x - 3 > c.x + 16 or b.y + 3 < c.y or b.y - 3 > c.y + 16)
    
    def update_bullet_enemy_collisions(self):
        # checks bullet-tank collisions. Note that this iterates over self.player_bullets
        # because enemy bullets cannot destroy enemy tanks.
        for bullet in self.player_bullets:
            if bullet.to_delete:
                continue
            for enemy in self.enemies:
                if self.bullet_tank_collision(enemy, bullet):
                    enemy.health -= bullet.power
                    if enemy.health <= 0:
                        enemy.to_delete = True
                        self.explosions.append(Explosion(enemy.x, enemy.y, 'tank', duration=4))
                        self.defeated_enemies += 1
                    bullet.to_delete = True
                    self.explosions.append(Explosion(bullet.x, bullet.y, 'bullet'))
                    pyxel.play(1, 3)
                    break 

    def update_bullet_bullet_collisions(self):
        # checks bullet-bullet collisions
        for bullet in self.enemy_bullets + self.player_bullets:
            if bullet.to_delete:
                continue
            if any(self.bullet_bullet_collision(bullet, b) for b in self.enemy_bullets + self.player_bullets if bullet is not b):
                bullet.to_delete = True
                self.explosions.append(Explosion(bullet.x, bullet.y, 'bullet'))
                pyxel.play(1, 3)

    def update_bullet_cell_collisions(self):
        for bullet in self.player_bullets + self.enemy_bullets:
            if bullet.to_delete:
                continue
            for cell in self.cells:
                if self.bullet_cell_collision(bullet, cell):
                    if cell.type == 'brick':
                        cell.type = 'cracked_brick'
                        bullet.to_delete = True
                    elif cell.type == 'cracked_brick':
                        cell.type = 'empty'
                        bullet.to_delete = True
                    elif cell.type == 'stone':
                        bullet.to_delete = True
                    elif cell.type == 'mirror_ne':
                        # check if the bullet hits the diagonal line y = 16 - x
                        if abs((bullet.x - cell.x) + (bullet.y - cell.y) - 16) <= 3:
                            bullet.bounce('ne')
                            bullet.x += self.bullet_velocities[bullet.dir][0]
                            bullet.y += self.bullet_velocities[bullet.dir][1]
                    elif cell.type == 'mirror_se':
                        # check if the bullet's hits the line y = x
                        if abs((bullet.x - cell.x) - (bullet.y - cell.y)) <= 3:
                            bullet.bounce('se')
                            bullet.x += self.bullet_velocities[bullet.dir][0]
                            bullet.y += self.bullet_velocities[bullet.dir][1]
                    elif cell.type == 'home':
                        bullet.to_delete = True
                        self.is_game_over = True
                    if bullet.to_delete:
                        pyxel.play(1,3)
                        self.explosions.append(Explosion(bullet.x, bullet.y, 'bullet'))
                        # if the bullet has hit a cell, no need to check if it collides with any other cells
                        break
    
    def update_bullet_player_collisions(self):
        for bullet in self.player_bullets + self.enemy_bullets:
            if bullet.to_delete:
                continue
            if self.bullet_tank_collision(self.player, bullet):
                self.player.health -= bullet.power
                if self.player.health <= 0:
                    self.player_lives -= 1
                    self.can_respawn = True
                    self.explosions.append(Explosion(self.player.x, self.player.y, 'tank', duration=4))
                    self.player.x, self.player.y = (-160, -160)
                bullet.to_delete = True
                self.explosions.append(Explosion(bullet.x, bullet.y, 'bullet'))
                pyxel.play(1, 3)
    
    def do_enemy_action(self, enemy):
        actions = ['stay', 'change_dir', 'move', 'shoot']
        probabilities = [0.4, 0.02, 0.6, 0.02]

        action = random.choices(actions, probabilities)[0]
        if action == 'change_dir':
            enemy.dir = random.choice(['north', 'south', 'east', 'west'])
        elif action == 'move':
            original_x, original_y = enemy.x, enemy.y

            enemy.x += self.tank_velocities[enemy.dir][0] * enemy.speed
            enemy.y += self.tank_velocities[enemy.dir][1] * enemy.speed
            if enemy.x < 0:
                enemy.x = 0
            elif enemy.x + 16 > self.screen_width - self.info_width:
                enemy.x = self.screen_width - 16 - self.info_width  
            elif enemy.y < 0:
                enemy.y = 0
            elif enemy.y + 16 > self.screen_height:
                enemy.y = self.screen_height - 16
                
            if not self.tank_can_move(enemy):
                enemy.x, enemy.y = original_x, original_y
        elif action == 'shoot':
            if enemy.time_since_last_shot >= self.bullet_cooldown:
                self.enemy_bullets.append(Bullet(enemy.dir,
                                                enemy.x + self.bullet_offsets[enemy.dir][0],
                                                enemy.y + self.bullet_offsets[enemy.dir][1],
                                                self.bullet_speed, 
                                                enemy.power))
                enemy.time_since_last_shot = 0
        
    def delete_destroyed_entities(self):
        self.player_bullets = [b for b in self.player_bullets if (0 <= b.x <= self.screen_width and 0 <= b.y <= self.screen_height) and not b.to_delete]
        self.enemy_bullets = [b for b in self.enemy_bullets if (0 <= b.x <= self.screen_width and 0 <= b.y <= self.screen_height) and not b.to_delete]
        self.enemies = [e for e in self.enemies if not e.to_delete]

    def update_enemy_actions(self):
        for enemy in self.enemies:
            enemy.time_since_last_shot += 1
            self.do_enemy_action(enemy)

    def update_player_bullets(self):
        self.player.time_since_last_shot += 1
        if pyxel.btn(pyxel.KEY_SPACE):
            if not self.player_bullets and self.player.time_since_last_shot >= self.bullet_cooldown:
                self.player_bullets.append(Bullet(self.player.dir,
                                                    self.player.x + self.bullet_offsets[self.player.dir][0],
                                                    self.player.y + self.bullet_offsets[self.player.dir][1],
                                                    self.bullet_speed,
                                                    self.player.power))
                pyxel.play(2, 6)
                self.player.time_since_last_shot = 0

    def move_bullets(self):
        for bullet in self.player_bullets + self.enemy_bullets:
            bullet.x += self.bullet_velocities[bullet.dir][0]
            bullet.y += self.bullet_velocities[bullet.dir][1]

    def update_player_movement(self):
        if not self.is_double_input():
            attempted_move = False
            original_x, original_y = self.player.x, self.player.y
            if pyxel.btn(pyxel.KEY_W) or pyxel.btn(pyxel.KEY_UP):
                self.player.dir = 'north'
                self.player.y -= self.player.speed
                attempted_move = True
            if pyxel.btn(pyxel.KEY_A) or pyxel.btn(pyxel.KEY_LEFT):
                self.player.dir = 'west'
                self.player.x -= self.player.speed
                attempted_move = True
            if pyxel.btn(pyxel.KEY_S) or pyxel.btn(pyxel.KEY_DOWN):
                self.player.dir = 'south'
                self.player.y += self.player.speed
                attempted_move = True
            if pyxel.btn(pyxel.KEY_D) or pyxel.btn(pyxel.KEY_RIGHT):
                self.player.dir = 'east'
                self.player.x += self.player.speed
                attempted_move = True

            if self.player.x < 0:
                self.player.x = 0
            elif self.player.x + 16 > self.screen_width - self.info_width:
                self.player.x = self.screen_width - 16 - self.info_width
            elif self.player.y < 0:
                self.player.y = 0
            elif self.player.y + 16 > self.screen_height:
                self.player.y = self.screen_height - 16
                
            if not self.tank_can_move(self.player):
                self.player.x, self.player.y = original_x, original_y
                if attempted_move:
                    pyxel.play(3, 5)
            else:
                if attempted_move:
                    pyxel.play(3, 4)
    
    def update_explosions(self):
        self.explosions = [x for x in self.explosions if x.current_frame < x.duration * x.frame_hold]
        for explosion in self.explosions:
            explosion.current_frame += 1

    def spawn_enemy(self):
        spawn_point = random.choice(self.enemy_spawn_points)
        # TODO: change the spawn condition to be a collision check instead
        if not any(self.cell_tank_collision(t, spawn_point) for t in self.enemies + [self.player]):
            tank_type = random.choice(['normal', 'speedy', 'chonky'])
            new_enemy = Tank(random.choice(['north', 'south', 'west', 'east']), 
                             spawn_point.x, spawn_point.y, 
                             self.enemy_types[tank_type][0], 
                             self.enemy_types[tank_type][1], 
                             self.enemy_types[tank_type][2], 
                             tank_type,
                             self.bullet_cooldown)
            self.enemies.append(new_enemy)
            self.spawned_enemies += 1
            self.spawn_timer = 0
    
    def spawn_powerup(self):
        x, y = random.choice(self.empty_positions)
        self.powerups.append(Powerup(x, y))
    
    def update_cheat(self):
        # cheat code: RTYU (add one life)        
        if pyxel.btnp(pyxel.KEY_R):
            self.cheat_sequence.append('R')
        if pyxel.btnp(pyxel.KEY_T):
            self.cheat_sequence.append('T')
        if pyxel.btnp(pyxel.KEY_Y):
            self.cheat_sequence.append('Y')
        if pyxel.btnp(pyxel.KEY_U):
            self.cheat_sequence.append('U')
        if 'RTYU' in ''.join(self.cheat_sequence):
            self.player_lives += 1
            pyxel.play(2, 13)
            self.cheat_sequence = []
        # cuts the cheat sequence off to the last 4 letters pressed
        self.cheat_sequence = self.cheat_sequence[-4:]

    def update_powerups(self):
        if self.defeated_enemies >= self.max_enemies / 2 and not self.powerups and not self.powerup_received:
            self.update_empty_positions()
            if self.empty_positions:
                self.spawn_powerup()

        for powerup in self.powerups:
            if self.tank_powerup_collision(self.player, powerup):
                self.player_lives += 1
                pyxel.play(2, 13)
                powerup.to_delete = True
                self.powerup_received = True

        self.powerups = [p for p in self.powerups if not p.to_delete]

    def reset_game(self):
        self.level = 1
        self.player_lives = 2
        self.reset_lives = self.player_lives
        self.checkpoint_lives = self.player_lives
        self.checkpoint_level = 1
        self.load_state()
        pyxel.playm(0)
    
    def reset_level(self):
        self.player_lives = self.reset_lives
        self.load_state()  
        pyxel.playm(0)
    
    def next_level(self):
        self.level = self.level % self.stage_count + 1
        self.reset_lives = self.player_lives
        if self.level % self.checkpoint_distance == 0:
            self.checkpoint_lives = self.player_lives
            self.checkpoint_level = self.level
        self.load_state()
        pyxel.playm(0)
    
    def reset_at_checkpoint(self):
        self.player_lives = self.checkpoint_lives
        self.level = self.checkpoint_level
        self.load_state()
        pyxel.playm(0)
        
    def update(self):
        # hard reset for the game
        if pyxel.btnp(pyxel.KEY_CTRL, repeat=True) and pyxel.btnp(pyxel.KEY_R):
            self.reset_game()
        
        # check if the delay for the win to count is done
        if self.win_timer >= self.win_delay:
            if not self.win_music_played:
                pyxel.playm(2)
                self.win_music_played = True

            if pyxel.btnp(pyxel.KEY_R):
                self.reset_level()

            if pyxel.btnp(pyxel.KEY_N):
                self.next_level()
        else:
            if self.defeated_enemies >= self.max_enemies: 
                self.win_timer += 1

            if self.is_game_over:
                if not self.game_over_music_played:
                    pyxel.playm(1)
                    self.game_over_music_played = True
                if pyxel.btnp(pyxel.KEY_R):
                    self.reset_at_checkpoint()
            else:
                self.update_cheat()

                # gradual enemy spawning logic
                self.spawn_timer += 1
                if self.spawn_timer >= self.spawn_delay and self.spawned_enemies < self.max_enemies:
                    self.spawn_enemy()
                
                self.update_powerups()
                
                # updates state of player bullets colliding with enemies
                self.update_bullet_enemy_collisions()

                # updates state of bullets colliding with other bullets
                self.update_bullet_bullet_collisions()
                
                # updates the state of bullets colliding with different cell types
                self.update_bullet_cell_collisions()

                # deletes enemies and bullets that are destroyed
                self.delete_destroyed_entities()

                self.update_enemy_actions()
                
                self.update_player_bullets()
    
                # move bullets
                self.move_bullets()

                self.update_bullet_player_collisions()
            
                self.update_explosions()

                # if the player gets destroyed
                if self.can_respawn:
                    if pyxel.btnp(pyxel.KEY_R):
                        self.player.x, self.player.y = self.player_spawn
                        self.can_respawn = False
                else: # if the player hasn't been destroyed, then check for movement
                    self.update_player_movement()

                if self.player_lives == 0:  
                    self.is_game_over = True
    
    def draw_enemies(self):
        for enemy in self.enemies:
            pyxel.blt(enemy.x,enemy.y,0,self.tank_dir_pyx_mappings[enemy.dir],self.enemy_pyx_mappings[enemy.type],16,16,colkey=pyxel.COLOR_BLACK)
    
    def draw_lower_cells(self):
        for cell in self.cells:
            if cell.type not in ('empty', 'forest'):
                pyxel.blt(cell.x, cell.y, 0, self.tile_pyx_mappings[cell.type][0], self.tile_pyx_mappings[cell.type][1], 16, 16, colkey=pyxel.COLOR_BLACK)
    
    def draw_obscuring_cells(self):
        for cell in self.cells:
            if cell.type in ('forest'):
                pyxel.blt(cell.x, cell.y, 0, self.tile_pyx_mappings[cell.type][0], self.tile_pyx_mappings[cell.type][1], 16, 16, colkey=pyxel.COLOR_BLACK)

    def draw_bullets(self):
        for bullet in self.player_bullets + self.enemy_bullets:
            pyxel.blt(bullet.x - 3,
                      bullet.y - 3,
                      0, 5, 37, 6, 6,
                      colkey=pyxel.COLOR_BLACK)
            
    def draw_explosions(self):
        for explosion in self.explosions:
            if explosion.type == 'bullet':
                pyxel.blt(explosion.x - 5, explosion.y - 5, 0, 
                        16 * (explosion.current_frame // explosion.frame_hold) + 3, 131,
                        10, 10,
                        colkey=pyxel.COLOR_BLACK)
            elif explosion.type == 'tank':
                pyxel.blt(explosion.x, explosion.y, 0, 
                        16 * (explosion.current_frame // explosion.frame_hold), 16,
                        16, 16,
                        colkey=pyxel.COLOR_BLACK)
    
    def draw_powerups(self):
        for powerup in self.powerups:
            pyxel.blt(powerup.x, powerup.y, 0, 32, 112, 16, 16, colkey=pyxel.COLOR_BLACK)
    
    def draw_win_screen(self):
        pyxel.text((self.screen_width - self.info_width) / 2 - 13,
            self.screen_height / 2 - 2, 'You win!', pyxel.COLOR_RED)
        pyxel.text((self.screen_width - self.info_width) / 2 - 59 ,
            self.screen_height / 2 + 6, 'Press [R] to Replay This Level', pyxel.COLOR_RED)
        pyxel.text((self.screen_width - self.info_width) / 2 - 55 ,
            self.screen_height / 2 + 14, 'Press [N] to Play Next Level', pyxel.COLOR_RED)
        
    def draw_game_over_screen(self):
        pyxel.text((self.screen_width - self.info_width) / 2 - 17,
                self.screen_height / 2 - 2, 'Game over', pyxel.COLOR_RED)
        pyxel.text((self.screen_width - self.info_width) / 2 - 70,
                self.screen_height / 2 + 4, 'Press [R] to Restart from Checkpoint', col=pyxel.COLOR_RED)
    
    def draw_respawn_screen(self):
        pyxel.text((self.screen_width - self.info_width) / 2 - 35, self.screen_height / 2 - 2, 'Press [R] to Respawn', col=pyxel.COLOR_RED)
    
    def draw_info_bar(self):
        pyxel.rect(self.screen_width - self.info_width, 0, self.info_width, self.screen_height, pyxel.COLOR_GRAY)
        pyxel.text((self.screen_width - self.info_width + 3), 10, f'Level {self.level}', pyxel.COLOR_RED)
        pyxel.text((self.screen_width - self.info_width + 3), 20, f'Lives:{self.player_lives}', pyxel.COLOR_BLACK)
    
    def draw_player(self):
        pyxel.blt(self.player.x,self.player.y,0,self.tank_dir_pyx_mappings[self.player.dir],0,16,16,colkey=pyxel.COLOR_BLACK)
        
    def draw(self) -> None:
        pyxel.cls(0) 
        self.draw_player()

        self.draw_enemies()

        self.draw_lower_cells()

        self.draw_bullets()

        self.draw_obscuring_cells()

        self.draw_explosions()
        
        self.draw_powerups()
            
        if self.win_timer >= self.win_delay:
            self.draw_win_screen()
        elif self.is_game_over:
            self.draw_game_over_screen()
        
        if self.can_respawn and not self.is_game_over and self.win_timer < self.win_delay:
            self.draw_respawn_screen()

        self.draw_info_bar()

TankGame()