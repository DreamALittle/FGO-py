import logging
import os
import sys
import types
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fgoTeamupParser import IniParser
from fgoTeamupTarget import master_skill2_enemy_target_key,master_skill2_target_key,read_teamup_target,select_attack_target


_kernel=None


def load_kernel_without_file_logging():
    global _kernel
    if _kernel is not None:return _kernel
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
    _kernel=fgoKernel
    return _kernel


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
            masterSkillMenuOpen=False
            def __init__(self,*args):self.enemyHp=[100,200,300,0,0,0]
            def getSkillTargetCount(self):return 0
            def isMasterSkillMenuOpen(self):return self.masterSkillMenuOpen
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
            def perform(keys,waits):
                if keys=='Q':FakeDetect.masterSkillMenuOpen=True
                elif isinstance(keys,str) and keys in 'WER':FakeDetect.masterSkillMenuOpen=False
            device.perform.side_effect=perform
            turn=kernel.ClassicTurn()
            turn.stage=turn.stageTurn=turn.stageTotal=1
            turn.friend=[False,False,False]
            turn.countDown[0][2]=[1,1,1]
            turn.castMasterSkill(1)
            turn.castMasterSkill(2)
            self.assertEqual(turn.countDown[0][2],[0,0,0])
            turn.dispatchSkill()

        self.assertEqual(device.perform.call_args_list[:7],[
            call('Q',(1000,)),
            call('E',(1000,)),
            call('i',(1000,)),
            call('Q',(1000,)),
            call('R',(1000,)),
            call(('U','I','Z'),(1000,1000,3500)),
            call('\x08',(3000,)),
        ])
        self.assertEqual([call.args[0] for call in device.press.call_args_list],['J','K','L'])
        FakeDetect.cache.getEnemyHp.assert_not_called()

    def test_master_skill_stops_before_attack_if_menu_does_not_open(self):
        kernel=load_kernel_without_file_logging()

        class FakeDetect:
            cache=None
            def __init__(self,*args):pass
            def isMasterSkillMenuOpen(self):return False

        device=Mock()
        with patch.object(kernel,'Detect',FakeDetect), \
             patch.object(kernel.fgoDevice,'device',device):
            turn=kernel.ClassicTurn()
            with self.assertRaises(kernel.ScriptStop):
                turn.castMasterSkill(1)

        self.assertEqual(device.perform.call_args_list,[
            call('Q',(1000,)),
            call('Q',(1000,)),
        ])
        self.assertEqual(turn.countDown[1][1],1)

    def test_master_skill_menu_detection_uses_skill_slot_frames(self):
        kernel=load_kernel_without_file_logging()
        detect_class=kernel.Detect.provider['CN']
        detect_globals=detect_class.isMasterSkillMenuOpen.__globals__
        cv2=detect_globals['cv2']
        numpy=detect_globals['numpy']
        detector=object.__new__(detect_class)
        detector.im=numpy.zeros((720,1280,3),dtype=numpy.uint8)
        edge_frames=[True,True,False]

        def fake_canny(image,*args):
            edges=numpy.zeros(image.shape,dtype=numpy.uint8)
            if edge_frames.pop(0):
                edges[:5,:]=edges[-5:,:]=255
                edges[:,:5]=edges[:,-5:]=255
            return edges

        with patch.object(cv2,'Canny',side_effect=fake_canny):
            self.assertTrue(detector.isMasterSkillMenuOpen())
        edge_frames[:]=[True,False,False]
        with patch.object(cv2,'Canny',side_effect=fake_canny):
            self.assertFalse(detector.isMasterSkillMenuOpen())

    def test_unaccepted_configured_skill_is_retried_next_turn(self):
        kernel=load_kernel_without_file_logging()

        class FakeDetect:
            cache=None
            calls=[]
            def __init__(self,*args):self.calls.append(args)
            def isSkillNone(self):return True
            def isTurnBegin(self):return True

        device=Mock()
        skill_info=[[[0,0,0,7]for _ in range(3)]for _ in range(6)]
        skill_info[0][0]=[1,1,0,1]
        with patch.object(kernel,'Detect',FakeDetect), \
             patch.object(kernel.fgoDevice,'device',device), \
             patch.object(kernel.ClassicTurn,'skillInfo',skill_info):
            turn=kernel.ClassicTurn()
            turn.stage=turn.stageTurn=turn.stageTotal=1
            turn.friend=[False,False,False]
            turn.dispatchSkill()
            self.assertEqual(turn.countDown[0][0][0],1)
            turn.dispatchSkill()

        self.assertEqual([call.args[0] for call in device.press.call_args_list],['A','A'])
        self.assertEqual(FakeDetect.calls.count((1.2,)),2)


if __name__ == '__main__':
    unittest.main()
