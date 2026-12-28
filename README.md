# gtirb-rewriting

## This Fork

This is the rewriting library of [Teapot](https://github.com/titech-caras/teapot/tree/multiarch), a fork of
[GrammaTech/gtirb-rewriting](https://github.com/GrammaTech/gtirb-rewriting). You need it to use Teapot or to rewrite RISC-V
programs. For anything else, use the original.

What it adds ([all differences](CHANGES.txt)):

- Only the blocks that change are prepared, which saves time and memory for large programs.
- RISC-V (RV64): decoder, assembler, and insertions that keep PC-relative addresses intact.
- The live registers that [Teapot's ddisasm](https://github.com/lin-toto/ddisasm) writes stay at their instructions when
  code moves.

Use the branch `main`. Teapot's `requirements.txt` installs the matching commit. To install the library alone:

```sh
python3 -m pip install "gtirb-rewriting @ git+https://github.com/lin-toto/gtirb-rewriting.git" capstone==6.0.0a11
```

Without the second name, pip takes Capstone 5, which does not decode RISC-V completely.

To run the tests in a clone of this repository:

```sh
python3 -m pip install -r requirements-tests.txt
python3 -m pytest tests
```

## Overview

The gtirb-rewriting package provides a Python API for rewriting GTIRB files.

## Getting Started

See the documentation in the [Getting Started guide](doc/Getting-Started.md).

Watch the [gtirb-rewriting presentation][] which introduces
gtirb-rewriting and then demonstrates writing an example binary
transform from scratch.

[gtirb-rewriting presentation]: https://download.grammatech.com/research/gtirb-rewriting.mp4

## Supported ABIs

| ISA          | File Format |
|--------------|-------------|
| ARM64        | ELF         |
| IA32 (x86)   | PE          |
| X64 (x86-64) | ELF         |
| X64 (x86-64) | PE          |
| MIPS32[^mips]| ELF         |

[^mips]: Currently, only partial support is available for MIPS32.

## Design

A `Pass` registers changes to be made in a module with the `RewritingContext`
passed to `begin_module`.

When using `RewritingContext.register_insert`, each change has a given `Scope`
and a `Patch` to apply. The `Scope` allows the pass to declaratively state
where the patch should be applied. Currently supported are:
* `AllBlocksScope` to insert in every basic block
* `AllFunctionsScope` to insert into every function's entry blocks or exit
   blocks.
* `SingleBlockScope` to insert at a specific block

Alternatively, `RewritingContext.insert_at` and `RewritingConext.replace_at`
take an exact location of function / block / offset to insert at.

A `Patch` consists of a method to generate an assembly string and a
`Constraints` object that describes metadata about the assembly (e.g. what
registers it clobbers or how many scratch registers it needs).

Once all changes from all passes have been registered, the rewriting context
finds concrete insertion locations to insert the patch into. This is based
off of the scope requested and the constraints in the patch. If the scope
allows it, the rewriting context may attempt to find a location that is
cheaper (e.g. requires no register spills). This is called bubbling.

After resolving the concrete insertion location, the patch is asked to
generate its assembly code. The assembly is then assembled to machine code and
inserted into the GTIRB representation. If the assembly refers to any symbols,
the rewriting API will look them up in the GTIRB module's symbol table
(asserting that they exist) and create the appropriate symbolic expressions.
Also, if the patch's constraints require additional work like aligning the
stack or spilling to free up the requested scratch register, this code will be
generated at this point.

A pass may optionally be called back after all patches have been applied with
the `end_module` method. This provides an opportunity to do per-module work,
such as writing an edge map for a profiling pass.

### Preparation

Before the patches are applied, the rewriting context lays out the module, if needed, and separates the blocks that can
change. It prepares only these blocks if all targets are exact locations, `AllBlocksScope`, `AllFunctionsScope` or
`SingleBlockScope`. For your own scope class it prepares the whole module, and refuses to if that could tear data blocks
apart that lie next to each other.

A replacement of another size that covers the start or the end of an overlapping block raises `AmbiguousIRError`.

ELF symbols with absolute values (`SHN_ABS` in `elfSymbolInfo`) keep their values. A local symbol without a section,
whose value lies outside the module, becomes such a symbol.

### RISC-V

The two halves of a PC-relative address (AUIPC and `%pcrel_lo`) stay connected when code is inserted between them or in
front of them. To change such a pair, replace both instructions with their relocations and give the new AUIPC a new symbol.
If only the AUIPC is removed or changed, the context raises an error.

There is no RISC-V ABI in this package; a client brings its own `ABI` class, as Teapot does. For RISC-V code, use
`gtirb_rewriting.decoder.GtirbInstructionDecoder` with Capstone 6.

## Aux Data Tables

gtirb-rewriting uses some non-standardized aux data tables for preserving
state across rewrites.

| <!-- --> | <!-- -->                                                 |
|----------|----------------------------------------------------------|
| Label    | ```"leafFunctions"``` .                                  |
| Type     | ```std::map<gtirb:UUID,uint8_t>```                       |
| Key      | The gtirb::UUID of a function.                           |
| Value    | Whether or not the function was a leaf function (0/1).   |
| AttachedTo | gtirb::Module                                          |
| Notes    | This table tracks whether functions were leaf functions when gtirb-rewriting initially saw them, which may not reflect the current state as rewriting passes can add calls. |

If a module has the tables `liveRegisterSets` and `liveRegisterSetsHigh` (`mapping<Offset,uint64_t>`), their entries move
with the instructions. New and replaced instructions have no entry. An entry says what was live in the original program: if
a pass uses other registers or changes the control flow, remove the entries that depend on it.

## Copyright and Acknowledgments

Copyright (C) 2020 GrammaTech, Inc.

This code is licensed under the GPLv3 license. See the LICENSE file in
the project root for license terms.

This project is sponsored by the Office of Naval Research, One Liberty
Center, 875 N. Randolph Street, Arlington, VA 22203 under contract
#N68335-17-C-0700.  The content of the information does not necessarily
reflect the position or policy of the Government and no official
endorsement should be inferred.
