import unittest

import config
from stage import Stage
from tests.helpers import advance, expected_numeric_summons, tap
from world import World


class DemoModeTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.world.cleared_stages.update((0, 1))
        self.world.demo = True
        self.world.reset()

    def test_six_manual_encounters_use_native_enemies_drops_and_one_second_loading(self):
        world = self.world
        self.assertEqual(len(world.stages), 6)
        for index, source_index in enumerate((0, 2, 4, 6, 8, 10)):
            with self.subTest(source_index=source_index):
                stage = world.stage
                native = Stage(source_index)
                self.assertEqual(stage.image_name, native.image_name)
                self.assertEqual(stage.walkable.bounds, native.walkable.bounds)
                self.assertEqual(stage.initial_drop_kinds, native.initial_drop_kinds)
                self.assertEqual(len(stage.drop_items), 15)
                self.assertTrue(all(item.kind in native.initial_drop_kinds for item in stage.drop_items))
                advance(world, 3)
                tap(world.controls, "stage_exits")
                world.step(config.FIXED_DT)
                self.assertEqual(stage.spawner.spawned_count, 0)
                self.assertNotIn(1, stage.arrow_sides)

                tap(world.controls, "spawn_2")
                world.step(config.FIXED_DT)
                world.enemies[0].take_damage(world.enemies[0].hp)
                tap(world.controls, "spawn_1")
                world.step(config.FIXED_DT)
                self.assertEqual([type(enemy) for enemy in world.enemies],
                                 expected_numeric_summons(source_index, 3))
                world.enemies[1].take_damage(world.enemies[1].hp)
                world.step(config.FIXED_DT)
                self.assertNotIn(1, stage.arrow_sides)
                world.enemies[2].take_damage(world.enemies[2].hp)
                world.step(config.FIXED_DT)
                self.assertEqual(stage.defeated_count, 3)
                if index == 5:
                    self.assertIsNone(stage.destination(1))
                    break
                self.assertIn(1, stage.arrow_sides)
                world.player.x = config.WORLD_WIDTH - config.STAGE_EXIT_MARGIN
                world.controls.press("right")
                # A fresh summon wins even if the player is crossing the open exit.
                tap(world.controls, "spawn_1")
                world.update(config.FIXED_DT)
                self.assertFalse(world.stage_loading)
                self.assertNotIn(1, stage.arrow_sides)
                world.enemies[-1].take_damage(world.enemies[-1].hp)
                world.update(config.FIXED_DT)
                world.update(config.FIXED_DT)
                world.controls.release("right")
                self.assertEqual(world.stage_loading_remaining, 1.0)
                self.assertFalse(world.entering_factory_gate)
                world.update(0.99)
                self.assertIs(world.stage, stage)
                world.update(0.01)
                self.assertEqual(world.stage_index, index + 1)
        self.assertEqual(world.cleared_stages, {0, 1})

    def test_factory_gate_relocks_and_uses_the_loading_screen_to_enter_the_interior(self):
        world = self.world
        world.select_stage(2)
        stage = world.stage
        self.assertIsNotNone(stage.factory_gate)
        for batch in range(2):
            tap(world.controls, "spawn_1")
            world.update(config.FIXED_DT)
            self.assertEqual(stage.factory_gate.state, "CLOSED")
            self.assertFalse(world.stage_loading)
            world.enemies[-1].take_damage(world.enemies[-1].hp)
            world.update(config.FIXED_DT)
            advance(world, config.FACTORY_GATE_DURATION + config.FIXED_DT, fps=120)
            self.assertTrue(stage.factory_gate.finished)
            world.player.x, world.player.ground_y = stage.factory_doorway(world.player.x)
        world.update(config.FIXED_DT)
        self.assertTrue(world.stage_loading)
        self.assertFalse(world.entering_factory_gate)
        world.update(1.0)
        self.assertEqual(world.stage.image_name, config.FACTORY_INSIDE_IMAGES[0])

    def test_retry_and_restart_keep_manual_spawning_and_campaign_progress(self):
        world = self.world
        world.select_stage(4)
        world.spawn_enemies(3)
        world.retry_current_map()
        self.assertEqual(world.stage.image_name, config.LAB_STAGE_IMAGES[0])
        self.assertFalse(world.enemies or world.stage.arrow_sides)
        tap(world.controls, "restart")
        world.update(config.FIXED_DT)
        self.assertEqual(world.stage.image_name, config.STAGE_IMAGE)
        self.assertEqual(len(world.stages), 6)
        self.assertFalse(world.enemies or world.stage.arrow_sides)
        self.assertEqual(world.cleared_stages, {0, 1})
