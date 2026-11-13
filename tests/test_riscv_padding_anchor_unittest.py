"""Padding must not begin at an interior PC-relative anchor."""
import unittest
import gtirb
import gtirb_rewriting

class PaddingAnchorTests(unittest.TestCase):
    def check_anchor(self, prefix):
        nop = bytes.fromhex("13000000")
        code = gtirb.CodeBlock(size=16)
        anchor = gtirb.CodeBlock(offset=12, size=0)
        body = gtirb.ByteInterval(address=0x1000, contents=nop * 4,
                                 blocks=[code, anchor])
        following = gtirb.CodeBlock(size=4)
        next_interval = gtirb.ByteInterval(contents=nop, blocks=[following])
        intervals = [body, next_interval]
        original = {code, anchor, following}
        if prefix:
            first = gtirb.CodeBlock(size=4)
            intervals.insert(0, gtirb.ByteInterval(address=0x1000, contents=nop,
                                                  blocks=[first]))
            original.add(first)
        result = gtirb_rewriting.join_byte_intervals(
            intervals, nop=nop, alignment={following: 32}, tables=[])
        padding = set(result.blocks) - original
        self.assertTrue(padding)
        self.assertTrue(all(block.offset >= code.offset + code.size for block in padding))
        self.assertEqual(anchor.offset, code.offset + 12)
        self.assertEqual(following.address % 32, 0)

    def test_anchor_in_destination(self):
        self.check_anchor(False)

    def test_anchor_in_appended_interval(self):
        self.check_anchor(True)

if __name__ == '__main__':
    unittest.main()
