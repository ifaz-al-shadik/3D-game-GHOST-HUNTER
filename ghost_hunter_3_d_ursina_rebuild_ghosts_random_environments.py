# Ghost Hunter 3D — Rebuild from scratch (Ursina)
# -------------------------------------------------------------
# Features
# - First-person ghost hunter with shooting
# - 4 random environments that switch AFTER EACH BOSS KILL:
#     1) Haunted Castle Halls
#     2) Abandoned City Streets
#     3) Dark Forest
#     4) Ancient Graveyard
# - Ghosts: visible/invisible toggle; visible via Goggles only
# - Goggles pickups with limited duration
# - Score + Annual Points on boss kill; temporary multiplier after boss
# - Boss spawns after N kills; boss summons minions
# - Spawners & goggles reposition on environment switch
# -------------------------------------------------------------
# Run:
#   pip install ursina
#   python ghost_hunter_random_envs.py
# -------------------------------------------------------------

from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
from math import ceil

app = Ursina()
window.title = 'Ghost Hunter 3D — Random Environments (Ursina)'
window.borderless = False
window.size = (1280, 720)

# ---------------------- CONFIG ----------------------
GHOST_POINTS = 10
BOSS_POINTS = 500              # Annual Points label
GOGGLES_PICKUP_POINTS = 5
KILLS_TO_BOSS = 25
GOGGLES_DURATION = 30          # seconds
GHOST_VISIBLE_TIME = 3
GHOST_INVISIBLE_TIME = 3
SCORE_MULTIPLIER_AFTER_BOSS = 2
SCORE_MULTIPLIER_TIME = 60
MAX_GHOSTS = 12
SPAWN_INTERVAL = 2.5
PROJECTILE_SPEED = 35
WEAPON_FIRE_RATE = 8           # bullets per second
PLAYER_MAX_HP = 100
GOGGLES_COUNT_PER_ENV = 25
ENV_SIZE = 80                  # logical size (~radius) for spawning

# ---------------------- STATE -----------------------
class GameState:
    score = 0
    annual_points = 0
    kills_since_boss = 0
    multiplier = 1
    multiplier_time = 0
    goggles_time = 0
    boss_active = False

state = GameState()

# ---------------------- UI --------------------------
score_text = Text(text='Score: 0', position=(-.85, .45), origin=(0,0), scale=1.2)
annual_text = Text(text='Annual: 0', position=(-.85, .40), origin=(0,0), scale=1.0)
health_text = Text(text='HP: 100/100', position=(-.85, .35), origin=(0,0), scale=1.0)
goggles_text = Text(text='Goggles: OFF', position=(-.85, .30), origin=(0,0), scale=1.0)
ammo_text = Text(text='Ammo: ∞', position=(-.85, .25), origin=(0,0), scale=1.0)
mult_text = Text(text='', position=(-.85, .20), origin=(0,0), scale=1.0, color=color.azure)

boss_bar_bg = Entity(model='quad', color=color.gray, scale=(.6, .03), position=(0, .44), enabled=False)
boss_bar_fg = Entity(model='quad', color=color.lime, scale=(.6, .03), position=(-.3, .44), origin_x=-.5, enabled=False)
boss_label = Text(text='BOSS', position=(0, .47), origin=(0,0), enabled=False, scale=1.2, color=color.red)

# ---------------------- WORLD ROOTS -----------------
# Keep environment entities under env_root so we can cleanly swap maps
env_root = Entity(name='env_root')
spawn_markers_root = Entity(name='spawn_markers_root')

# ---------------------- PLAYER ----------------------
player = FirstPersonController(position=(0,2,0), speed=7)
player.hp = PLAYER_MAX_HP
player.max_hp = PLAYER_MAX_HP
player.cursor = Entity(parent=camera.ui, model='quad', color=color.white, scale=.005)

# weapon dummy (visual muzzle)
muzzle = Entity(parent=camera, model='cube', scale=(.03,.03,.2), color=color.yellow, position=(.03,-.05,.5))

# ---------------------- HELPERS ---------------------

def add_score(amount):
    amount = int(round(amount * state.multiplier))
    state.score += amount
    score_text.text = f'Score: {state.score}'

def add_annual(amount):
    state.annual_points += amount
    annual_text.text = f'Annual: {state.annual_points}'


def set_goggles_time(t):
    state.goggles_time = max(state.goggles_time, t)
    update_goggles_ui()


def update_goggles_ui():
    if state.gogles_available():
        goggles_text.text = f'Goggles: {int(ceil(state.goggles_time))}s'
        goggles_text.color = color.azure
    else:
        goggles_text.text = 'Goggles: OFF'
        goggles_text.color = color.white

# attach helper to state for cleaner checks
setattr(GameState, 'gogles_available', lambda self: self.goggles_time > 0)


def damage_player(dmg):
    player.hp = max(0, player.hp - dmg)
    health_text.text = f'HP: {player.hp}/{player.max_hp}'
    if player.hp <= 0:
        Text(text='YOU DIED', origin=(0,0), scale=3, color=color.red)
        application.pause()

# ---------------------- PROJECTILES -----------------
class Projectile(Entity):
    def __init__(self, **kwargs):
        super().__init__(model='sphere', color=color.white, scale=.05, collider='box', **kwargs)
        self.velocity = self.forward * PROJECTILE_SPEED
        self.life = 4

    def update(self):
        self.position += self.velocity * time.dt
        self.life -= time.dt
        if self.life <= 0:
            destroy(self)
            return
        hit = self.intersects()
        if hit.hit and hit.entity and hasattr(hit.entity, 'take_damage'):
            hit.entity.take_damage(20)
            destroy(self)

# ---------------------- ENEMIES ---------------------
class Ghost(Entity):
    def __init__(self, **kwargs):
        super().__init__(model='cube', color=color.rgba(0,255,255,160), collider='box', scale=(1,2,1), **kwargs)
        self.speed = 3.5
        self.hp = 60
        self.visible_time = GHOST_VISIBLE_TIME
        self.invisible_time = GHOST_INVISIBLE_TIME
        self.timer = self.visible_time
        self.invisible = False
        self.base_color = color.rgba(0,255,255,160)
        self.goggles_color = color.rgba(0,255,100,255)
        self.bite_cd = 0

    def update(self):
        # chase player
        dir_vec = (player.position - self.position)
        dir_vec.y = 0
        if dir_vec.length() > .1:
            self.look_at_2d(player.position, axis='y')
            self.position += dir_vec.normalized() * self.speed * time.dt

        # visibility state machine
        self.timer -= time.dt
        if self.timer <= 0:
            self.invisible = not self.invisible
            self.timer = self.invisible_time if self.invisible else self.visible_time
        # render based on goggles
        if not self.invisible:
            self.enabled = True
            self.color = self.base_color
        else:
            if state.gogles_available():
                self.enabled = True
                self.color = self.goggles_color
            else:
                self.enabled = False

        # melee damage when close
        self.bite_cd = max(0, self.bite_cd - time.dt)
        if distance(self.position, player.position) < 1.6 and self.bite_cd == 0:
            damage_player(10)
            self.bite_cd = 1.2

    def take_damage(self, dmg):
        # can only be damaged if visible to player
        if self.invisible and not state.gogles_available():
            return
        self.hp -= dmg
        if self.hp <= 0:
            self.die()

    def die(self):
        add_score(GHOST_POINTS)
        state.kills_since_boss += 1
        if state.kills_since_boss >= KILLS_TO_BOSS and not state.boss_active:
            state.kills_since_boss = 0
            spawn_boss()
        destroy(self)


class MinionGhost(Ghost):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.speed = 4.2
        self.hp = 40

    def die(self):
        add_score(GHOST_POINTS - 2)
        destroy(self)


class BossGhost(Entity):
    def __init__(self, **kwargs):
        super().__init__(model='cube', color=color.rgba(255,80,80,220), collider='box', scale=(2.2,4,2.2), **kwargs)
        self.speed = 2.2
        self.hp = 800
        self.summon_interval = 6
        self.summon_timer = self.summon_interval
        state.boss_active = True
        boss_bar_bg.enabled = True
        boss_bar_fg.enabled = True
        boss_label.enabled = True
        self.update_boss_bar()

    def update_boss_bar(self):
        t = max(0, self.hp) / 800
        boss_bar_fg.scale_x = .6 * t

    def update(self):
        # chase
        dir_vec = (player.position - self.position)
        dir_vec.y = 0
        if dir_vec.length() > .1:
            self.look_at_2d(player.position, axis='y')
            self.position += dir_vec.normalized() * self.speed * time.dt

        # summon minions
        self.summon_timer -= time.dt
        if self.summon_timer <= 0:
            self.summon_timer = self.summon_interval
            for _ in range(clamp(2 + state.score // 200, 2, 6)):
                p = random.choice(env_manager.spawn_points)
                MinionGhost(position=(p[0],1,p[2]))

        # UI
        self.update_boss_bar()

        # melee hurt more
        if distance(self.position, player.position) < 2.0:
            damage_player(20)

    def take_damage(self, dmg):
        self.hp -= dmg
        if self.hp <= 0:
            self.die()

    def die(self):
        add_annual(BOSS_POINTS)
        # temporary multiplier
        state.multiplier = SCORE_MULTIPLIER_AFTER_BOSS
        state.multiplier_time = SCORE_MULTIPLIER_TIME
        mult_text.text = f'Multiplier: x{state.multiplier} ({int(state.multiplier_time)}s)'
        destroy(self)
        state.boss_active = False
        boss_bar_bg.enabled = False
        boss_bar_fg.enabled = False
        boss_label.enabled = False
        # Switch environment after boss kill
        env_manager.load_random_environment()
        # Clear all remaining ghosts/minions when switching
        despawn_all_enemies()

# ---------------------- PICKUPS ---------------------
class GogglesPickup(Entity):
    def __init__(self, **kwargs):
        super().__init__(parent=env_root, model='cube', color=color.azure, scale=(.6,.2,.6), collider='box', **kwargs)
        self.rotation_y = random.uniform(0,360)

    def update(self):
        self.rotation_y += 40 * time.dt
        if self.intersects(player).hit:
            set_goggles_time(GOGGLES_DURATION)
            add_score(GOGGLES_PICKUP_POINTS)
            destroy(self)

# ---------------------- ENVIRONMENTS ----------------
class EnvironmentManager:
    def __init__(self):
        self.spawn_points = []
        self.name_label = None
        self.sky = None

    def _clear_env(self):
        for child in env_root.children:
            destroy(child)
        for child in spawn_markers_root.children:
            destroy(child)
        self.spawn_points = []
        if self.name_label:
            destroy(self.name_label)
            self.name_label = None
        if self.sky:
            destroy(self.sky)
            self.sky = None

    def _label(self, text, col):
        self.name_label = Text(text=text, scale=2, color=col, position=(-.28, .46))

    def _scatter_spawn_points(self, count=40, radius=ENV_SIZE*0.5):
        pts = []
        for _ in range(count):
            x = random.uniform(-radius, radius)
            z = random.uniform(-radius, radius)
            pts.append((x, 0, z))
            # optional gizmo:
            # Entity(parent=spawn_markers_root, model='sphere', color=color.rgba(255,255,0,100), scale=.2, position=(x, .1, z))
        self.spawn_points = pts

    def _scatter_goggles(self, count=GOGGLES_COUNT_PER_ENV):
        for _ in range(count):
            x, z = random.uniform(-ENV_SIZE*0.4, ENV_SIZE*0.4), random.uniform(-ENV_SIZE*0.4, ENV_SIZE*0.4)
            GogglesPickup(position=(x, .12, z))

    # ----- individual builders -----
    def haunted_castle_halls(self):
        floor = Entity(parent=env_root, model='plane', texture='brick', scale=ENV_SIZE, collider='box')
        # walls and pillars
        for i in range(-5, 6, 2):
            Entity(parent=env_root, model='cube', texture='brick', scale=(1, 5, 1), position=(i*3, 2.5, -ENV_SIZE*0.35))
            Entity(parent=env_root, model='cube', texture='brick', scale=(1, 5, 1), position=(i*3, 2.5, +ENV_SIZE*0.35))
        for i in range(-5, 6, 2):
            Entity(parent=env_root, model='cube', texture='brick', scale=(1, 5, 1), position=(-ENV_SIZE*0.35, 2.5, i*3))
            Entity(parent=env_root, model='cube', texture='brick', scale=(1, 5, 1), position=(+ENV_SIZE*0.35, 2.5, i*3))
        self.sky = Sky(texture='sky_default')
        self._label('Haunted Castle Halls', color.red)
        self._scatter_spawn_points()
        self._scatter_goggles()

    def abandoned_city_streets(self):
        road = Entity(parent=env_root, model='plane', texture='white_cube', scale=ENV_SIZE*1.2, color=color.gray, collider='box')
        # buildings rows
        for i in range(-int(ENV_SIZE*0.5), int(ENV_SIZE*0.5)+1, 10):
            h1 = random.randint(5,12)
            h2 = random.randint(5,12)
            Entity(parent=env_root, model='cube', color=color.dark_gray, scale=(5, h1, 5), position=(i, h1/2, -ENV_SIZE*0.35))
            Entity(parent=env_root, model='cube', color=color.dark_gray, scale=(5, h2, 5), position=(i, h2/2, +ENV_SIZE*0.35))
        self.sky = Sky(texture='sky_default')
        self._label('Abandoned City Streets', color.azure)
        self._scatter_spawn_points()
        self._scatter_goggles()

    def dark_forest(self):
        floor = Entity(parent=env_root, model='plane', texture='grass', scale=ENV_SIZE*1.2, collider='box')
        for i in range(40):
            x = random.uniform(-ENV_SIZE*0.45, ENV_SIZE*0.45)
            z = random.uniform(-ENV_SIZE*0.45, ENV_SIZE*0.45)
            h = random.randint(3,7)
            Entity(parent=env_root, model='cube', color=color.brown, scale=(1, h, 1), position=(x, h/2, z))
            Entity(parent=env_root, model='sphere', color=color.green, scale=3, position=(x, h+1, z))
        self.sky = Sky(texture='sky_default')
        self._label('Dark Forest', color.lime)
        self._scatter_spawn_points()
        self._scatter_goggles()

    def ancient_graveyard(self):
        ground = Entity(parent=env_root, model='plane', texture='white_cube', color=color.dark_gray, scale=ENV_SIZE, collider='box')
        for i in range(35):
            x = random.uniform(-ENV_SIZE*0.45, ENV_SIZE*0.45)
            z = random.uniform(-ENV_SIZE*0.45, ENV_SIZE*0.45)
            Entity(parent=env_root, model='cube', color=color.light_gray, scale=(1, 2, 0.5), position=(x, 1, z))
        self.sky = Sky(texture='sky_default')
        self._label('Ancient Graveyard', color.violet)
        self._scatter_spawn_points()
        self._scatter_goggles()

    def load_random_environment(self):
        self._clear_env()
        random.choice([
            self.haunted_castle_halls,
            self.abandoned_city_streets,
            self.dark_forest,
            self.ancient_graveyard
        ])()
        # re-place player at center a bit above ground
        player.position = (0, 2, 0)

env_manager = EnvironmentManager()

# ---------------------- SPAWNING --------------------
spawn_timer = 0


def live_ghosts():
    return [e for e in scene.entities if isinstance(e, Ghost)]


def despawn_all_enemies():
    for e in scene.entities:
        if isinstance(e, Ghost) or isinstance(e, MinionGhost) or isinstance(e, BossGhost):
            destroy(e)


def try_spawn_ghost():
    if len(live_ghosts()) >= MAX_GHOSTS or state.boss_active:
        return
    if not env_manager.spawn_points:
        return
    p = random.choice(env_manager.spawn_points)
    Ghost(position=(p[0],1,p[2]))


def spawn_boss():
    if not env_manager.spawn_points:
        env_manager._scatter_spawn_points()
    p = random.choice(env_manager.spawn_points)
    BossGhost(position=(p[0],2,p[2]))

# ---------------------- INPUT / FIRE ----------------
fire_cooldown = 0


def input(key):
    global fire_cooldown
    if key == 'left mouse down' or key == 'left mouse hold':
        if fire_cooldown <= 0:
            fire_cooldown = 1/WEAPON_FIRE_RATE
            Projectile(parent=scene, position=muzzle.world_position, rotation=camera.world_rotation)

# ---------------------- MAIN UPDATE -----------------

def update():
    global spawn_timer, fire_cooldown

    # Timers
    fire_cooldown = max(0, fire_cooldown - time.dt)

    # spawn ghosts
    spawn_timer += time.dt
    if spawn_timer >= SPAWN_INTERVAL:
        spawn_timer = 0
        try_spawn_ghost()

    # goggles timer
    if state.goggles_time > 0:
        state.goggles_time -= time.dt
        update_goggles_ui()

    # multiplier timer
    if state.multiplier_time > 0:
        state.multiplier_time -= time.dt
        if state.multiplier_time <= 0:
            state.multiplier = 1
            mult_text.text = ''
        else:
            mult_text.text = f'Multiplier: x{state.multiplier} ({int(ceil(state.multiplier_time))}s)'

# ---------------------- BOOT ------------------------
health_text.text = f'HP: {player.hp}/{player.max_hp}'
update_goggles_ui()

# Load first environment
env_manager.load_random_environment()

app.run()
