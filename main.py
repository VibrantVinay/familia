import pygame
import random
import json
import math
from enum import Enum
from datetime import datetime
import os
import sys

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Constants
WIDTH, HEIGHT = 1280, 720
FPS = 60

# Colors with professional palette
COLORS = {
    "bg_dark": (15, 20, 30),
    "bg_panel": (25, 35, 50),
    "bg_light": (40, 50, 70),
    "text": (240, 245, 255),
    "text_dark": (180, 190, 210),
    "mafia_red": (220, 60, 60),
    "town_blue": (60, 140, 220),
    "neutral_green": (60, 220, 140),
    "you_gold": (255, 200, 50),
    "dead_gray": (80, 80, 80),
    "highlight": (255, 255, 255, 100),
    "vote_yes": (100, 220, 100),
    "vote_no": (220, 100, 100),
    "evidence": (255, 215, 0),
}

# Game States
class GameState(Enum):
    LOBBY = 1
    NIGHT = 2
    DAY = 3
    VOTING = 4
    TRIAL = 5
    GAME_OVER = 6

# Role System
ROLE_DATA = {
    "Godfather": {
        "faction": "Mafia",
        "description": "Mafia leader, appears innocent to investigations",
        "night_action": "Kill",
        "special": "Appears as Town to Detective",
        "priority": 1,
        "icon": "👑"
    },
    "Mafioso": {
        "faction": "Mafia",
        "description": "Standard mafia member, carries out kills",
        "night_action": "Kill",
        "priority": 2,
        "icon": "🔪"
    },
    "Janitor": {
        "faction": "Mafia",
        "description": "Cleans bodies, hides roles",
        "night_action": "Clean",
        "priority": 3,
        "icon": "🧹"
    },
    "Consigliere": {
        "faction": "Mafia",
        "description": "Investigates roles",
        "night_action": "Investigate",
        "priority": 4,
        "icon": "🕵️"
    },
    "Detective": {
        "faction": "Town",
        "description": "Investigates faction",
        "night_action": "Investigate",
        "priority": 1,
        "icon": "🔍"
    },
    "Doctor": {
        "faction": "Town",
        "description": "Heals players from attacks",
        "night_action": "Heal",
        "priority": 2,
        "icon": "💊"
    },
    "Lookout": {
        "faction": "Town",
        "description": "Watches players to see who visits them",
        "night_action": "Watch",
        "priority": 3,
        "icon": "👀"
    },
    "Escort": {
        "faction": "Town",
        "description": "Blocks players from using their night ability",
        "night_action": "Block",
        "priority": 4,
        "icon": "💃"
    },
    "Vigilante": {
        "faction": "Town",
        "description": "Can kill at night (limited bullets)",
        "night_action": "Shoot",
        "priority": 5,
        "icon": "🔫"
    },
    "Bodyguard": {
        "faction": "Town",
        "description": "Protects players, dies in their place",
        "night_action": "Protect",
        "priority": 6,
        "icon": "🛡️"
    },
    "Investigator": {
        "faction": "Town",
        "description": "Discovers what actions players have taken",
        "night_action": "Research",
        "priority": 7,
        "icon": "📋"
    },
    "Mayor": {
        "faction": "Town",
        "description": "Vote counts as 3 votes, can reveal identity",
        "night_action": "None",
        "priority": 0,
        "icon": "🎖️"
    },
    "Jester": {
        "faction": "Neutral",
        "description": "Wins by being voted out",
        "night_action": "Haunt",
        "priority": 8,
        "icon": "🎭"
    },
    "Executioner": {
        "faction": "Neutral",
        "description": "Wins by getting specific player lynched",
        "night_action": "None",
        "priority": 9,
        "icon": "⚖️"
    }
}

# Sound System
SOUNDS = {}
def load_sounds():
    try:
        SOUNDS["click"] = pygame.mixer.Sound(buffer=bytes([0]*1000))  # Placeholder
        SOUNDS["kill"] = pygame.mixer.Sound(buffer=bytes([0]*1000))
        SOUNDS["vote"] = pygame.mixer.Sound(buffer=bytes([0]*1000))
        SOUNDS["night"] = pygame.mixer.Sound(buffer=bytes([0]*1000))
        SOUNDS["day"] = pygame.mixer.Sound(buffer=bytes([0]*1000))
    except:
        pass

load_sounds()

# Particle System
class Particle:
    def __init__(self, x, y, color, velocity, size, lifetime):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1  # Gravity
        self.lifetime -= 1
        self.size *= 0.95
        
    def draw(self, screen):
        if self.lifetime > 0:
            alpha = int(255 * (self.lifetime / self.max_lifetime))
            color = (*self.color[:3], alpha)
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), int(self.size))
            
    def is_alive(self):
        return self.lifetime > 0

class ParticleSystem:
    def __init__(self):
        self.particles = []
        
    def add_particles(self, x, y, color, count=10):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 3)
            velocity = (math.cos(angle) * speed, math.sin(angle) * speed)
            self.particles.append(Particle(x, y, color, velocity, 
                                         random.uniform(2, 5), 
                                         random.randint(20, 40)))
    
    def update(self):
        self.particles = [p for p in self.particles if p.is_alive()]
        for p in self.particles:
            p.update()
    
    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)

# Player Class
class Player:
    def __init__(self, id, x, y, role, is_local=False, name=""):
        self.id = id
        self.rect = pygame.Rect(x, y, 50, 50)
        self.role = role
        self.faction = ROLE_DATA[role]["faction"]
        self.is_local = is_local
        self.name = name if name else f"Player {id}"
        self.speed = 5
        self.alive = True
        self.revealed = False
        self.vote_target = None
        self.defense = 0
        self.evidence = []
        self.night_action_target = None
        self.night_action_used = False
        self.protected = False
        self.blocked = False
        self.healed = False
        self.visited_by = []
        self.last_will = ""
        self.death_note = ""
        self.cosmetics = {
            "hat": random.choice([None, "tophat", "crown", "beanie"]),
            "color_variant": random.randint(0, 2)
        }
        
    def move(self, keys, obstacles):
        if not self.alive: 
            return
            
        dx, dy = 0, 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += self.speed
            
        # Normalize diagonal movement
        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071
            
        # Collision with obstacles
        new_rect = self.rect.move(dx, dy)
        new_rect.clamp_ip(pygame.Rect(50, 50, WIDTH-100, HEIGHT-100))
        
        for obstacle in obstacles:
            if new_rect.colliderect(obstacle.rect):
                # Try horizontal movement only
                temp_rect = self.rect.move(dx, 0)
                if not temp_rect.colliderect(obstacle.rect):
                    new_rect = temp_rect
                else:
                    # Try vertical movement only
                    temp_rect = self.rect.move(0, dy)
                    if not temp_rect.colliderect(obstacle.rect):
                        new_rect = temp_rect
                    else:
                        return
                        
        self.rect = new_rect
        
    def draw(self, screen, camera_offset=(0, 0), show_role=False):
        offset_x, offset_y = camera_offset
        
        # Draw player with cosmetics
        color = COLORS["you_gold"] if self.is_local else (
            COLORS["mafia_red"] if self.faction == "Mafia" else (
                COLORS["neutral_green"] if self.faction == "Neutral" else COLORS["town_blue"]
            )
        )
        
        if not self.alive:
            color = COLORS["dead_gray"]
            
        # Draw shadow
        shadow_rect = self.rect.move(offset_x + 3, offset_y + 3)
        pygame.draw.ellipse(screen, (0, 0, 0, 100), shadow_rect)
        
        # Draw main body
        body_rect = self.rect.move(offset_x, offset_y)
        pygame.draw.rect(screen, color, body_rect, border_radius=10)
        
        # Draw faction border
        border_color = color
        pygame.draw.rect(screen, border_color, body_rect, 3, border_radius=10)
        
        # Draw role icon
        icon = ROLE_DATA[self.role]["icon"]
        font = pygame.font.SysFont("segoeuisymbol", 30)
        icon_surf = font.render(icon, True, COLORS["text"])
        screen.blit(icon_surf, icon_surf.get_rect(center=body_rect.center))
        
        # Draw name
        name_font = pygame.font.Font(None, 22)
        name_surf = name_font.render(self.name, True, COLORS["text"])
        screen.blit(name_surf, (body_rect.centerx - name_surf.get_width()//2, body_rect.top - 25))
        
        # Draw status effects
        if self.protected:
            pygame.draw.circle(screen, COLORS["town_blue"], 
                             (body_rect.centerx, body_rect.top - 10), 5)
        if self.blocked:
            pygame.draw.circle(screen, COLORS["mafia_red"],
                             (body_rect.centerx + 8, body_rect.top - 10), 5)
        if not self.alive:
            font = pygame.font.Font(None, 40)
            cross = font.render("†", True, (255, 0, 0, 150))
            screen.blit(cross, cross.get_rect(center=body_rect.center))
        
        # Show role if revealed or local player
        if show_role or self.revealed or self.is_local:
            role_font = pygame.font.Font(None, 18)
            role_surf = role_font.render(self.role, True, COLORS["text"])
            screen.blit(role_surf, (body_rect.centerx - role_surf.get_width()//2, body_rect.bottom + 5))

# Environment Objects
class Obstacle:
    def __init__(self, x, y, width, height, obj_type="building"):
        self.rect = pygame.Rect(x, y, width, height)
        self.type = obj_type
        self.windows = []
        
        # Add windows for buildings
        if obj_type == "building":
            for wx in range(x + 10, x + width - 10, 30):
                for wy in range(y + 10, y + height - 10, 40):
                    if random.random() > 0.7:  # Some windows lit
                        self.windows.append((wx, wy))
    
    def draw(self, screen, camera_offset=(0, 0)):
        offset_x, offset_y = camera_offset
        rect = self.rect.move(offset_x, offset_y)
        
        if self.type == "building":
            pygame.draw.rect(screen, (40, 40, 60), rect)
            pygame.draw.rect(screen, (30, 30, 50), rect, 3)
            
            # Draw windows
            for wx, wy in self.windows:
                color = (255, 255, 200) if random.random() > 0.5 else (255, 200, 100)
                pygame.draw.rect(screen, color, (wx + offset_x, wy + offset_y, 20, 30))
        else:  # Streetlight, bench, etc.
            pygame.draw.rect(screen, (100, 100, 100), rect)

# Voting System
class VotingSystem:
    def __init__(self):
        self.votes = {}
        self.time_remaining = 60  # seconds
        self.in_progress = False
        
    def cast_vote(self, voter_id, target_id):
        self.votes[voter_id] = target_id
        
    def get_results(self, players):
        vote_count = {}
        for player in players:
            if player.alive:
                vote_count[player.id] = 0
                
        for voter_id, target_id in self.votes.items():
            if target_id in vote_count:
                vote_count[target_id] += 1
                
        # Check for mayor votes
        for player in players:
            if player.alive and player.role == "Mayor" and player.revealed:
                vote_count[player.vote_target] += 2  # Extra votes
                
        return vote_count
    
    def get_highest_voted(self, players):
        results = self.get_results(players)
        if not results:
            return None
            
        max_votes = max(results.values())
        if max_votes == 0:
            return None
            
        # Get all players with max votes
        candidates = [pid for pid, votes in results.items() if votes == max_votes]
        return random.choice(candidates) if candidates else None
    
    def reset(self):
        self.votes.clear()
        self.time_remaining = 60

# Game Manager
class GameManager:
    def __init__(self):
        self.state = GameState.LOBBY
        self.players = []
        self.local_player = None
        self.obstacles = []
        self.particle_system = ParticleSystem()
        self.voting_system = VotingSystem()
        self.day_number = 1
        self.night_actions = {}
        self.chat_messages = []
        self.game_log = []
        self.camera_offset = [0, 0]
        self.selected_player = None
        self.phase_timer = 0
        self.phase_duration = 45  # seconds per phase
        self.evidence_board = {}
        self.settings = {
            "sound_volume": 0.7,
            "music_volume": 0.5,
            "show_names": True,
            "show_effects": True,
            "camera_follow": True
        }
        self.generate_environment()
        
    def generate_environment(self):
        # Create city obstacles
        for _ in range(15):
            x = random.randint(50, WIDTH - 200)
            y = random.randint(50, HEIGHT - 200)
            width = random.randint(80, 160)
            height = random.randint(120, 250)
            self.obstacles.append(Obstacle(x, y, width, height, "building"))
            
        # Add some street objects
        for _ in range(10):
            x = random.randint(50, WIDTH - 50)
            y = random.randint(50, HEIGHT - 50)
            self.obstacles.append(Obstacle(x, y, 20, 60, "streetlight"))
    
    def setup_game(self, player_count=10):
        self.players.clear()
        
        # Role distribution based on player count
        base_roles = ["Godfather", "Mafioso", "Detective", "Doctor", "Lookout", "Vigilante"]
        if player_count > 6:
            base_roles.extend(["Consigliere", "Janitor", "Escort", "Bodyguard", "Mayor"])
        if player_count > 11:
            base_roles.extend(["Jester", "Executioner"])
            
        # Assign roles
        roles = random.sample(base_roles, player_count)
        
        # Create players
        for i in range(player_count):
            # Find valid spawn position
            while True:
                x = random.randint(100, WIDTH - 150)
                y = random.randint(100, HEIGHT - 150)
                spawn_rect = pygame.Rect(x, y, 50, 50)
                
                # Check collision with obstacles
                collision = False
                for obstacle in self.obstacles:
                    if spawn_rect.colliderect(obstacle.rect):
                        collision = True
                        break
                        
                if not collision:
                    break
                    
            player = Player(i, x, y, roles[i], name=f"Player{i+1}")
            
            # Make first player local
            if i == 0:
                player.is_local = True
                self.local_player = player
                
            self.players.append(player)
            
        self.log_event("Game started!")
        self.log_event(f"Day {self.day_number} begins...")
        
    def update(self, keys):
        if self.state == GameState.LOBBY:
            if keys[pygame.K_SPACE]:
                self.state = GameState.NIGHT
                self.phase_timer = pygame.time.get_ticks()
                self.log_event("Night falls... Be careful!")
                
        elif self.state == GameState.NIGHT:
            # Local player movement
            if self.local_player and self.local_player.alive:
                self.local_player.move(keys, self.obstacles)
                
            # Camera follows local player
            if self.settings["camera_follow"] and self.local_player:
                target_x = WIDTH//2 - self.local_player.rect.centerx
                target_y = HEIGHT//2 - self.local_player.rect.centery
                self.camera_offset[0] += (target_x - self.camera_offset[0]) * 0.1
                self.camera_offset[1] += (target_y - self.camera_offset[1]) * 0.1
                
            # AI players move randomly at night
            for player in self.players:
                if not player.is_local and player.alive and random.random() < 0.02:
                    player.rect.x += random.randint(-20, 20)
                    player.rect.y += random.randint(-20, 20)
                    
            # Check phase timer
            current_time = pygame.time.get_ticks()
            if current_time - self.phase_timer > self.phase_duration * 1000:
                self.resolve_night_actions()
                self.state = GameState.DAY
                self.phase_timer = current_time
                self.log_event("The sun rises... Who survived the night?")
                
        elif self.state == GameState.DAY:
            # Day phase logic
            current_time = pygame.time.get_ticks()
            if current_time - self.phase_timer > 30 * 1000:  # 30 seconds discussion
                self.state = GameState.VOTING
                self.voting_system.reset()
                self.voting_system.in_progress = True
                self.phase_timer = current_time
                self.log_event("Voting time! Choose who to eliminate.")
                
        elif self.state == GameState.VOTING:
            current_time = pygame.time.get_ticks()
            self.voting_system.time_remaining = max(0, 60 - (current_time - self.phase_timer) // 1000)
            
            if self.voting_system.time_remaining <= 0:
                self.execute_voting()
                
        # Update particles
        self.particle_system.update()
        
        # Check win conditions
        self.check_win_conditions()
    
    def resolve_night_actions(self):
        # Process night actions in priority order
        action_order = sorted(self.players, 
                            key=lambda p: ROLE_DATA[p.role]["priority"] if p.alive else 999)
        
        # Reset night status
        for player in self.players:
            player.visited_by.clear()
            player.protected = False
            player.blocked = False
            player.healed = False
            
        # Execute actions
        for player in action_order:
            if not player.alive or not player.night_action_target:
                continue
                
            target = self.get_player_by_id(player.night_action_target)
            if not target or not target.alive:
                continue
                
            # Record visit
            target.visited_by.append(player.id)
            
            # Execute based on role
            if player.role == "Doctor":
                target.healed = True
                self.log_event(f"Someone was healed...", secret=True)
                
            elif player.role == "Bodyguard":
                target.protected = True
                
            elif player.role == "Escort":
                target.blocked = True
                # Block target's action
                for p in self.players:
                    if p.id == player.night_action_target:
                        p.night_action_target = None
                        break
                        
            elif player.role in ["Godfather", "Mafioso", "Vigilante"]:
                # Kill action
                if not target.protected and not target.healed:
                    target.alive = False
                    self.particle_system.add_particles(
                        target.rect.centerx, target.rect.centery,
                        COLORS["mafia_red"], 20
                    )
                    self.log_event(f"{target.name} was found dead!")
                    
            elif player.role == "Lookout":
                # Watch target - will see visitors
                player.evidence.extend(target.visited_by)
                
            elif player.role in ["Detective", "Consigliere"]:
                # Investigate target
                player.evidence.append({
                    "target": target.id,
                    "faction": target.faction if player.role == "Detective" else target.role,
                    "type": "investigation"
                })
                
            elif player.role == "Janitor":
                # Clean target if they die tonight
                pass  # Handled in death processing
                
            elif player.role == "Investigator":
                # See what actions target has taken
                if target.night_action_target:
                    player.evidence.append({
                        "target": target.id,
                        "action": "visited",
                        "visited": target.night_action_target
                    })
                    
        # Reset night actions
        for player in self.players:
            player.night_action_target = None
            player.night_action_used = False
            
        self.day_number += 1
    
    def execute_voting(self):
        voted_out = self.voting_system.get_highest_voted(self.players)
        
        if voted_out is not None:
            player = self.get_player_by_id(voted_out)
            if player:
                player.alive = False
                self.particle_system.add_particles(
                    player.rect.centerx, player.rect.centery,
                    COLORS["vote_no"], 30
                )
                
                # Check for Jester win
                if player.role == "Jester":
                    self.log_event("The Jester laughs as they're eliminated! Jester wins!")
                    self.state = GameState.GAME_OVER
                    return
                    
                self.log_event(f"{player.name} has been eliminated! They were a {player.role}.")
                
                # Reveal role
                player.revealed = True
                
        self.voting_system.in_progress = False
        self.state = GameState.NIGHT
        self.phase_timer = pygame.time.get_ticks()
        self.log_event("Night falls again...")
    
    def check_win_conditions(self):
        alive_players = [p for p in self.players if p.alive]
        mafia = [p for p in alive_players if p.faction == "Mafia"]
        town = [p for p in alive_players if p.faction == "Town"]
        neutral = [p for p in alive_players if p.faction == "Neutral"]
        
        # Mafia win condition
        if len(mafia) >= len(town) + len(neutral):
            self.state = GameState.GAME_OVER
            self.log_event("MAFIA VICTORY! The town has fallen!")
            return
            
        # Town win condition
        if len(mafia) == 0 and len(alive_players) > 0:
            self.state = GameState.GAME_OVER
            self.log_event("TOWN VICTORY! Justice prevails!")
            return
            
        # Executioner win condition
        for player in self.players:
            if player.role == "Executioner" and player.alive:
                target_id = player.night_action_target  # In Executioner's case, this stores their target
                target = self.get_player_by_id(target_id)
                if target and not target.alive and self.day_number > 1:
                    self.state = GameState.GAME_OVER
                    self.log_event("EXECUTIONER VICTORY! Target eliminated!")
                    return
    
    def get_player_by_id(self, player_id):
        for player in self.players:
            if player.id == player_id:
                return player
        return None
    
    def log_event(self, message, secret=False):
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.game_log.append(log_entry)
        
        # Keep log manageable
        if len(self.game_log) > 50:
            self.game_log.pop(0)
            
        print(log_entry)  # Also print to console

# UI System
class UI:
    def __init__(self, game_manager):
        self.gm = game_manager
        self.fonts = {
            "title": pygame.font.Font(None, 48),
            "heading": pygame.font.Font(None, 32),
            "normal": pygame.font.Font(None, 24),
            "small": pygame.font.Font(None, 18)
        }
        self.ui_elements = []
        
    def draw_sidebar(self, screen):
        # Sidebar background
        sidebar = pygame.Rect(WIDTH - 300, 0, 300, HEIGHT)
        pygame.draw.rect(screen, COLORS["bg_panel"], sidebar)
        pygame.draw.line(screen, COLORS["bg_light"], 
                        (WIDTH - 300, 0), (WIDTH - 300, HEIGHT), 3)
        
        # Player list
        y_offset = 20
        title = self.fonts["heading"].render("Players", True, COLORS["text"])
        screen.blit(title, (WIDTH - 280, y_offset))
        y_offset += 40
        
        for player in self.gm.players:
            color = COLORS["text"]
            if not player.alive:
                color = COLORS["dead_gray"]
            elif player.is_local:
                color = COLORS["you_gold"]
                
            status = "💀" if not player.alive else "🛡️" if player.protected else "🌙" if self.gm.state == GameState.NIGHT else "☀️"
            player_text = f"{status} {player.name}"
            
            if player.revealed or player.is_local:
                player_text += f" ({player.role})"
                
            text = self.fonts["normal"].render(player_text, True, color)
            screen.blit(text, (WIDTH - 280, y_offset))
            
            # Voting indicator
            if self.gm.state == GameState.VOTING and player.alive:
                votes = sum(1 for v in self.gm.voting_system.votes.values() if v == player.id)
                if votes > 0:
                    vote_text = self.fonts["small"].render(f"📊 {votes}", True, COLORS["vote_yes"])
                    screen.blit(vote_text, (WIDTH - 100, y_offset))
                    
            y_offset += 30
            
        # Game state info
        y_offset += 20
        state_text = self.gm.state.name.capitalize()
        if self.gm.state == GameState.VOTING:
            state_text += f" - {self.gm.voting_system.time_remaining}s"
        state_surf = self.fonts["heading"].render(state_text, True, COLORS["text"])
        screen.blit(state_surf, (WIDTH - 280, y_offset))
        
        # Day counter
        day_surf = self.fonts["normal"].render(f"Day {self.gm.day_number}", True, COLORS["text_dark"])
        screen.blit(day_surf, (WIDTH - 280, y_offset + 40))
        
        # Local player info
        if self.gm.local_player:
            y_offset += 100
            role_info = ROLE_DATA[self.gm.local_player.role]
            role_text = f"Role: {self.gm.local_player.role} ({role_info['faction']})"
            role_surf = self.fonts["normal"].render(role_text, True, COLORS["text"])
            screen.blit(role_surf, (WIDTH - 280, y_offset))
            
            desc_surf = self.fonts["small"].render(role_info["description"], True, COLORS["text_dark"])
            screen.blit(desc_surf, (WIDTH - 280, y_offset + 25))
            
            # Night action info
            if self.gm.state == GameState.NIGHT and role_info["night_action"] != "None":
                action_text = f"Night Action: {role_info['night_action']}"
                action_surf = self.fonts["small"].render(action_text, True, COLORS["you_gold"])
                screen.blit(action_surf, (WIDTH - 280, y_offset + 50))
                
                if self.gm.local_player.night_action_target:
                    target = self.gm.get_player_by_id(self.gm.local_player.night_action_target)
                    if target:
                        target_text = f"Target: {target.name}"
                        target_surf = self.fonts["small"].render(target_text, True, COLORS["text_dark"])
                        screen.blit(target_surf, (WIDTH - 280, y_offset + 70))
    
    def draw_game_log(self, screen):
        # Log background
        log_rect = pygame.Rect(20, HEIGHT - 200, WIDTH - 340, 180)
        pygame.draw.rect(screen, COLORS["bg_panel"], log_rect, border_radius=10)
        pygame.draw.rect(screen, COLORS["bg_light"], log_rect, 2, border_radius=10)
        
        # Log title
        title = self.fonts["small"].render("Game Log", True, COLORS["text"])
        screen.blit(title, (30, HEIGHT - 195))
        
        # Log entries
        y_offset = HEIGHT - 165
        for entry in self.gm.game_log[-8:]:  # Show last 8 entries
            text = self.fonts["small"].render(entry, True, COLORS["text_dark"])
            screen.blit(text, (30, y_offset))
            y_offset += 20
    
    def draw_voting_ui(self, screen):
        if self.gm.state != GameState.VOTING:
            return
            
        # Voting overlay
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        
        # Voting box
        vote_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 150, 400, 300)
        pygame.draw.rect(screen, COLORS["bg_panel"], vote_rect, border_radius=15)
        pygame.draw.rect(screen, COLORS["bg_light"], vote_rect, 3, border_radius=15)
        
        # Title
        title = self.fonts["heading"].render("VOTE FOR ELIMINATION", True, COLORS["text"])
        screen.blit(title, (vote_rect.centerx - title.get_width()//2, vote_rect.y + 20))
        
        # Timer
        timer = self.fonts["normal"].render(f"Time: {self.gm.voting_system.time_remaining}s", 
                                          True, COLORS["text"])
        screen.blit(timer, (vote_rect.centerx - timer.get_width()//2, vote_rect.y + 60))
        
        # Player buttons
        button_height = 35
        y_offset = vote_rect.y + 100
        
        for player in self.gm.players:
            if player.alive:
                button_rect = pygame.Rect(vote_rect.x + 50, y_offset, 300, button_height)
                color = COLORS["bg_light"]
                
                # Highlight if hovered or selected
                mouse_pos = pygame.mouse.get_pos()
                if button_rect.collidepoint(mouse_pos):
                    color = COLORS["highlight"]
                    
                pygame.draw.rect(screen, color, button_rect, border_radius=5)
                pygame.draw.rect(screen, COLORS["text"], button_rect, 1, border_radius=5)
                
                player_text = f"{player.name}"
                if player.revealed:
                    player_text += f" ({player.role})"
                    
                text = self.fonts["normal"].render(player_text, True, COLORS["text"])
                screen.blit(text, (button_rect.x + 10, button_rect.y + 8))
                
                y_offset += button_height + 10
    
    def draw_night_action_ui(self, screen):
        if self.gm.state != GameState.NIGHT or not self.gm.local_player:
            return
            
        role_info = ROLE_DATA[self.gm.local_player.role]
        if role_info["night_action"] == "None" or not self.gm.local_player.alive:
            return
            
        # Action overlay
        overlay = pygame.Surface((WIDTH - 300, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        screen.blit(overlay, (0, 0))
        
        # Instruction
        action_text = f"Select target for {role_info['night_action']} action"
        text = self.fonts["normal"].render(action_text, True, COLORS["you_gold"])
        screen.blit(text, (20, 20))
        
        # Current target
        if self.gm.local_player.night_action_target:
            target = self.gm.get_player_by_id(self.gm.local_player.night_action_target)
            if target:
                target_text = f"Target: {target.name}"
                target_surf = self.fonts["small"].render(target_text, True, COLORS["text"])
                screen.blit(target_surf, (20, 50))
    
    def draw_game_over(self, screen):
        if self.gm.state != GameState.GAME_OVER:
            return
            
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))
        
        # Game over box
        game_over_rect = pygame.Rect(WIDTH//2 - 250, HEIGHT//2 - 150, 500, 300)
        pygame.draw.rect(screen, COLORS["bg_panel"], game_over_rect, border_radius=20)
        pygame.draw.rect(screen, COLORS["bg_light"], game_over_rect, 4, border_radius=20)
        
        # Title
        title = self.fonts["title"].render("GAME OVER", True, COLORS["text"])
        screen.blit(title, (game_over_rect.centerx - title.get_width()//2, 
                          game_over_rect.y + 30))
        
        # Results
        alive_players = [p for p in self.gm.players if p.alive]
        mafia = [p for p in alive_players if p.faction == "Mafia"]
        town = [p for p in alive_players if p.faction == "Town"]
        neutral = [p for p in alive_players if p.faction == "Neutral"]
        
        result_text = ""
        if len(mafia) >= len(town) + len(neutral):
            result_text = "MAFIA VICTORY!"
            color = COLORS["mafia_red"]
        elif len(mafia) == 0:
            result_text = "TOWN VICTORY!"
            color = COLORS["town_blue"]
        else:
            result_text = "NEUTRAL VICTORY!"
            color = COLORS["neutral_green"]
            
        result_surf = self.fonts["heading"].render(result_text, True, color)
        screen.blit(result_surf, (game_over_rect.centerx - result_surf.get_width()//2,
                                game_over_rect.y + 100))
        
        # Stats
        stats_text = f"Game lasted {self.gm.day_number} days"
        stats_surf = self.fonts["normal"].render(stats_text, True, COLORS["text_dark"])
        screen.blit(stats_surf, (game_over_rect.centerx - stats_surf.get_width()//2,
                               game_over_rect.y + 150))
        
        # Restart button
        restart_rect = pygame.Rect(game_over_rect.centerx - 100, game_over_rect.y + 200, 200, 50)
        pygame.draw.rect(screen, COLORS["bg_light"], restart_rect, border_radius=10)
        pygame.draw.rect(screen, COLORS["text"], restart_rect, 2, border_radius=10)
        
        restart_text = self.fonts["normal"].render("PLAY AGAIN", True, COLORS["text"])
        screen.blit(restart_text, (restart_rect.centerx - restart_text.get_width()//2,
                                 restart_rect.y + 15))
        
        return restart_rect

# Main Game Class
class MafiaNight:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("MAFIA NIGHT - The Ultimate Social Deduction Game")
        pygame.display.set_icon(pygame.Surface((32, 32)))  # Add proper icon
        
        self.clock = pygame.time.Clock()
        self.gm = GameManager()
        self.ui = UI(self.gm)
        self.running = True
        self.gm.setup_game(12)  # Start with 12 players
        
        # Mouse tracking
        self.mouse_down = False
        
        # Add logo and title
        self.title_font = pygame.font.Font(None, 72)
        self.subtitle_font = pygame.font.Font(None, 36)
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.KEYDOWN:
                # Quick actions
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                    
                elif event.key == pygame.K_SPACE:
                    if self.gm.state == GameState.NIGHT and self.gm.local_player:
                        role_info = ROLE_DATA[self.gm.local_player.role]
                        if role_info["night_action"] == "Kill" and self.gm.selected_player:
                            self.gm.local_player.night_action_target = self.gm.selected_player.id
                            
                elif event.key == pygame.K_r and self.gm.state == GameState.GAME_OVER:
                    # Restart game
                    self.gm = GameManager()
                    self.ui = UI(self.gm)
                    self.gm.setup_game(12)
                    
                elif event.key == pygame.K_TAB:
                    # Toggle player highlights
                    for player in self.gm.players:
                        if not player.is_local:
                            player.revealed = not player.revealed
                            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.mouse_down = True
                mouse_pos = pygame.mouse.get_pos()
                
                # Handle voting
                if self.gm.state == GameState.VOTING:
                    button_height = 35
                    vote_rect = pygame.Rect(WIDTH//2 - 200, HEIGHT//2 - 150, 400, 300)
                    y_offset = vote_rect.y + 100
                    
                    for player in self.gm.players:
                        if player.alive:
                            button_rect = pygame.Rect(vote_rect.x + 50, y_offset, 300, button_height)
                            if button_rect.collidepoint(mouse_pos):
                                self.gm.voting_system.cast_vote(self.gm.local_player.id, player.id)
                                break
                            y_offset += button_height + 10
                
                # Handle game over restart
                elif self.gm.state == GameState.GAME_OVER:
                    restart_rect = pygame.Rect(WIDTH//2 - 100, HEIGHT//2 + 50, 200, 50)
                    if restart_rect.collidepoint(mouse_pos):
                        self.gm = GameManager()
                        self.ui = UI(self.gm)
                        self.gm.setup_game(12)
                        
                # Night action targeting
                elif self.gm.state == GameState.NIGHT and self.gm.local_player:
                    adjusted_pos = (
                        mouse_pos[0] - self.gm.camera_offset[0],
                        mouse_pos[1] - self.gm.camera_offset[1]
                    )
                    
                    for player in self.gm.players:
                        if player.alive and not player.is_local and player.rect.collidepoint(adjusted_pos):
                            self.gm.selected_player = player
                            role_info = ROLE_DATA[self.gm.local_player.role]
                            
                            if role_info["night_action"] != "None":
                                self.gm.local_player.night_action_target = player.id
                            break
                            
            elif event.type == pygame.MOUSEBUTTONUP:
                self.mouse_down = False
                
            elif event.type == pygame.MOUSEWHEEL:
                # Zoom (future feature)
                pass
                
            elif event.type == pygame.VIDEORESIZE:
                global WIDTH, HEIGHT
                WIDTH, HEIGHT = event.size
                self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    
    def update(self):
        keys = pygame.key.get_pressed()
        self.gm.update(keys)
        
        # Auto-select nearest player for targeting
        if self.gm.state == GameState.NIGHT and self.gm.local_player and not self.gm.selected_player:
            closest = None
            min_dist = float('inf')
            local_pos = self.gm.local_player.rect.center
            
            for player in self.gm.players:
                if player.alive and not player.is_local:
                    dist = math.sqrt((player.rect.centerx - local_pos[0])**2 + 
                                   (player.rect.centery - local_pos[1])**2)
                    if dist < min_dist and dist < 200:  # 200px range
                        min_dist = dist
                        closest = player
                        
            self.gm.selected_player = closest
    
    def draw(self):
        # Clear screen
        self.screen.fill(COLORS["bg_dark"])
        
        # Draw game world with camera offset
        offset = self.gm.camera_offset
        
        # Draw obstacles
        for obstacle in self.gm.obstacles:
            obstacle.draw(self.screen, offset)
            
        # Draw players
        for player in self.gm.players:
            show_role = (self.gm.state == GameState.GAME_OVER or 
                        (self.gm.state == GameState.DAY and player.revealed))
            player.draw(self.screen, offset, show_role)
            
            # Highlight selected player
            if player == self.gm.selected_player and self.gm.local_player:
                highlight_rect = player.rect.move(offset[0], offset[1])
                pygame.draw.rect(self.screen, COLORS["highlight"], 
                               highlight_rect.inflate(10, 10), 3, border_radius=15)
        
        # Draw particles
        self.gm.particle_system.draw(self.screen)
        
        # Draw UI
        self.ui.draw_sidebar(self.screen)
        self.ui.draw_game_log(self.screen)
        
        if self.gm.state == GameState.VOTING:
            self.ui.draw_voting_ui(self.screen)
        elif self.gm.state == GameState.NIGHT:
            self.ui.draw_night_action_ui(self.screen)
        elif self.gm.state == GameState.GAME_OVER:
            self.ui.draw_game_over(self.screen)
        
        # Draw FPS
        fps_text = self.ui.fonts["small"].render(f"FPS: {int(self.clock.get_fps())}", 
                                               True, COLORS["text_dark"])
        self.screen.blit(fps_text, (10, 10))
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

# Entry Point
if __name__ == "__main__":
    # Check for saved settings
    if os.path.exists("mafia_settings.json"):
        try:
            with open("mafia_settings.json", "r") as f:
                saved_settings = json.load(f)
                # Could load settings here
        except:
            pass
            
    game = MafiaNight()
    game.run()
