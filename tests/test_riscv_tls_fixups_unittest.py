"""RISC-V Initial-Exec and Local-Exec thread-local fixups become GTIRB symbolic operands."""
import unittest

import gtirb

from gtirb_rewriting import Assembler

A = gtirb.SymbolicExpression.Attribute


class RiscvTlsFixupTests(unittest.TestCase):
    def test_tls_operands(self):
        cases = [
            ("auipc t0,%tls_ie_pcrel_hi(tls_var)", {A.GOT, A.TPREL}, 0),
            ("lui t0,%tprel_hi(tls_var)", {A.TPREL, A.HI}, 0),
            ("addi t0,tp,%tprel_lo(tls_var)", {A.TPREL, A.LO}, 0),
            ("lw t0,%tprel_lo(tls_var)(tp)", {A.TPREL, A.LO}, 0),
            ("sw t0,%tprel_lo(tls_var+8)(tp)", {A.TPREL, A.LO}, 8),
        ]
        for assembly, attributes, addend in cases:
            with self.subTest(assembly=assembly):
                module = gtirb.Module(name="test", isa=gtirb.Module.ISA.ValidButUnsupported,
                                      file_format=gtirb.Module.FileFormat.ELF, ir=gtirb.IR())
                module.aux_data["archInfo"] = gtirb.AuxData({"ISA": "RISCV64"}, "mapping<string,string>")
                gtirb.Symbol("tls_var", payload=gtirb.ProxyBlock(module=module), module=module)
                assembler = Assembler(module)
                assembler.assemble(assembly)
                (expression,) = assembler.finalize().text_section.symbolic_expressions.values()
                self.assertEqual((expression.symbol.name, expression.offset), ("tls_var", addend))
                self.assertEqual(expression.attributes, attributes)


if __name__ == "__main__":
    unittest.main()
