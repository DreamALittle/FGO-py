import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fgoTeamupParser import IniParser
from fgoTeamupTarget import master_skill2_target_key,read_teamup_target,select_attack_target


class ClassicTargetingTests(unittest.TestCase):
    def test_master_skill_two_target_maps_to_enemy_keys(self):
        self.assertEqual(
            [master_skill2_target_key(target) for target in range(4)],
            [None, 'g', 'h', 'i'],
        )

    def test_attack_target_uses_configured_living_enemy(self):
        for configured,expected in ((1,0),(2,1),(3,2)):
            self.assertEqual(select_attack_target(configured,[100,200,1,0,0,0]),expected)

    def test_attack_target_falls_back_to_highest_hp_living_enemy(self):
        self.assertEqual(
            select_attack_target(1, [0, 200, 500, 0, 0, 0]),
            2,
        )
        self.assertEqual(
            select_attack_target(0, [100, 200, 0, 0, 0, 0]),
            1,
        )

    def test_attack_target_is_none_when_no_enemy_is_alive(self):
        self.assertIsNone(
            select_attack_target(1, [0, 0, 0, 0, 0, 0]),
        )

    def test_missing_target_options_default_to_automatic(self):
        teamup = IniParser('')
        teamup.read_dict({
            'DEFAULT': {
                'masterSkill': '[]',
            },
        })
        teamup['Legacy'] = {}
        self.assertEqual(read_teamup_target(teamup['Legacy'],'masterSkill2EnemyTarget'),0)
        self.assertEqual(read_teamup_target(teamup['Legacy'],'attackTarget'),0)


if __name__ == '__main__':
    unittest.main()
