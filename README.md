# QAM16 Modulator Generator

Generate a QAM16 modulator SystemVerilog project. Created as a demo project for [Oombak](https://github.com/fuad1502/oombak).

## Generate SystemVerilog project

```sh
python3 main.py
```

Output files:
- `clk_gates.sv`
- `qam16_modulator.sv`
- `rrc.sv`
- `top_level.sv` (top-level module)

Default parameters:
- M (samples / symbol) = 7
- D (root-raised-cosine FIR depth) = 5 symbols
- B (total number of bits) = 16 bits
- P (number of fractional bits) = 14 bits
