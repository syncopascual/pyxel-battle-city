[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/-nd8uuv_)

# **CS12: Battle City**

## Overview
This is a Python Pyxel-based implementation of Battle City, a 2-D tank shooter video game for the NES.
- **Implemented Phase:** 3
- **Video Demo:** [Google Drive Link](https://drive.google.com/file/d/1SN_v4O9GZ90pRhOx7cVHXIjFLwlYrUD8/view?usp=sharing)
  - [0:35] Player Respawns after losing a life
  - [0:44] Player Restarts from a Game Over
  - [1:08] Player goes to the next level
  - [1:13] Player enters the cheat code `RTYU` 4 times
- **Contributions**
  - Marcus Pascual
    - collision functions and collision behavior
    - enemy movement and behavior
    - powerup behavior and spawning
    - music transcription and sound effects
    - art
    - README.md formatting and extra documentation
  - Lian Paulo
    - .csv file reading, stage file format
    - stage layout designs
    - player movement functions
    - cheat sequence functions
    - game reset, level reset, next level functions
    - README.md overview, video demonstration

### **Gameplay:**

The objective of the game is to destroy enemy tanks while protecting the home base of the player. Use the `WASD keys` or the `Arrow keys` to move, and the `SPACEBAR` to shoot.

Enemies will periodically spawn at spawn points throughout the map, and their behavior is random. They may choose to stay in place, move, change direction, or shoot a bullet.

A stage is completed/won when the player destroys all enemy tanks. A game over occurs if the player loses all their lives, or if a home base is destroyed by a bullet. Note that although enemies cannot friendly fire, player bullets can still destroy the player, as well as their home base.

After completing a stage, the player has the option to continue to the next stage of the game or replay the current stage.

After a game over, the player can reset the game from their last checkpoint, which is saved after every certain number of stages (which can be edited in the `TankGame` class under the `checkpoint_distance` attribute, which is `1` by default).

### **Controls:**
- Movement: `[W,A,S,D]` or Arrow keys
- Shooting: `[Space]`
- Force Reset: `[Ctrl] + [R]`
  - Resets the entire game to initial conditions, i.e. the game will restart at Stage 1 (defined by a stage file), with lives and entities reset
- Respawn/Reset: `[R]`
  - If the player loses a life, and they still have lives remaining, they can press [R] to Respawn their tank, appearing at their designated spawn point defined in the stage file.
  - Pressing `[R]` after a game over will load the last checkpoint.
- Next level: `[N]`, after completing a stage
- Cheat code: `[R] -> [T] -> [Y] -> [U]` (pressed in sequence, does not need to be simultaneous)
  - Adds one life to the player’s current life total
- End Program: `[Esc]`

### **Stage File Format**

- A valid stage or level file for the game must be in the `.csv` format (comma separated values). It must follow these conditions:
  - The first row of the file contains 2 float values `x,y` representing the upper-leftmost corner of the spawn point of the player tank
  - The second row contains a single integer value representing the maximum number of enemies that will spawn in this stage
  - Any succeeding lines consist of 3 values each, `x,y,type`, representing the cells to be placed on the stage. The first 2 values are the coordinates of the upper-leftmost corner of the cell, and the third is its cell type.
  - If the maximum number of enemies is a non-zero positive integer, there must be **at least one** `enemy_spawn` cell in the stage file for the stage to be valid.
- The stage file must be named `stage_<NUMBER>.csv`, for example, `stage_1.csv` or `stage_10.csv`.
- To load more than 1 stage, name the files sequentially, starting with `stage_1.csv`, and change the `stage_count` attribute of the TankGame class to the number of stages in this sequence.
- Additional notes:
  - This repository already includes 2 stages:
    - `stage_1.csv`
      - Cell types present: Home, Enemy Spawner, Bricks, Stone
      - Enemy count: 2
    - `stage_2.csv`
      - Cell types present: Home, Enemy Spawner, Bricks, Stone, Forest, Water, and Mirrors
      - Enemy count: 2
  - The coordinates of the cells and spawn point of the tank do not have to be divisible by 16 to be placed in a game, but the game works ideally for cells placed in a grid.
  - **Unwanted behavior may occur when placing cells and/or the player spawn point colliding with each other** (such as the player or spawned enemies not being able to move when stuck in a cell).
- Example of a valid stage file:
```
96,96
12
0,0,enemy_spawn
192,0,enemy_spawn
96,208,home
0,112,stone
32,112,brick
48,112,brick
64,112,brick
128,112,brick
144,112,brick
160,112,brick
192,112,stone
```

### **Cell Types**

- `empty` - a cell that has no collision, i.e. tanks and bullets can all pass through the cell
- `brick` - a destructible cell that turns into Cracked Brick when a bullet collides with it. Impassable for Tanks and Bullets.
- `cracked_brick` - a destructible cell that becomes an empty cell when a bullet collides with it. Impassable for Tanks and Bullets.
- `stone` - an indestructible cell. Impassable for Tanks and Bullets.
- `water` - an indestructible cell. Impassable for Tanks, but passable for Bullets.
- `forest` - a semi-transparent indestructible cell that both tanks and bullets can pass through. Conceals entities under it.
- `home` - a special cell that needs to be protected; instant game over for the player when hit by a friendly/enemy bullet.
- `enemy_spawn` - a special cell that spawns enemies. Has no collision, but enemies cannot spawn when a Tank is on the cell.
- `mirror_se` and `mirror_ne` - a cell that changes bullet trajectory depending on the mirror direction (se for southeast, and ne for northeast).

### **Tank Types**
In the game, there are multiple different enemy tank types that can be spawned. Listed below are all the tank types available as well as their pre-set parameters in the program. The player tank has all values set to 1, similar to the Normal enemy tank. Speedy is a special enemy tank type that moves faster than the player. Lastly, Chonky is another special tank with twice the health of the player requiring two bullets before getting destroyed.

The following values can be found in the `TankGame.enemy_types` attribute, which is a dictionary containing the string types of the tanks, with their corresponding values being a 3-tuple of the health, speed, and power of that type, in that order:

- `player`
  - `health`: 1
  - `speed`: 1
  - `power`: 1
- `normal`
  - `health`: 1
  - `speed`: 1
  - `power`: 1
- `speedy`
  - `health`: 1
  - `speed`: 3
  - `power`: 1
- `chonky`
  - `health`: 2
  - `speed`: 1
  - `power`: 1

### **Powerup**
The powerup, represented by a heart, spawns when the player has defeated at least half of the maximum enemies that will be spawned in a stage. When collected, this item will award the player with an extra life.

## Additional details

### TankGame class

Most behaviors (including the movement of tanks and bullets, the placement of cells from the stage file, and collision/game state updates) are handled by the TankGame class.

- `screen_width`, `screen_height`, `info_width`
  The width and height of the screen and the info element. Effectively, the bounds of the game has a width of `screen_width - info_width`, and a height of `screen_height`

- `stage_count`
  The number of stages the game will attempt to load and search for before looping back to Stage 1.

- `level`, `checkpoint_level`, `checkpoint_distance`
  The current stage level that the game is loading, and the level the game will reset to after a checkpoint every `checkpoint_distance` levels.

- `tank_speed`, `bullet_speed`, `bullet_cooldown`
  The maximum speed that tanks and bullets can move. Bullets can only be shot by each tank every `bullet_cooldown` number of frames. `bulllet_speed` is asserted to be greater than `tank_speed`.

- `load_state()`
  Reloads the state of the game to the initial conditions of the stage corresponding to the current value of `level`, with the current value of `player_lives`

- `reset_game()`
  Loads the stage file named `stage_1.csv`. Effectively a full game reset.

- `reset_level()`
  Reloads the current level and resets `player_lives` to the number of lives at the beginning of the level.

- `reset_at_checkpoint()`
  Loads the last level and number of lives that were saved as a checkpoint.

### Tank dataclass
Handles both the player's tank and enemy tanks
- `x`, `y`, `dir`
  The position of the upper-leftmost corner of the Tank, and the direction it is facing.

- `health`
  The health of the tank before it is destroyed (or loses a life, in the case of the player)

- `speed`
  Maximum speed that a tank can move per frame.

- `power`
  The damage that a bullet shot by the tank will deal to an enemy or player.

- `type`
  Determines the `health`, `speed`, and `power` of the tank as described in the overview.

- `time_since_last_shot`
  Number of frames that have to pass until the Tank can shoot another bullet.

### Bullet dataclass
- `x`, `y`, `dir`
  The position of the upper-leftmost corner of the Tank, and the direction it is moving.

- `speed`
  Maximum speed that a bullet can move per frame.

- `power`
  The damage that the bullet will deal to an enemy or player.

- `bounce(mirror_type: str)`
  Changes the trajectory of the bullet based on the type of mirror it has hit. In this game, `mirror_type` can be `mirror_ne` or `mirror_se`.

### Powerup dataclass
- `x`, `y`
  The position of the upper-leftmost corner of the Powerup.

Note that the `Tank`, `Bullet`, and `Powerup` dataclasses all have a boolean `to_delete` attribute that is `False` by default. This is set to `True` depending on the state of the game (e.g. when a Tank is destroyed, when a Bullet explodes, and when a Powerup is collected by the player).

### Cell dataclass
- `x`, `y`
  The position of the upper-leftmost corner of the Cell.

- `type`
  Determines the behavior and appearance of the cell, as described in the overview.
