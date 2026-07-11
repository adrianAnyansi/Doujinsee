import unittest

from typing import List, Tuple, Set

import logging
import sys
import os.path as os_path

from util.UtilModule import BiMap

sys.path.append(os_path.dirname(os_path.dirname(os_path.dirname(__file__))))

unittestLogger = logging.getLogger(__name__)

class HelperClassTest(unittest.TestCase):
    """
    Testing various helper classes
    """

    def test_1_bihash(self):
        """
        Test BiHash creation & get
        """

        kv = { chr(65+n): n for n in range(0,10)}
        
        bihash:BiMap[str,int] = BiMap()
        for (key, value) in kv.items():
            bihash.setKeyValue(key, value)
        
        (k,v) = list(kv.items())[1]
        self.assertEqual(v, bihash.getFromKey(k))
        self.assertEqual(k, bihash.getFromValue(v))
        
        bihash2 = BiMap(kv)
        self.assertEqual(v, bihash2.getFromKey(k))
        self.assertEqual(k, bihash2.getFromValue(v))
        