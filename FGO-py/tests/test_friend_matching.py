import logging
import os
import sys
import types
import unittest
from unittest.mock import patch

import cv2
import numpy


def load_detector_without_file_logging():
    if 'fgoDetect' in sys.modules:
        return sys.modules['fgoDetect']

    logging_module=types.ModuleType('fgoLogging')
    logging_module.getLogger=logging.getLogger
    logging_module.logit=lambda logger,*args,**kwargs:lambda func:func
    logging_module.logMeta=lambda logger:type
    working_directory=os.getcwd()
    os.chdir(os.path.dirname(os.path.dirname(__file__)))
    try:
        with patch.dict(sys.modules,{'fgoLogging':logging_module}):
            import fgoDetect
    finally:
        os.chdir(working_directory)
    return fgoDetect


class FriendMatchingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.detect=load_detector_without_file_logging()

    def test_choose_friend_marker_is_found_along_the_support_list_edge(self):
        detector=self.detect.XDetectBase.__new__(self.detect.XDetectBase)
        detector.im=numpy.zeros((720,1280,3),dtype=numpy.uint8)
        image,_=detector.tmpl.CHOOSEFRIEND
        height,width=image.shape[:2]
        detector.im[352:352+height,1191:1191+width]=image

        self.assertTrue(detector.isChooseFriend())

    def test_friend_template_matches_stable_portrait_when_card_header_changes(self):
        detector=self.detect.XDetectBase.__new__(self.detect.XDetectBase)
        image=numpy.zeros((100,100,3),dtype=numpy.uint8)
        image[22:78,12:88]=numpy.random.RandomState(7).randint(
            0,256,(56,76,3),
        ).astype(numpy.uint8)
        mask=numpy.full((100,100),255,dtype=numpy.uint8)
        portrait=cv2.resize(image[22:78,12:88],(46,34),interpolation=cv2.INTER_CUBIC)
        detector.im=numpy.zeros((720,1280,3),dtype=numpy.uint8)
        detector.im[300:334,400:446]=portrait

        position=detector.findFriend((image,mask))

        self.assertIsNotNone(position)
        self.assertAlmostEqual(position[0],423,delta=1)
        self.assertAlmostEqual(position[1],317,delta=1)


if __name__ == '__main__':
    unittest.main()
