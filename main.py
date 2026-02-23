import arcade
from pyglet.graphics import Batch
import random


SCREEN_WIDTH = 960
SCREEN_HEIGHT = 500
SCREEN_TITLE = "Further and further Runner"
TILE_SCALING = 0.5
GRAVITY = 0.5
PLAYER_SPEED = 6
CAMERA_LERP = 0.12
MAX_JUMPS = 1
JUMP_BUFFER = 0.12
JUMP_SPEED = 20
COYOTE_TIME = 0.08
DEAD_ZONE_W = int(SCREEN_WIDTH * 0.35)
DEAD_ZONE_H = int(SCREEN_HEIGHT * 0.45)
LADDER_SPEED = 6


class MyGame(arcade.Window):
    def __init__(self, width, height, title):
        super().__init__(width, height, title)

        arcade.set_background_color(arcade.color.SPANISH_SKY_BLUE)

        self.world_camera = arcade.Camera2D()
        self.gui_camera = arcade.Camera2D()

        self.jump_buffer_timer = 0
        self.time_since_ground = 999.0
        self.jumps_left = MAX_JUMPS
        self.left = self.right = self.up = self.down = self.jump_pressed = False

    def setup(self):
        self.tile_map = arcade.load_tilemap('assets/further_and_further.tmx', TILE_SCALING)

        self.world_width = self.tile_map.tile_width * self.tile_map.width
        self.world_height = self.tile_map.tile_height * self.tile_map.height

        self.ground_list = arcade.SpriteList(use_spatial_hash=True)

        self.platforms_list = self.tile_map.sprite_lists['platforms']
        self.lava_water_list = self.tile_map.sprite_lists['lava_water']
        self.collisions_list = self.tile_map.sprite_lists['collisions']
        self.ladders_list = self.tile_map.sprite_lists['ladders']
        self.ground_list = self.tile_map.sprite_lists['ground']

        self.player_spritelist = arcade.SpriteList()
        self.player = arcade.Sprite(
            ':resources:/images/animated_characters/female_adventurer/femaleAdventurer_idle.png',
            0.5
        )
        self.player.center_x = 50
        self.player.center_y = 100
        self.player_spritelist.append(self.player)

        self.coins = arcade.SpriteList()
        for _ in range(random.randint(5, 7)):
            coin = arcade.Sprite(
                ':resources:images/items/keyYellow.png',
                0.5
            )
            coin.center_x = random.randint(100, 1200)
            coin.center_y = random.randint(90, 500)

            while arcade.check_for_collision_with_list(coin, self.ground_list):
                coin.center_x = random.randint(100, 1200)
                coin.center_y = random.randint(80, 500)

            self.coins.append(coin)

        # Физический движок
        self.physics_engine = arcade.PhysicsEnginePlatformer(
            player_sprite=self.player,
            gravity_constant=GRAVITY,
            walls=self.collisions_list,
            platforms=self.platforms_list,
            ladders=self.ladders_list
        )

        # Batch
        self.batch = Batch()
        self.score = 0

    def on_draw(self):
        self.clear()

        self.world_camera.use()

        self.platforms_list.draw()
        self.lava_water_list.draw()
        self.ladders_list.draw()
        self.ground_list.draw()
        self.coins.draw()

        self.player_spritelist.draw()

        self.gui_camera.use()
        self.batch.draw()

    def on_update(self, delta_time):
        move = 0
        if self.left and not self.right:
            move = -PLAYER_SPEED
        elif self.right and not self.left:
            move = PLAYER_SPEED
        self.player.change_x = move

        # Лестницы имеют приоритет над гравитацией: висим/лезем
        on_ladder = self.physics_engine.is_on_ladder()  # На лестнице?
        if on_ladder:
            # По лестнице вверх/вниз
            if self.up and not self.down:
                self.player.change_y = LADDER_SPEED
            elif self.down and not self.up:
                self.player.change_y = -LADDER_SPEED
            else:
                self.player.change_y = 0

        grounded = self.physics_engine.can_jump(y_distance=6)
        if grounded:
            self.time_since_ground = 0
            self.jumps_left = MAX_JUMPS
        else:
            self.time_since_ground += delta_time

        if self.jump_buffer_timer > 0:
            self.jump_buffer_timer -= delta_time

        want_jump = self.jump_pressed or (self.jump_buffer_timer > 0)

        if want_jump:
            can_coyote = (self.time_since_ground <= COYOTE_TIME)
            if grounded or can_coyote:
                self.physics_engine.jump(JUMP_SPEED)
                self.jump_buffer_timer = 0

        # Если нужно оставьте

        # if arcade.check_for_collision_with_list(self.player, self.lava_water_list):
        #     # респавн
        #     self.player.center_x = 50
        #     self.player.center_y = 100
        #     self.player.change_x = 0
        #     self.player.change_y = 0
        #     self.time_since_ground = 999
        #     self.jumps_left = MAX_JUMPS

        self.physics_engine.update()

        player_and_coins_collision = arcade.check_for_collision_with_list(self.player, self.coins)
        for coin in player_and_coins_collision:
            self.score += 1
            coin.remove_from_sprite_lists()

        # Камера: мёртвая зона + плавное следование
        cam_x, cam_y = self.world_camera.position

        dz_left = cam_x - DEAD_ZONE_W // 2
        dz_right = cam_x + DEAD_ZONE_W // 2
        dz_bottom = cam_y - DEAD_ZONE_H // 2
        dz_top = cam_y + DEAD_ZONE_H // 2

        px, py = self.player.center_x, self.player.center_y
        target_x, target_y = cam_x, cam_y

        if px < dz_left:
            target_x = px + DEAD_ZONE_W // 2
        elif px > dz_right:
            target_x = px - DEAD_ZONE_W // 2

        if py < dz_bottom:
            target_y = py + DEAD_ZONE_H // 2
        elif py > dz_top:
            target_y = py - DEAD_ZONE_H // 2

        half_w = SCREEN_WIDTH // 2
        half_h = SCREEN_HEIGHT // 2

        target_x = max(half_w, min(self.world_width - half_w, target_x))
        target_y = max(half_h, min(self.world_height - half_h, target_y))

        smooth_x = cam_x + (target_x - cam_x) * CAMERA_LERP
        smooth_y = cam_y + (target_y - cam_y) * CAMERA_LERP

        self.world_camera.position = (smooth_x, smooth_y)

        # Text
        self.text = arcade.Text(f'Score: {self.score}', 10, self.height - 30, arcade.color.WHITE,
                                24, batch=self.batch)

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.LEFT, arcade.key.A):
            self.left = True
        elif key in (arcade.key.RIGHT, arcade.key.D):
            self.right = True
        elif key in (arcade.key.UP, arcade.key.W):
            self.up = True
        elif key in (arcade.key.DOWN, arcade.key.S):
            self.down = True
        elif key == arcade.key.SPACE:
            self.jump_pressed = True
            self.jump_buffer_timer = JUMP_BUFFER

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.LEFT, arcade.key.A):
            self.left = False
        elif key in (arcade.key.RIGHT, arcade.key.D):
            self.right = False
        elif key in (arcade.key.UP, arcade.key.W):
            self.up = False
        elif key in (arcade.key.DOWN, arcade.key.S):
            self.down = False
        elif key == arcade.key.SPACE:
            self.jump_pressed = False

            if self.player.change_y > 0:
                self.player.change_y *= 0.45


def setup_game(width=960, height=500, title="Further and further Runner"):
    game = MyGame(width, height, title)
    game.setup()
    return game


def main():
    setup_game(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
    arcade.run()


if __name__ == "__main__":
    main()