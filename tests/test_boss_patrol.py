from math import hypot
import unittest

import config
from final_boss import FinalBoss
from projectiles import RifleBullet
from tests.helpers import advance, tap
from world import World


def demo_boss_room():
    world = World()
    world.demo = True
    world.reset()
    world.select_stage(config.DEMO_STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[0]))
    advance(world, 1)
    return world


class BossPatrolTests(unittest.TestCase):
    def test_demo_first_entry_revisit_and_retry(self):
        world = demo_boss_room()
        guards = world.enemies.copy()
        self.assertEqual(len(guards), 6)
        self.assertTrue(all(isinstance(g, FinalBoss) for g in guards))
        self.assertCountEqual([g.patrol_role for g in guards], ["melee"] + ["patrol"] * 5)
        self.assertEqual(len({g.patrol_bounds for g in guards}), 6)
        index = world.stage_index
        world.select_stage(index - 1)
        advance(world, 0.25)
        world.select_stage(index)
        advance(world, 1.1)
        self.assertEqual(world.enemies, guards)
        world.retry_current_map()
        self.assertFalse(world.enemies)
        advance(world, 1)
        self.assertEqual(len(world.enemies), 6)
        self.assertTrue(set(guards).isdisjoint(world.enemies))
        self.assertEqual(sum(g.patrol_role == "melee" for g in world.enemies), 1)

    def test_guards_close_in_but_only_the_closest_attacks_before_alert(self):
        world = World()
        world.demo = True
        world.reset(stage_index=len(config.DEMO_STAGE_IMAGES) - 2)
        advance(world, 1)
        for enemy in world.enemies:
            enemy.take_damage(enemy.hp)
        world.step(config.FIXED_DT)
        world.player.x = config.WORLD_WIDTH - config.STAGE_EXIT_MARGIN
        world.controls.press("right")
        self.assertTrue(world.try_stage_transition())
        world.update(config.DEMO_STAGE_LOADING_DURATION)
        self.assertFalse(world.enemies)
        world.controls.press("left_shift")
        advance(world, 1)
        world.controls.release("right")
        world.controls.release("left_shift")
        player = world.player
        closest = min(world.enemies, key=lambda g: hypot(g.x - player.x, g.ground_y - player.ground_y))
        self.assertEqual(closest.patrol_role, "melee")
        initial_gaps = {guard: abs(guard.x - player.x) for guard in world.enemies}
        hp = player.hp
        advance(world, 4)
        for guard, gap in initial_gaps.items():
            self.assertLess(abs(guard.x - player.x), gap)
        self.assertLess(player.hp, hp)
        self.assertTrue(all(g.patrol_role == "patrol" for g in world.enemies if g is not closest))
        self.assertTrue(all(g.ammo == config.FIREARM_MAGAZINE_SIZES["boss_rifle"] for g in world.enemies))

    def test_campaign_boss_room_keeps_delayed_wave_and_rifle_burst(self):
        world = World()
        world.select_stage(config.STAGE_IMAGES.index(config.BOSS_STAGE_IMAGES[0]))
        self.assertEqual(world.enemies, [])
        advance(world, config.STAGE_ENCOUNTER_DELAY)
        self.assertEqual([type(e) for e in world.enemies], [FinalBoss] * 4)
        boss = world.enemies[0]
        world.player.invincible = True
        boss.x, boss.ground_y = world.player.x + 350, world.player.ground_y
        advance(world, 1.5)
        self.assertLess(boss.ammo, config.FIREARM_MAGAZINE_SIZES["boss_rifle"] - 1)

    def test_patrol_turns_at_both_limits_and_watches_the_player_inside_sight(self):
        world = demo_boss_room()
        world.player.invincible = True
        world.player.x = 1100
        guard = world.enemies[0]
        left, right = guard.patrol_bounds
        advance(world, 0.5)  # Walk in from the edge to the assigned patrol sector.
        visited = []
        for _ in range(1200):
            world.step(config.FIXED_DT)
            visited.append(guard.x)
        self.assertEqual((min(visited), max(visited)), (left, right))
        world.player.x = guard.x + guard.sight_radius
        world.player.ground_y = guard.ground_y
        start = guard.x
        advance(world, 1.5)
        self.assertEqual((guard.x, guard.facing, guard.state), (start, 1, "IDLE"))
        self.assertFalse(world.projectiles)
        world.player.x = start + guard.sight_radius + 10
        world.step(config.FIXED_DT)
        self.assertEqual(guard.state, "WALK")
        self.assertNotEqual(guard.x, start)

    def test_missed_attack_triggers_one_simultaneous_volley_then_all_guards_close_for_melee(self):
        world = demo_boss_room()
        patrol = [g for g in world.enemies if g.patrol_role == "patrol"]
        self.assertEqual(len(patrol), 5)
        player = world.player
        player.invincible = True
        player.x, player.ground_y = 640, 210
        shots = []
        world.on_projectile_fired = lambda shot: shots.append((world.elapsed, shot))
        tap(world.controls, "combat_a")
        world.step(config.FIXED_DT)
        self.assertTrue(all(g.state == "AIM" for g in patrol))
        self.assertTrue(all(g.hp == g.max_hp for g in world.enemies))
        advance(world, FinalBoss.aim_duration - config.FIXED_DT, fps=120)
        self.assertFalse(shots)
        world.step(config.FIXED_DT)
        self.assertCountEqual([shot.shooter for _, shot in shots], patrol)
        self.assertEqual(len({time for time, _ in shots}), 1)
        self.assertTrue(all(isinstance(shot, RifleBullet) for _, shot in shots))
        self.assertTrue(all(g.state == "RIFLE_RECOIL" for g in patrol))
        contacted = set()
        for _ in range(1800):
            world.step(config.FIXED_DT)
            contacted.update(g for g in world.enemies if g.state == "ATTACK" and g.has_hit)
        self.assertEqual(contacted, set(world.enemies))
        self.assertTrue(all(shot.impact_target is player for _, shot in shots))
        self.assertEqual(len(shots), 5)
        self.assertTrue(all(g.patrol_role == "melee" for g in world.enemies))

    def test_passing_the_lead_guard_without_attacking_triggers_one_patrol_volley(self):
        for side, moving, jump in ((1, "right", False), (-1, "left", True)):
            with self.subTest(moving=moving, jump=jump):
                world = demo_boss_room()
                player = world.player
                lead, = (g for g in world.enemies if g.patrol_role == "melee")
                patrol = [g for g in world.enemies if g is not lead]
                lead.x = lead.previous_x = 700
                lead.stop()
                player.x = lead.x - side * 125
                player.ground_y = lead.ground_y if jump else lead.ground_y + 90
                shots = []
                world.on_projectile_fired = lambda shot: shots.append((world.elapsed, shot))
                world.controls.press(moving)
                if jump:
                    world.controls.press("left_shift")
                    tap(world.controls, "jump")
                for tick in range(180):
                    if jump and tick == 15:
                        tap(world.controls, "jump")
                    world.step(config.FIXED_DT)
                    if side * (player.x - lead.x) > 0:
                        break
                    self.assertTrue(all(g.patrol_role == "patrol" for g in patrol))
                self.assertGreater(side * (player.x - lead.x), 0)
                if jump:
                    self.assertGreater(player.jump_height, 0)
                world.controls.release(moving)
                world.step(config.FIXED_DT)
                self.assertTrue(all(g.state == "AIM" for g in patrol))
                self.assertEqual(len({g.volley_target for g in patrol}), 1)
                advance(world, 0.95)
                self.assertFalse(shots)
                advance(world, 1.5)
                self.assertCountEqual([shot.shooter for _, shot in shots], patrol)
                self.assertEqual(len({when for when, _ in shots}), 1)
                self.assertTrue(all(g.patrol_role == "melee" for g in patrol))

    def test_passing_a_patroller_while_retreating_from_the_lead_guard_does_not_trigger_fire(self):
        world = demo_boss_room()
        player = world.player
        lead, = (g for g in world.enemies if g.patrol_role == "melee")
        patrol = [g for g in world.enemies if g is not lead]
        lead.x = lead.previous_x = 900
        player.x = 400
        nearest_patroller = min(patrol, key=lambda g: abs(g.x - player.x))
        self.assertLess(nearest_patroller.x, player.x)
        self.assertGreater(lead.x, player.x)
        player.ground_y = world.stage.walkable.bounds[3]
        world.controls.press("left")
        world.controls.press("left_shift")
        advance(world, 0.9)
        self.assertLess(player.x, nearest_patroller.x)
        self.assertTrue(all(g.patrol_role == "patrol" for g in patrol))

    def test_pistol_attack_starts_the_volley_and_a_lethally_interrupted_guard_cannot_fire(self):
        world = demo_boss_room()
        patrol = [g for g in world.enemies if g.patrol_role == "patrol"]
        first = next(g for g in patrol if g.spawn_source == ("edge", 1))
        player = world.player
        player.x, player.ground_y = first.x - 150, first.ground_y
        player.invincible = True
        first.hp = 1
        player.equip_weapon("pistol")
        player.facing = -1
        player.pistol_ammo -= 1
        tap(world.controls, "combat_r")
        advance(world, 1.5)
        self.assertTrue(all(g.patrol_role == "patrol" for g in patrol))
        player.x, player.ground_y = first.x - 150, first.ground_y
        player.facing = 1
        shots = []
        world.on_projectile_fired = shots.append
        tap(world.controls, "combat_a")
        world.step(config.FIXED_DT)
        self.assertTrue(all(g.state == "AIM" for g in patrol))
        self.assertTrue(first.alive)
        advance(world, 1.5)
        self.assertFalse(first.alive)
        self.assertCountEqual([s.shooter for s in shots if type(s) is RifleBullet],
                              [guard for guard in patrol if guard is not first])
