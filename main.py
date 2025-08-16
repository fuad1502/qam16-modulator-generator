from numpy import binary_repr, cos, sin, pi, sqrt

def float_to_fixed_point(value, B, P):
    repr = binary_repr(int(value * pow(2, P)), B)
    return repr[0:(B-P)] + "_" + repr[B-P:B]

def rrc_impulse_response(tau, alpha, t):
    h0 = (1 / sqrt(tau)) * (1 + alpha * (4 / pi - 1))
    scale = 0.05
    if t == 0:
        return scale * h0
    else:
        term1 = scale * 1
        term2 = (4 * alpha / (pi * sqrt(tau)))
        term3 = (cos(pi * (1 + alpha) * t / tau)) 
        term4 = tau / (4 * alpha * t) * sin(pi * (1 - alpha) * t / tau)
        term5 = (1 - pow(4 * alpha * t / tau, 2))
        return float(term1 * term2 * ((term3 + term4) / term5))

def calculate_fir_coeffs(alpha, M, D, B, P):
    tau = 1
    N = M * D

    fir_coeffs = []
    for i in range(-(N - 1) // 2, (N - 1) // 2 + 1):
        t = i * tau / M
        fir_coeffs.append(rrc_impulse_response(tau, alpha, t))

    res = []
    for coeff in fir_coeffs:
        res.append(float_to_fixed_point(coeff, B, P))
    return res

def generate_rrc(fir_coeffs, B, P):
    N = len(fir_coeffs)
    f = open("rrc.sv", "w")

    print(f"""module rrc #(
    int B = {B},
    int P = {P}
) (
    input logic clk,
    input logic symbol_clk_en,
    input logic rst_n,
    input logic signed [B-1:0] in,
    output wire signed [B-1:0] out
);""", file = f)
    print(file = f)

    for i in range(0,N):
        print(f"  logic signed [B-1:0] d{i};", file = f)
    for i in range(N):
        print(f"  wire signed [2*B-1:0] b{i};", file = f)
    print()

    print("  wire signed [2*B-1:0] temp;", file = f)
    print(file = f)

    print("""  always_ff @(posedge clk) begin
  if (!rst_n) begin
      d0 <= 0;
    end else if (symbol_clk_en) begin
      d0 <= in;
    end else begin
      d0 <= 0;
    end
  end""", file = f)
    print(file = f)

    for i, coeff in enumerate(fir_coeffs):
        print(f"  assign b{i} = d{i} * {B}'sb{coeff};", file = f)
    print(file = f)

    summation = "  assign temp = "
    for i in range(N):
        summation += f"b{i}"
        if i != N-1:
            summation += " + "
    summation += ";"
    print(summation, file = f)
    print("  assign out = $signed(temp[B+P-1:P]);", file = f)
    print(file = f)

    print(f"  always_ff @(posedge clk) begin\n" \
           "    if (!rst_n) begin", file = f)
    for i in range(1,N):
        print(f"      d{i} <= 0;", file = f)
    print("    end else begin", file = f)
    for i in range(1,N):
        print(f"      d{i} <= d{i-1};", file = f)
    print("    end\n" \
          "  end\n\n"
          "endmodule", file = f)

def generate_clk_gates(M):
    f = open("clk_gates.sv", "w")
    print(f"""module clk_gates #(
    int M = {M},
    int C = $clog2(2 * M)
) (
    input  logic clk,
    input  logic rst_n,
    output wire  symbol_clk_en,
    output wire  byte_clk_en
);
  logic [C-1:0] counter;

  always_ff @(posedge clk) begin
    if (!rst_n || (int'(counter) == (M * 2 - 1))) begin
      counter <= 0;
    end else begin
      counter <= counter + 1;
    end
  end

  assign byte_clk_en   = (counter == 0) ? 1'b1 : 1'b0;
  assign symbol_clk_en = ((counter == 0) || (int'(counter) == M)) ? 1'b1 : 1'b0;

endmodule""", file = f)

def generate_qam16_modulator(B, P):
    f = open("qam16_modulator.sv", "w")
    print(f"""module qam16_modulator #(
    int B = {B}
) (
    input logic clk,
    input logic byte_clk_en,
    input logic symbol_clk_en,
    input logic rst_n,
    input logic [7:0] in,
    output logic signed [B-1:0] out_I,
    output logic signed [B-1:0] out_Q
);

  logic [3:0] d0;
  logic [3:0] d1;
  wire  [3:0] d0_in;
  wire  [3:0] d1_in;

  assign d0_in = (byte_clk_en == 1'b1) ? in[3:0] : 0;
  assign d1_in = (byte_clk_en == 1'b1) ? in[7:4] : d0;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      d0 <= 0;
      d1 <= 0;
    end else if (symbol_clk_en) begin
      d0 <= d0_in;
      d1 <= d1_in;
    end else begin
      d0 <= d0;
      d1 <= d1;
    end
  end

  always_comb begin
    unique case (d1[3:2])
      2'b00: out_I = {B}'sb{float_to_fixed_point(-1, B, P)};
      2'b01: out_I = {B}'sb{float_to_fixed_point(-1/3, B, P)};
      2'b10: out_I = {B}'sb{float_to_fixed_point(1/3, B, P)};
      2'b11: out_I = {B}'sb{float_to_fixed_point(1, B, P)};
    endcase
  end

  always_comb begin
    unique case (d1[1:0])
      2'b00: out_Q = {B}'sb{float_to_fixed_point(1, B, P)};
      2'b01: out_Q = {B}'sb{float_to_fixed_point(1/3, B, P)};
      2'b10: out_Q = {B}'sb{float_to_fixed_point(-1/3, B, P)};
      2'b11: out_Q = {B}'sb{float_to_fixed_point(-1, B, P)};
    endcase
  end

endmodule""", file = f)

def generate_top_level(B):
    f = open("top_level.sv", "w")
    print(f"""module top_level #(
    int B = {B}
) (
    input logic clk,
    input logic rst_n,
    input logic [7:0] in,
    output wire signed [B-1:0] out_I,
    output wire signed [B-1:0] out_Q
);

  wire symbol_clk_en;
  wire byte_clk_en;
  wire signed [B-1:0] out_I_unfiltered;
  wire signed [B-1:0] out_Q_unfiltered;

  clk_gates clk_gates_inst (
      .clk(clk),
      .rst_n(rst_n),
      .symbol_clk_en(symbol_clk_en),
      .byte_clk_en(byte_clk_en)
  );

  qam16_modulator qam16_modulator_inst (
      .clk(clk),
      .rst_n(rst_n),
      .symbol_clk_en(symbol_clk_en),
      .byte_clk_en(byte_clk_en),
      .in(in),
      .out_I(out_I_unfiltered),
      .out_Q(out_Q_unfiltered)
  );

  rrc rrc_i_inst (
      .clk(clk),
      .rst_n(rst_n),
      .symbol_clk_en(symbol_clk_en),
      .in(out_I_unfiltered),
      .out(out_I)
  );

  rrc rrc_q_inst (
      .clk(clk),
      .rst_n(rst_n),
      .symbol_clk_en(symbol_clk_en),
      .in(out_Q_unfiltered),
      .out(out_Q)
  );

endmodule""", file = f)

def main():
    M = 7
    D = 5
    B = 16
    P = 14
    alpha = 0.5

    fir_coeffs = calculate_fir_coeffs(alpha, M, D, B, P);

    generate_rrc(fir_coeffs, B, P)
    generate_clk_gates(M)
    generate_qam16_modulator(B, P)
    generate_top_level(B)

if __name__ == "__main__":
    main()
