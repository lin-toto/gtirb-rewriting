"""End-symbol/CFI ownership without optional pytest test dependencies."""
import unittest
from uuid import UUID, uuid4

import gtirb
from gtirb_functions import Function
from gtirb_rewriting._modify import make_modify_cache, remove_block


class CfiEndSymbolsTests(unittest.TestCase):
    def test_empty_tail_end_symbols_follow_endproc(self):
        for isa, nop in ((gtirb.Module.ISA.X64, b'\x90'),
                         (gtirb.Module.ISA.ARM64, bytes.fromhex('1f2003d5')),
                         (gtirb.Module.ISA.RISCV64, bytes.fromhex('0100'))):
            for separate in (False, True):
                for proxy in (False, True):
                    with self.subTest(isa=isa, separate=separate, proxy=proxy):
                        module = gtirb.Module(name='boundary', isa=isa,
                                              file_format=gtirb.Module.FileFormat.ELF)
                        ir = gtirb.IR(modules=[module])
                        section = gtirb.Section(name='.text', module=module)
                        interval = gtirb.ByteInterval(address=0x1000, contents=nop if separate else nop*2,
                                                     section=section)
                        caller = gtirb.CodeBlock(size=len(nop), byte_interval=interval)
                        if separate:
                            tail_interval = gtirb.ByteInterval(address=0x1000+len(nop), section=section)
                            next_interval = gtirb.ByteInterval(address=0x1000+len(nop), contents=nop,
                                                              section=section)
                        else:
                            tail_interval = next_interval = interval
                        offset = 0 if separate else len(nop)
                        tail = gtirb.CodeBlock(size=0, offset=offset, byte_interval=tail_interval)
                        following = gtirb.CodeBlock(size=len(nop), offset=offset, byte_interval=next_interval)
                        end = gtirb.Symbol('lsda_end', payload=tail, at_end=True, module=module)
                        start = gtirb.Symbol('entry', payload=tail, module=module)
                        functions = [Function(uuid4(), {caller}, {caller, tail}, []),
                                     Function(uuid4(), {following}, {following}, [])]
                        endproc = ('.cfi_endproc', [], UUID(int=0))
                        module.aux_data['cfiDirectives'] = gtirb.AuxData(
                            {gtirb.Offset(tail, 0): [endproc]},
                            'mapping<Offset,sequence<tuple<string,sequence<int64_t>,UUID>>>')
                        with make_modify_cache(module, functions) as cache:
                            self.assertTrue(remove_block(cache, tail, retarget_to_proxy=proxy))
                        self.assertEqual(module.aux_data['cfiDirectives'].data,
                                         {gtirb.Offset(caller, caller.size): [endproc]})
                        if proxy:
                            self.assertIsInstance(end.referent, gtirb.ProxyBlock)
                            self.assertIs(start.referent, end.referent)
                        else:
                            self.assertIs(end.referent, caller)
                            self.assertTrue(end.at_end)
                            self.assertIs(start.referent, following)
                            self.assertFalse(start.at_end)


if __name__ == '__main__':
    unittest.main()
