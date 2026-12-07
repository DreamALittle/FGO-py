import logging
import os
import sys
import types
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fgoTeamupParser import IniParser
from fgoTeamupTarget import master_skill2_enemy_target_key,master_skill2_target_key,read_teamup_target,select_attack_target


def load_kernel_without_file_logging():
    logging_module=types.ModuleType('fgoLogging')
    logging_module.getLogger=logging.getLogger
    logging_module.logit=lambda logger,*args,**kwargs:lambda func:func
    logging_module.logMeta=lambda logger:type
    working_directory=os.getcwd()
    os.chdir(os.path.dirname(os.path.dirname(__file__)))
    try:
        with patch.dict(sys.modules,{'fgoLogging':logging_module}):
            import fgoKernel
    finally:
        os.chdir(working_directory)
    return fgoKernel


class ClassicTargetingTests(unittest.TestCase):
    def test_master_skill_two_target_maps_to_enemy_keys(self):
        self.assertEqual(
            [master_skill2_target_key(target) for target in range(8)],
            [None, 'g', 'h', 'i', 'd', 'e', 'f', None],
        )

    def test_master_skill_two_enemy_target_is_routed_independently(self):
        self.assertEqual(master_skill2_enemy_target_key(1,1),'g')
        self.assertEqual(master_skill2_enemy_target_key(1,3,[100,200,300,0,0,0]),'i')
        self.assertEqual(master_skill2_enemy_target_key(1,3,[100,200,0,0,0,0]),'h')
        self.assertEqual(master_skill2_enemy_target_key(1,3,[100,200,0,0,0,300]),'f')
        self.assertIsNone(master_skill2_enemy_target_key(1,3,[0,0,0,0,0,0]))
        self.assertIsNone(master_skill2_enemy_target_key(0,1))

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

    def test_master_skill_two_target_and_skill_three_swap_use_configured_slots(self):
        kernel=load_kernel_without_file_logging()

        class FakeDetect:
            cache=None
            def __init__(self,*args):self.enemyHp=[100,200,300,0,0,0]
            def getSkillTargetCount(self):return 0
            def getEnemyHp(self,pos):return self.enemyHp[pos]
            def isSkillNone(self):return False
            def isSkillCastFailed(self):return False
            def isTurnBegin(self):return True
            def isServantFriend(self,pos):return False
            def setupServantDead(self,friend):pass

        FakeDetect.cache=FakeDetect()
        FakeDetect.cache.getEnemyHp=Mock(return_value=0)
        device=Mock()
        skill_info=[[[0,0,0,0]for _ in range(3)]for _ in range(6)]
        skill_info[3]=[[1,1,0,1]for _ in range(3)]
        master_skill=[[0,0,0,1],[1,1,0,1],[1,1,3,4,2]]
        with patch.object(kernel,'Detect',FakeDetect), \
             patch.object(kernel.fgoDevice,'device',device), \
             patch.object(kernel.ClassicTurn,'skillInfo',skill_info), \
             patch.object(kernel.ClassicTurn,'masterSkill',master_skill), \
             patch.object(kernel.ClassicTurn,'masterSkill2EnemyTarget',3):
            turn=kernel.ClassicTurn()
            turn.stage=turn.stageTurn=turn.stageTotal=1
            turn.friend=[False,False,False]
            turn.countDown[0][2]=[1,1,1]
            turn.castMasterSkill(1)
            turn.castMasterSkill(2)
            self.assertEqual(turn.countDown[0][2],[0,0,0])
            turn.dispatchSkill()

        self.assertEqual(device.perform.call_args_list[:5],[
            call('QE',(300,300)),
            call('i',(300,)),
            call('QR',(300,300)),
            call(('U','I','Z'),(300,300,2600)),
            call('\x08',(2300,)),
        ])
        self.assertEqual([call.args[0] for call in device.press.call_args_list],['J','K','L'])
        FakeDetect.cache.getEnemyHp.assert_not_called()


if __name__ == '__main__':
    unittest.main()
