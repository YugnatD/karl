// Modele du sous-ensemble utilise par dsp_macc.vhd
module DSP48E1(output [29:0] ACOUT, output [17:0] BCOUT, output CARRYCASCOUT, output [3:0] CARRYOUT, output MULTSIGNOUT, OVERFLOW, PATTERNBDETECT, PATTERNDETECT, UNDERFLOW,
  output [47:0] P, PCOUT, input [29:0] A, ACIN, input [3:0] ALUMODE, input [17:0] B, BCIN, input [47:0] C, PCIN, input CARRYCASCIN, CARRYIN, input [2:0] CARRYINSEL,
  input CEA1, CEA2, CEAD, CEALUMODE, CEB1, CEB2, CEC, CECARRYIN, CECTRL, CED, CEINMODE, CEM, CEP, CLK, input [24:0] D, input [4:0] INMODE, input MULTSIGNIN, input [6:0] OPMODE,
  input RSTA, RSTALLCARRYIN, RSTALUMODE, RSTB, RSTC, RSTCTRL, RSTD, RSTINMODE, RSTM, RSTP);
 parameter ACASCREG=1, ADREG=0, ALUMODEREG=0, AREG=1, BCASCREG=1, BREG=1, CARRYINREG=0, CARRYINSELREG=0, CREG=0, DREG=0, INMODEREG=0, MREG=1, OPMODEREG=1, PREG=1;
 parameter A_INPUT="DIRECT", B_INPUT="DIRECT", USE_DPORT="FALSE", USE_MULT="MULTIPLY", USE_PATTERN_DETECT="NO_PATDET", USE_SIMD="ONE48", AUTORESET_PATDET="NO_RESET", SEL_MASK="MASK", SEL_PATTERN="PATTERN";
 reg signed [24:0] a=0; reg signed [17:0] b=0; reg signed [42:0] m=0; reg signed [47:0] p=0; reg [6:0] o=0; assign P=p;
 always @(posedge CLK) begin a<=A[24:0]; b<=B; m<=a*b; o<=OPMODE; if(CEP) p <= (o[5:4]==2'b10 ? p : 48'sd0) + m; end
endmodule
